from http.cookiejar import MozillaCookieJar
import json
from pathlib import Path
from unittest.mock import Mock

import pytest

from finary_uapi import auth
from finary_uapi.constants import (
    APP_ROOT,
    CLERK_ROOT,
    COOKIE_FILENAME,
    CREDENTIAL_FILE,
    JWT_FILENAME,
)
from finary_uapi.signin import signin


@pytest.fixture(autouse=True)
def isolated_auth(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("FINARY_EMAIL", raising=False)
    monkeypatch.delenv("FINARY_PASSWORD", raising=False)


def completed_signin() -> dict[str, object]:
    return {
        "response": {"status": "complete"},
        "client": {
            "sessions": [
                {"id": "test-session", "last_active_token": {"jwt": "test-token"}}
            ]
        },
    }


@pytest.mark.parametrize("use_environment", [True, False])
def test_signin_saves_session(
    use_environment, monkeypatch, http: Mock, response
) -> None:
    if use_environment:
        monkeypatch.setenv("FINARY_EMAIL", "unit@example.test")
        monkeypatch.setenv("FINARY_PASSWORD", "test-password")
    else:
        Path(CREDENTIAL_FILE).write_text(
            json.dumps({"email": "unit@example.test", "password": "test-password"}),
            encoding="utf-8",
        )
    payload = completed_signin()
    http.side_effect = [response(payload)]

    assert signin() == payload
    sent = http.call_args.kwargs
    assert sent["url"] == f"{CLERK_ROOT}/v1/client/sign_ins"
    assert sent["method"] == "POST"
    assert sent["data"] == {
        "identifier": "unit@example.test",
        "password": "test-password",
    }
    assert json.loads(Path(JWT_FILENAME).read_text()) == {
        "session_id": "test-session",
        "session_token": "test-token",
    }
    assert Path(COOKIE_FILENAME).is_file()


def test_signin_with_mfa(monkeypatch, http: Mock, response) -> None:
    monkeypatch.setenv("FINARY_EMAIL", "unit@example.test")
    monkeypatch.setenv("FINARY_PASSWORD", "test-password")
    monkeypatch.setattr("finary_uapi.signin.time.sleep", Mock())
    http.side_effect = [
        response({"response": {"status": "needs_second_factor", "id": "challenge"}}),
        response(completed_signin()),
    ]

    assert signin("123456") == completed_signin()
    sent = http.call_args.kwargs
    assert (
        sent["url"]
        == f"{CLERK_ROOT}/v1/client/sign_ins/challenge/attempt_second_factor"
    )
    assert sent["data"] == {"strategy": "totp", "code": "123456"}


def test_missing_mfa_keeps_existing_files(monkeypatch, http: Mock, response) -> None:
    monkeypatch.setenv("FINARY_EMAIL", "unit@example.test")
    monkeypatch.setenv("FINARY_PASSWORD", "test-password")
    Path(JWT_FILENAME).write_text("old token", encoding="utf-8")
    Path(COOKIE_FILENAME).write_text("old cookies", encoding="utf-8")
    http.side_effect = [response({"response": {"status": "needs_second_factor"}})]

    with pytest.raises(RuntimeError, match="OTP code is required"):
        signin()

    assert Path(JWT_FILENAME).read_text() == "old token"
    assert Path(COOKIE_FILENAME).read_text() == "old cookies"


@pytest.mark.parametrize("status", [200, 403])
def test_prepare_session_refresh_or_cached_token(status, http: Mock, response) -> None:
    Path(JWT_FILENAME).write_text(
        json.dumps({"session_id": "test-session", "session_token": "old-token"}),
        encoding="utf-8",
    )
    MozillaCookieJar(COOKIE_FILENAME).save()
    http.side_effect = [response({"jwt": "new-token"}, status=status)]

    expected_token = "new-token" if status == 200 else "old-token"
    with auth.prepare_session() as session:
        assert session.headers["authorization"] == f"Bearer {expected_token}"
        assert session.impersonate == "chrome110"
    assert json.loads(Path(JWT_FILENAME).read_text())["session_token"] == expected_token
    http.assert_called_once_with(
        method="POST",
        url=f"{CLERK_ROOT}/v1/client/sessions/test-session/tokens",
        headers={"Origin": APP_ROOT, "Referer": APP_ROOT},
    )


def test_rejected_mfa_does_not_save_session(monkeypatch, http: Mock, response) -> None:
    monkeypatch.setenv("FINARY_EMAIL", "unit@example.test")
    monkeypatch.setenv("FINARY_PASSWORD", "test-password")
    monkeypatch.setattr("finary_uapi.signin.time.sleep", Mock())
    http.side_effect = [
        response({"response": {"status": "needs_second_factor", "id": "challenge"}}),
        response({"errors": [{"long_message": "Incorrect code"}]}, status=422),
    ]

    with pytest.raises(RuntimeError, match="Login failed: Incorrect code"):
        signin("000000")

    assert not Path(JWT_FILENAME).exists()
    assert not Path(COOKIE_FILENAME).exists()


@pytest.mark.parametrize(
    "status,payload",
    [
        (429, {"errors": [{"long_message": "Too many requests"}]}),
        (200, {"response": {"status": "needs_first_factor"}}),
    ],
)
def test_incomplete_signin_does_not_replace_saved_session(
    status, payload, monkeypatch, http: Mock, response
) -> None:
    monkeypatch.setenv("FINARY_EMAIL", "unit@example.test")
    monkeypatch.setenv("FINARY_PASSWORD", "test-password")
    Path(JWT_FILENAME).write_text("old token", encoding="utf-8")
    Path(COOKIE_FILENAME).write_text("old cookies", encoding="utf-8")
    http.side_effect = [response(payload, status=status)]

    assert signin() == payload
    assert http.call_count == 1
    assert Path(JWT_FILENAME).read_text() == "old token"
    assert Path(COOKIE_FILENAME).read_text() == "old cookies"

from http.cookiejar import MozillaCookieJar
import json
import logging
import os
import stat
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
from finary_uapi.errors import SessionNotFoundError, SignInError
from finary_uapi.signin import load_credentials, signin

posix_only = pytest.mark.skipif(os.name != "posix", reason="POSIX file modes")


def mode(path: str) -> int:
    return stat.S_IMODE(Path(path).stat().st_mode)


def save_session(token: str = "old-token") -> None:
    Path(JWT_FILENAME).write_text(
        json.dumps({"session_id": "test-session", "session_token": token}),
        encoding="utf-8",
    )
    MozillaCookieJar(COOKIE_FILENAME).save()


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

    with pytest.raises(SignInError, match="OTP code is required"):
        signin()

    assert Path(JWT_FILENAME).read_text() == "old token"
    assert Path(COOKIE_FILENAME).read_text() == "old cookies"


def test_signin_without_credentials_explains_the_options(http: Mock) -> None:
    assert load_credentials() is None

    with pytest.raises(SignInError) as error:
        signin()

    message = str(error.value)
    assert "FINARY_EMAIL" in message
    assert "FINARY_PASSWORD" in message
    assert CREDENTIAL_FILE in message
    http.assert_not_called()


def test_environment_credentials_take_precedence(monkeypatch) -> None:
    monkeypatch.setenv("FINARY_EMAIL", "env@example.test")
    monkeypatch.setenv("FINARY_PASSWORD", "env-password")
    Path(CREDENTIAL_FILE).write_text(
        json.dumps({"email": "file@example.test", "password": "file-password"}),
        encoding="utf-8",
    )

    assert load_credentials() == {
        "email": "env@example.test",
        "password": "env-password",
    }


def test_signin_uses_given_credentials(http: Mock, response) -> None:
    http.side_effect = [response(completed_signin())]

    signin(credentials={"email": "typed@example.test", "password": "typed-password"})

    assert http.call_args.kwargs["data"] == {
        "identifier": "typed@example.test",
        "password": "typed-password",
    }


def test_signin_asks_for_the_second_factor_only_when_needed(
    monkeypatch, http: Mock, response
) -> None:
    monkeypatch.setattr("finary_uapi.signin.time.sleep", Mock())
    credentials = {"email": "unit@example.test", "password": "test-password"}
    ask = Mock(return_value=" 654321 ")
    http.side_effect = [response(completed_signin())]

    signin(credentials=credentials, ask_otp_code=ask)
    ask.assert_not_called()

    http.side_effect = [
        response({"response": {"status": "needs_second_factor", "id": "challenge"}}),
        response(completed_signin()),
    ]
    signin(credentials=credentials, ask_otp_code=ask)

    ask.assert_called_once_with()
    assert http.call_args.kwargs["data"] == {"strategy": "totp", "code": "654321"}


def test_signin_prefers_a_given_second_factor_code(
    monkeypatch, http: Mock, response
) -> None:
    monkeypatch.setattr("finary_uapi.signin.time.sleep", Mock())
    ask = Mock()
    http.side_effect = [
        response({"response": {"status": "needs_second_factor", "id": "challenge"}}),
        response(completed_signin()),
    ]

    signin(
        "123456",
        credentials={"email": "unit@example.test", "password": "test-password"},
        ask_otp_code=ask,
    )

    ask.assert_not_called()
    assert http.call_args.kwargs["data"] == {"strategy": "totp", "code": "123456"}


@pytest.mark.parametrize("status", [200, 403])
def test_prepare_session_refresh_or_cached_token(
    status, http: Mock, response, caplog
) -> None:
    save_session()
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
        impersonate="chrome110",
    )
    warnings = [r.getMessage() for r in caplog.records if r.levelno >= logging.WARNING]
    if status == 200:
        assert warnings == []
    else:
        assert warnings == [
            "Session token refresh failed with HTTP 403; using the saved token. "
            "Run signin again if requests are rejected."
        ]


def test_rejected_mfa_does_not_save_session(monkeypatch, http: Mock, response) -> None:
    monkeypatch.setenv("FINARY_EMAIL", "unit@example.test")
    monkeypatch.setenv("FINARY_PASSWORD", "test-password")
    monkeypatch.setattr("finary_uapi.signin.time.sleep", Mock())
    http.side_effect = [
        response({"response": {"status": "needs_second_factor", "id": "challenge"}}),
        response({"errors": [{"long_message": "Incorrect code"}]}, status=422),
    ]

    with pytest.raises(SignInError, match="Login failed: Incorrect code"):
        signin("000000")

    assert not Path(JWT_FILENAME).exists()
    assert not Path(COOKIE_FILENAME).exists()


@pytest.mark.parametrize(
    "status,payload,message",
    [
        (
            429,
            {"errors": [{"long_message": "Too many requests"}]},
            "^Login failed: Too many requests$",
        ),
        (503, None, "^Login failed with HTTP 503$"),
        (
            200,
            {"response": {"status": "needs_first_factor"}},
            "^Sign-in did not complete \\(status: needs_first_factor\\)$",
        ),
    ],
)
def test_incomplete_signin_does_not_replace_saved_session(
    status, payload, message, monkeypatch, http: Mock, response
) -> None:
    monkeypatch.setenv("FINARY_EMAIL", "unit@example.test")
    monkeypatch.setenv("FINARY_PASSWORD", "test-password")
    Path(JWT_FILENAME).write_text("old token", encoding="utf-8")
    Path(COOKIE_FILENAME).write_text("old cookies", encoding="utf-8")
    http.side_effect = [response(payload, status=status)]

    with pytest.raises(SignInError, match=message):
        signin()
    assert http.call_count == 1
    assert Path(JWT_FILENAME).read_text() == "old token"
    assert Path(COOKIE_FILENAME).read_text() == "old cookies"


@pytest.mark.parametrize("missing", [JWT_FILENAME, COOKIE_FILENAME])
def test_missing_session_files_ask_for_signin(missing, http: Mock) -> None:
    save_session()
    Path(missing).unlink()

    with pytest.raises(SessionNotFoundError) as caught:
        auth.prepare_session()

    message = str(caught.value)
    assert missing in message
    assert "python -m finary_uapi signin" in message
    http.assert_not_called()


@posix_only
def test_refreshed_token_file_is_private(http: Mock, response) -> None:
    save_session()
    os.chmod(JWT_FILENAME, 0o644)
    http.side_effect = [response({"jwt": "new-token"})]

    auth.prepare_session().close()

    assert mode(JWT_FILENAME) == 0o600


@posix_only
@pytest.mark.parametrize("existing", [False, True])
def test_signin_session_files_are_private(
    existing, monkeypatch, http: Mock, response
) -> None:
    monkeypatch.setenv("FINARY_EMAIL", "unit@example.test")
    monkeypatch.setenv("FINARY_PASSWORD", "test-password")
    previous = os.umask(0o022)
    if existing:
        for name in (JWT_FILENAME, COOKIE_FILENAME):
            Path(name).write_text("old", encoding="utf-8")
            os.chmod(name, 0o644)
    http.side_effect = [response(completed_signin())]

    try:
        signin()
    finally:
        os.umask(previous)

    assert mode(JWT_FILENAME) == 0o600
    assert mode(COOKIE_FILENAME) == 0o600

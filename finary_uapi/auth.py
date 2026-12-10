import http.cookiejar
import json
import logging
import os
from typing import Any

from ._types import Session
from .constants import (
    APP_ROOT,
    CLERK_ROOT,
    COOKIE_FILENAME,
    IMPERSONATE,
    JWT_FILENAME,
)
from .errors import SessionNotFoundError

PRIVATE_MODE = 0o600


def create_private_file(path: str) -> None:
    """Create `path` if needed and restrict it to the current user."""
    fd = os.open(path, os.O_WRONLY | os.O_CREAT, PRIVATE_MODE)
    try:
        # O_CREAT only applies the mode to new files, so tighten old ones too.
        os.chmod(path, PRIVATE_MODE)
    finally:
        os.close(fd)


def write_private_json(path: str, data: Any) -> None:
    """Write JSON to a file that only the current user can read."""
    create_private_file(path)
    with open(path, "w", encoding="utf-8") as json_file:
        json.dump(data, json_file)


def prepare_session() -> Session:
    for file_name in (JWT_FILENAME, COOKIE_FILENAME):
        if not os.path.isfile(file_name):
            raise SessionNotFoundError(
                f"No saved session: {file_name} is missing from {os.getcwd()}. "
                "Run `python -m finary_uapi signin` in this directory first."
            )

    with open(JWT_FILENAME, "r") as json_file:
        data = json.load(json_file)

    # Extract the session_token from the loaded data
    session_token = data.get("session_token")
    session_id = data.get("session_id")

    s = Session()
    # refresh the token if needed
    s.headers.clear()

    saved_cookie = s.cookies
    cookie_jar_file = http.cookiejar.MozillaCookieJar(COOKIE_FILENAME)
    cookie_jar_file.load(COOKIE_FILENAME)
    s.cookies = cookie_jar_file

    tokens_url = f"{CLERK_ROOT}/v1/client/sessions/{session_id}/tokens"
    headers = {"Origin": f"{APP_ROOT}", "Referer": f"{APP_ROOT}"}
    x = s.post(tokens_url, headers=headers, impersonate=IMPERSONATE)
    if x.status_code == 200:
        session_token = x.json()["jwt"]
        data = {"session_token": session_token, "session_id": session_id}
        write_private_json(JWT_FILENAME, data)
    else:
        logging.warning(
            "Session token refresh failed with HTTP %s; using the saved token. "
            "Run signin again if requests are rejected.",
            x.status_code,
        )

    s.cookies = saved_cookie
    s.headers.update({"authorization": f"Bearer {session_token}"})
    s.impersonate = IMPERSONATE

    return s

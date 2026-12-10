import logging
import http.cookiejar
import json
import os
import time
from collections.abc import Callable
from typing import Any

from curl_cffi import requests

from ._types import Session
from .auth import create_private_file, write_private_json
from .constants import (
    APP_ROOT,
    CLERK_ROOT,
    COOKIE_FILENAME,
    CREDENTIAL_FILE,
    IMPERSONATE,
    JWT_FILENAME,
)
from .errors import SignInError, describe_payload
from . import __version__


def _read_signin_response(response: requests.Response) -> dict[str, Any]:
    """Return a Clerk response body, or raise `SignInError` if it was rejected."""
    try:
        payload = response.json()
    except ValueError:
        payload = None
    if isinstance(payload, dict) and payload.get("errors"):
        raise SignInError(f"Login failed: {describe_payload(payload)}")
    if response.status_code != 200 or not isinstance(payload, dict):
        raise SignInError(f"Login failed with HTTP {response.status_code}")
    return payload


Credentials = dict[str, str]
"""A Finary login: `{"email": ..., "password": ...}`."""

NO_CREDENTIALS = (
    "No Finary credentials: set FINARY_EMAIL and FINARY_PASSWORD, create "
    f"{CREDENTIAL_FILE} in this directory, or run signin in a terminal to be "
    "asked for them."
)


def load_credentials() -> Credentials | None:
    """Return the saved Finary login, or None if there is none.

    `FINARY_EMAIL` and `FINARY_PASSWORD` take precedence over a
    `credentials.json` file in the working directory.
    """
    email = os.environ.get("FINARY_EMAIL")
    password = os.environ.get("FINARY_PASSWORD")
    if email and password:
        return {"email": email, "password": password}
    try:
        with open(CREDENTIAL_FILE, encoding="utf-8") as cred_file:
            saved = json.load(cred_file)
    except FileNotFoundError:
        return None
    return {"email": saved["email"], "password": saved["password"]}


def signin(
    otp_code: str = "",
    *,
    credentials: Credentials | None = None,
    ask_otp_code: Callable[[], str] | None = None,
) -> Any:
    """Sign in and save the session files in the working directory.

    Uses `credentials` when given, otherwise the saved login from
    `load_credentials`. If Finary asks for a second factor and `otp_code` is
    empty, calls `ask_otp_code` for it.

    Returns Clerk's response, which contains session tokens. Raises
    `SignInError` if there are no credentials, or if sign-in is rejected or
    does not complete.
    """
    signin_url = f"{CLERK_ROOT}/v1/client/sign_ins"
    if credentials is None:
        credentials = load_credentials()
    if credentials is None:
        raise SignInError(NO_CREDENTIALS)
    login = {"identifier": credentials["email"], "password": credentials["password"]}

    headers = {
        "Accept-Encoding": "identity",
        "Origin": APP_ROOT,
        "Referer": APP_ROOT,
        "User-Agent": f"finary_uapi {__version__}",
    }
    with Session() as session:
        cookie_jar_file = http.cookiejar.MozillaCookieJar(COOKIE_FILENAME)
        session.cookies = cookie_jar_file
        logging.debug(f"Signing in with {login['identifier']}")
        x = session.post(
            signin_url, data=login, headers=headers, impersonate=IMPERSONATE
        )
        xjson = _read_signin_response(x)
        if xjson["response"]["status"] == "needs_second_factor":
            if not otp_code and ask_otp_code is not None:
                otp_code = ask_otp_code().strip()
            if not otp_code:
                raise SignInError("OTP code is required and has not been provided")
            time.sleep(0.5)  # Human-like delay
            logging.debug("Sending OTP code")
            sia = xjson["response"]["id"]
            second_factor_url = (
                f"{CLERK_ROOT}/v1/client/sign_ins/{sia}/attempt_second_factor"
            )
            data = {"strategy": "totp", "code": otp_code}
            x = session.post(
                second_factor_url, data=data, headers=headers, impersonate=IMPERSONATE
            )
            xjson = _read_signin_response(x)

        status = xjson["response"]["status"]
        if status != "complete":
            raise SignInError(f"Sign-in did not complete (status: {status})")

        clerk_session = xjson["client"]["sessions"][0]
        session_id = clerk_session["id"]
        session_token = clerk_session["last_active_token"]["jwt"]
        data = {"session_token": session_token, "session_id": session_id}
        write_private_json(JWT_FILENAME, data)
        create_private_file(COOKIE_FILENAME)
        cookie_jar_file.save()
        logging.debug("Sign in successful!")

    return xjson

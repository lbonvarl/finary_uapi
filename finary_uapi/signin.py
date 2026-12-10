import logging
import http.cookiejar
import json
import os
import time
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


def signin(otp_code: str = "") -> Any:
    """Sign in and save the session files in the working directory.

    Returns Clerk's response, which contains session tokens. Raises
    `SignInError` if sign-in is rejected or does not complete.
    """
    signin_url = f"{CLERK_ROOT}/v1/client/sign_ins"

    # load from environment variables
    email = os.environ.get("FINARY_EMAIL")
    password = os.environ.get("FINARY_PASSWORD")

    if email and password:
        credentials = {
            "email": email,
            "password": password,
        }
    else:  # load from credentials.json
        with open(CREDENTIAL_FILE, encoding="utf-8") as cred_file:
            credentials = json.load(cred_file)

    credentials["identifier"] = credentials["email"]
    credentials.pop("email")

    headers = {
        "Accept-Encoding": "identity",
        "Origin": APP_ROOT,
        "Referer": APP_ROOT,
        "User-Agent": f"finary_uapi {__version__}",
    }
    with Session() as session:
        cookie_jar_file = http.cookiejar.MozillaCookieJar(COOKIE_FILENAME)
        session.cookies = cookie_jar_file
        logging.debug(f"Signing in with {credentials['identifier']}")
        x = session.post(
            signin_url, data=credentials, headers=headers, impersonate=IMPERSONATE
        )
        xjson = _read_signin_response(x)
        if xjson["response"]["status"] == "needs_second_factor":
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

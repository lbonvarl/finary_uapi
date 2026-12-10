"""Exceptions raised by the Finary client."""

from typing import Any


class FinaryError(RuntimeError):
    """Base class for errors reported by the client."""


class SessionNotFoundError(FinaryError):
    """The saved session files are missing from the working directory."""


class SignInError(FinaryError):
    """Sign-in was rejected or did not complete."""


class FinaryAPIError(FinaryError):
    """An HTTP request returned an error status or an unreadable body."""

    def __init__(
        self,
        method: str,
        url: str,
        status_code: int,
        payload: Any = None,
        detail: str | None = None,
    ) -> None:
        self.method = method
        self.url = url
        self.status_code = status_code
        self.payload = payload
        message = f"{method} {url} failed with HTTP {status_code}"
        detail = detail or describe_payload(payload)
        super().__init__(f"{message}: {detail}" if detail else message)


def describe_payload(payload: Any) -> str | None:
    """Extract a readable message from a Finary or Clerk error body."""
    if not isinstance(payload, dict):
        return None
    if errors := payload.get("errors"):
        if isinstance(errors, list):
            messages = [
                str(error.get("long_message") or error.get("message"))
                for error in errors
                if isinstance(error, dict)
            ]
            return ", ".join(messages) or None
    error = payload.get("error")
    if isinstance(error, dict) and error.get("message"):
        return str(error["message"])
    message = payload.get("message")
    if isinstance(message, str) and message and message != "OK":
        return message
    if isinstance(error, str) and error:
        return error
    return None

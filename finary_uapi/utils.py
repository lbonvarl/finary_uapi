import json
import logging
from typing import Any, Literal

from curl_cffi import requests

from ._types import Session
from .errors import FinaryAPIError

HttpMethod = Literal["GET", "POST", "PUT", "DELETE"]


def request(
    session: Session, method: HttpMethod, url: str, **kwargs: Any
) -> requests.Response:
    """Send a request and raise `FinaryAPIError` unless it succeeded."""
    response = session.request(method=method, url=url, **kwargs)
    if not (200 <= response.status_code < 300 or response.status_code == 304):
        try:
            payload = response.json()
        except ValueError:
            payload = None
        raise FinaryAPIError(method, url, response.status_code, payload)
    return response


def request_json(session: Session, method: HttpMethod, url: str, **kwargs: Any) -> Any:
    """Send a request and return its JSON body, or `{}` for an empty body."""
    response = request(session, method, url, **kwargs)
    if not response.content:
        return {}
    try:
        payload = response.json()
    except ValueError:
        raise FinaryAPIError(
            method, url, response.status_code, detail="response is not JSON"
        ) from None
    logging.debug(json.dumps(payload, indent=4))
    return payload


def send_json(session: Session, method: HttpMethod, url: str, data: Any) -> Any:
    """Send `data` as a JSON request body and return the JSON response."""
    return request_json(
        session,
        method,
        url,
        data=json.dumps(data),
        headers={"Content-Type": "application/json"},
    )


def get_and_print(session: Session, url: str) -> Any:
    return request_json(session, "GET", url)


def get_and_print_autocomplete(session: Session, root_url: str, query: str) -> Any:
    params = {}
    if query:
        params["query"] = query
    return request_json(session, "GET", f"{root_url}/autocomplete", params=params)


def get_and_print_most_popular(
    session: Session, root_url: str, country: str = "FR", limit: int = 20
) -> Any:
    """
    This function will get a list of `limit` popular watches for a given country,
    a user watch can be added as a generic asset
    """
    params = {"limit": limit, "country": country}
    return request_json(session, "GET", f"{root_url}/most_popular", params=params)

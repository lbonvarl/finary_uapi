import json
import logging
from ._types import Session
from typing import Any

from .utils import get_and_print
from .constants import API_ROOT


def get_user_me(session: Session) -> Any:
    url = f"{API_ROOT}/users/me"
    return get_and_print(session, url)


def get_user_me_institution_connections(session: Session) -> Any:
    url = f"{API_ROOT}/users/me/institution_connections/details"
    return get_and_print(session, url)


def get_user_me_sharing_links(session: Session) -> Any:
    url = f"{API_ROOT}/users/me/sharing_links"
    return get_and_print(session, url)


def get_user_me_organizations(session: Session) -> Any:
    url = f"{API_ROOT}/users/me/organizations"
    return get_and_print(session, url)


def get_user_me_subscription_details(session: Session) -> Any:
    url = f"{API_ROOT}/users/me/subscription_details"
    return get_and_print(session, url)


def get_family_org_id(session: Session) -> str | None:
    """Return the ID of the user's family organisation, or None."""
    data = get_user_me_organizations(session)
    for org in data.get("result", []):
        if org.get("organization_type") == "family":
            return str(org["id"])
    return None


# convenience functions


def get_display_currency_code(session: Session):
    display_currency_code = get_user_me(session)
    return display_currency_code["result"]["ui_configuration"]["display_currency"][
        "code"
    ]


def update_display_currency_by_code(session: Session, code: str):
    """
    code = ISO 4217 three-letter code
    Currently limited by Finary to "EUR", "USD", "SGD", "CHF", "GBP",or "CAD"
    """
    url = f"{API_ROOT}/users/me"
    data = {"ui_configuration": {"display_currency": {"code": code}}}
    data_json = json.dumps(data)
    headers = {}
    headers["Content-Length"] = str(len(data_json))
    headers["Content-Type"] = "application/json"
    x = session.put(url, data=data_json, headers=headers)
    logging.debug(x.status_code)
    logging.debug(json.dumps(x.json(), indent=4))
    return x.json()

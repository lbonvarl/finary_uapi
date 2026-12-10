from typing import Any

from ._types import Session
from .constants import API_ROOT
from .utils import request_json


def get_institutions(session: Session, name: str) -> Any:
    """Search the institutions (banks) Finary can link, by name."""
    url = f"{API_ROOT}/users/me/institutions/autocomplete"
    params = {}
    if name:
        params["name"] = name
    return request_json(session, "GET", url, params=params)

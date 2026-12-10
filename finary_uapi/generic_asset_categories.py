from typing import Any

from ._types import Session
from .constants import API_ROOT
from .utils import request_json


def get_generic_asset_categories(session: Session) -> Any:
    url = f"{API_ROOT}/generic_asset_categories/autocomplete"
    return request_json(session, "GET", url)

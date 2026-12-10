from typing import Any

from ._types import JSON, Session
from .constants import API_ROOT
from .utils import request_json


def get_bank_account_types(session: Session, type: str) -> Any:
    """
    type = 'invest' (securities) or 'cash' (bank_accounts)
    """
    url = f"{API_ROOT}/bank_account_types"
    params = {}
    if type:
        params["type"] = type
    return request_json(session, "GET", url, params=params)


# utils functions
def get_bank_account_type_per_name(session: Session, type: str, name: str) -> JSON:
    accounts = get_bank_account_types(session, type)
    for a in accounts["result"]:
        if a["display_name"] == name:
            return a
    return {}

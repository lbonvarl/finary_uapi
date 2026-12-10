from typing import Any

from ._types import JSON, Session
from .constants import API_ROOT
from .utils import request_json


def get_currencies(session: Session, type: str, query: str) -> Any:
    """
    type = 'crypto' or 'fiat'
    """
    url = f"{API_ROOT}/currencies/autocomplete"
    params = {}
    if type:
        params["type"] = type
    if query:
        params["query"] = query
    return request_json(session, "GET", url, params=params)


# utils functions


def get_currency_by_code(session: Session, type: str, code: str) -> JSON:
    """
    type = 'crypto' or 'fiat'
    """
    currencies = get_currencies(session, type, code)
    if len(currencies["result"]) > 0:
        currency = currencies["result"][0]
        for currency in currencies["result"]:
            if currency["code"] == code:
                return currency
        return currency
    return {}


def get_cryptocurrency_by_code(session: Session, code: str) -> JSON:
    return get_currency_by_code(session, "crypto", code)


def get_fiatcurrency_by_code(session: Session, code: str) -> JSON:
    return get_currency_by_code(session, "fiat", code)

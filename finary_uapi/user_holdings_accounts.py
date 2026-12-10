import logging
from typing import Any, Dict
from ._types import JSON, Amount, Session

from .constants import API_ROOT
from .institutions import get_institutions
from .bank_account_types import get_bank_account_type_per_name
from .utils import request_json, send_json

holdings_accounts_url = f"{API_ROOT}/users/me/holdings_accounts"


def add_holdings_account(
    session: Session,
    name: str,
    type: str,
    currency: str = "USD",
    bank_account_type: dict[str, Any] | None = None,
    institution: dict[str, Any] | None = None,
    balance: Amount | None = None,
) -> JSON:
    """
    type can be "crypto", "stocks", "crowdlending"
    #TODO currency code seems to be an old API, maybe replace by currency_id
    """
    url = holdings_accounts_url
    data: Dict[str, Any] = {}
    data["name"] = name
    if type:
        data["manual_type"] = type
    data["currency"] = {"code": currency}
    if bank_account_type:
        data["bank_account_type"] = bank_account_type
    if institution:
        data["institution"] = institution
    if balance is not None:
        data["balance"] = balance
    return send_json(session, "POST", url, data)


def get_holdings_accounts(session: Session, type: str = "") -> JSON:
    """
    type can be "crypto", "stocks", "crowdlending" or empty for all accounts
    """
    url = holdings_accounts_url
    params = {}
    if type:
        params["manual_type"] = type
    return request_json(session, "GET", url, params=params)


def delete_holdings_account(session: Session, account_id: str) -> JSON:
    """
    account_id is the alphanumeric id of the account, as provided by GET
    """
    url = f"{holdings_accounts_url}/{account_id}"
    return request_json(session, "DELETE", url)


def update_holdings_account(
    session: Session, account_id: str, name: str, balance: Amount | None = None
) -> JSON:
    """
    account_id is the alphanumeric id of the account, as provided by GET
    """
    url = f"{holdings_accounts_url}/{account_id}"
    data: Dict[str, Any] = {}
    data["name"] = name
    if balance is not None:
        data["balance"] = balance
    return send_json(session, "PUT", url, data)


# convenience functions
def get_holdings_account_per_name_or_id(
    session: Session, name: str, type: str = ""
) -> JSON:
    accounts = get_holdings_accounts(session, type)
    for a in accounts["result"]:
        if a["name"] == name or a["id"] == name:
            return a
    return {}


def add_checking_saving_account(
    session: Session,
    account_name: str,
    institution_name: str,
    account_type: str,
    balance: Amount,
) -> JSON:
    # TODO currency
    institutions = get_institutions(session, institution_name)
    if not institutions or not institutions.get("result"):
        logging.error(f"Can't find institution : [{institution_name}]")
        return {}
    institution = institutions["result"][0]
    bank_account_type = get_bank_account_type_per_name(session, "cash", account_type)
    if not bank_account_type:
        logging.error(f"Can't find bank account type : [{account_type}]")
        return {}
    return add_holdings_account(
        session,
        account_name,
        "",
        bank_account_type=bank_account_type,
        institution=institution,
        balance=balance,
    )

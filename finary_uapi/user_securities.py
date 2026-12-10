import logging
from decimal import Decimal, InvalidOperation
from typing import Any

from ._types import JSON, Amount, ItemId, Session
from .constants import API_ROOT
from .utils import request, request_json, send_json
from .securities import get_securities, guess_security
from .user_holdings_accounts import (
    get_holdings_account_per_name_or_id,
    add_holdings_account,
)


def get_user_securities(session: Session) -> JSON:
    url = f"{API_ROOT}/users/me/securities"
    return request_json(session, "GET", url)


def add_user_security(
    session: Session,
    holdings_account_id: ItemId,
    correlation_id: ItemId,
    quantity: Amount,
    buying_price: Amount,
) -> JSON:
    url = f"{API_ROOT}/users/me/securities"
    data: dict[str, Any] = {}
    data["holdings_account"] = {"id": holdings_account_id}
    data["buying_price"] = buying_price
    data["correlation_id"] = correlation_id
    data["quantity"] = quantity
    return send_json(session, "POST", url, data)


def update_user_security(
    session: Session,
    security: dict[str, Any],
    quantity: Amount,
    buying_price: Amount,
    account_id: ItemId,
) -> JSON:
    url = f"{API_ROOT}/users/me/securities/{security['id']}"
    data: dict[str, Any] = {}
    # data["bank_account_type"] = {id:""}
    data["quantity"] = quantity
    data["buying_price"] = buying_price
    data["symbol"] = security["security"]
    data["holdings_account"] = {"id": account_id}
    return send_json(session, "PUT", url, data)


def delete_user_security(session: Session, security_id: ItemId) -> int:
    """
    `security_id` is the id of the asset for this user, as provided by GET
    """
    url = f"{API_ROOT}/users/me/securities/{security_id}"
    return request(session, "DELETE", url).status_code


# convenience functions


def add_user_security_by_symbol(
    session: Session,
    symbol: str,
    holdings_account_id: ItemId,
    quantity: Amount,
    buying_price: Amount,
) -> JSON:
    securities = get_securities(session, symbol)
    if securities["result"]:
        correlation_id = securities["result"][0]["correlation_id"]
        return add_user_security(
            session,
            holdings_account_id,
            correlation_id,
            quantity,
            buying_price,
        )
    else:
        logging.warning("Symbol not found")
    return {}


def add_user_security_by_symbol_to_account(
    session: Session,
    symbol: str,
    account_name: str,
    quantity: Amount,
    buying_price: Amount,
) -> JSON:
    """ """
    holdings_account_id = ""
    if account := get_holdings_account_per_name_or_id(session, account_name):
        holdings_account_id = account["id"]
        return add_user_security_by_symbol(
            session, symbol, holdings_account_id, quantity, buying_price
        )
    else:
        logging.warning("Account not found")
        return {}


def add_user_security_to_account(
    session: Session,
    security: dict[str, Any],
    account_name: str,
    quantity: Amount,
    buying_price: Amount,
) -> JSON:
    """
    security is a json object as returned by get
    """
    holdings_account_id = ""
    if account := get_holdings_account_per_name_or_id(session, account_name):
        holdings_account_id = account["id"]
        return add_user_security(
            session,
            holdings_account_id,
            security["correlation_id"],
            quantity,
            buying_price,
        )
    else:
        logging.warning("Account not found")
        return {}


def _same_amount(imported: object, existing: object) -> bool:
    if imported == existing:
        return True
    try:
        return Decimal(str(imported)) == Decimal(str(existing))
    except InvalidOperation:
        return False


def add_imported_securities_to_account(
    session: Session,
    account_name_id: str,
    to_be_imported: list[dict[str, Any]],
    edit: bool = False,
    delete: bool = False,
    dry_run: bool = False,
) -> None:
    """
    `account_name_id` is a name or an id
    `to_be_imported` in array of dict as defined in the import folder for stocks
    The function will try to find the account and create it if missing.
    Then add the securities, and so add to them if they exist
    If `edit` is True, it will edit the security instead of adding to it,
    it will create the security line if not found. It doesn't delete securities!
    If `dry_run` is True, it only reads data and logs the planned changes.
    """
    account = get_holdings_account_per_name_or_id(session, account_name_id)
    if not account:
        if dry_run:
            logging.info("Create stocks account %s", account_name_id)
            account = {"securities": []}
        else:
            account = add_holdings_account(session, account_name_id, "stocks")["result"]

    for line in to_be_imported:
        # search by ISIN in the account
        security = {}
        for account_security in account["securities"]:
            if account_security["security"]["isin"] == line["isin_code"]:
                security = account_security["security"]
                break
        # if not found, try to guess
        if not security:
            security = guess_security(session, line)
        if security:
            if edit:
                found = False
                for account_security in account["securities"]:
                    if (
                        security["correlation_id"]
                        == account_security["security"]["correlation_id"]
                    ):
                        if not (
                            _same_amount(line["quantity"], account_security["quantity"])
                            and _same_amount(
                                line["price"], account_security["display_buying_price"]
                            )
                        ):
                            if dry_run:
                                logging.info(
                                    f'** Update [{security["name"]}]: {account_security["quantity"]} -> {line["quantity"]} - [{account_security["display_buying_price"]} -> {line["price"]}]'  # noqa
                                )
                            else:
                                update_user_security(
                                    session,
                                    account_security,
                                    line["quantity"],
                                    line["price"],
                                    account["id"],
                                )
                        found = True
                        break
                if not found:
                    if dry_run:
                        logging.info(
                            f'++ Add [{security["symbol"]}]: {line["quantity"]} - {line["price"]}'  # noqa
                        )
                    else:
                        add_user_security(
                            session,
                            account["id"],
                            security["correlation_id"],
                            line["quantity"],
                            line["price"],
                        )
            else:
                if dry_run:
                    logging.info(
                        f'+ Add [{security["symbol"]}]: {line["quantity"]} - {line["price"]}'
                    )
                else:
                    add_user_security(
                        session,
                        account["id"],
                        security["correlation_id"],
                        line["quantity"],
                        line["price"],
                    )

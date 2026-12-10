import logging
from typing import Any

from ._types import JSON, Amount, ItemId, Session
from .constants import API_ROOT
from .utils import request_json, send_json
from .currencies import get_cryptocurrency_by_code


def get_user_cryptos(session: Session) -> JSON:
    url = f"{API_ROOT}/users/me/cryptos"
    return request_json(session, "GET", url)


def delete_user_crypto(session: Session, crypto_id: ItemId) -> JSON:
    """
    crypto_id is the numerical id of the crypto for this user, as provided by GET
    """
    url = f"{API_ROOT}/users/me/cryptos/{crypto_id}"
    return request_json(session, "DELETE", url)


def add_user_crypto(
    session: Session,
    correlation_id: ItemId,
    quantity: Amount,
    buying_price: Amount,
    holdings_account_id: ItemId,
) -> JSON:
    """
    correlation_id is a correlation id as send back by the currencies API (currencies.py)
    holdings_account_id is the id of the account the crypto will be added too
    """
    url = f"{API_ROOT}/users/me/cryptos"
    data: dict[str, Any] = {}
    data["quantity"] = quantity
    data["buying_price"] = buying_price
    data["correlation_id"] = correlation_id
    data["holdings_account"] = {"id": holdings_account_id}
    return send_json(session, "POST", url, data)


def update_user_crypto(
    session: Session, crypto: dict[str, Any], quantity: Amount, buying_price: Amount
) -> JSON:
    """
    crypto is a crypto dict as provided by GET
    """
    url = f"{API_ROOT}/users/me/cryptos/{crypto['id']}"
    data = {**crypto, "quantity": quantity, "buying_price": buying_price}
    return send_json(session, "PUT", url, data)


# convenience functions


def add_user_crypto_by_code(
    session: Session,
    crypto_code: str,
    quantity: Amount,
    buying_price: Amount,
    holdings_account_id: ItemId,
) -> JSON:
    """
    Search for a crypto by code and add it for a user
    crypto_code is ETH, BTC etc...
    """
    if currency := get_cryptocurrency_by_code(session, crypto_code):
        correlation_id = currency["correlation_id"]
        return add_user_crypto(
            session, correlation_id, quantity, buying_price, holdings_account_id
        )
    else:
        logging.info(f"Crypto currency [{crypto_code}] not found")
        return {}


def get_user_crypto_by_code(
    session: Session, crypto_code: str, holdings_account_id: ItemId
) -> JSON:
    user_cryptos = get_user_cryptos(session)
    user_crypto = {}
    for crypto in user_cryptos["result"]:
        if (
            crypto["crypto"]["code"] == crypto_code
            and crypto["account"]["id"] == holdings_account_id
        ):
            logging.debug(crypto)
            user_crypto = crypto
            break
    return user_crypto


def update_user_crypto_by_code(
    session: Session,
    crypto_code: str,
    quantity: Amount,
    buying_price: Amount,
    holdings_account_id: ItemId,
) -> JSON:
    """
    Get user cryptos, find the one corresponding to crypto_code and update it
    with quantity and buying price. Add new crypto if not found
    """
    user_crypto = get_user_crypto_by_code(session, crypto_code, holdings_account_id)
    if user_crypto:
        return update_user_crypto(session, user_crypto, quantity, buying_price)
    else:
        return add_user_crypto_by_code(
            session, crypto_code, quantity, buying_price, holdings_account_id
        )


def delete_user_crypto_by_code(
    session: Session, crypto_code: str, holdings_account_id: ItemId
) -> JSON:
    """
    Get user cryptos, find the one corresponding to crypto_code and delete it
    """
    crypto = get_user_crypto_by_code(session, crypto_code, holdings_account_id)
    if crypto:
        return delete_user_crypto(session, crypto["id"])

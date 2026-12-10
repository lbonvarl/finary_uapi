from typing import Any

from ._types import JSON, Amount, ItemId, Session

from .utils import get_and_print, request, send_json
from .constants import API_ROOT

GENERIC_ASSET_ROOT = f"{API_ROOT}/users/me/generic_assets"


def get_user_generic_assets(session: Session) -> JSON:
    return get_and_print(session, GENERIC_ASSET_ROOT)


def add_user_generic_asset(
    session: Session,
    name: str,
    category: str,
    quantity: Amount,
    buying_price: Amount,
    current_price: Amount,
) -> JSON:
    """
    category must be a string as returned by generic_assets_categories
    """
    url = GENERIC_ASSET_ROOT
    data: dict[str, Any] = {}
    data["name"] = name
    data["category"] = category
    data["quantity"] = quantity
    data["buying_price"] = buying_price
    data["current_price"] = current_price
    return send_json(session, "POST", url, data)


def update_user_generic_asset(
    session: Session,
    asset_id: ItemId,
    name: str,
    category: str,
    quantity: Amount,
    buying_price: Amount,
    current_price: Amount,
) -> JSON:
    url = f"{GENERIC_ASSET_ROOT}/{asset_id}"
    data: dict[str, Any] = {}
    data["name"] = name
    data["category"] = category
    data["quantity"] = quantity
    data["buying_price"] = buying_price
    data["current_price"] = current_price
    data["id"] = asset_id
    return send_json(session, "PUT", url, data)


def delete_user_generic_asset(session: Session, asset_id: ItemId) -> int:
    """
    `asset_id` is the id of the asset for this user, as provided by GET
    """
    url = f"{GENERIC_ASSET_ROOT}/{asset_id}"
    return request(session, "DELETE", url).status_code

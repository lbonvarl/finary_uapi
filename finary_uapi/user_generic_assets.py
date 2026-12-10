from ._types import Session

from .utils import get_and_print, request, send_json
from .constants import API_ROOT

GENERIC_ASSET_ROOT = f"{API_ROOT}/users/me/generic_assets"


def get_user_generic_assets(session: Session):
    return get_and_print(session, GENERIC_ASSET_ROOT)


def add_user_generic_asset(
    session: Session, name, category, quantity, buying_price, current_price
):
    """
    category must be a string as returned by generic_assets_categories
    """
    url = GENERIC_ASSET_ROOT
    data = {}
    data["name"] = name
    data["category"] = category
    data["quantity"] = quantity
    data["buying_price"] = buying_price
    data["current_price"] = current_price
    return send_json(session, "POST", url, data)


def update_user_generic_asset(
    session: Session,
    asset_id,
    name,
    category,
    quantity,
    buying_price,
    current_price,
):
    url = f"{GENERIC_ASSET_ROOT}/{asset_id}"
    data = {}
    data["name"] = name
    data["category"] = category
    data["quantity"] = quantity
    data["buying_price"] = buying_price
    data["current_price"] = current_price
    data["id"] = asset_id
    return send_json(session, "PUT", url, data)


def delete_user_generic_asset(session: Session, asset_id):
    """
    `asset_id` is the id of the asset for this user, as provided by GET
    """
    url = f"{GENERIC_ASSET_ROOT}/{asset_id}"
    return request(session, "DELETE", url).status_code

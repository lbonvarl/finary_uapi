from typing import Any

from ._types import JSON, Amount, ItemId, Session
from .constants import API_ROOT
from .utils import request, request_json, send_json
from .precious_metals import get_precious_metals


def get_user_precious_metals(session: Session) -> JSON:
    url = f"{API_ROOT}/users/me/precious_metals"
    return request_json(session, "GET", url)


def add_user_precious_metals(
    session: Session, precious_metal_id: ItemId, quantity: Amount, buying_price: Amount
) -> JSON:
    url = f"{API_ROOT}/users/me/precious_metals"
    data: dict[str, Any] = {}
    data["quantity"] = quantity
    data["buying_price"] = buying_price
    data["precious_metal"] = {"id": precious_metal_id}
    return send_json(session, "POST", url, data)


def add_user_precious_metals_by_name(
    session: Session, name: str, quantity: Amount, buying_price: Amount
) -> JSON:
    metals = get_precious_metals(session, name)
    if metals and metals["result"]:
        precious_metal_id = metals["result"][0]["id"]
        return add_user_precious_metals(
            session, precious_metal_id, quantity, buying_price
        )
    return {}


def delete_user_precious_metals(
    session: Session, user_precious_metal_id: ItemId
) -> int:
    """
    user_precious_metal_id is the id of the line for the given user,
    """
    url = f"{API_ROOT}/users/me/precious_metals/{user_precious_metal_id}"
    return request(session, "DELETE", url).status_code


# TODO update, apparently it's possible to update not only quantity and price,
# but also the type of metal, to be investigated.

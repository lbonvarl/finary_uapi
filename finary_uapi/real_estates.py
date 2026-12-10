from ._types import JSON, Session
from .constants import API_ROOT
from .utils import request_json


def get_real_estates_placeid(session: Session, search_str: str) -> JSON:
    data = request_json(
        session,
        "GET",
        f"{API_ROOT}/real_estates/autocomplete",
        params={"query": search_str},
    )
    places = data.get("result")
    if not places:
        raise ValueError(f"No place found for address {search_str!r}")
    return places[0]["place_id"]

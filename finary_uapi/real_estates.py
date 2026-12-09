import json
import logging
from ._types import Session
from .constants import API_ROOT


def get_real_estates_placeid(session: Session, search_str: str):
    response = session.get(
        f"{API_ROOT}/real_estates/autocomplete", params={"query": search_str}
    )
    data = response.json()
    logging.debug(json.dumps(data, indent=4))
    places = data.get("result")
    if not places:
        raise ValueError(f"No place found for address {search_str!r}")
    return places[0]["place_id"]

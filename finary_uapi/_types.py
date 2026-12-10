from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from curl_cffi import requests

    Session = requests.Session[requests.Response]
else:
    from curl_cffi.requests import Session

# Parsed JSON as Finary returns it, usually a dict with a "result" key.
JSON = Any

# Quantities and prices are sent as given: the CLI passes the strings it
# parsed, and Python callers usually pass numbers.
Amount = int | float | str

# Finary identifies some objects by number and others by string.
ItemId = int | str

__all__ = ["Amount", "ItemId", "JSON", "Session"]

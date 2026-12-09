from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from curl_cffi import requests

    Session = requests.Session[requests.Response]
else:
    from curl_cffi.requests import Session

__all__ = ["Session"]

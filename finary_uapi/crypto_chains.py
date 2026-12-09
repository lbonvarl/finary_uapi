from typing import Any
from ._types import Session

from .utils import get_and_print
from .constants import API_ROOT


def get_crypto_chains(session: Session) -> Any:
    url = f"{API_ROOT}/crypto/chains"
    return get_and_print(session, url)

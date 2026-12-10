from .constants import API_ROOT
from ._types import JSON, Session
from .utils import get_and_print

fe_url = f"{API_ROOT}/users/me/fonds_euro"


def get_user_fonds_euro(session: Session) -> JSON:
    return get_and_print(session, fe_url)

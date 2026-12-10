from ._types import JSON, Session
from .constants import API_ROOT
from .utils import get_and_print


def get_user_scpis(session: Session) -> JSON:
    url = f"{API_ROOT}/users/me/scpis"
    return get_and_print(session, url)

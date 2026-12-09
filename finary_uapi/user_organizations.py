from ._types import Session
from typing import Any

from .constants import API_ROOT
from .utils import get_and_print


def get_organization_investments(session: Session, org_id: str) -> Any:
    """Aggregated portfolio view — result is a dict, not a list."""
    url = f"{API_ROOT}/organizations/{org_id}/portfolio/investments"
    return get_and_print(session, url)


def get_organization_securities(session: Session, org_id: str) -> Any:
    url = f"{API_ROOT}/organizations/{org_id}/securities"
    return get_and_print(session, url)


def get_organization_cryptos(session: Session, org_id: str) -> Any:
    url = f"{API_ROOT}/organizations/{org_id}/cryptos"
    return get_and_print(session, url)


def get_organization_fonds_euro(session: Session, org_id: str) -> Any:
    url = f"{API_ROOT}/organizations/{org_id}/fonds_euro"
    return get_and_print(session, url)


def get_organization_real_estates(session: Session, org_id: str) -> Any:
    url = f"{API_ROOT}/organizations/{org_id}/real_estates"
    return get_and_print(session, url)


def get_organization_scpis(session: Session, org_id: str) -> Any:
    url = f"{API_ROOT}/organizations/{org_id}/scpis"
    return get_and_print(session, url)


def get_organization_holdings_accounts(session: Session, org_id: str) -> Any:
    url = f"{API_ROOT}/organizations/{org_id}/holdings_accounts"
    return get_and_print(session, url)

from ._types import JSON, Session

from .constants import API_ROOT
from .errors import FinaryError
from .utils import get_and_print, request_json

portfolio_api = f"{API_ROOT}/users/me/portfolio"


def get_portfolio(session: Session, portfolio_type: str) -> JSON:
    """
    portfolio_type is "investments", "cryptos", "crowdlendings"
    """
    url = f"{portfolio_api}/{portfolio_type}"
    return get_and_print(session, url)


def get_portfolio_crowdlendings(session: Session) -> JSON:
    return get_portfolio(session, "crowdlendings")


def get_portfolio_crowdlendings_distribution(session: Session) -> JSON:
    return get_portfolio_distribution(session, "crowdlendings", "account")


def get_portfolio_cryptos(session: Session) -> JSON:
    return get_portfolio(session, "cryptos")


def get_portfolio_cryptos_distribution(session: Session) -> JSON:
    return get_portfolio_distribution(session, "cryptos", "crypto")


def get_portfolio_investments(session: Session) -> JSON:
    return get_portfolio(session, "investments")


def get_portfolio_timeseries(session: Session, period: str, type: str) -> JSON:
    """
    `period` can be "all", "1w", "1m", "ytd", "1y". If not specified, Finary will use "all"
    `type` can be "gross", "net", "finary" (aka financial)
    """
    url = f"{portfolio_api}/timeseries"
    params = {}
    if type:
        params["type"] = type
    if period:
        params["period"] = period
    return request_json(session, "GET", url, params=params)


def get_portfolio_distribution(
    session: Session, portfolio_type: str, type: str
) -> JSON:
    """
    `portfolio_type` is "investments", "cryptos" or "crowdlendings"
    `type` is "crypto" or "stock" or "sector" or "account" (all ?)
    """
    url = f"{portfolio_api}/{portfolio_type}/distribution"
    params = {}
    if type:
        params["type"] = type
    return request_json(session, "GET", url, params=params)


def get_portfolio_investments_dividends(session: Session) -> JSON:
    portfolio_type = "investments"
    url = f"{portfolio_api}/{portfolio_type}/dividends"
    return get_and_print(session, url)


def get_portfolio_transactions(
    session: Session,
    portfolio_type: str = "checking_accounts",
    page: int | str = 1,
    per_page: int | str = 50,
    query: str = "",
    account_id: str = "",
    institution_id: str = "",
    start_date: str = "",
    end_date: str = "",
    marked: str = "",
) -> JSON:
    """
    `portfolio_type` is  "investments", "checking_accounts", "credit_accounts"
    `start_date` and `end_date` should be in YYYY-MM-DD format
    `marked` can be "true" or "false". Use `page=-1` to fetch every page.
    """
    if page in (-1, "-1"):
        return get_portfolio_unpaged_transactions(
            session,
            portfolio_type=portfolio_type,
            per_page=per_page,
            query=query,
            account_id=account_id,
            institution_id=institution_id,
            start_date=start_date,
            end_date=end_date,
            marked=marked,
        )
    url = f"{portfolio_api}/{portfolio_type}/transactions"
    params: dict[str, str | int] = {}
    params["page"] = page
    params["per_page"] = per_page
    if query:
        params["query"] = query
    if account_id:
        params["account_id"] = account_id
    if institution_id:
        params["institution_id"] = institution_id
    if start_date:
        params["start_date"] = start_date
    if end_date:
        params["end_date"] = end_date
    if marked:
        params["marked"] = marked
    return request_json(session, "GET", url, params=params)


def get_portfolio_checking_accounts_transactions(
    session: Session,
    page: int | str = 1,
    per_page: int | str = 50,
    query: str = "",
    account_id: str = "",
    institution_id: str = "",
    start_date: str = "",
    end_date: str = "",
    marked: str = "",
) -> JSON:
    portfolio_type = "checking_accounts"
    return get_portfolio_transactions(
        session,
        portfolio_type,
        page,
        per_page,
        query,
        account_id,
        institution_id,
        start_date,
        end_date,
        marked,
    )


def get_portfolio_credit_accounts_transactions(
    session: Session,
    page: int | str = 1,
    per_page: int | str = 50,
    query: str = "",
    account_id: str = "",
    institution_id: str = "",
    start_date: str = "",
    end_date: str = "",
    marked: str = "",
) -> JSON:
    portfolio_type = "credit_accounts"
    return get_portfolio_transactions(
        session,
        portfolio_type,
        page,
        per_page,
        query,
        account_id,
        institution_id,
        start_date,
        end_date,
        marked,
    )


def get_portfolio_investments_transactions(
    session: Session,
    page: int | str = 1,
    per_page: int | str = 50,
    query: str = "",
    account_id: str = "",
    institution_id: str = "",
    start_date: str = "",
    end_date: str = "",
    marked: str = "",
) -> JSON:
    portfolio_type = "investments"
    return get_portfolio_transactions(
        session,
        portfolio_type,
        page,
        per_page,
        query,
        account_id,
        institution_id,
        start_date,
        end_date,
        marked,
    )


def get_portfolio_unpaged_transactions(
    session: Session,
    portfolio_type: str = "checking_accounts",
    per_page: int | str = 50,
    query: str = "",
    account_id: str = "",
    institution_id: str = "",
    start_date: str = "",
    end_date: str = "",
    marked: str = "",
) -> JSON:
    """Aggregate every transaction page.

    An HTTP error on any page raises `FinaryAPIError`, so a partial list is
    never returned as if it were complete. A first page without a result list
    is returned unchanged; a later one raises `FinaryError`.
    """
    filters = {
        "query": query,
        "account_id": account_id,
        "institution_id": institution_id,
        "start_date": start_date,
        "end_date": end_date,
        "marked": marked,
    }
    page = 1
    response = get_portfolio_transactions(
        session, portfolio_type, page, per_page, **filters
    )
    if not isinstance(response.get("result"), list) or not response["result"]:
        return response

    transactions = list(response["result"])
    while True:
        page += 1
        next_response = get_portfolio_transactions(
            session, portfolio_type, page, per_page, **filters
        )
        if not isinstance(next_response.get("result"), list):
            raise FinaryError(
                f"Transactions page {page} has no result list; "
                "the read is incomplete"
            )
        if not next_response["result"]:
            break
        transactions.extend(next_response["result"])

    return {**response, "result": transactions}

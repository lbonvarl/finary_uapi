from unittest.mock import Mock, call

import pytest

from finary_uapi.constants import API_ROOT
from finary_uapi.errors import FinaryAPIError, FinaryError
from finary_uapi.user_portfolio import (
    get_portfolio_checking_accounts_transactions,
    get_portfolio_credit_accounts_transactions,
    get_portfolio_investments_transactions,
    get_portfolio_transactions,
)


@pytest.mark.parametrize(
    "fetch,portfolio",
    [
        (get_portfolio_checking_accounts_transactions, "checking_accounts"),
        (get_portfolio_credit_accounts_transactions, "credit_accounts"),
        (get_portfolio_investments_transactions, "investments"),
    ],
)
def test_transaction_filters(fetch, portfolio, session, http: Mock, response) -> None:
    options = {
        "page": 2,
        "per_page": 10,
        "query": "coffee",
        "account_id": "a1,a2",
        "institution_id": "bank",
        "start_date": "2026-01-01",
        "end_date": "2026-02-01",
        "marked": "false",
    }
    http.side_effect = [response({"result": []})]

    assert fetch(session, **options) == {"result": []}
    http.assert_called_once_with(
        method="GET",
        url=f"{API_ROOT}/users/me/portfolio/{portfolio}/transactions",
        params=options,
    )


@pytest.mark.parametrize("all_pages", [-1, "-1"])
def test_fetch_all_pages_preserves_filters_and_result_order(
    all_pages, session, http: Mock, response
) -> None:
    http.side_effect = [
        response({"result": [{"id": 1}], "message": "OK"}),
        response({"result": [{"id": 2}]}),
        response({"result": []}),
    ]

    assert get_portfolio_transactions(
        session, page=all_pages, per_page=1, marked="false"
    ) == {
        "result": [{"id": 1}, {"id": 2}],
        "message": "OK",
    }
    assert http.call_args_list == [
        call(
            method="GET",
            url=f"{API_ROOT}/users/me/portfolio/checking_accounts/transactions",
            params={"page": page, "per_page": 1, "marked": "false"},
        )
        for page in (1, 2, 3)
    ]


@pytest.mark.parametrize("prior_pages", [[], [{"result": [{"id": 1}]}]])
def test_pagination_raises_on_api_errors(
    prior_pages, session, http: Mock, response
) -> None:
    http.side_effect = [response(page) for page in prior_pages] + [
        response({"error": "unavailable", "result": None}, status=503)
    ]

    with pytest.raises(FinaryAPIError, match="HTTP 503: unavailable"):
        get_portfolio_transactions(session, page=-1)
    assert http.call_count == len(prior_pages) + 1


def test_pagination_rejects_a_later_page_without_results(
    session, http: Mock, response
) -> None:
    http.side_effect = [response({"result": [{"id": 1}]}), response({"result": None})]

    with pytest.raises(FinaryError, match="page 2 has no result list"):
        get_portfolio_transactions(session, page=-1)


def test_empty_first_page_stops_pagination(session, http: Mock, response) -> None:
    http.side_effect = [response({"result": []})]

    assert get_portfolio_transactions(session, page=-1) == {"result": []}
    assert http.call_count == 1

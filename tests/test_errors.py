import json
from unittest.mock import Mock

import pytest
from curl_cffi import requests

from finary_uapi import (
    bank_account_types,
    crypto_chains,
    currencies,
    generic_asset_categories,
    institutions,
    precious_metals,
    real_estates,
    scpis,
    securities,
    user_crowdlendings,
    user_cryptos,
    user_fonds_euro,
    user_generic_assets,
    user_holdings_accounts,
    user_me,
    user_organizations,
    user_portfolio,
    user_precious_metals,
    user_real_estates,
    user_scpis,
    user_securities,
    user_startups,
    watches,
)
from finary_uapi.constants import API_ROOT
from finary_uapi.errors import FinaryAPIError, FinaryError
from finary_uapi.utils import request, request_json, send_json

URL = f"{API_ROOT}/users/me"


def html_response(status: int) -> requests.Response:
    reply = requests.Response()
    reply.status_code = status
    reply.content = b"<html><body>Access denied</body></html>"
    return reply


def test_request_json_returns_payload(session, http: Mock, response) -> None:
    http.side_effect = [response({"result": {"id": "me"}})]

    assert request_json(session, "GET", URL, params={"a": "b"}) == {
        "result": {"id": "me"}
    }
    http.assert_called_once_with(method="GET", url=URL, params={"a": "b"})


@pytest.mark.parametrize("status", [204, 304])
def test_request_json_treats_empty_body_as_empty_result(
    status, session, http: Mock, response
) -> None:
    http.side_effect = [response(status=status)]

    assert request_json(session, "DELETE", URL) == {}


@pytest.mark.parametrize(
    "payload,detail",
    [
        ({"message": "Unauthorized", "error": {"code": "x"}}, "Unauthorized"),
        ({"error": {"message": "Token expired"}}, "Token expired"),
        ({"error": "unavailable"}, "unavailable"),
        ({"errors": [{"long_message": "A"}, {"message": "B"}]}, "A, B"),
        ({"errors": "malformed", "message": "Nope"}, "Nope"),
        ({"message": "OK"}, None),
        (None, None),
    ],
)
def test_http_error_raises_api_error(
    payload, detail, session, http: Mock, response
) -> None:
    http.side_effect = [response(payload, status=401)]

    with pytest.raises(FinaryAPIError) as caught:
        request_json(session, "GET", URL)

    error = caught.value
    assert isinstance(error, FinaryError)
    assert isinstance(error, RuntimeError)
    assert (error.method, error.url, error.status_code) == ("GET", URL, 401)
    assert error.payload == payload
    message = f"GET {URL} failed with HTTP 401"
    assert str(error) == (f"{message}: {detail}" if detail else message)


def test_html_error_page_raises_api_error(session, http: Mock) -> None:
    http.side_effect = [html_response(403)]

    with pytest.raises(FinaryAPIError, match="failed with HTTP 403$") as caught:
        request(session, "GET", URL)

    assert caught.value.payload is None


def test_successful_non_json_body_raises_api_error(session, http: Mock) -> None:
    http.side_effect = [html_response(200)]

    with pytest.raises(FinaryAPIError, match="HTTP 200: response is not JSON"):
        request_json(session, "GET", URL)


def test_request_returns_response_for_status_checks(
    session, http: Mock, response
) -> None:
    http.side_effect = [response(status=204)]

    assert request(session, "DELETE", URL).status_code == 204


def test_send_json_serializes_body(session, http: Mock, response) -> None:
    http.side_effect = [response({"result": True})]

    assert send_json(session, "PUT", URL, {"name": "é"}) == {"result": True}
    sent = http.call_args.kwargs
    assert sent["method"] == "PUT"
    assert sent["url"] == URL
    assert json.loads(sent["data"]) == {"name": "é"}
    # curl derives Content-Length from the encoded body, so non-ASCII text
    # cannot produce a character count that differs from the byte count.
    assert sent["headers"] == {"Content-Type": "application/json"}


# Every function that talks to Finary, with arguments that reach its first request.
ENDPOINTS = {
    "user_me.get_user_me": lambda s: user_me.get_user_me(s),
    "user_me.institution_connections": lambda s: (
        user_me.get_user_me_institution_connections(s)
    ),
    "user_me.sharing_links": lambda s: user_me.get_user_me_sharing_links(s),
    "user_me.organizations": lambda s: user_me.get_user_me_organizations(s),
    "user_me.subscription": lambda s: user_me.get_user_me_subscription_details(s),
    "user_me.family_org_id": lambda s: user_me.get_family_org_id(s),
    "user_me.display_currency": lambda s: user_me.get_display_currency_code(s),
    "user_me.update_display_currency": lambda s: (
        user_me.update_display_currency_by_code(s, "EUR")
    ),
    "organizations.investments": lambda s: (
        user_organizations.get_organization_investments(s, "org")
    ),
    "organizations.holdings_accounts": lambda s: (
        user_organizations.get_organization_holdings_accounts(s, "org")
    ),
    "fonds_euro": lambda s: user_fonds_euro.get_user_fonds_euro(s),
    "user_scpis": lambda s: user_scpis.get_user_scpis(s),
    "startups": lambda s: user_startups.get_user_startups(s),
    "crypto_chains": lambda s: crypto_chains.get_crypto_chains(s),
    "generic_asset_categories": lambda s: (
        generic_asset_categories.get_generic_asset_categories(s)
    ),
    "precious_metals.search": lambda s: precious_metals.get_precious_metals(s, "q"),
    "precious_metals.popular": lambda s: (
        precious_metals.get_most_popular_precious_metals(s, "FR", 2)
    ),
    "scpis.search": lambda s: scpis.get_scpis(s, "q"),
    "watches.search": lambda s: watches.get_watches(s, "q"),
    "watches.popular": lambda s: watches.get_most_popular_watches(s, "FR", 2),
    "securities.search": lambda s: securities.get_securities(s, "q"),
    "securities.guess": lambda s: securities.guess_security(
        s, {"isin_code": "FR0000120271", "description": "", "currency": "EUR"}
    ),
    "currencies.search": lambda s: currencies.get_currencies(s, "crypto", "q"),
    "currencies.by_code": lambda s: currencies.get_cryptocurrency_by_code(s, "BTC"),
    "institutions.search": lambda s: institutions.get_institutions(s, "q"),
    "bank_account_types": lambda s: bank_account_types.get_bank_account_types(
        s, "cash"
    ),
    "real_estates.place_id": lambda s: real_estates.get_real_estates_placeid(s, "a"),
    "portfolio.investments": lambda s: user_portfolio.get_portfolio_investments(s),
    "portfolio.dividends": lambda s: (
        user_portfolio.get_portfolio_investments_dividends(s)
    ),
    "portfolio.timeseries": lambda s: user_portfolio.get_portfolio_timeseries(
        s, "all", "gross"
    ),
    "portfolio.distribution": lambda s: (
        user_portfolio.get_portfolio_cryptos_distribution(s)
    ),
    "portfolio.transactions": lambda s: (
        user_portfolio.get_portfolio_checking_accounts_transactions(s)
    ),
    "portfolio.all_transactions": lambda s: (
        user_portfolio.get_portfolio_transactions(s, page=-1)
    ),
    "holdings.add": lambda s: user_holdings_accounts.add_holdings_account(
        s, "n", "stocks"
    ),
    "holdings.list": lambda s: user_holdings_accounts.get_holdings_accounts(s),
    "holdings.delete": lambda s: user_holdings_accounts.delete_holdings_account(
        s, "id"
    ),
    "holdings.update": lambda s: user_holdings_accounts.update_holdings_account(
        s, "id", "n"
    ),
    "holdings.by_name": lambda s: (
        user_holdings_accounts.get_holdings_account_per_name_or_id(s, "n")
    ),
    "holdings.add_checking": lambda s: (
        user_holdings_accounts.add_checking_saving_account(s, "a", "b", "t", 0)
    ),
    "securities.list": lambda s: user_securities.get_user_securities(s),
    "securities.add": lambda s: user_securities.add_user_security(s, "a", "c", 1, 2),
    "securities.update": lambda s: user_securities.update_user_security(
        s, {"id": "x", "security": {}}, 1, 2, "a"
    ),
    "securities.delete": lambda s: user_securities.delete_user_security(s, "x"),
    "securities.add_by_symbol": lambda s: (
        user_securities.add_user_security_by_symbol(s, "S", "a", 1, 2)
    ),
    "securities.import": lambda s: (
        user_securities.add_imported_securities_to_account(s, "a", [])
    ),
    "crowdlendings.list": lambda s: user_crowdlendings.get_user_crowdlendings(s),
    "crowdlendings.update": lambda s: user_crowdlendings.update_user_crowdlending(
        s, {"id": 1}
    ),
    "crowdlendings.delete": lambda s: user_crowdlendings.delete_user_crowdlending(s, 1),
    "crowdlendings.add": lambda s: user_crowdlendings.add_user_crowdlending(
        s, "a", 1.0, "EUR", 1.0, 1.0, 12, "n", "2026-01-01"
    ),
    "crowdlendings.import": lambda s: (
        user_crowdlendings.add_imported_user_crowdlendings(s, [], False, False)
    ),
    "cryptos.list": lambda s: user_cryptos.get_user_cryptos(s),
    "cryptos.delete": lambda s: user_cryptos.delete_user_crypto(s, 1),
    "cryptos.add": lambda s: user_cryptos.add_user_crypto(s, "c", 1, 2, "a"),
    "cryptos.update": lambda s: user_cryptos.update_user_crypto(s, {"id": 1}, 1, 2),
    "cryptos.update_by_code": lambda s: user_cryptos.update_user_crypto_by_code(
        s, "BTC", 1, 2, "a"
    ),
    "real_estates.list": lambda s: user_real_estates.get_user_real_estates(s),
    "real_estates.update": lambda s: user_real_estates.update_user_real_estates(
        s, "rent", "id", 1, "d", 1, 0.5, 100
    ),
    "real_estates.delete": lambda s: user_real_estates.delete_user_real_estates(
        s, "id"
    ),
    "generic_assets.list": lambda s: user_generic_assets.get_user_generic_assets(s),
    "generic_assets.add": lambda s: user_generic_assets.add_user_generic_asset(
        s, "n", "c", 1, 2, 3
    ),
    "generic_assets.update": lambda s: (
        user_generic_assets.update_user_generic_asset(s, "id", "n", "c", 1, 2, 3)
    ),
    "generic_assets.delete": lambda s: (
        user_generic_assets.delete_user_generic_asset(s, "id")
    ),
    "precious_metals.list": lambda s: user_precious_metals.get_user_precious_metals(s),
    "precious_metals.add": lambda s: user_precious_metals.add_user_precious_metals(
        s, 1, 1, 2
    ),
    "precious_metals.delete": lambda s: (
        user_precious_metals.delete_user_precious_metals(s, 1)
    ),
}


@pytest.mark.parametrize("call", ENDPOINTS.values(), ids=ENDPOINTS.keys())
@pytest.mark.parametrize("status", [401, 500])
def test_endpoints_raise_on_http_errors(
    call, status, session, http: Mock, response
) -> None:
    http.side_effect = [response({"message": "Denied"}, status=status)]

    with pytest.raises(FinaryAPIError, match=f"HTTP {status}: Denied"):
        call(session)
    assert http.call_count == 1


@pytest.mark.parametrize("call", ENDPOINTS.values(), ids=ENDPOINTS.keys())
def test_endpoints_raise_on_html_error_pages(call, session, http: Mock) -> None:
    http.side_effect = [html_response(403)]

    with pytest.raises(FinaryAPIError, match="HTTP 403$"):
        call(session)

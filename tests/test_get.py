from unittest.mock import Mock

import pytest

from finary_uapi import (
    bank_account_types,
    crypto_chains,
    currencies,
    generic_asset_categories,
    institutions,
    precious_metals,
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


@pytest.mark.parametrize(
    "fetch,args,path,params",
    [
        (
            bank_account_types.get_bank_account_types,
            ("cash",),
            "/bank_account_types",
            {"type": "cash"},
        ),
        (crypto_chains.get_crypto_chains, (), "/crypto/chains", None),
        (
            currencies.get_currencies,
            ("crypto", "BTC"),
            "/currencies/autocomplete",
            {"type": "crypto", "query": "BTC"},
        ),
        (
            generic_asset_categories.get_generic_asset_categories,
            (),
            "/generic_asset_categories/autocomplete",
            None,
        ),
        (
            institutions.get_institutions,
            ("bank",),
            "/users/me/institutions/autocomplete",
            {"name": "bank"},
        ),
        (
            precious_metals.get_precious_metals,
            ("gold",),
            "/precious_metals/autocomplete",
            {"query": "gold"},
        ),
        (
            precious_metals.get_most_popular_precious_metals,
            ("FR", 2),
            "/precious_metals/most_popular",
            {"country": "FR", "limit": 2},
        ),
        (scpis.get_scpis, ("fund",), "/scpis/autocomplete", {"query": "fund"}),
        (
            scpis.get_most_popular_watches,
            ("FR", 2),
            "/scpis/most_popular",
            {"country": "FR", "limit": 2},
        ),
        (
            securities.get_securities,
            ("GOOG",),
            "/securities/autocomplete",
            {"query": "GOOG"},
        ),
        (
            user_crowdlendings.get_user_crowdlendings,
            (),
            "/users/me/crowdlendings",
            None,
        ),
        (user_cryptos.get_user_cryptos, (), "/users/me/cryptos", None),
        (user_fonds_euro.get_user_fonds_euro, (), "/users/me/fonds_euro", None),
        (
            user_generic_assets.get_user_generic_assets,
            (),
            "/users/me/generic_assets",
            None,
        ),
        (
            user_holdings_accounts.get_holdings_accounts,
            ("stocks",),
            "/users/me/holdings_accounts",
            {"manual_type": "stocks"},
        ),
        (user_me.get_user_me, (), "/users/me", None),
        (
            user_me.get_user_me_institution_connections,
            (),
            "/users/me/institution_connections/details",
            None,
        ),
        (user_me.get_user_me_organizations, (), "/users/me/organizations", None),
        (user_me.get_user_me_sharing_links, (), "/users/me/sharing_links", None),
        (
            user_me.get_user_me_subscription_details,
            (),
            "/users/me/subscription_details",
            None,
        ),
        (
            user_portfolio.get_portfolio_investments,
            (),
            "/users/me/portfolio/investments",
            None,
        ),
        (
            user_portfolio.get_portfolio_investments_dividends,
            (),
            "/users/me/portfolio/investments/dividends",
            None,
        ),
        (
            user_portfolio.get_portfolio_crowdlendings,
            (),
            "/users/me/portfolio/crowdlendings",
            None,
        ),
        (
            user_portfolio.get_portfolio_crowdlendings_distribution,
            (),
            "/users/me/portfolio/crowdlendings/distribution",
            {"type": "account"},
        ),
        (user_portfolio.get_portfolio_cryptos, (), "/users/me/portfolio/cryptos", None),
        (
            user_portfolio.get_portfolio_cryptos_distribution,
            (),
            "/users/me/portfolio/cryptos/distribution",
            {"type": "crypto"},
        ),
        (
            user_portfolio.get_portfolio_timeseries,
            ("1m", "net"),
            "/users/me/portfolio/timeseries",
            {"period": "1m", "type": "net"},
        ),
        (
            user_precious_metals.get_user_precious_metals,
            (),
            "/users/me/precious_metals",
            None,
        ),
        (user_real_estates.get_user_real_estates, (), "/users/me/real_estates", None),
        (user_scpis.get_user_scpis, (), "/users/me/scpis", None),
        (user_securities.get_user_securities, (), "/users/me/securities", None),
        (user_startups.get_user_startups, (), "/users/me/startups", None),
        (watches.get_watches, ("watch",), "/watches/autocomplete", {"query": "watch"}),
        (
            watches.get_most_popular_watches,
            ("FR", 2),
            "/watches/most_popular",
            {"country": "FR", "limit": 2},
        ),
    ],
)
def test_read_requests(
    fetch, args, path, params, session, http: Mock, response
) -> None:
    payload = {"message": "OK", "error": None, "result": [{"id": "sample"}]}
    http.side_effect = None
    http.return_value = response(payload)

    assert fetch(session, *args) == payload
    kwargs = {"params": params} if params is not None else {}
    http.assert_called_once_with(method="GET", url=f"{API_ROOT}{path}", **kwargs)


@pytest.mark.parametrize(
    "fetch,path",
    [
        (user_organizations.get_organization_investments, "portfolio/investments"),
        (user_organizations.get_organization_securities, "securities"),
        (user_organizations.get_organization_cryptos, "cryptos"),
        (user_organizations.get_organization_fonds_euro, "fonds_euro"),
        (user_organizations.get_organization_real_estates, "real_estates"),
        (user_organizations.get_organization_scpis, "scpis"),
        (user_organizations.get_organization_holdings_accounts, "holdings_accounts"),
    ],
)
def test_organization_routes(fetch, path, session, http: Mock, response) -> None:
    payload = {"result": {"total": 42} if path == "portfolio/investments" else []}
    http.side_effect = None
    http.return_value = response(payload)

    assert fetch(session, "org-1") == payload
    http.assert_called_once_with(
        method="GET", url=f"{API_ROOT}/organizations/org-1/{path}"
    )


def test_failed_read_keeps_empty_result_contract(session, http: Mock, response) -> None:
    http.side_effect = [response(status=401), response(status=503)]

    assert user_me.get_user_me(session) == {}
    assert securities.get_securities(session, "missing") == {"result": []}


@pytest.mark.parametrize(
    "fetch,args,path",
    [
        (bank_account_types.get_bank_account_types, ("",), "/bank_account_types"),
        (currencies.get_currencies, ("", ""), "/currencies/autocomplete"),
        (institutions.get_institutions, ("",), "/users/me/institutions/autocomplete"),
        (precious_metals.get_precious_metals, ("",), "/precious_metals/autocomplete"),
        (securities.get_securities, ("",), "/securities/autocomplete"),
        (
            user_portfolio.get_portfolio_timeseries,
            ("", ""),
            "/users/me/portfolio/timeseries",
        ),
        (
            user_portfolio.get_portfolio_distribution,
            ("cryptos", ""),
            "/users/me/portfolio/cryptos/distribution",
        ),
    ],
)
def test_empty_filters_are_omitted_from_requests(
    fetch, args, path, session, http: Mock, response
) -> None:
    result: dict[str, object] = {"result": []}
    http.side_effect = [response(result)]

    assert fetch(session, *args) == result
    http.assert_called_once_with(method="GET", url=f"{API_ROOT}{path}", params={})

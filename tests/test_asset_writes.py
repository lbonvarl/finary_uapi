import json
from unittest.mock import Mock, call

import pytest

from finary_uapi import __main__ as cli
from finary_uapi.constants import API_ROOT


@pytest.fixture(autouse=True)
def cli_session(monkeypatch, session):
    monkeypatch.setattr(cli, "prepare_session", lambda: session)


@pytest.mark.parametrize(
    "asset, query, search_path, params, match, command_args, payload",
    [
        (
            "cryptos",
            "BTC",
            "/currencies/autocomplete",
            {"type": "crypto", "query": "BTC"},
            {"code": "BTC", "correlation_id": "btc"},
            ["account-1"],
            {"correlation_id": "btc", "holdings_account": {"id": "account-1"}},
        ),
        (
            "securities",
            "TTE",
            "/securities/autocomplete",
            {"query": "TTE"},
            {"symbol": "TTE", "correlation_id": "tte"},
            ["account-1"],
            {"correlation_id": "tte", "holdings_account": {"id": "account-1"}},
        ),
        (
            "precious_metals",
            "Gold",
            "/precious_metals/autocomplete",
            {"query": "Gold"},
            {"id": "gold"},
            [],
            {"precious_metal": {"id": "gold"}},
        ),
    ],
)
@pytest.mark.parametrize("found", [True, False])
def test_add_holding_uses_catalogue_match(
    asset,
    query,
    search_path,
    params,
    match,
    command_args,
    payload,
    found,
    http: Mock,
    response,
) -> None:
    result = {"result": {"id": "holding-1"}}
    http.side_effect = [
        response({"result": [match] if found else []}),
        response(result),
    ]

    assert cli.main([asset, "add", query, "2", "100", *command_args]) == 0
    assert http.call_args_list[0] == call(
        method="GET", url=f"{API_ROOT}{search_path}", params=params
    )
    if found:
        sent = http.call_args.kwargs
        assert sent["method"] == "POST"
        assert sent["url"] == f"{API_ROOT}/users/me/{asset}"
        assert json.loads(sent["data"]) == {
            **payload,
            "quantity": "2",
            "buying_price": "100",
        }
    else:
        assert http.call_count == 1


@pytest.mark.parametrize(
    "asset", ["securities", "precious_metals", "crowdlendings", "holdings_accounts"]
)
def test_delete_holding_by_id(asset, http: Mock, response) -> None:
    http.side_effect = [response(status=204)]

    assert cli.main([asset, "delete", "holding-1"]) == 0
    http.assert_called_once_with(
        method="DELETE", url=f"{API_ROOT}/users/me/{asset}/holding-1"
    )


@pytest.mark.parametrize("kind", ["checking", "saving"])
@pytest.mark.parametrize("available", [True, False])
def test_cash_account_uses_matching_bank_type(
    kind, available, http: Mock, response
) -> None:
    institution = {"name": "Example Bank", "id": "bank-1"}
    account_type = {"name": kind, "display_name": "Compte exemple"}
    http.side_effect = [
        response({"result": [institution]}),
        response({"result": [account_type] if available else []}),
        response({"result": {"id": "account-1"}}),
    ]

    assert (
        cli.main(
            [
                "holdings_accounts",
                "add",
                kind,
                "Cash",
                "Example Bank",
                "Compte exemple",
                "0",
            ]
        )
        == 0
    )
    if available:
        sent = http.call_args.kwargs
        assert sent["method"] == "POST"
        assert sent["url"] == f"{API_ROOT}/users/me/holdings_accounts"
        assert json.loads(sent["data"]) == {
            "name": "Cash",
            "balance": "0",
            "currency": {"code": "USD"},
            "bank_account_type": account_type,
            "institution": institution,
        }
    else:
        assert http.call_count == 2


def test_update_missing_crypto_creates_holding(http: Mock, response) -> None:
    http.side_effect = [
        response({"result": []}),
        response({"result": [{"code": "BTC", "correlation_id": "btc"}]}),
        response({"result": {"id": "holding-1"}}),
    ]

    assert cli.main(["cryptos", "update", "BTC", "2", "100", "account-1"]) == 0

    assert [request.kwargs["method"] for request in http.call_args_list] == [
        "GET",
        "GET",
        "POST",
    ]
    sent = http.call_args.kwargs
    assert sent["url"] == f"{API_ROOT}/users/me/cryptos"
    assert json.loads(sent["data"]) == {
        "correlation_id": "btc",
        "holdings_account": {"id": "account-1"},
        "quantity": "2",
        "buying_price": "100",
    }

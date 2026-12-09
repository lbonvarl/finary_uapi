import json
from unittest.mock import Mock, call

import pytest

from finary_uapi.constants import API_ROOT
from finary_uapi.user_securities import (
    add_imported_securities_to_account,
    add_user_security_by_symbol_to_account,
    add_user_security_to_account,
)

ACCOUNTS = f"{API_ROOT}/users/me/holdings_accounts"
SECURITIES = f"{API_ROOT}/users/me/securities"
STOCK = {
    "isin": "FR0000120271",
    "symbol": "TTE",
    "name": "TotalEnergies",
    "correlation_id": "listing-1",
}
IMPORT_ROW = {
    "isin_code": STOCK["isin"],
    "description": STOCK["name"],
    "quantity": "3.00",
    "price": "44.050",
    "currency": "EUR",
}


@pytest.mark.parametrize(
    "add, identifier",
    [
        (add_user_security_by_symbol_to_account, "TTE"),
        (add_user_security_to_account, STOCK),
    ],
)
@pytest.mark.parametrize("found", [True, False])
def test_add_security_by_account_name(
    add, identifier, found, session, http: Mock, response
) -> None:
    account = {"id": "account-1", "name": "Broker"}
    result = {"result": {"id": "holding-1"}}
    replies = [response({"result": [account] if found else []})]
    if add is add_user_security_by_symbol_to_account:
        replies.append(response({"result": [STOCK]}))
    replies.append(response(result))
    http.side_effect = replies

    assert add(session, identifier, "Broker", 3, 44.05) == (result if found else {})
    assert http.call_args_list[0] == call(method="GET", url=ACCOUNTS, params={})
    if not found:
        assert http.call_count == 1
        return

    sent = http.call_args.kwargs
    assert sent["method"] == "POST"
    assert sent["url"] == SECURITIES
    assert json.loads(sent["data"]) == {
        "correlation_id": "listing-1",
        "holdings_account": {"id": "account-1"},
        "quantity": 3,
        "buying_price": 44.05,
    }


@pytest.mark.parametrize(
    "buying_price, expect_update",
    [(44.05, False), ("44.050", False), (None, True), (45, True)],
)
def test_stock_edit_only_writes_a_changed_position(
    buying_price, expect_update, session, http: Mock, response
) -> None:
    holding = {
        "id": "holding-1",
        "security": STOCK,
        "quantity": 3,
        "display_buying_price": buying_price,
    }
    other = {"security": {"isin": "OTHER", "correlation_id": "other"}}
    account = {"id": "account-1", "name": "Broker", "securities": [other, holding]}
    http.side_effect = [
        response({"result": [account]}),
        response({"result": {"id": "holding-1"}}),
    ]

    add_imported_securities_to_account(session, "Broker", [IMPORT_ROW], edit=True)

    if not expect_update:
        http.assert_called_once_with(method="GET", url=ACCOUNTS, params={})
    else:
        sent = http.call_args.kwargs
        assert sent["method"] == "PUT"
        assert sent["url"] == f"{SECURITIES}/holding-1"
        assert json.loads(sent["data"])["buying_price"] == "44.050"


def test_stock_import_creates_missing_account(session, http: Mock, response) -> None:
    account = {"id": "created", "name": "New broker", "securities": []}
    http.side_effect = [
        response({"result": []}),
        response({"result": account}),
        response({"result": [STOCK]}),
        response({"result": {"id": "holding-1"}}),
    ]

    add_imported_securities_to_account(session, "New broker", [IMPORT_ROW])

    account_create, holding_create = [
        request.kwargs
        for request in http.call_args_list
        if request.kwargs["method"] == "POST"
    ]
    assert account_create["url"] == ACCOUNTS
    assert json.loads(account_create["data"])["name"] == "New broker"
    assert holding_create["url"] == SECURITIES
    assert json.loads(holding_create["data"])["holdings_account"] == {"id": "created"}

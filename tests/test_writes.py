import json
from unittest.mock import Mock, call

import pytest

from finary_uapi import user_real_estates
from finary_uapi.constants import API_ROOT
from finary_uapi.user_cryptos import delete_user_crypto, update_user_crypto
from finary_uapi.user_holdings_accounts import (
    add_checking_saving_account,
    delete_holdings_account,
    update_holdings_account,
)


@pytest.mark.parametrize(
    "delete, resource",
    [(delete_user_crypto, "cryptos"), (delete_holdings_account, "holdings_accounts")],
)
@pytest.mark.parametrize(
    "status,payload,expected",
    [(204, None, {}), (200, {"result": True}, {"result": True})],
)
def test_delete_accepts_empty_and_json_responses(
    delete, resource, status, payload, expected, session, http: Mock, response
) -> None:
    http.side_effect = [response(payload, status=status)]

    assert delete(session, "object-1") == expected
    http.assert_called_once_with(
        method="DELETE", url=f"{API_ROOT}/users/me/{resource}/object-1"
    )


def test_update_account_sends_zero_balance(session, http: Mock, response) -> None:
    http.side_effect = [response({"result": {"balance": 0}})]

    assert update_holdings_account(session, "account-1", "Account", 0) == {
        "result": {"balance": 0}
    }
    sent = http.call_args.kwargs
    assert sent["method"] == "PUT"
    assert sent["url"] == f"{API_ROOT}/users/me/holdings_accounts/account-1"
    assert json.loads(sent["data"]) == {"name": "Account", "balance": 0}


def test_missing_institution_leaves_account_untouched(
    session, http: Mock, response
) -> None:
    http.side_effect = [response({"result": []})]

    assert (
        add_checking_saving_account(
            session, "Account", "Missing Bank", "Compte courant", 0
        )
        == {}
    )
    http.assert_called_once_with(
        method="GET",
        url=f"{API_ROOT}/users/me/institutions/autocomplete",
        params={"name": "Missing Bank"},
    )


@pytest.mark.parametrize("failure", [False, True])
def test_create_real_estate_restores_display_currency(
    failure, session, monkeypatch
) -> None:
    set_currency = Mock()
    create_property = Mock(
        side_effect=RuntimeError("create failed") if failure else None
    )
    monkeypatch.setattr(
        user_real_estates, "get_display_currency_code", Mock(return_value="EUR")
    )
    monkeypatch.setattr(
        user_real_estates, "update_display_currency_by_code", set_currency
    )
    monkeypatch.setattr(user_real_estates, "add_user_real_estates", create_property)
    args = (
        session,
        "live_primary",
        "Example address",
        "USD",
        100,
        "House",
        10,
        90,
        "house",
        100,
    )

    if failure:
        with pytest.raises(RuntimeError, match="create failed"):
            user_real_estates.add_user_real_estates_with_currency(*args)
    else:
        assert (
            user_real_estates.add_user_real_estates_with_currency(*args)
            == create_property.return_value
        )

    assert set_currency.call_args_list == [call(session, "USD"), call(session, "EUR")]
    create_property.assert_called_once()


def test_update_crypto_leaves_caller_holding_unchanged(
    session, http: Mock, response
) -> None:
    holding = {"id": 7, "quantity": 1, "buying_price": 10, "crypto": {"code": "BTC"}}
    original = json.loads(json.dumps(holding))
    http.side_effect = [response({"result": {"id": 7}})]

    update_user_crypto(session, holding, 2, 20)

    assert holding == original
    assert json.loads(http.call_args.kwargs["data"]) == {
        **original,
        "quantity": 2,
        "buying_price": 20,
    }

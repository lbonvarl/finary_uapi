from unittest.mock import Mock

import pytest

from finary_uapi.bank_account_types import get_bank_account_type_per_name
from finary_uapi.currencies import get_cryptocurrency_by_code, get_fiatcurrency_by_code
from finary_uapi.securities import guess_security
from finary_uapi.user_cryptos import get_user_crypto_by_code
from finary_uapi.user_holdings_accounts import get_holdings_account_per_name_or_id
from finary_uapi.user_me import get_family_org_id


@pytest.mark.parametrize("name", ["Compte courant", "missing"])
def test_match_bank_account_type(name, session, http: Mock, response) -> None:
    account = {"name": "checking", "display_name": "Compte courant"}
    http.side_effect = [response({"result": [account]})]

    assert get_bank_account_type_per_name(session, "cash", name) == (
        {} if name == "missing" else account
    )


@pytest.mark.parametrize(
    "lookup,code,result",
    [
        (get_cryptocurrency_by_code, "BTC", {"code": "BTC", "name": "Bitcoin"}),
        (
            get_cryptocurrency_by_code,
            "SushiToken",
            {"code": "SUSHI", "name": "SushiToken"},
        ),
        (get_fiatcurrency_by_code, "EUR", {"code": "EUR", "name": "Euro"}),
        (get_fiatcurrency_by_code, "missing", {}),
    ],
)
def test_match_currency(lookup, code, result, session, http: Mock, response) -> None:
    http.side_effect = [
        response(
            {"result": [{"code": "USD", "name": "Dollar"}, result] if result else []}
        )
    ]

    assert lookup(session, code) == result


@pytest.mark.parametrize("identifier", ["Demo account", "account-1", "missing"])
def test_match_account(identifier, session, http: Mock, response) -> None:
    account = {"name": "Demo account", "id": "account-1"}
    http.side_effect = [response({"result": [account]})]

    assert get_holdings_account_per_name_or_id(session, identifier) == (
        {} if identifier == "missing" else account
    )


@pytest.mark.parametrize("code", ["BTC", "ETH"])
def test_match_user_crypto_in_requested_account(
    code, session, http: Mock, response
) -> None:
    wrong_account = {"crypto": {"code": "BTC"}, "account": {"id": "other"}}
    holding = {"quantity": 1, "crypto": {"code": "BTC"}, "account": {"id": "account-1"}}
    http.side_effect = [response({"result": [wrong_account, holding]})]

    assert get_user_crypto_by_code(session, code, "account-1") == (
        holding if code == "BTC" else {}
    )


@pytest.mark.parametrize(
    "query,description,currency,count,expected",
    [
        ("missing", "", "EUR", 0, None),
        ("FR0000120271", "TotalEnergies", "EUR", 1, "TTE"),
        ("FR0000120271", "", "EUR", 1, "TTE"),
        ("FR0000120271", "ZZZZZ", "EUR", 1, None),
        ("TTE", "", "EUR", 2, "TTE"),
        ("FR0000120271", "TotalEnergies", "USD", 2, "TTE-US"),
        ("FR0000120271", "", "USD", 2, "TTE-US"),
        ("FR0000120271", "ZZZZZ", "USD", 2, None),
        ("FR0000120271", "", "GBP", 2, None),
    ],
)
def test_guess_security(
    query, description, currency, count, expected, session, http: Mock, response
) -> None:
    candidates = [
        {"symbol": "TTE", "name": "TotalEnergies", "currency": {"code": "EUR"}},
        {"symbol": "TTE-US", "name": "TotalEnergies", "currency": {"code": "USD"}},
    ]
    http.side_effect = [response({"result": candidates[:count]})]

    security = guess_security(
        session, {"isin_code": query, "description": description, "currency": currency}
    )
    assert security.get("symbol") == expected


@pytest.mark.parametrize(
    "organizations,expected",
    [
        (
            [
                {"id": 1, "organization_type": "personal"},
                {"id": 2, "organization_type": "family"},
            ],
            "2",
        ),
        ([{"id": 1, "organization_type": "personal"}], None),
        ([], None),
    ],
)
def test_family_organization(
    organizations, expected, session, http: Mock, response
) -> None:
    http.side_effect = [response({"result": organizations})]

    assert get_family_org_id(session) == expected

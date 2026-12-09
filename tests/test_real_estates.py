import json
from unittest.mock import Mock, call

import pytest

from finary_uapi import __main__ as cli
from finary_uapi.constants import API_ROOT
from finary_uapi.user_real_estates import add_user_real_estates

ADDRESS = "1 rue de l'Église & 2 rue du Port"
REAL_ESTATES = f"{API_ROOT}/users/me/real_estates"
LOOKUP = f"{API_ROOT}/real_estates/autocomplete"


@pytest.fixture
def cli_session(monkeypatch, session):
    monkeypatch.setattr(cli, "prepare_session", lambda: session)


@pytest.mark.parametrize("category", ["rent", "live_primary"])
@pytest.mark.usefixtures("cli_session")
def test_cli_creates_real_estate_payload(category, http: Mock, response) -> None:
    address = response({"result": [{"place_id": "place-1"}, {"place_id": "place-2"}]})
    http.side_effect = [address, response({"result": {"id": "property-1"}})]
    args = [
        "real_estates",
        "add",
        category,
        ADDRESS,
        "150000",
        "Maison",
        "60",
        "125000",
        "house",
        "50",
    ]
    if category == "rent":
        args += ["200", "875.50", "1200", "annual", "nue"]

    assert cli.main(args) == 0
    lookup, create = http.call_args_list
    assert lookup == call(method="GET", url=LOOKUP, params={"query": ADDRESS})
    assert create.kwargs["method"] == "POST"
    assert create.kwargs["url"] == REAL_ESTATES
    payload = json.loads(create.kwargs["data"])
    assert payload["place_id"] == "place-1"
    assert payload["category"] == category
    assert payload["user_estimated_value"] == 150000
    assert payload["surface"] == 60
    assert payload["buying_price"] == 125000
    assert payload["ownership_percentage"] == 50
    rental_terms = {
        "monthly_charges": 200,
        "monthly_rent": 875.50,
        "yearly_taxes": 1200,
        "rental_period": "annual",
        "rental_type": "nue",
    }
    if category == "rent":
        assert {key: payload[key] for key in rental_terms} == rental_terms
    else:
        assert rental_terms.keys().isdisjoint(payload)


@pytest.mark.parametrize("category", ["rent", "live_primary"])
@pytest.mark.usefixtures("cli_session")
def test_cli_updates_real_estate_with_decimal_rent(
    category, http: Mock, response
) -> None:
    http.side_effect = [response({"result": {"id": "property-1"}})]
    args = [
        "real_estates",
        "update",
        category,
        "property-1",
        "170000",
        "Maison",
        "125000",
        "50",
    ]
    if category == "rent":
        args.append("875.50")

    assert cli.main(args) == 0
    sent = http.call_args.kwargs
    assert sent["method"] == "PUT"
    assert sent["url"] == f"{REAL_ESTATES}/property-1"
    payload = {
        "id": "property-1",
        "user_estimated_value": 170000,
        "description": "Maison",
        "buying_price": 125000,
        "ownership_percentage": 50.0,
    }
    if category == "rent":
        payload["monthly_rent"] = 875.50
    assert json.loads(sent["data"]) == payload


@pytest.mark.usefixtures("cli_session")
def test_cli_deletes_real_estate(http: Mock, response) -> None:
    http.side_effect = [response(status=204)]

    assert cli.main(["real_estates", "delete", "property-1"]) == 0
    http.assert_called_once_with(method="DELETE", url=f"{REAL_ESTATES}/property-1")


def test_create_real_estate_requires_matching_address(
    session, http: Mock, response
) -> None:
    http.side_effect = [response({"result": []})]

    with pytest.raises(ValueError, match="No place found"):
        add_user_real_estates(
            session, "live_primary", ADDRESS, 150000, "Maison", 60, 125000, "house", 50
        )

    http.assert_called_once_with(method="GET", url=LOOKUP, params={"query": ADDRESS})


@pytest.mark.usefixtures("cli_session")
def test_currency_specific_create_restores_setting_after_failed_address(
    http: Mock, response
) -> None:
    current_currency = {
        "result": {"ui_configuration": {"display_currency": {"code": "EUR"}}}
    }
    http.side_effect = [
        response(current_currency),
        response({"result": {}}),
        response({"result": []}),
        response(current_currency),
    ]
    args = [
        "real_estates",
        "add",
        "live_primary",
        ADDRESS,
        "150000",
        "Maison",
        "60",
        "125000",
        "house",
        "50",
        "USD",
    ]

    with pytest.raises(ValueError, match="No place found"):
        cli.main(args)

    requests = [request.kwargs for request in http.call_args_list]
    assert [request["method"] for request in requests] == ["GET", "PUT", "GET", "PUT"]
    assert requests[1]["url"] == requests[3]["url"] == f"{API_ROOT}/users/me"
    configurations = [
        json.loads(requests[i]["data"])["ui_configuration"] for i in (1, 3)
    ]
    assert configurations == [
        {"display_currency": {"code": "USD"}},
        {"display_currency": {"code": "EUR"}},
    ]

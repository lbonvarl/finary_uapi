import json
import subprocess
import sys
from pathlib import Path
from unittest.mock import Mock, call

import pytest

from finary_uapi import __main__ as cli
from finary_uapi.constants import API_ROOT
from finary_uapi.errors import SignInError

DATA = Path(__file__).parent / "data"


def test_module_help_runs_without_docstrings(tmp_path: Path) -> None:
    result = subprocess.run(
        [
            sys.executable,
            "-OO",
            "-W",
            "error::SyntaxWarning",
            "-m",
            "finary_uapi",
            "--help",
        ],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=True,
    )
    assert "Usage:" in result.stdout
    assert "--org-id" in result.stdout


@pytest.fixture
def cli_session(monkeypatch, session):
    monkeypatch.setattr(cli, "prepare_session", lambda: session)
    return session


@pytest.mark.parametrize(
    "args,exit_code", [(["--help"], 0), (["unknown-command"], None)]
)
def test_cli_parses_arguments_without_signin(
    args, exit_code, monkeypatch, capsys
) -> None:
    prepare_session = Mock()
    monkeypatch.setattr(cli, "prepare_session", prepare_session)

    with pytest.raises(SystemExit) as error:
        cli.main(args)

    prepare_session.assert_not_called()
    if exit_code == 0:
        assert error.value.code is None
        assert "--org-id" in capsys.readouterr().out
    else:
        assert "Usage:" in str(error.value.code)


def test_cli_signin_prints_status_without_tokens(monkeypatch, capsys) -> None:
    signin = Mock(
        return_value={
            "response": {"status": "complete"},
            "client": {"sessions": [{"last_active_token": {"jwt": "secret-jwt"}}]},
        }
    )
    monkeypatch.setattr(cli, "signin", signin)

    assert cli.main(["signin", "123456"]) == 0
    signin.assert_called_once_with("123456", credentials=None, ask_otp_code=None)
    output = capsys.readouterr().out
    assert json.loads(output) == {"status": "complete"}
    assert "secret-jwt" not in output


@pytest.fixture
def no_saved_credentials(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("FINARY_EMAIL", raising=False)
    monkeypatch.delenv("FINARY_PASSWORD", raising=False)


def completed(*args: object, **kwargs: object) -> dict[str, object]:
    return {"response": {"status": "complete"}}


def test_cli_signin_prompts_in_a_terminal(
    no_saved_credentials, monkeypatch, capsys
) -> None:
    monkeypatch.setattr(cli.sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr("builtins.input", Mock(return_value=" typed@example.test "))
    hidden = Mock(side_effect=["typed-password", "654321"])
    monkeypatch.setattr(cli, "getpass", hidden)
    signin = Mock(side_effect=completed)
    monkeypatch.setattr(cli, "signin", signin)

    assert cli.main(["signin"]) == 0

    kwargs = signin.call_args.kwargs
    assert signin.call_args.args == ("",)
    assert kwargs["credentials"] == {
        "email": "typed@example.test",
        "password": "typed-password",
    }
    assert kwargs["ask_otp_code"]() == "654321"
    assert hidden.call_args_list == [call("Finary password: "), call("2FA code: ")]
    captured = capsys.readouterr()
    assert "typed-password" not in captured.out + captured.err
    assert json.loads(captured.out) == {"status": "complete"}


def test_cli_signin_does_not_prompt_with_saved_credentials(
    no_saved_credentials, monkeypatch
) -> None:
    monkeypatch.setenv("FINARY_EMAIL", "env@example.test")
    monkeypatch.setenv("FINARY_PASSWORD", "env-password")
    monkeypatch.setattr(cli.sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr("builtins.input", Mock(side_effect=AssertionError))
    signin = Mock(side_effect=completed)
    monkeypatch.setattr(cli, "signin", signin)

    assert cli.main(["signin", "123456"]) == 0

    signin.assert_called_once_with("123456", credentials=None, ask_otp_code=None)


def test_cli_signin_rejects_an_empty_prompt_answer(
    no_saved_credentials, monkeypatch, capsys
) -> None:
    monkeypatch.setattr(cli.sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr("builtins.input", Mock(return_value=""))
    monkeypatch.setattr(cli, "getpass", Mock(return_value="typed-password"))
    signin = Mock(side_effect=completed)
    monkeypatch.setattr(cli, "signin", signin)

    assert cli.main(["signin"]) == 1

    signin.assert_not_called()
    assert capsys.readouterr().err == "Error: An email and a password are required.\n"


@pytest.mark.parametrize("interruption", [EOFError, KeyboardInterrupt])
@pytest.mark.parametrize("prompt", ["email", "password", "code"])
def test_cli_signin_reports_a_cancelled_prompt(
    interruption, prompt, no_saved_credentials, monkeypatch, capsys
) -> None:
    monkeypatch.setattr(cli.sys.stdin, "isatty", lambda: True)
    answers = {"email": "typed@example.test", "password": "pw", "code": "1"}
    answers[prompt] = interruption
    monkeypatch.setattr("builtins.input", Mock(side_effect=[answers["email"]]))
    monkeypatch.setattr(
        cli, "getpass", Mock(side_effect=[answers["password"], answers["code"]])
    )
    monkeypatch.setattr(
        cli,
        "signin",
        lambda code, credentials, ask_otp_code: {
            "response": {"status": ask_otp_code()}
        },
    )

    assert cli.main(["signin"]) == 1

    assert capsys.readouterr().err.endswith("Error: Sign-in cancelled.\n")


def test_cli_signin_without_terminal_or_credentials_explains(tmp_path: Path) -> None:
    env = {
        key: value
        for key, value in __import__("os").environ.items()
        if key not in {"FINARY_EMAIL", "FINARY_PASSWORD"}
    }
    result = subprocess.run(
        [sys.executable, "-m", "finary_uapi", "signin"],
        cwd=tmp_path,
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr.startswith("Error: No Finary credentials")
    assert "Traceback" not in result.stderr


def test_cli_reports_signin_failure(monkeypatch, capsys) -> None:
    monkeypatch.setattr(
        cli, "signin", Mock(side_effect=SignInError("Login failed: Bad password"))
    )

    assert cli.main(["signin"]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "Error: Login failed: Bad password\n"


@pytest.mark.parametrize(
    "status,hint",
    [
        (500, ""),
        (
            401,
            "\nThe session may have expired, or this account cannot access the "
            "resource. If the session expired, run `python -m finary_uapi signin`.",
        ),
    ],
)
@pytest.mark.usefixtures("cli_session")
def test_cli_reports_api_errors(status, hint, http: Mock, response, capsys) -> None:
    http.side_effect = [response({"message": "Denied"}, status=status)]

    assert cli.main(["me"]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == (
        f"Error: GET {API_ROOT}/users/me failed with HTTP {status}: Denied{hint}\n"
    )


@pytest.mark.parametrize(
    "args",
    [
        ["generic_assets", "delete", "object-1"],
        ["real_estates", "delete", "object-1"],
        ["precious_metals", "delete", "object-1"],
        ["securities", "delete", "object-1"],
        ["holdings_accounts", "delete", "object-1"],
        ["crowdlendings", "delete", "object-1"],
    ],
)
@pytest.mark.usefixtures("cli_session")
def test_cli_reports_failed_deletes(args, http: Mock, response, capsys) -> None:
    http.side_effect = [response({"message": "Not found"}, status=404)]

    assert cli.main(args) == 1
    assert "failed with HTTP 404: Not found" in capsys.readouterr().err


@pytest.mark.usefixtures("cli_session")
def test_cli_reports_partial_import(tmp_path, http: Mock, response, capsys) -> None:
    filename = tmp_path / "cryptos.csv"
    filename.write_text("BTC,1,100\nETH,2,50\n", encoding="utf-8")
    http.side_effect = [
        response({"result": [{"code": "BTC", "correlation_id": "btc"}]}),
        response({"result": {"id": "holding-1"}}),
        response({"result": [{"code": "ETH", "correlation_id": "eth"}]}),
        response({"message": "Unavailable"}, status=503),
    ]

    assert cli.main(["import", "crypto_csv", str(filename), "--add=account-1"]) == 1
    assert http.call_count == 4
    assert capsys.readouterr().err.endswith(
        "HTTP 503: Unavailable\n"
        "The import stopped; changes made before this error were kept.\n"
    )


def test_cli_without_session_explains_signin(tmp_path: Path) -> None:
    result = subprocess.run(
        [sys.executable, "-m", "finary_uapi", "me"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 1
    assert result.stdout == ""
    assert "Traceback" not in result.stderr
    assert result.stderr.startswith("Error: No saved session: jwt.json is missing")
    assert "Run `python -m finary_uapi signin`" in result.stderr


@pytest.mark.parametrize(
    "args,path,params",
    [
        (["me"], "/users/me", {}),
        (["organizations"], "/users/me/organizations", {}),
        (["institution_connections"], "/users/me/institution_connections/details", {}),
        (["fonds_euro"], "/users/me/fonds_euro", {}),
        (["startups"], "/users/me/startups", {}),
        (
            ["crypto_currency", "search", "BTC"],
            "/currencies/autocomplete",
            {"type": "crypto", "query": "BTC"},
        ),
        (
            ["fiat_currency", "search", "EUR"],
            "/currencies/autocomplete",
            {"type": "fiat", "query": "EUR"},
        ),
        (
            ["institutions", "search", "bank"],
            "/users/me/institutions/autocomplete",
            {"name": "bank"},
        ),
        (
            ["precious_metals", "search", "gold"],
            "/precious_metals/autocomplete",
            {"query": "gold"},
        ),
        (["scpis", "search", "fund"], "/scpis/autocomplete", {"query": "fund"}),
        (["securities", "search", "ABC"], "/securities/autocomplete", {"query": "ABC"}),
        (["watches", "search", "watch"], "/watches/autocomplete", {"query": "watch"}),
        (["crowdlendings"], "/users/me/portfolio/crowdlendings", {}),
        (
            ["crowdlendings", "distribution"],
            "/users/me/portfolio/crowdlendings/distribution",
            {"type": "account"},
        ),
        (["crypto_chains"], "/crypto/chains", {}),
        (
            ["cryptos", "distribution"],
            "/users/me/portfolio/cryptos/distribution",
            {"type": "crypto"},
        ),
        (["cryptos"], "/users/me/cryptos", {}),
        (["investments"], "/users/me/portfolio/investments", {}),
        (["investments", "dividends"], "/users/me/portfolio/investments/dividends", {}),
        (
            ["timeseries", "1m", "net"],
            "/users/me/portfolio/timeseries",
            {"period": "1m", "type": "net"},
        ),
        (
            ["holdings_accounts", "stocks"],
            "/users/me/holdings_accounts",
            {"manual_type": "stocks"},
        ),
        (["generic_asset_categories"], "/generic_asset_categories/autocomplete", {}),
        (["generic_assets"], "/users/me/generic_assets", {}),
        (["precious_metals"], "/users/me/precious_metals", {}),
        (["securities"], "/users/me/securities", {}),
        (["real_estates"], "/users/me/real_estates", {}),
        (["scpis"], "/users/me/scpis", {}),
        (
            ["investments", "--org-id=org-1"],
            "/organizations/org-1/portfolio/investments",
            {},
        ),
        (["cryptos", "--org-id=org-1"], "/organizations/org-1/cryptos", {}),
        (["fonds_euro", "--org-id=org-1"], "/organizations/org-1/fonds_euro", {}),
        (
            ["holdings_accounts", "--org-id=org-1"],
            "/organizations/org-1/holdings_accounts",
            {},
        ),
        (["securities", "--org-id=org-1"], "/organizations/org-1/securities", {}),
        (["real_estates", "--org-id=org-1"], "/organizations/org-1/real_estates", {}),
        (["scpis", "--org-id=org-1"], "/organizations/org-1/scpis", {}),
    ],
)
@pytest.mark.usefixtures("cli_session")
def test_cli_read_commands(args, path, params, http: Mock, response, capsys) -> None:
    payload = {"result": [{"id": "sample"}]}
    http.side_effect = [response(payload)]

    assert cli.main(args) == 0
    sent = http.call_args.kwargs
    assert sent["method"] == "GET"
    assert sent["url"] == f"{API_ROOT}{path}"
    assert sent.get("params", {}) == params
    assert json.loads(capsys.readouterr().out) == payload


@pytest.mark.parametrize(
    "resource", ["checking_accounts", "credit_accounts", "investments"]
)
@pytest.mark.usefixtures("cli_session")
def test_cli_fetches_all_transaction_pages(
    resource, http: Mock, response, capsys
) -> None:
    http.side_effect = [response({"result": [{"id": 1}]}), response({"result": []})]

    assert cli.main([resource, "transactions", "--page=-1", "--marked=false"]) == 0
    assert http.call_args_list == [
        call(
            method="GET",
            url=f"{API_ROOT}/users/me/portfolio/{resource}/transactions",
            params={"page": page, "per_page": "50", "marked": "false"},
        )
        for page in (1, 2)
    ]
    assert json.loads(capsys.readouterr().out) == {"result": [{"id": 1}]}


@pytest.mark.usefixtures("cli_session")
def test_cli_family_lookup_resolves_organization(http: Mock, response, capsys) -> None:
    organization = {"id": "org-1", "organization_type": "family"}
    http.side_effect = [response({"result": [organization]}), response({"result": []})]

    assert cli.main(["securities", "--org-id=family"]) == 0
    assert http.call_args_list == [
        call(method="GET", url=f"{API_ROOT}/users/me/organizations"),
        call(method="GET", url=f"{API_ROOT}/organizations/org-1/securities"),
    ]
    assert json.loads(capsys.readouterr().out) == {"result": []}


@pytest.mark.usefixtures("cli_session")
def test_cli_reports_missing_family(http: Mock, response, capsys) -> None:
    http.side_effect = [response({"result": []})]

    assert cli.main(["securities", "--org-id=family"]) == 1
    assert http.call_count == 1
    assert "no family organisation found" in capsys.readouterr().err


@pytest.mark.parametrize("kind", ["crypto", "stocks", "crowdlending"])
@pytest.mark.usefixtures("cli_session")
def test_cli_creates_manual_account(kind, http: Mock, response) -> None:
    http.side_effect = [response({"result": {"id": "new-account"}})]

    assert cli.main(["holdings_accounts", "add", kind, "Sample"]) == 0
    sent = http.call_args.kwargs
    assert sent["method"] == "POST"
    assert sent["url"] == f"{API_ROOT}/users/me/holdings_accounts"
    assert json.loads(sent["data"]) == {
        "name": "Sample",
        "manual_type": kind,
        "currency": {"code": "USD"},
    }


@pytest.mark.parametrize("suffix", ["csv", "json"])
@pytest.mark.usefixtures("cli_session")
def test_stock_import_dry_run_does_not_create_account(
    suffix, http: Mock, response, caplog
) -> None:
    caplog.set_level("INFO")
    stock = {"symbol": "TTE", "name": "TotalEnergies", "currency": {"code": "EUR"}}
    http.side_effect = [
        response({"result": []}),
        response({"result": [stock]}),
        response({"result": []}),
    ]

    assert (
        cli.main(
            [
                "import",
                f"stocks_{suffix}",
                str(DATA / f"stocks.{suffix}"),
                "--new=Sample",
                "-d",
            ]
        )
        == 0
    )
    assert [request.kwargs["method"] for request in http.call_args_list] == [
        "GET",
        "GET",
        "GET",
    ]
    assert "Create stocks account Sample" in caplog.text
    assert "Add [TTE]" in caplog.text


@pytest.mark.parametrize(
    "mode,handler", [("--new", "add"), ("--add", "add"), ("--edit", "update")]
)
def test_crypto_import_sends_parsed_holdings(
    mode, handler, cli_session, monkeypatch
) -> None:
    add = Mock()
    update = Mock()
    create_account = Mock(return_value={"result": {"id": "account-1"}})
    monkeypatch.setattr(cli, "add_holdings_account", create_account)
    monkeypatch.setattr(cli, "add_user_crypto_by_code", add)
    monkeypatch.setattr(cli, "update_user_crypto_by_code", update)

    account = "Sample" if mode == "--new" else "account-1"
    assert (
        cli.main(
            ["import", "crypto_csv", str(DATA / "cryptos.csv"), f"{mode}={account}"]
        )
        == 0
    )
    selected, other = (add, update) if handler == "add" else (update, add)
    assert selected.call_args_list == [
        call(cli_session, "BTC", 15.0, 2000.0, "account-1"),
        call(cli_session, "ETH", 1.3, 1234.56656, "account-1"),
    ]
    other.assert_not_called()
    if mode == "--new":
        create_account.assert_called_once_with(cli_session, "Sample", "crypto")
    else:
        create_account.assert_not_called()


@pytest.mark.usefixtures("cli_session")
def test_crowdlending_clean_preview_does_not_delete_projects(
    http: Mock, response, caplog
) -> None:
    caplog.set_level("INFO")
    http.side_effect = [
        response({"result": [{"account": {"name": "Old"}, "name": "Project"}]})
    ]

    assert (
        cli.main(
            ["import", "crowdlending_csv", str(DATA / "crowdlendings.csv"), "-d", "-f"]
        )
        == 0
    )
    http.assert_called_once_with(method="GET", url=f"{API_ROOT}/users/me/crowdlendings")
    assert "Delete Old - Project" in caplog.text


@pytest.mark.parametrize("dry_run", [True, False])
@pytest.mark.usefixtures("cli_session")
def test_stock_edit_only_updates_matching_holding(
    dry_run, tmp_path, http: Mock, response, caplog
) -> None:
    caplog.set_level("INFO")
    filename = tmp_path / "edit.csv"
    filename.write_text("FR0000120271,TotalEnergies,3,44.05,EUR\n", encoding="utf-8")
    stock = {
        "isin": "FR0000120271",
        "symbol": "TTE",
        "name": "TotalEnergies",
        "correlation_id": "listing-1",
    }
    holding = {
        "security": stock,
        "id": "holding-1",
        "quantity": 2,
        "display_buying_price": 40,
    }
    account = {"id": "account-1", "name": "Sample", "securities": [holding]}
    http.side_effect = [
        response({"result": [account]}),
        response({"result": {"id": "holding-1"}}),
    ]
    args = ["import", "stocks_csv", str(filename), "--edit=account-1"]

    assert cli.main(args + (["-d"] if dry_run else [])) == 0
    if dry_run:
        assert http.call_count == 1
        assert "Update [TotalEnergies]" in caplog.text
    else:
        sent = http.call_args.kwargs
        assert sent["method"] == "PUT"
        assert sent["url"] == f"{API_ROOT}/users/me/securities/holding-1"
        assert json.loads(sent["data"]) == {
            "quantity": "3",
            "buying_price": "44.05",
            "symbol": stock,
            "holdings_account": {"id": "account-1"},
        }


@pytest.mark.usefixtures("cli_session")
def test_stock_import_selects_listing_by_currency(
    tmp_path, http: Mock, response
) -> None:
    filename = tmp_path / "stocks.csv"
    filename.write_text("FR0000120271,TotalEnergies,3,44.05,EUR\n", encoding="utf-8")
    account = {"id": "account-1", "name": "Sample", "securities": []}
    listings = [
        {
            "symbol": "TTE-US",
            "name": "TotalEnergies",
            "currency": {"code": "USD"},
            "correlation_id": "us",
        },
        {
            "symbol": "TTE",
            "name": "TotalEnergies",
            "currency": {"code": "EUR"},
            "correlation_id": "eu",
        },
    ]
    http.side_effect = [
        response({"result": [account]}),
        response({"result": listings}),
        response({"result": {"id": "holding-1"}}),
    ]

    assert cli.main(["import", "stocks_csv", str(filename), "--add=account-1"]) == 0
    sent = http.call_args.kwargs
    assert sent["method"] == "POST"
    assert sent["url"] == f"{API_ROOT}/users/me/securities"
    assert json.loads(sent["data"])["correlation_id"] == "eu"


@pytest.mark.usefixtures("cli_session")
def test_crowdlending_import_changes_projects_by_account_and_name(
    tmp_path, http: Mock, response
) -> None:
    filename = tmp_path / "projects.csv"
    filename.write_text(
        "Sample,Existing,2023-12-25,12,8,100,98,EUR\n"
        "Sample,New,2023-12-25,12,8,100,100,EUR\n",
        encoding="utf-8",
    )
    existing = {
        "id": "keep",
        "account": {"name": "Sample"},
        "name": "Existing",
        "current_price": 100,
    }
    obsolete = {
        "id": "remove",
        "account": {"name": "Other"},
        "name": "Existing",
        "current_price": 100,
    }
    http.side_effect = [
        response({"result": [existing, obsolete]}),
        response({"result": {"id": "keep"}}),
        response({"result": [{"id": "account-1", "name": "Sample"}]}),
        response({"result": {"id": "new-project"}}),
        response(status=204),
    ]

    assert cli.main(["import", "crowdlending_csv", str(filename), "-f"]) == 0
    sent = [request.kwargs for request in http.call_args_list]
    assert [request["method"] for request in sent] == [
        "GET",
        "PUT",
        "GET",
        "POST",
        "DELETE",
    ]
    assert sent[1]["url"] == f"{API_ROOT}/users/me/crowdlendings/keep"
    assert json.loads(sent[1]["data"])["current_price"] == "98"
    assert json.loads(sent[3]["data"])["account"] == {"id": "account-1"}
    assert sent[4]["url"] == f"{API_ROOT}/users/me/crowdlendings/remove"


@pytest.mark.usefixtures("cli_session")
def test_crypto_update_and_delete_target_holding_id(http: Mock, response) -> None:
    holding = {
        "id": "holding-1",
        "crypto": {"code": "BTC"},
        "account": {"id": "account-1"},
    }
    http.side_effect = [
        response({"result": [holding]}),
        response({"result": holding}),
        response({"result": [holding]}),
        response(status=204),
    ]

    assert cli.main(["cryptos", "update", "BTC", "2", "100", "account-1"]) == 0
    assert cli.main(["cryptos", "delete", "BTC", "account-1"]) == 0
    sent = [request.kwargs for request in http.call_args_list]
    assert [request["method"] for request in sent] == ["GET", "PUT", "GET", "DELETE"]
    assert sent[1]["url"] == sent[3]["url"] == f"{API_ROOT}/users/me/cryptos/holding-1"
    assert json.loads(sent[1]["data"]) == {
        **holding,
        "quantity": "2",
        "buying_price": "100",
    }


@pytest.mark.parametrize(
    "command,method,payload",
    [
        ("add", "POST", {"result": {}}),
        ("update", "PUT", {"result": {}}),
        ("delete", "DELETE", None),
    ],
)
@pytest.mark.usefixtures("cli_session")
def test_generic_asset_writes(command, method, payload, http: Mock, response) -> None:
    args = ["generic_assets", command]
    if command != "add":
        args += ["asset-1"]
    if command != "delete":
        args += ["Example", "collectible", "2", "100", "120"]
    http.side_effect = [response(payload, status=200 if payload else 204)]

    assert cli.main(args) == 0
    sent = http.call_args.kwargs
    assert sent["method"] == method
    path = "/users/me/generic_assets"
    if command != "add":
        path += "/asset-1"
    assert sent["url"] == f"{API_ROOT}{path}"
    if command != "delete":
        body = {
            "name": "Example",
            "category": "collectible",
            "quantity": "2",
            "buying_price": "100",
            "current_price": "120",
        }
        if command == "update":
            body["id"] = "asset-1"
        assert json.loads(sent["data"]) == body


@pytest.mark.usefixtures("cli_session")
def test_empty_crowdlending_clean_import_makes_no_requests(
    tmp_path, http: Mock
) -> None:
    filename = tmp_path / "empty.csv"
    filename.touch()

    assert cli.main(["import", "crowdlending_csv", str(filename), "-f"]) == 0
    http.assert_not_called()


@pytest.mark.usefixtures("cli_session")
def test_add_crowdlending_creates_missing_account(http: Mock, response) -> None:
    http.side_effect = [
        response({"result": []}),
        response({"result": {"id": "account-1"}}),
        response({"result": {"id": "project-1"}}),
    ]
    args = [
        "crowdlendings",
        "add",
        "Example platform",
        "Example project",
        "8",
        "12",
        "1000",
        "950",
        "EUR",
        "2026-12-01",
    ]

    assert cli.main(args) == 0
    lookup, account, project = [request.kwargs for request in http.call_args_list]
    assert lookup == {
        "method": "GET",
        "url": f"{API_ROOT}/users/me/holdings_accounts",
        "params": {"manual_type": "crowdlending"},
    }
    assert account["method"] == project["method"] == "POST"
    assert account["url"] == f"{API_ROOT}/users/me/holdings_accounts"
    assert json.loads(account["data"]) == {
        "name": "Example platform",
        "currency": {"code": "EUR"},
        "manual_type": "crowdlending",
    }
    assert project["url"] == f"{API_ROOT}/users/me/crowdlendings"
    assert json.loads(project["data"]) == {
        "account": {"id": "account-1"},
        "name": "Example project",
        "annual_yield": "8",
        "month_duration": "12",
        "currency": {"code": "EUR"},
        "initial_investment": "1000",
        "current_price": "950",
        "start_date": "2026-12-01",
    }


@pytest.mark.parametrize("balance", [None, "0"])
@pytest.mark.usefixtures("cli_session")
def test_update_holdings_account_balance_is_optional(
    balance, http: Mock, response
) -> None:
    http.side_effect = [response({"result": {"id": "account-1"}})]
    args = ["holdings_accounts", "update", "account-1", "New name"]
    if balance is not None:
        args.append(balance)

    assert cli.main(args) == 0
    sent = http.call_args.kwargs
    assert sent["method"] == "PUT"
    assert sent["url"] == f"{API_ROOT}/users/me/holdings_accounts/account-1"
    expected = {"name": "New name"}
    if balance is not None:
        expected["balance"] = balance
    assert json.loads(sent["data"]) == expected


@pytest.mark.parametrize("dry_run", [True, False])
@pytest.mark.usefixtures("cli_session")
def test_stock_edit_adds_missing_holding(
    dry_run, tmp_path, http: Mock, response, caplog
) -> None:
    caplog.set_level("INFO")
    filename = tmp_path / "edit.csv"
    filename.write_text("FR0000120271,TotalEnergies,3,44.05,EUR\n", encoding="utf-8")
    account = {"id": "account-1", "name": "Sample", "securities": []}
    stock = {"symbol": "TTE", "name": "TotalEnergies", "correlation_id": "listing-1"}
    http.side_effect = [
        response({"result": [account]}),
        response({"result": [stock]}),
        response({"result": {"id": "holding-1"}}),
    ]
    args = ["import", "stocks_csv", str(filename), "--edit=account-1"]

    assert cli.main(args + (["-d"] if dry_run else [])) == 0
    methods = [request.kwargs["method"] for request in http.call_args_list]
    if dry_run:
        assert methods == ["GET", "GET"]
        assert "Add [TTE]" in caplog.text
    else:
        assert methods == ["GET", "GET", "POST"]
        sent = http.call_args.kwargs
        assert sent["url"] == f"{API_ROOT}/users/me/securities"
        assert json.loads(sent["data"]) == {
            "correlation_id": "listing-1",
            "holdings_account": {"id": "account-1"},
            "quantity": "3",
            "buying_price": "44.05",
        }


@pytest.mark.usefixtures("cli_session")
def test_cli_resolves_holdings_account_by_name(http: Mock, response, capsys) -> None:
    account = {"name": "Broker", "id": "account-1"}
    http.side_effect = [
        response({"result": [{"name": "Other", "id": "account-2"}, account]})
    ]

    assert cli.main(["holdings_accounts", "Broker"]) == 0
    http.assert_called_once_with(
        method="GET", url=f"{API_ROOT}/users/me/holdings_accounts", params={}
    )
    assert json.loads(capsys.readouterr().out) == account


@pytest.mark.usefixtures("cli_session")
def test_cli_can_list_holdings_without_a_type_filter(http: Mock, response) -> None:
    http.side_effect = [response({"result": []})]

    assert cli.main(["holdings_accounts"]) == 0
    http.assert_called_once_with(
        method="GET", url=f"{API_ROOT}/users/me/holdings_accounts", params={}
    )


@pytest.mark.parametrize(
    "source,export",
    [
        (
            "cryptocom",
            "Timestamp,Description,Currency,Amount,To Currency,To Amount,"
            "Native Currency,Native Amount,Native Amount USD,Transaction Kind\n"
            "2026-01-01,Bought,EUR,10,BTC,2,EUR,10,10,viban_purchase\n",
        ),
        (
            "nexo",
            "Transaction,Type,Input Currency,Input Amount,Output Currency,Output Amount,USD Equivalent,Details\n"
            "id,Exchange,EURX,-10,BTC,2,10,Purchase\n",
        ),
    ],
)
def test_cli_imports_provider_csv(
    source, export, tmp_path, cli_session, monkeypatch
) -> None:
    filename = tmp_path / "export.csv"
    filename.write_text(export, encoding="utf-8")
    add = Mock()
    monkeypatch.setattr(cli, "add_user_crypto_by_code", add)

    assert cli.main(["import", source, str(filename), "--add=account-1"]) == 0
    assert call(cli_session, "BTC", 2, 5, "account-1") in add.call_args_list


@pytest.mark.parametrize("source", ["crypto_csv", "stocks_csv"])
@pytest.mark.usefixtures("cli_session")
def test_import_without_destination_makes_no_portfolio_requests(
    source, http: Mock
) -> None:
    fixture = "cryptos.csv" if source == "crypto_csv" else "stocks.csv"

    assert cli.main(["import", source, str(DATA / fixture)]) == 0
    http.assert_not_called()


@pytest.mark.usefixtures("cli_session")
def test_delete_missing_crypto_does_not_send_delete(http: Mock, response) -> None:
    holding = {"crypto": {"code": "BTC"}, "account": {"id": "other"}}
    http.side_effect = [response({"result": [holding]})]

    assert cli.main(["cryptos", "delete", "BTC", "account-1"]) == 0
    http.assert_called_once_with(method="GET", url=f"{API_ROOT}/users/me/cryptos")


@pytest.mark.usefixtures("cli_session")
def test_clean_import_keeps_matching_crowdlending_with_unchanged_price(
    tmp_path, http: Mock, response
) -> None:
    filename = tmp_path / "projects.csv"
    filename.write_text(
        "Sample,Existing,2023-12-25,12,8,100,100.00,EUR\n", encoding="utf-8"
    )
    project = {
        "id": "keep",
        "account": {"name": "Sample"},
        "name": "Existing",
        "current_price": 100,
    }
    http.side_effect = [response({"result": [project]})]

    assert cli.main(["import", "crowdlending_csv", str(filename), "-f"]) == 0
    http.assert_called_once_with(method="GET", url=f"{API_ROOT}/users/me/crowdlendings")


@pytest.mark.usefixtures("cli_session")
def test_empty_crypto_import_does_not_create_account(tmp_path, http: Mock) -> None:
    filename = tmp_path / "empty.csv"
    filename.write_text("code,quantity,price\n", encoding="utf-8")

    assert cli.main(["import", "crypto_csv", str(filename), "--new=Empty"]) == 0
    http.assert_not_called()


@pytest.mark.usefixtures("cli_session")
def test_crowdlending_dry_run_reports_changed_price_without_writing(
    tmp_path, http: Mock, response, caplog
) -> None:
    filename = tmp_path / "projects.csv"
    filename.write_text(
        "Sample,Existing,2023-12-25,12,8,100,95,EUR\n", encoding="utf-8"
    )
    caplog.set_level("INFO")
    project = {
        "id": "keep",
        "account": {"name": "Sample"},
        "name": "Existing",
        "current_price": 100,
    }
    http.side_effect = [response({"result": [project]})]

    assert cli.main(["import", "crowdlending_csv", str(filename), "-d"]) == 0
    http.assert_called_once_with(method="GET", url=f"{API_ROOT}/users/me/crowdlendings")
    assert "Update Sample - Existing" in caplog.text


@pytest.mark.parametrize(
    "arguments",
    [
        ["real_estates", "search", "Paris"],
        ["holdings_accounts", "add", "unsupported", "Name"],
        ["precious_metals", "update", "asset-1", "3", "100"],
        ["crypto_currency", "delete", "BTC"],
        ["import", "unsupported", "export.csv"],
    ],
)
def test_cli_rejects_unsupported_commands_before_signin(arguments, monkeypatch) -> None:
    prepare_session = Mock()
    monkeypatch.setattr(cli, "prepare_session", prepare_session)

    with pytest.raises(SystemExit, match="Usage:"):
        cli.main(arguments)

    prepare_session.assert_not_called()


def test_console_script_runs_cli() -> None:
    from importlib.metadata import entry_points

    (script,) = entry_points(group="console_scripts", name="finary_uapi")
    assert script.load() is cli.main


@pytest.mark.parametrize(
    "args",
    [
        ["generic_assets", "delete", "object-1"],
        ["real_estates", "delete", "object-1"],
        ["precious_metals", "delete", "object-1"],
        ["securities", "delete", "object-1"],
        ["holdings_accounts", "delete", "object-1"],
        ["crowdlendings", "delete", "object-1"],
    ],
)
@pytest.mark.usefixtures("cli_session")
def test_successful_deletes_print_nothing(args, http: Mock, response, capsys) -> None:
    http.side_effect = [response(status=204)]

    assert cli.main(args) == 0
    assert capsys.readouterr().out == ""

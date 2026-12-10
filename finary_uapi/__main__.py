"""Command-line entry point for the Finary client."""

import json
import logging
import os
import sys
from getpass import getpass
from collections.abc import Callable
from typing import Any

from docopt import docopt

from ._types import Session
from .auth import prepare_session
from .crypto_chains import get_crypto_chains
from .errors import FinaryAPIError, FinaryError, SignInError
from .currencies import get_currencies
from .generic_asset_categories import get_generic_asset_categories
from .user_holdings_accounts import (
    add_checking_saving_account,
    add_holdings_account,
    get_holdings_accounts,
    delete_holdings_account,
    get_holdings_account_per_name_or_id,
    update_holdings_account,
)
from .importers.crowdlending_generic_csv import import_crowdlending_generic_csv
from .importers.cryptocom import import_cc_csv
from .importers.nexo import import_nexo_csv
from .importers.crypto_generic_csv import import_crypto_generic_csv
from .importers.stocks_generic_csv import import_stocks_generic_csv
from .institutions import get_institutions
from .user_portfolio import (
    get_portfolio_investments,
    get_portfolio_investments_dividends,
    get_portfolio_crowdlendings,
    get_portfolio_crowdlendings_distribution,
    get_portfolio_cryptos_distribution,
    get_portfolio_timeseries,
    get_portfolio_transactions,
)
from .precious_metals import get_precious_metals
from .user_generic_assets import (
    add_user_generic_asset,
    delete_user_generic_asset,
    get_user_generic_assets,
    update_user_generic_asset,
)
from .user_real_estates import (
    get_user_real_estates,
    add_user_real_estates_with_currency,
    update_user_real_estates,
    delete_user_real_estates,
)
from .user_scpis import get_user_scpis
from .scpis import get_scpis
from .securities import get_securities
from .signin import Credentials, load_credentials, signin
from .user_startups import get_user_startups
from .user_crowdlendings import (
    add_user_crowdlending_to_account,
    delete_user_crowdlending,
    add_imported_user_crowdlendings,
)
from .user_cryptos import (
    add_user_crypto_by_code,
    delete_user_crypto_by_code,
    get_user_cryptos,
    update_user_crypto_by_code,
)
from .user_fonds_euro import get_user_fonds_euro
from .user_me import (
    get_family_org_id,
    get_user_me,
    get_user_me_institution_connections,
    get_user_me_organizations,
)
from .user_organizations import (
    get_organization_cryptos,
    get_organization_fonds_euro,
    get_organization_holdings_accounts,
    get_organization_investments,
    get_organization_real_estates,
    get_organization_scpis,
    get_organization_securities,
)
from .user_precious_metals import (
    add_user_precious_metals_by_name,
    delete_user_precious_metals,
    get_user_precious_metals,
)
from .user_securities import (
    add_imported_securities_to_account,
    add_user_security_by_symbol,
    get_user_securities,
    delete_user_security,
)
from .watches import get_watches

USAGE = """
Finary command line
Usage:
    finary_uapi signin [MFA_CODE]
    finary_uapi me
    finary_uapi institution_connections
    finary_uapi organizations
    finary_uapi timeseries <period> <type>
    finary_uapi checking_accounts transactions [--page=<page>] [--perpage=<perpage>] [--account=<account_ids>] [--institution=<institution_ids>] [--query=<query>] [--start-date=<start_date>] [--end-date=<end_date>] [--marked=<marked>]
    finary_uapi fonds_euro [--org-id=<org_id>]
    finary_uapi startups
    finary_uapi investments [--org-id=<org_id>]
    finary_uapi investments dividends
    finary_uapi investments transactions [--page=<page>] [--perpage=<perpage>] [--account=<account_ids>] [--institution=<institution_ids>] [--query=<query>] [--start-date=<start_date>] [--end-date=<end_date>] [--marked=<marked>]
    finary_uapi crowdlendings
    finary_uapi crowdlendings distribution
    finary_uapi crowdlendings add <account_name> <name> <annual_yield> <month_duration> <initial_investment> <current_price> <currency_code> <start_date>
    finary_uapi crowdlendings delete <crowdlending_id>
    finary_uapi cryptos [--org-id=<org_id>]
    finary_uapi cryptos distribution
    finary_uapi cryptos add <code> <quantity> <price> <account_id>
    finary_uapi cryptos update <code> <quantity> <price> <account_id>
    finary_uapi cryptos delete <code> <account_id>
    finary_uapi precious_metals search QUERY
    finary_uapi precious_metals
    finary_uapi precious_metals add <name> <quantity> <price>
    finary_uapi precious_metals delete <commodity_id>
    finary_uapi holdings_accounts [crypto | stocks | crowdlending | <account_name>] [--org-id=<org_id>]
    finary_uapi holdings_accounts add (crypto | stocks | crowdlending) <account_name>
    finary_uapi holdings_accounts add (checking | saving) <account_name> <bank_name> <account_type> <balance>
    finary_uapi holdings_accounts delete <account_id>
    finary_uapi holdings_accounts update <account_id> <account_name> [<account_balance>]
    finary_uapi generic_asset_categories
    finary_uapi generic_assets
    finary_uapi generic_assets add <name> <category> <quantity> <buying_price> <current_price>
    finary_uapi generic_assets update <asset_id> <name> <category> <quantity> <buying_price> <current_price>
    finary_uapi generic_assets delete <asset_id>
    finary_uapi crypto_chains
    finary_uapi crypto_currency search QUERY
    finary_uapi fiat_currency search QUERY
    finary_uapi institutions search QUERY
    finary_uapi securities search QUERY
    finary_uapi securities [--org-id=<org_id>]
    finary_uapi securities add <code> <quantity> <price> <account_id>
    finary_uapi securities delete <security_id>
    finary_uapi credit_accounts transactions [--page=<page>] [--perpage=<perpage>] [--account=<account_ids>] [--institution=<institution_ids>] [--query=<query>] [--start-date=<start_date>] [--end-date=<end_date>] [--marked=<marked>]
    finary_uapi real_estates [--org-id=<org_id>]
    finary_uapi real_estates add rent <address> <user_estimated_value> <description> <surface> <buying_price> <building_type> <ownership_percentage> <monthly_charges> <monthly_rent> <yearly_taxes> <rental_period> <rental_type> [<currency_code>]
    finary_uapi real_estates add <category> <address> <user_estimated_value> <description> <surface> <buying_price> <building_type> <ownership_percentage> [<currency_code>]
    finary_uapi real_estates update rent <asset_id> <user_estimated_value> <description> <buying_price> <ownership_percentage> <monthly_rent>
    finary_uapi real_estates update <category> <asset_id> <user_estimated_value> <description> <buying_price> <ownership_percentage>
    finary_uapi real_estates delete <asset_id>
    finary_uapi scpis search QUERY
    finary_uapi scpis [--org-id=<org_id>]
    finary_uapi watches search QUERY
    finary_uapi import crowdlending_csv FILENAME [-d] [-f]
    finary_uapi import cryptocom FILENAME [(--new=NAME | --edit=account_id | --add=account_id)]
    finary_uapi import nexo FILENAME [(--new=NAME | --edit=account_id | --add=account_id)]
    finary_uapi import crypto_csv FILENAME [(--new=NAME | --edit=account_id | --add=account_id)]
    finary_uapi import stocks_csv FILENAME [(--new=NAME | --edit=account_id | --add=account_id)] [-d]
    finary_uapi import stocks_json FILENAME [(--new=NAME | --edit=account_id | --add=account_id)] [-d]


Options:
  --new=NAME                        Import into a named account (stocks may reuse an existing account)
  --edit=account_id                 Edit the line with new value if it exists, create it otherwise
  --add=account_id                  Submit each holding through the add endpoint for the account
  --page=<page>                     Page number, or -1 for all pages [default: 1].
  --perpage=<perpage>               Elements per page [default: 50].
  --account=<account_ids>           Account ids, comma separated if necessary
  --institution=<institution_ids>   Institutions (banks) ids, comma separated if necessary
  --query=<query>                   Full text search
  --start-date=<start_date>         Start date for transactions (format: YYYY-MM-DD)
  --end-date=<end_date>             End date for transactions (format: YYYY-MM-DD)
  --marked=<marked>                 Filter marked transactions (true or false)
  -d                                Preview a stocks or crowdlending import.
  -f                                Delete crowdlending projects missing from the import.
  --org-id=<org_id>                 Organisation ID (UUID or 'family' to auto-resolve); queries org-level endpoint instead of /users/me/


"""  # noqa


# Finary also answers 401 for resources the account cannot access, such as an
# unknown organization ID, so the hint must not assume an expired session.
SIGNIN_HINT = (
    "The session may have expired, or this account cannot access the resource. "
    "If the session expired, run `python -m finary_uapi signin`."
)
IMPORT_STOPPED = "The import stopped; changes made before this error were kept."


def main(argv: list[str] | None = None) -> int:
    """Parse and run a command, using process arguments by default.

    Returns 0 on success and 1 when Finary rejects the command, printing the
    reason to stderr.
    """
    logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO").upper())
    args = docopt(USAGE, argv=argv)
    try:
        return _run(args)
    except FinaryError as error:
        print(f"Error: {error}", file=sys.stderr)
        if isinstance(error, FinaryAPIError) and error.status_code == 401:
            print(SIGNIN_HINT, file=sys.stderr)
        if args["import"]:
            print(IMPORT_STOPPED, file=sys.stderr)
        return 1


Args = dict[str, Any]
Handler = Callable[[Session, Args, str | None], Any]


def _prompt(ask: Callable[[str], str], text: str) -> str:
    try:
        return ask(text)
    except (EOFError, KeyboardInterrupt):
        print(file=sys.stderr)  # End the unanswered prompt's line.
        raise SignInError("Sign-in cancelled.") from None


def _ask_credentials() -> Credentials:
    email = _prompt(input, "Finary email: ").strip()
    password = _prompt(getpass, "Finary password: ")
    if not email or not password:
        raise SignInError("An email and a password are required.")
    return {"email": email, "password": password}


def _ask_otp_code() -> str:
    return _prompt(getpass, "2FA code: ")


def _signin(mfa_code: str | None) -> int:
    credentials = None
    ask_otp_code = None
    if sys.stdin.isatty():
        # Ask in the terminal only for what is not already saved or given.
        if load_credentials() is None:
            credentials = _ask_credentials()
        if not mfa_code:
            ask_otp_code = _ask_otp_code
    response = signin(
        mfa_code or "", credentials=credentials, ask_otp_code=ask_otp_code
    )
    # The response holds session tokens, so print only its status.
    _print_result({"status": response["response"]["status"]})
    return 0


def _run(args: Args) -> int:
    if args["signin"]:
        return _signin(args["MFA_CODE"])

    session = prepare_session()
    org_id = args["--org-id"]
    if org_id == "family":
        org_id = get_family_org_id(session)
        if org_id is None:
            print(
                "Error: no family organisation found for this account",
                file=sys.stderr,
            )
            return 1
    # docopt sets exactly one top-level command word to True.
    command = next(name for name in COMMANDS if args[name])
    _print_result(COMMANDS[command](session, args, org_id))
    return 0


def _print_result(result: Any) -> None:
    if result:
        print(json.dumps(result, indent=4))


def _by_org(
    session: Session,
    org_id: str | None,
    user_read: Callable[[Session], Any],
    org_read: Callable[[Session, str], Any],
) -> Any:
    """Read the organization's view when `--org-id` is given, else the user's."""
    return org_read(session, org_id) if org_id else user_read(session)


def _transactions(session: Session, args: Args, portfolio_type: str) -> Any:
    return get_portfolio_transactions(
        session,
        portfolio_type,
        page=args["--page"],
        per_page=args["--perpage"],
        account_id=args["--account"],
        institution_id=args["--institution"],
        query=args["--query"],
        start_date=args["--start-date"],
        end_date=args["--end-date"],
        marked=args["--marked"],
    )


def _checking_accounts(session: Session, args: Args, org_id: str | None) -> Any:
    return _transactions(session, args, "checking_accounts")


def _credit_accounts(session: Session, args: Args, org_id: str | None) -> Any:
    return _transactions(session, args, "credit_accounts")


def _investments(session: Session, args: Args, org_id: str | None) -> Any:
    if args["transactions"]:
        return _transactions(session, args, "investments")
    if args["dividends"]:
        return get_portfolio_investments_dividends(session)
    return _by_org(
        session, org_id, get_portfolio_investments, get_organization_investments
    )


def _timeseries(session: Session, args: Args, org_id: str | None) -> Any:
    return get_portfolio_timeseries(session, args["<period>"], args["<type>"])


def _crowdlendings(session: Session, args: Args, org_id: str | None) -> Any:
    if args["add"]:
        return add_user_crowdlending_to_account(
            session,
            args["<account_name>"],
            args["<annual_yield>"],
            args["<currency_code>"],
            args["<current_price>"],
            args["<initial_investment>"],
            args["<month_duration>"],
            args["<name>"],
            args["<start_date>"],
        )
    if args["delete"]:
        delete_user_crowdlending(session, args["<crowdlending_id>"])
        return None
    if args["distribution"]:
        return get_portfolio_crowdlendings_distribution(session)
    return get_portfolio_crowdlendings(session)


def _cryptos(session: Session, args: Args, org_id: str | None) -> Any:
    if args["add"]:
        return add_user_crypto_by_code(
            session,
            args["<code>"],
            args["<quantity>"],
            args["<price>"],
            args["<account_id>"],
        )
    if args["update"]:
        return update_user_crypto_by_code(
            session,
            args["<code>"],
            args["<quantity>"],
            args["<price>"],
            args["<account_id>"],
        )
    if args["delete"]:
        return delete_user_crypto_by_code(session, args["<code>"], args["<account_id>"])
    if args["distribution"]:
        return get_portfolio_cryptos_distribution(session)
    return _by_org(session, org_id, get_user_cryptos, get_organization_cryptos)


def _precious_metals(session: Session, args: Args, org_id: str | None) -> Any:
    if args["search"]:
        return get_precious_metals(session, args["QUERY"])
    if args["add"]:
        return add_user_precious_metals_by_name(
            session, args["<name>"], args["<quantity>"], args["<price>"]
        )
    if args["delete"]:
        delete_user_precious_metals(session, args["<commodity_id>"])
        return None
    return get_user_precious_metals(session)


MANUAL_ACCOUNT_TYPES = ("stocks", "crypto", "crowdlending")


def _holdings_accounts(session: Session, args: Args, org_id: str | None) -> Any:
    manual_type = next((kind for kind in MANUAL_ACCOUNT_TYPES if args[kind]), "")
    if args["add"]:
        if manual_type:
            return add_holdings_account(session, args["<account_name>"], manual_type)
        return add_checking_saving_account(
            session,
            args["<account_name>"],
            args["<bank_name>"],
            args["<account_type>"],
            args["<balance>"],
        )
    if args["delete"]:
        return delete_holdings_account(session, args["<account_id>"])
    if args["update"]:
        return update_holdings_account(
            session,
            args["<account_id>"],
            args["<account_name>"],
            args["<account_balance>"],
        )
    if args["<account_name>"]:
        return get_holdings_account_per_name_or_id(session, args["<account_name>"])
    if org_id:
        return get_organization_holdings_accounts(session, org_id)
    return get_holdings_accounts(session, manual_type)


def _generic_assets(session: Session, args: Args, org_id: str | None) -> Any:
    if args["add"]:
        return add_user_generic_asset(
            session,
            args["<name>"],
            args["<category>"],
            args["<quantity>"],
            args["<buying_price>"],
            args["<current_price>"],
        )
    if args["update"]:
        return update_user_generic_asset(
            session,
            args["<asset_id>"],
            args["<name>"],
            args["<category>"],
            args["<quantity>"],
            args["<buying_price>"],
            args["<current_price>"],
        )
    if args["delete"]:
        delete_user_generic_asset(session, args["<asset_id>"])
        return None
    return get_user_generic_assets(session)


def _securities(session: Session, args: Args, org_id: str | None) -> Any:
    if args["search"]:
        return get_securities(session, args["QUERY"])
    if args["add"]:
        return add_user_security_by_symbol(
            session,
            args["<code>"],
            args["<account_id>"],
            args["<quantity>"],
            args["<price>"],
        )
    if args["delete"]:
        delete_user_security(session, args["<security_id>"])
        return None
    return _by_org(session, org_id, get_user_securities, get_organization_securities)


def _real_estates(session: Session, args: Args, org_id: str | None) -> Any:
    category = "rent" if args["rent"] else args["<category>"]
    # Rental terms exist only in the rent forms; other categories keep the
    # library defaults instead of passing docopt's None.
    rent_fields = [
        "<monthly_charges>",
        "<monthly_rent>",
        "<yearly_taxes>",
        "<rental_period>",
        "<rental_type>",
    ]
    if args["add"]:
        rental_terms = [args[field] for field in rent_fields] if args["rent"] else []
        return add_user_real_estates_with_currency(
            session,
            category,
            args["<address>"],
            args["<currency_code>"] or "",
            args["<user_estimated_value>"],
            args["<description>"],
            args["<surface>"],
            args["<buying_price>"],
            args["<building_type>"],
            args["<ownership_percentage>"],
            *rental_terms,
        )
    if args["update"]:
        rent = [args["<monthly_rent>"]] if args["rent"] else []
        return update_user_real_estates(
            session,
            category,
            args["<asset_id>"],
            args["<user_estimated_value>"],
            args["<description>"],
            args["<buying_price>"],
            args["<ownership_percentage>"],
            *rent,
        )
    if args["delete"]:
        delete_user_real_estates(session, args["<asset_id>"])
        return None
    return _by_org(
        session, org_id, get_user_real_estates, get_organization_real_estates
    )


def _scpis(session: Session, args: Args, org_id: str | None) -> Any:
    if args["search"]:
        return get_scpis(session, args["QUERY"])
    return _by_org(session, org_id, get_user_scpis, get_organization_scpis)


def _fonds_euro(session: Session, args: Args, org_id: str | None) -> Any:
    return _by_org(session, org_id, get_user_fonds_euro, get_organization_fonds_euro)


def _import(session: Session, args: Args, org_id: str | None) -> None:
    filename = args["FILENAME"]
    if args["crowdlending_csv"]:
        projects = import_crowdlending_generic_csv(filename)
        if projects:
            add_imported_user_crowdlendings(
                session, projects, dry_run=args["-d"], clean=args["-f"]
            )
    elif args["stocks_csv"] or args["stocks_json"]:
        _import_stocks(session, args, filename)
    else:
        _import_cryptos(session, args, filename)


def _import_stocks(session: Session, args: Args, filename: str) -> None:
    if args["stocks_csv"]:
        securities = import_stocks_generic_csv(filename)
    else:
        with open(filename, encoding="utf-8-sig") as input_file:
            securities = json.load(input_file)
    account = args["--new"] or args["--edit"] or args["--add"]
    if securities and account:
        add_imported_securities_to_account(
            session,
            account,
            securities,
            edit=bool(args["--edit"]),
            dry_run=args["-d"],
        )


def _import_cryptos(session: Session, args: Args, filename: str) -> None:
    if args["cryptocom"]:
        holdings = import_cc_csv(filename)
    elif args["nexo"]:
        holdings = import_nexo_csv(filename)
    else:
        holdings = import_crypto_generic_csv(filename)
    if not holdings:
        return
    account_id = args["--edit"] or args["--add"]
    if args["--new"]:
        account = add_holdings_account(session, args["--new"], "crypto")
        account_id = account["result"]["id"]
    if not account_id:
        return
    write_crypto = (
        update_user_crypto_by_code if args["--edit"] else add_user_crypto_by_code
    )
    for code, line in holdings.items():
        write_crypto(session, code, line["quantity"], line["price"], account_id)


def _simple(read: Callable[[Session], Any]) -> Handler:
    return lambda session, args, org_id: read(session)


def _search(read: Callable[[Session, str], Any]) -> Handler:
    return lambda session, args, org_id: read(session, args["QUERY"])


COMMANDS: dict[str, Handler] = {
    "me": _simple(get_user_me),
    "institution_connections": _simple(get_user_me_institution_connections),
    "organizations": _simple(get_user_me_organizations),
    "timeseries": _timeseries,
    "checking_accounts": _checking_accounts,
    "credit_accounts": _credit_accounts,
    "fonds_euro": _fonds_euro,
    "startups": _simple(get_user_startups),
    "investments": _investments,
    "crowdlendings": _crowdlendings,
    "cryptos": _cryptos,
    "precious_metals": _precious_metals,
    "holdings_accounts": _holdings_accounts,
    "generic_asset_categories": _simple(get_generic_asset_categories),
    "generic_assets": _generic_assets,
    "crypto_chains": _simple(get_crypto_chains),
    "crypto_currency": _search(lambda s, q: get_currencies(s, "crypto", q)),
    "fiat_currency": _search(lambda s, q: get_currencies(s, "fiat", q)),
    "institutions": _search(get_institutions),
    "securities": _securities,
    "real_estates": _real_estates,
    "scpis": _scpis,
    "watches": _search(get_watches),
    "import": _import,
}


if __name__ == "__main__":
    sys.exit(main())

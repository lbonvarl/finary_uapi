"""Command-line entry point for the Finary client."""

import json
import logging
import os
import sys
from typing import Any

from docopt import docopt

from .auth import prepare_session
from .crypto_chains import get_crypto_chains
from .errors import FinaryAPIError, FinaryError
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
    get_portfolio_checking_accounts_transactions,
    get_portfolio_investments_transactions,
    get_portfolio_crowdlendings,
    get_portfolio_crowdlendings_distribution,
    get_portfolio_cryptos_distribution,
    get_portfolio_credit_accounts_transactions,
    get_portfolio_timeseries,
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
from .signin import signin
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


def _run(args: dict[str, Any]) -> int:
    result: Any = ""
    if args["signin"]:
        # The response holds session tokens, so print only its status.
        response = signin(args["MFA_CODE"])
        result = {"status": response["response"]["status"]}
    else:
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
        if args["me"]:
            result = get_user_me(session)
        elif args["institution_connections"]:
            result = get_user_me_institution_connections(session)
        elif args["organizations"]:
            result = get_user_me_organizations(session)
        elif args["transactions"]:
            transaction_handlers = {
                "checking_accounts": get_portfolio_checking_accounts_transactions,
                "credit_accounts": get_portfolio_credit_accounts_transactions,
                "investments": get_portfolio_investments_transactions,
            }
            handler = next(
                fn for command, fn in transaction_handlers.items() if args[command]
            )
            result = handler(
                session,
                page=args["--page"],
                per_page=args["--perpage"],
                account_id=args["--account"],
                institution_id=args["--institution"],
                query=args["--query"],
                start_date=args["--start-date"],
                end_date=args["--end-date"],
                marked=args["--marked"],
            )
        elif args["fonds_euro"]:
            if org_id:
                result = get_organization_fonds_euro(session, org_id)
            else:
                result = get_user_fonds_euro(session)
        elif args["startups"]:
            result = get_user_startups(session)
        elif args["search"]:
            if args["crypto_currency"]:
                result = get_currencies(session, "crypto", args["QUERY"])
            elif args["fiat_currency"]:
                result = get_currencies(session, "fiat", args["QUERY"])
            elif args["institutions"]:
                result = get_institutions(session, args["QUERY"])
            elif args["precious_metals"]:
                result = get_precious_metals(session, args["QUERY"])
            elif args["scpis"]:
                result = get_scpis(session, args["QUERY"])
            elif args["securities"]:
                result = get_securities(session, args["QUERY"])
            else:
                result = get_watches(session, args["QUERY"])
        elif args["add"]:
            if args["crowdlendings"]:
                result = add_user_crowdlending_to_account(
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
            elif args["cryptos"]:
                result = add_user_crypto_by_code(
                    session,
                    args["<code>"],
                    args["<quantity>"],
                    args["<price>"],
                    args["<account_id>"],
                )
            elif args["generic_assets"]:
                result = add_user_generic_asset(
                    session,
                    args["<name>"],
                    args["<category>"],
                    args["<quantity>"],
                    args["<buying_price>"],
                    args["<current_price>"],
                )
            elif args["real_estates"]:
                result = add_user_real_estates_with_currency(
                    session,
                    "rent" if args["rent"] else args["<category>"],
                    args["<address>"],
                    args["<currency_code>"],
                    args["<user_estimated_value>"],
                    args["<description>"],
                    args["<surface>"],
                    args["<buying_price>"],
                    args["<building_type>"],
                    args["<ownership_percentage>"],
                    args["<monthly_charges>"],
                    args["<monthly_rent>"],
                    args["<yearly_taxes>"],
                    args["<rental_period>"],
                    args["<rental_type>"],
                )
            elif args["precious_metals"]:
                result = add_user_precious_metals_by_name(
                    session, args["<name>"], args["<quantity>"], args["<price>"]
                )
            elif args["holdings_accounts"]:
                if args["stocks"] or args["crypto"] or args["crowdlending"]:
                    account_type = next(
                        kind
                        for kind in ("stocks", "crypto", "crowdlending")
                        if args[kind]
                    )
                    result = add_holdings_account(
                        session, args["<account_name>"], account_type
                    )
                else:
                    result = add_checking_saving_account(
                        session,
                        args["<account_name>"],
                        args["<bank_name>"],
                        args["<account_type>"],
                        args["<balance>"],
                    )
            else:
                result = add_user_security_by_symbol(
                    session,
                    args["<code>"],
                    args["<account_id>"],
                    args["<quantity>"],
                    args["<price>"],
                )
        elif args["update"]:
            if args["cryptos"]:
                result = update_user_crypto_by_code(
                    session,
                    args["<code>"],
                    args["<quantity>"],
                    args["<price>"],
                    args["<account_id>"],
                )
            elif args["generic_assets"]:
                result = update_user_generic_asset(
                    session,
                    args["<asset_id>"],
                    args["<name>"],
                    args["<category>"],
                    args["<quantity>"],
                    args["<buying_price>"],
                    args["<current_price>"],
                )
            elif args["real_estates"]:
                result = update_user_real_estates(
                    session,
                    "rent" if args["rent"] else args["<category>"],
                    args["<asset_id>"],
                    args["<user_estimated_value>"],
                    args["<description>"],
                    args["<buying_price>"],
                    args["<ownership_percentage>"],
                    args["<monthly_rent>"],
                )
            else:
                result = update_holdings_account(
                    session,
                    args["<account_id>"],
                    args["<account_name>"],
                    args["<account_balance>"],
                )
        elif args["delete"]:
            if args["crowdlendings"]:
                result = delete_user_crowdlending(session, args["<crowdlending_id>"])
            elif args["cryptos"]:
                result = delete_user_crypto_by_code(
                    session,
                    args["<code>"],
                    args["<account_id>"],
                )
            elif args["generic_assets"]:
                delete_user_generic_asset(session, args["<asset_id>"])
            elif args["real_estates"]:
                delete_user_real_estates(session, args["<asset_id>"])
            elif args["holdings_accounts"]:
                result = delete_holdings_account(session, args["<account_id>"])
            elif args["precious_metals"]:
                delete_user_precious_metals(session, args["<commodity_id>"])
            else:
                delete_user_security(session, args["<security_id>"])
        elif args["crowdlendings"]:
            if args["distribution"]:
                result = get_portfolio_crowdlendings_distribution(session)
            else:
                result = get_portfolio_crowdlendings(session)
        elif args["crypto_chains"]:
            result = get_crypto_chains(session)
        elif args["cryptos"]:
            if args["distribution"]:
                result = get_portfolio_cryptos_distribution(session)
            elif org_id:
                result = get_organization_cryptos(session, org_id)
            else:
                result = get_user_cryptos(session)
        elif args["investments"]:
            if args["dividends"]:
                result = get_portfolio_investments_dividends(session)
            elif org_id:
                result = get_organization_investments(session, org_id)
            else:
                result = get_portfolio_investments(session)
        elif args["timeseries"]:
            result = get_portfolio_timeseries(session, args["<period>"], args["<type>"])
        elif args["holdings_accounts"]:
            if args["<account_name>"]:
                result = get_holdings_account_per_name_or_id(
                    session, args["<account_name>"]
                )
            elif org_id:
                result = get_organization_holdings_accounts(session, org_id)
            else:
                holdings_account_types = ["crypto", "stocks", "crowdlending"]
                hats = [i for i in holdings_account_types if args[i]]
                holdings_account_type = hats[0] if hats else ""
                result = get_holdings_accounts(session, holdings_account_type)
        elif args["generic_asset_categories"]:
            result = get_generic_asset_categories(session)
        elif args["generic_assets"]:
            result = get_user_generic_assets(session)
        elif args["precious_metals"]:
            result = get_user_precious_metals(session)
        elif args["securities"]:
            if org_id:
                result = get_organization_securities(session, org_id)
            else:
                result = get_user_securities(session)
        elif args["real_estates"]:
            if org_id:
                result = get_organization_real_estates(session, org_id)
            else:
                result = get_user_real_estates(session)
        elif args["scpis"]:
            if org_id:
                result = get_organization_scpis(session, org_id)
            else:
                result = get_user_scpis(session)
        else:
            # The remaining usage patterns are imports.
            filename = args["FILENAME"]
            if args["crowdlending_csv"]:
                projects = import_crowdlending_generic_csv(filename)
                if projects:
                    add_imported_user_crowdlendings(
                        session, projects, dry_run=args["-d"], clean=args["-f"]
                    )
            elif args["stocks_csv"] or args["stocks_json"]:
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
            else:
                if args["cryptocom"]:
                    holdings = import_cc_csv(filename)
                elif args["nexo"]:
                    holdings = import_nexo_csv(filename)
                else:
                    holdings = import_crypto_generic_csv(filename)
                if holdings:
                    account_id = args["--edit"] or args["--add"]
                    if args["--new"]:
                        account = add_holdings_account(session, args["--new"], "crypto")
                        account_id = account["result"]["id"]
                    if account_id:
                        write_crypto = (
                            update_user_crypto_by_code
                            if args["--edit"]
                            else add_user_crypto_by_code
                        )
                        for code, line in holdings.items():
                            write_crypto(
                                session,
                                code,
                                line["quantity"],
                                line["price"],
                                account_id,
                            )
    if result:
        print(json.dumps(result, indent=4))

    return 0


if __name__ == "__main__":
    sys.exit(main())

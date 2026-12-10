# Finary unofficial API wrapper

A Python client and command line tool for viewing and updating a Finary portfolio.
This fork of [lasconic/finary_uapi](https://github.com/lasconic/finary_uapi) uses
the unofficial API used by the Finary app and authenticates with a saved session.
Finary's [public API](https://public-api.finary.com/docs) has its own endpoints
and uses API keys.

## Install

The [fork's GitHub releases](https://github.com/lbonvarl/finary_uapi/releases)
provide wheels and source archives for the package. The test matrix covers
CPython 3.10 through 3.15.

```sh
python -m pip install "https://github.com/lbonvarl/finary_uapi/releases/download/v0.3.0/finary_uapi-0.3.0-py3-none-any.whl"
python -m finary_uapi --help
```

The package also installs a `finary_uapi` command, so `finary_uapi --help` works
when the environment's scripts directory is on your `PATH`. The examples below
use `python -m finary_uapi`, which works in either case.

For a local checkout, follow the [contributing guide](CONTRIBUTING.md).

## Sign in

Use a private working directory for the session files. On macOS and Linux, for
example, you can use the following directory.

```sh
umask 077
mkdir -p ~/.config/finary_uapi
cd ~/.config/finary_uapi
```

In that directory, run `signin`. In a terminal, it asks for your Finary email
and password and, if your account uses two-factor authentication, the current
authenticator code. The password and code are not shown or saved.

```sh
python -m finary_uapi signin
python -m finary_uapi me
```

For scripts, set both `FINARY_EMAIL` and `FINARY_PASSWORD`, or create
`credentials.json` from the [template](credentials.json.tpl). `signin` then
asks only for a missing authenticator code, or takes it as its argument:
`python -m finary_uapi signin 123456`. The variables take precedence over the
file.

Sign-in creates `jwt.json` and `localCookiesMozilla.txt`. Run subsequent
commands from the same directory so the client can load the cookies and refresh
the token. If the session expires, sign in again.

Sign-in prints only its status and saves the session files so that only your
user can read them. If you use `credentials.json`, keep it private or delete it
after signing in. `LOG_LEVEL=DEBUG` can include portfolio data.

## Read your portfolio

```sh
python -m finary_uapi investments
python -m finary_uapi holdings_accounts stocks
python -m finary_uapi investments --org-id=family
python -m finary_uapi checking_accounts transactions --page=-1 --start-date=2026-01-01 --marked=false
python -m finary_uapi timeseries all gross
```

Run `python -m finary_uapi --help` for the full command list. `--org-id` accepts
an organization ID from the `organizations` command, or `family` to resolve the
family organization automatically. Transaction commands return one page by default.
Use `--page=-1` to fetch every page with the same filters. If any page fails, the
command reports the error instead of printing a partial list.

On success, commands print any result as JSON on stdout and exit with status 0.
When Finary rejects a request or the session files are missing, the command
prints the reason on stderr and exits with status 1. An HTTP 401 means the
session has expired or the account cannot access that resource, such as an
unknown organization ID. A token refresh warning before it means you need to
sign in again. A failed import stops at the first rejected
write and keeps the changes made before it.

Python callers use the same session directory and pass a session to the endpoint
function. The function returns the API's JSON response and raises
`FinaryAPIError` when a request fails. All client errors derive from
`FinaryError`, a `RuntimeError` subclass.

```python
from finary_uapi.auth import prepare_session
from finary_uapi.errors import FinaryAPIError
from finary_uapi.user_portfolio import get_portfolio_investments

with prepare_session() as session:
    try:
        investments = get_portfolio_investments(session)
    except FinaryAPIError as error:
        print(error.status_code, error.payload)
```

## Change your portfolio

Write commands change your Finary data immediately. Use an account or object ID
from the matching read command, such as `holdings_accounts` or `generic_assets`.

```sh
python -m finary_uapi holdings_accounts add stocks "My broker"
python -m finary_uapi holdings_accounts add checking "Daily account" "BNP Paribas" "Compte courant" 1000
python -m finary_uapi holdings_accounts update ACCOUNT_ID "Renamed account" 1200
python -m finary_uapi cryptos add BTC 0.5 30000 ACCOUNT_ID
python -m finary_uapi securities add FR0000120271 10 55.2 ACCOUNT_ID
python -m finary_uapi crowdlendings add "My platform" "Project A" 8.5 24 1000 1000 EUR 2026-01-15
python -m finary_uapi generic_assets add "Painting" art 1 2000 2500
python -m finary_uapi precious_metals add "Napoléon 20 Francs" 2 400
python -m finary_uapi real_estates add live_primary "10 rue de Rivoli, Paris" 500000 "Flat" 60 450000 apartment 100
python -m finary_uapi real_estates add rent "1 place Bellecour, Lyon" 250000 "Studio" 25 200000 apartment 100 100 900 800 annual lmnp EUR
python -m finary_uapi cryptos delete BTC ACCOUNT_ID
```

| Command | Notes |
| --- | --- |
| `holdings_accounts add` | Manual `stocks`, `crypto` and `crowdlending` accounts take a name. `checking` and `saving` accounts also take the bank name, which uses the first institution search match, the account type's display name and the balance. |
| `cryptos`, `securities` | Quantities are units and prices are unit buying prices. The code uses the first search match: a crypto code such as `BTC`, or a security symbol or ISIN. `cryptos update` adds the holding when the account has none. |
| `crowdlendings add` | Arguments are the account name, project name, annual yield in percent, duration in months, initial investment, current value, currency code and start date (`YYYY-MM-DD`). A missing account is created. |
| `generic_assets` | The category must be one of the names listed by `generic_asset_categories`. |
| `precious_metals add` | The name uses the first match from `precious_metals search`. |
| `real_estates add` | The category is `live_primary`, `live_secondary`, `other` or `rent`. The building type is `house`, `building`, `apartment`, `land`, `commercial`, `parking_box` or `other`. Ownership is a percentage, so `100` means full ownership. Values, prices, surface, charges and taxes are whole numbers. The address uses the first place search match. |
| `real_estates add rent` | After ownership, give monthly charges, monthly rent, yearly taxes, the rental period (`annual` or `seasonal`) and the rental type (`nue`, `lmnp` or `sci`). |
| Real estate currency | The optional last argument is the property's currency: `EUR`, `USD`, `SGD`, `CHF`, `GBP` or `CAD`. Finary records new properties in your display currency, so the command switches it for the request and then restores it. |

Delete commands print nothing when they succeed.

## Import holdings

The generic importers read UTF-8 comma-separated files. Headers are optional.
Use the column order and header spelling shown in the samples.

| Format | Sample or source |
| --- | --- |
| `crypto_csv` | [Crypto CSV](tests/data/cryptos.csv). Use one unit price per row. Rows with the same code are combined using a quantity-weighted price. |
| `stocks_csv` | [Stocks CSV](tests/data/stocks.csv). The last column is the currency code. |
| `stocks_json` | [Stocks JSON](tests/data/stocks.json). Supply an array of objects with the same fields as the CSV. |
| `crowdlending_csv` | [Crowdlending CSV](tests/data/crowdlendings.csv). Use `YYYY-MM-DD` dates and match existing projects by account and project name. |
| `cryptocom`, `nexo` | Use the corresponding provider's transaction export. |

```sh
python -m finary_uapi import stocks_csv stocks.csv --edit=ACCOUNT_ID -d
python -m finary_uapi import crypto_csv cryptos.csv --new="My crypto account"
python -m finary_uapi import crowdlending_csv crowdlendings.csv -d
```

- `--new=NAME` targets a named account. Crypto imports create it. Stocks imports
  reuse a matching account when one exists.
- `--edit=ACCOUNT_ID` updates matching holdings and adds missing ones. A stock
  import skips positions whose quantity and buying price already match.
- `--add=ACCOUNT_ID` submits rows through the add endpoint. Re-running an add
  import can change positions again.
- Stock imports look up the supplied account name or ID and create a stocks
  account when there is no match. Use an account ID from `holdings_accounts stocks`
  when targeting an existing account.
- `-d` previews stocks and crowdlending imports without changing portfolio data.
  It still authenticates and reads from Finary.
- `-f` deletes existing crowdlending projects missing from the input, including
  projects in accounts absent from the file. Pair it with `-d` to preview deletions.

## Development and API verification

Run the offline suite with `poetry run python -m pytest`. It measures line and
branch coverage, including the CLI and importer subprocesses. For coding and
live-test guidance, see [AGENTS.md](AGENTS.md) and the
[contributing guide](CONTRIBUTING.md). The [changelog](CHANGELOG.md)
records the live checks performed for each release.

## Contributors ✨

<!-- ALL-CONTRIBUTORS-BADGE:START - Do not remove or modify this section -->
[![All Contributors](https://img.shields.io/badge/all_contributors-6-orange.svg?style=flat-square)](#contributors-)
<!-- ALL-CONTRIBUTORS-BADGE:END -->

Thanks go to these people ([emoji key](https://allcontributors.org/docs/en/emoji-key)):

<!-- ALL-CONTRIBUTORS-LIST:START - Do not remove or modify this section -->
<!-- prettier-ignore-start -->
<!-- markdownlint-disable -->
<table>
  <tbody>
    <tr>
      <td align="center" valign="top" width="16.66%"><a href="http://lasconic.com"><img src="https://avatars.githubusercontent.com/u/234271?v=4?s=100" width="100px;" alt="Nicolas Froment"/><br /><sub><b>Nicolas Froment</b></sub></a><br /><a href="#projectManagement-lasconic" title="Project Management">📆</a> <a href="#promotion-lasconic" title="Promotion">📣</a> <a href="https://github.com/lasconic/finary_uapi/commits?author=lasconic" title="Code">💻</a> <a href="https://github.com/lasconic/finary_uapi/issues?q=author%3Alasconic" title="Bug reports">🐛</a> <a href="#ideas-lasconic" title="Ideas, Planning, & Feedback">🤔</a> <a href="https://github.com/lasconic/finary_uapi/commits?author=lasconic" title="Documentation">📖</a></td>
      <td align="center" valign="top" width="16.66%"><a href="http://varal7.fr"><img src="https://avatars.githubusercontent.com/u/8019486?v=4?s=100" width="100px;" alt="Victor Quach"/><br /><sub><b>Victor Quach</b></sub></a><br /><a href="https://github.com/lasconic/finary_uapi/commits?author=Varal7" title="Code">💻</a></td>
      <td align="center" valign="top" width="16.66%"><a href="https://github.com/nmathey"><img src="https://avatars.githubusercontent.com/u/20896232?v=4?s=100" width="100px;" alt="NickFR"/><br /><sub><b>NickFR</b></sub></a><br /><a href="https://github.com/lasconic/finary_uapi/commits?author=nmathey" title="Code">💻</a></td>
      <td align="center" valign="top" width="16.66%"><a href="https://github.com/clemlesne"><img src="https://avatars.githubusercontent.com/u/10001945?v=4?s=100" width="100px;" alt="Clémence Lesné"/><br /><sub><b>Clémence Lesné</b></sub></a><br /><a href="https://github.com/lasconic/finary_uapi/commits?author=clemlesne" title="Code">💻</a></td>
      <td align="center" valign="top" width="16.66%"><a href="https://github.com/OxyFlax"><img src="https://avatars.githubusercontent.com/u/14943003?v=4?s=100" width="100px;" alt="OxyFlax"/><br /><sub><b>OxyFlax</b></sub></a><br /><a href="https://github.com/lasconic/finary_uapi/commits?author=OxyFlax" title="Code">💻</a></td>
      <td align="center" valign="top" width="16.66%"><a href="https://github.com/patjlm"><img src="https://avatars.githubusercontent.com/u/9153866?v=4?s=100" width="100px;" alt="Patrick Martin"/><br /><sub><b>Patrick Martin</b></sub></a><br /><a href="https://github.com/lasconic/finary_uapi/commits?author=patjlm" title="Code">💻</a></td>
    </tr>
  </tbody>
</table>

<!-- markdownlint-restore -->
<!-- prettier-ignore-end -->

<!-- ALL-CONTRIBUTORS-LIST:END -->


This project follows the [all-contributors](https://github.com/all-contributors/all-contributors) specification. Contributions of any kind welcome!

# Working on Finary UAPI

This fork contains a Python client for Finary's unofficial API and the
`python -m finary_uapi` CLI. The command grammar and dispatch are in
`finary_uapi/__main__.py`. Endpoint wrappers live under `finary_uapi/` and
CSV parsers under `finary_uapi/importers/`. Keep the CLI grammar, parser
behavior, and README examples in sync when changing a command.

## Development checks

Use Poetry 2.5.3 with the lockfile. CI runs on CPython 3.10 through 3.15, so
keep production code and tests compatible with Python 3.10 syntax.

```sh
poetry install
poetry run ./check.sh
poetry run python -m pytest
```

`check.sh` runs Black, Flake8, and mypy. Tests use synthetic data and replace
`curl_cffi` requests at the session boundary. Assert the method, path, and
relevant request data for new endpoint tests. Use `tests/data/` for reusable
synthetic fixtures. The 95% combined line and branch coverage gate includes
CLI and importer subprocesses. To verify an exact 100% run, add
`--cov-fail-under=100` to pytest.

## Live verification

Use the offline tests for routine development. For an authorized live check,
copy only the saved JWT and cookie files into a private temporary directory.
Run the client from that directory to keep token refreshes isolated from the
original session. Report statuses and contract checks. Keep session tokens,
credentials, and live response bodies out of logs, fixtures, and release notes.

Follow the requested scope for live operations. If the scope allows only
dummy-account creation, create a clearly named empty manual account, confirm
it by reading the account list, and report its name. Recheck the account list
before retrying a create that timed out.

## Releases

Read [CONTRIBUTING.md](finary_uapi/CONTRIBUTING.md) for the release checklist.
Keep `pyproject.toml`, `finary_uapi/__init__.py`, the README install example,
and `CHANGELOG.md` in sync when the package version changes. The fork's
publication target is [GitHub Releases](https://github.com/lbonvarl/finary_uapi/releases).

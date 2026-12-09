# Changelog

## 0.3.0

### Compatibility and tooling

- Added CI coverage for CPython 3.10 through 3.15. Updated `curl-cffi` and
  switched to `docopt-ng`. CLI help also runs when Python strips docstrings
  with `-OO`.
- Updated package metadata and standardized the offline test setup. The suite
  checks HTTP request contracts with synthetic fixtures and measures line and
  branch coverage, including CLI subprocesses.

### API and CLI fixes

- All-page transaction reads accept both the Python integer and CLI string
  forms of `-1`. Terminal pages stop pagination, and API errors on later pages
  are returned to the caller.
- Fixed manual crowdlending account creation through the CLI. Empty HTTP 204
  responses work for holdings account and crypto deletions. Missing
  institutions return an empty result.
- Address lookup now uses encoded query parameters. Real-estate updates retain
  fractional rent amounts, and temporary display currency changes are restored
  if property creation fails.
- Popular precious metal, watch, and SCPI helpers return their API results.

### Import fixes

- Generic CSV imports handle UTF-8 BOMs, optional sample headers, blank rows,
  and quoted fields. Stock imports read the currency column and skip unchanged
  positions during edits. Stock previews can describe a missing account
  without creating it.
- Generic crypto imports use quantity-weighted unit prices. Crypto.com
  exchanges transfer the cost basis for the units sold. Crypto.com and Nexo
  readers handle quoted CSV fields and send diagnostics to logging so their
  standalone command output remains JSON.

### Verification

- 247 offline tests passed on CPython 3.10 through 3.15 with 100% measured
  line and branch coverage. Black, Flake8, and mypy passed.
- A December 2026 live check of the unofficial API passed 50 read cases after
  retry, including date-filtered transactions and family organization reads.
  The live write check created and read back one empty manual stocks account.
  Other write paths were exercised with synthetic fixtures.

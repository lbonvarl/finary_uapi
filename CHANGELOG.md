# Changelog

## 0.4.0

### Features

- In a terminal, `signin` asks for the Finary email and password when neither
  `FINARY_EMAIL` and `FINARY_PASSWORD` nor `credentials.json` provide them, and
  for the authenticator code when Finary requires one and none was passed. The
  password and code are read without echo. `signin()` accepts `credentials`
  and an `ask_otp_code` callback, and `load_credentials()` returns the saved
  login.

### Breaking changes

- Endpoint functions raise `finary_uapi.errors.FinaryAPIError` when Finary
  returns an HTTP error or a body that is not JSON. They previously returned
  `{}`, `{"result": []}` or the error body. The error carries `status_code`,
  `method`, `url` and the parsed `payload`. All client errors derive from
  `FinaryError`, which subclasses `RuntimeError`.
- All-page transaction reads (`page=-1`) raise instead of returning the error
  body of the failing page.
- `signin` raises `SignInError` when sign-in is rejected or does not complete,
  instead of returning Clerk's response.
- `python -m finary_uapi signin` prints `{"status": "complete"}` instead of
  the full response, which contained session tokens.

### Fixes

- The CLI prints errors on stderr and exits with status 1, including failed
  deletes, failed import writes and missing session files. An HTTP 401 adds a
  hint that the session may have expired.
- Sign-in and token refresh save `jwt.json` and the cookie file with mode
  `0600`, tightening existing files. A failed token refresh logs a warning.
- `update_user_crypto` no longer modifies the holding passed to it.
- The session token refresh presents the same browser fingerprint as sign-in.
- `crowdlendings delete` prints nothing on success, like the other deletes.
- `signin` without credentials raises `SignInError` naming the options,
  instead of an uncaught `FileNotFoundError` for `credentials.json`.

### Packaging

- Replaced `fuzzywuzzy` (GPLv2) with `rapidfuzz` (MIT) for security matching
  during stock imports. The CLI no longer prints a `SequenceMatcher` warning.
  Matching scores are the same for typical names, but `rapidfuzz` can rate a
  loosely related description slightly higher, so preview imports with `-d`.
- Added a `finary_uapi` console command.
- Moved the contributing guide to the repository root so the wheel no longer
  ships it, and removed the unused `pdoc3` and `pydocstyle` dev dependencies.
- Updated `black` and `pygments` to releases without known vulnerabilities.

### Documentation and internals

- The README documents the write commands and their argument formats.
- The CLI dispatches each command to its own handler instead of one long
  conditional, and the package's functions declare their types.
- Property-based tests cover the CSV readers and the crypto price averaging.

### Continuous integration

- Pushing a `v<version>` tag publishes the fork's GitHub release after the tests
  pass and the tag matches the package version.
- CI checks the lockfile, builds and installs the wheel, runs the quality
  checks on Python 3.10 and 3.15, and keeps the coverage report. A weekly job
  audits dependencies for known vulnerabilities.
- Workflows pin actions to commit hashes and use read-only tokens by default.
  Dependabot runs weekly, groups updates and also covers GitHub Actions.
- Tests check that the README examples match the CLI grammar and that the
  version is the same in the package metadata, README and changelog.

### Verification

- 522 offline tests passed on CPython 3.10 and 3.15 with 100% measured line
  and branch coverage. Black, Flake8, and mypy passed. CI runs the full
  CPython 3.10 to 3.15 matrix before publishing.
- A December 2026 live check of the unofficial API passed 41 read cases and
  3 error cases (missing session, invalid session, inaccessible organization).
  The live write check created and read back one empty manual stocks account.
  Other write paths were exercised with synthetic fixtures.
- A live Gloom sync through the gloomberb-finary plugin returned the same
  accounts, positions and security identities as finary_uapi 0.2.3.
- The terminal sign-in prompt was checked in a pseudo-terminal with empty and
  cancelled answers. A live sign-in with the prompt was not run.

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

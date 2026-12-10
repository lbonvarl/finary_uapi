# Contributing

Install CPython 3.10 through 3.15 and Poetry 2.5.3 to match the lockfile and CI.

```sh
python -m pip install poetry==2.5.3
poetry install
poetry run python -m finary_uapi --help
```

Run the checks from the repository root.

```sh
poetry run ./check.sh
poetry run python -m pytest
```

`check.sh` runs Black in check mode, Flake8, and mypy. To apply formatting,
run `poetry run python -m black finary_uapi tests`. The test command reports
line and branch coverage and enforces a 95% minimum for the combined score.

Tests replace curl_cffi requests with local fixtures. They require no Finary
credentials and fail if a test attempts an unstubbed request. Authentication
tests write synthetic JWT and cookie files in temporary directories. Add
request assertions for API changes and use synthetic data for new fixtures.

Use `poetry install --only main,test` for a test-only environment. To run just
one area, select a test module and disable coverage for that run.

```sh
poetry run python -m pytest --no-cov tests/test_importers.py
```

To build the wheel and source distribution locally, run `poetry build`.

## Release checklist

1. Set the new version in `pyproject.toml`, `finary_uapi/__init__.py` and the
   README install URL. Move the `Unreleased` changelog entries under a
   `## <version>` heading, and state which checks were offline and which were
   live API checks. `tests/test_docs.py` fails until these agree.
2. Merge the release commit to `main` once the tests and code checks pass.
3. Push a `v<version>` tag for that commit.

The tag starts the GitHub release workflow. It reruns the test matrix and code
checks, confirms that the tag matches the package version, and checks that the
built wheel installs and runs. It then publishes the wheel, the source
archive and a `SHA256SUMS.txt` checksum file on the fork's
[GitHub Releases](https://github.com/lbonvarl/finary_uapi/releases) with that
version's changelog notes. PyPI publication is reserved for the
upstream repository.

A weekly workflow audits the locked dependencies for known vulnerabilities, and
Dependabot proposes dependency and action updates once a week.

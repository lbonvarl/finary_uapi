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

Update the version in the package metadata, module, and README. Add a changelog
entry that distinguishes offline coverage from live API checks. Run the full
test matrix and the code quality checks before tagging.

Build the wheel and source archive with `poetry build`. Install the wheel
into a clean environment and check that `python -m finary_uapi --help` works.
Publish the matching `v<version>` tag and both archives on the fork's
[GitHub Releases](https://github.com/lbonvarl/finary_uapi/releases). PyPI
publication is reserved for the upstream repository.

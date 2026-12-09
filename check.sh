#!/bin/sh
set -eu

python -m black --check --diff finary_uapi tests
python -m flake8 finary_uapi tests
python -m mypy finary_uapi tests

"""Property-based checks for the CSV readers and the importers' arithmetic."""

import csv
import io
import math
import os
import random
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager

from hypothesis import assume, given, settings
from hypothesis import strategies as st

from finary_uapi.importers._csv import read_generic_rows
from finary_uapi.importers.crypto_generic_csv import import_crypto_generic_csv
from finary_uapi.importers.cryptocom import CryptoLines, add_quantity

COLUMNS = ("code", "quantity", "price")

# Any text the csv module can quote, excluding NUL, which it rejects.
cell = st.text(st.characters(exclude_characters="\x00", exclude_categories=["Cs"]))
row = st.lists(cell, min_size=len(COLUMNS), max_size=len(COLUMNS) + 2).filter(
    lambda cells: any(value.strip() for value in cells)
)
quantities = st.floats(min_value=1e-6, max_value=1e6, allow_nan=False)
prices = st.floats(min_value=0, max_value=1e6, allow_nan=False)
purchases = st.lists(
    st.tuples(st.sampled_from(["BTC", "ETH", "SOL"]), quantities, prices),
    min_size=1,
    max_size=20,
)


@contextmanager
def csv_file(rows: list[list[str]], encoding: str = "utf-8") -> Iterator[str]:
    """Write rows with every field quoted and yield the file name."""
    buffer = io.StringIO(newline="")
    csv.writer(buffer, quoting=csv.QUOTE_ALL).writerows(rows)
    descriptor, name = tempfile.mkstemp(suffix=".csv")
    try:
        with os.fdopen(descriptor, "w", encoding=encoding, newline="") as output:
            output.write(buffer.getvalue())
        yield name
    finally:
        os.unlink(name)


@settings(deadline=None)
@given(
    rows=st.lists(row, min_size=1, max_size=8), header=st.booleans(), bom=st.booleans()
)
def test_generic_reader_round_trips_quoted_rows(rows, header, bom) -> None:
    first_labels = tuple(value.strip().casefold() for value in rows[0][: len(COLUMNS)])
    assume(first_labels != COLUMNS)
    written = ([list(COLUMNS)] if header else []) + rows

    with csv_file(written, "utf-8-sig" if bom else "utf-8") as name:
        read = [cells for _, cells in read_generic_rows(name, COLUMNS)]

    assert read == rows


@settings(deadline=None)
@given(purchases=purchases)
def test_crypto_import_weights_prices_by_quantity(purchases) -> None:
    rows = [[code, repr(quantity), repr(price)] for code, quantity, price in purchases]

    with csv_file(rows) as name:
        result = import_crypto_generic_csv(name)

    assert set(result) == {code for code, _, _ in purchases}
    for code, line in result.items():
        bought = [(q, p) for c, q, p in purchases if c == code]
        quantity = sum(q for q, _ in bought)
        cost = sum(q * p for q, p in bought)
        assert math.isclose(line["quantity"], quantity, rel_tol=1e-9)
        assert math.isclose(line["price"], cost / quantity, rel_tol=1e-9, abs_tol=1e-9)


@settings(deadline=None)
@given(purchases=purchases, seed=st.integers())
def test_crypto_import_ignores_row_order(purchases, seed) -> None:
    shuffled = list(purchases)
    random.Random(seed).shuffle(shuffled)

    def load(lines: list[tuple[str, float, float]]) -> dict[str, dict[str, float]]:
        rows = [[code, repr(quantity), repr(price)] for code, quantity, price in lines]
        with csv_file(rows) as name:
            return import_crypto_generic_csv(name)

    original, reordered = load(purchases), load(shuffled)
    assert set(original) == set(reordered)
    for code in original:
        for field in ("quantity", "price"):
            assert math.isclose(
                original[code][field],
                reordered[code][field],
                rel_tol=1e-9,
                abs_tol=1e-9,
            )


@given(purchases=purchases)
def test_cryptocom_purchases_preserve_total_cost(purchases) -> None:
    results: CryptoLines = {}
    for code, quantity, unit_price in purchases:
        add_quantity(results, code, quantity, quantity * unit_price)

    for code, line in results.items():
        bought = [(q, p) for c, q, p in purchases if c == code]
        assert math.isclose(line["quantity"], sum(q for q, _ in bought), rel_tol=1e-9)
        assert math.isclose(
            line["quantity"] * line["price"],
            sum(q * p for q, p in bought),
            rel_tol=1e-9,
            abs_tol=1e-6,
        )

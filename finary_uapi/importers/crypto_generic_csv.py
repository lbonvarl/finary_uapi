import sys
from math import isfinite

from ._csv import read_generic_rows


def import_crypto_generic_csv(filename: str) -> dict[str, dict[str, float]]:
    """Read crypto quantities and calculate weighted average unit prices."""
    results: dict[str, dict[str, float]] = {}
    for line_number, row in read_generic_rows(filename, ("code", "quantity", "price")):
        code = row[0].strip()
        try:
            quantity, price = float(row[1]), float(row[2])
        except ValueError as error:
            raise ValueError(
                f"{filename}:{line_number}: expected numeric quantity and unit price"
            ) from error
        if not code or not isfinite(quantity) or not isfinite(price):
            raise ValueError(
                f"{filename}:{line_number}: expected a code and finite quantity and price"
            )
        previous = results.get(code)
        if previous is None:
            results[code] = {"quantity": quantity, "price": price}
            continue

        total_quantity = previous["quantity"] + quantity
        if total_quantity == 0:
            del results[code]
            continue
        total_cost = previous["quantity"] * previous["price"] + quantity * price
        results[code] = {
            "quantity": total_quantity,
            "price": total_cost / total_quantity,
        }
    return results


def main() -> int:
    """Main entry point."""
    args = sys.argv[1:]
    result = import_crypto_generic_csv(args[0])
    import json

    print(json.dumps(result, indent=4))
    return 0


if __name__ == "__main__":
    sys.exit(main())

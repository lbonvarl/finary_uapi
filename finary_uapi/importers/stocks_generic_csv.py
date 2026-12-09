import sys

from ._csv import read_generic_rows


def import_stocks_generic_csv(filename: str) -> list[dict[str, str]]:
    """Read securities with the price and ISO currency in separate columns."""
    columns = ("isin_code", "description", "quantity", "price", "currency")
    return [dict(zip(columns, row)) for _, row in read_generic_rows(filename, columns)]


def main() -> int:
    """Main entry point."""
    args = sys.argv[1:]
    result = import_stocks_generic_csv(args[0])
    import json

    print(json.dumps(result, indent=4))
    return 0


if __name__ == "__main__":
    sys.exit(main())

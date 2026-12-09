import sys

from ._csv import read_generic_rows


def import_crowdlending_generic_csv(filename: str) -> list[dict[str, str]]:
    """Read crowdlending projects in the order used by the sample CSV."""
    columns = (
        "account name",
        "project name",
        "date (yyyy-mm-dd)",
        "duration (months)",
        "expected annual yield",
        "initial investment",
        "current price",
        "currency",
    )
    keys = (
        "account_name",
        "name",
        "start_date",
        "month_duration",
        "annual_yield",
        "initial_investment",
        "current_price",
        "currency_code",
    )
    return [dict(zip(keys, row)) for _, row in read_generic_rows(filename, columns)]


def main() -> int:
    """Main entry point."""
    args = sys.argv[1:]
    result = import_crowdlending_generic_csv(args[0])
    import json

    print(json.dumps(result, indent=4))
    return 0


if __name__ == "__main__":
    sys.exit(main())

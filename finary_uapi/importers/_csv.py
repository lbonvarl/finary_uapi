import csv
from collections.abc import Iterator


def read_generic_rows(
    filename: str, columns: tuple[str, ...]
) -> Iterator[tuple[int, list[str]]]:
    """Read positional CSV data with an optional, case-insensitive header."""
    with open(filename, encoding="utf-8-sig", newline="") as source:
        reader = csv.reader(source, skipinitialspace=True, strict=True)
        first_row = True
        try:
            for row in reader:
                if not any(cell.strip() for cell in row):
                    continue
                if first_row:
                    first_row = False
                    labels = tuple(
                        cell.strip().casefold() for cell in row[: len(columns)]
                    )
                    if labels == columns:
                        continue
                if len(row) < len(columns):
                    raise ValueError(
                        f"{filename}:{reader.line_num}: expected at least "
                        f"{len(columns)} columns, got {len(row)}"
                    )
                yield reader.line_num, row
        except csv.Error as error:
            raise ValueError(f"{filename}:{reader.line_num}: {error}") from error

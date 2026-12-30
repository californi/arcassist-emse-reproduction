"""Verify the seven additional EMSE tables or write a separate copy."""

import argparse
import csv
import io
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RESULTS = HERE / "results"

# Isolated mode (-I) omits the directory containing this script.
sys.path.insert(0, str(HERE))
import citations
import item_checks


def render():
    tables = citations.calculate(ROOT) | item_checks.calculate(ROOT)
    if len(tables) != 7:
        raise ValueError("Expected seven distinct result tables")
    files = {}
    for name, (header, rows) in sorted(tables.items()):
        if not rows or any(len(row) != len(header) for row in rows):
            raise ValueError(f"Empty or malformed table {name}")
        stream = io.StringIO(newline="")
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)
        files[name] = stream.getvalue().encode("utf-8")
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--output", type=Path, metavar="DIRECTORY",
                        help="write all seven CSVs to a new or empty directory instead of verifying")
    output = parser.parse_args().output
    if output is not None:
        if output.exists() and (not output.is_dir() or any(output.iterdir())):
            parser.error("--output requires a new or empty directory")
        files = render()
        output.mkdir(parents=True, exist_ok=True)
        for name, data in files.items():
            with (output / name).open("xb") as stream:
                stream.write(data)
        print(f"Wrote {len(files)} tables to {output}")
        return

    files = render()
    archived = {p.name for p in RESULTS.glob("*.csv")}
    if archived != files.keys():
        raise ValueError(f"Missing or unexpected CSVs in {RESULTS}: {sorted(archived ^ files.keys())}")
    for name, data in files.items():
        if (RESULTS / name).read_bytes() != data:
            raise ValueError(f"Recalculated content differs from {RESULTS / name}")
    print(f"Verified {len(files)} tables in {RESULTS}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, csv.Error) as error:
        sys.exit(f"Additional analysis failed: {error}")

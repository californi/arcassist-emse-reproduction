"""Reproduce repository-level differences from the v1.0.0 positions.csv."""
import argparse
import csv
import json
from fractions import Fraction
from pathlib import Path
from statistics import mean, median


REPOSITORIES = {
    "CASE03": "Turnex", "CASE05": "DAEMON", "CASE06": "Checkbox",
    "CASE13": "Railbench", "CASE14": "Aiven", "CASE15": "Gamers",
    "CASE16": "NOMAD", "CASE17": "Sambee",
}
CONTRASTS = (("C0", "C1-T"), ("C1-T", "C1-V"), ("C0", "C2"))
MEASURES = {"located": "opportunities", "reference_matches": "focal_items"}


def difference(first, second, numerator, denominator):
    n = int(first[denominator])
    if n <= 0 or int(second[denominator]) != n:
        raise ValueError(f"Invalid paired denominator for {first['case']}: {denominator}")
    return 100 * Fraction(int(second[numerator]) - int(first[numerator]), n)


def describe(values):
    leave_one_out = [mean(values[:i] + values[i + 1:]) for i in range(len(values))]
    return {
        "median": median(values), "minimum": min(values), "maximum": max(values),
        "leave_one_out_mean_min": min(leave_one_out),
        "leave_one_out_mean_max": max(leave_one_out),
    }


def analyse(path):
    with path.open(newline="") as source:
        rows = list(csv.DictReader(source))
    completed = {
        (row["case"], row["condition"], row["repetition"]): row
        for row in rows if row["terminal_status"] == "COMPLETE"
    }
    result = {}
    for first, second in CONTRASTS:
        cases = {}
        for case, name in REPOSITORIES.items():
            pairs = [
                (completed[case, first, round_id], completed[case, second, round_id])
                for round_id in ("1", "2", "3")
                if (case, first, round_id) in completed and (case, second, round_id) in completed
            ]
            cases[name] = None
            if pairs:
                cases[name] = {
                    "pairs": len(pairs),
                    **{num: mean([difference(a, b, num, den) for a, b in pairs])
                       for num, den in MEASURES.items()},
                }
        observed = [row for row in cases.values() if row is not None]
        result[f"{first} / {second}"] = {
            "repositories": len(observed), "pairs": sum(row["pairs"] for row in observed),
            "cases": cases,
            "summary": {num: describe([row[num] for row in observed]) for num in MEASURES},
        }
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("positions", type=Path)
    args = parser.parse_args()
    print(json.dumps(analyse(args.positions), indent=2, default=float))

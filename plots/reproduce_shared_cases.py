"""Recompute the descriptive results for the five C2-eligible repository cases."""
import argparse
import csv
import json
from collections import defaultdict
from fractions import Fraction
from pathlib import Path
from statistics import mean


CONDITIONS = ("C0", "C1-T", "C1-V", "C2")
RATIOS = {
    "contained_coverage": ("located", "opportunities"),
    "exact_coverage": ("exact", "opportunities"),
    "item_agreement": ("reference_matches", "focal_items"),
}


def analyse(positions):
    complete = {}
    with positions.open(newline="", encoding="utf-8") as source:
        for row in csv.DictReader(source):
            if row["terminal_status"] == "COMPLETE":
                key = row["case"], row["condition"], row["repetition"]
                if key in complete:
                    raise ValueError(f"Duplicate completed position: {key}")
                complete[key] = row
    shared = sorted({
        case for case, condition, repetition in complete
        if condition == "C2" and (case, "C0", repetition) in complete
    })
    baseline = {case for case, condition, _ in complete if condition == "C0"}
    if len(shared) != 5 or len(baseline) != 8:
        raise ValueError("Expected five eligible cases and eight baseline cases in this study cut")

    by_case = defaultdict(list)
    for (case, condition, _), row in complete.items():
        by_case[case, condition].append(
            tuple(Fraction(int(row[num]), int(row[den])) for num, den in RATIOS.values())
        )

    def average(cases, condition):
        values = []
        for case in cases:
            observed = set(by_case[case, condition])
            if len(observed) != 1:
                raise ValueError(f"Missing or inconsistent metrics: {case}, {condition}")
            values.append(observed.pop())
        return {
            metric: float(100 * mean(column))
            for metric, column in zip(RATIOS, zip(*values, strict=True), strict=True)
        }

    return {
        "eligible_cases": shared,
        "percentages_by_condition": {arm: average(shared, arm) for arm in CONDITIONS},
        "baseline_other_cases": average(sorted(baseline - set(shared)), "C0"),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("positions", type=Path)
    print(json.dumps(analyse(parser.parse_args().positions), indent=2))

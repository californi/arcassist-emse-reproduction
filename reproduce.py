"""Recover the reported numerical summaries from the derived position data."""

import csv
import json
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
from statistics import mean


HERE = Path(__file__).resolve().parent
ARMS = ("C0", "C1-T", "C1-V", "C2")
CONTRASTS = (("C0", "C1-T"), ("C1-T", "C1-V"), ("C0", "C2"))
DIMENSIONS = ("traceability", "fidelity", "coverage", "clarity")
METRICS = ("opportunities", "located", "exact", "focal_items", "reference_matches", "unratable", *DIMENSIONS)


def read():
    rows = {}
    with (HERE / "positions.csv").open(newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            key = row["case"], int(row["repetition"]), row["condition"]
            assert key not in rows
            if row["terminal_status"] == "COMPLETE":
                row.update({name: int(row[name]) for name in METRICS})
                assert 0 <= row["reference_matches"] <= row["focal_items"]
                assert 0 <= row["exact"] <= row["located"] <= row["opportunities"]
                assert all(row[dimension] in (0, 1, 2) for dimension in DIMENSIONS)
            else:
                assert all(row[name] == "" for name in METRICS)
            rows[key] = row
    blocks = {(case, repetition) for case, repetition, _ in rows}
    assert set(rows) == {(case, repetition, arm) for case, repetition in blocks for arm in ARMS}
    return rows


def agreement(row):
    return Fraction(row["reference_matches"], row["focal_items"])


def complete(row):
    return row["terminal_status"] == "COMPLETE"


def signs(values):
    return [sum(v > 0 for v in values), sum(v == 0 for v in values), sum(v < 0 for v in values)]


def condition_summary(rows, arm):
    cases = defaultdict(list)
    for (case, _, condition), row in rows.items():
        if condition == arm and complete(row):
            cases[case].append(row)
    all_complete = [r for group in cases.values() for r in group]
    return {
        "complete": len(all_complete),
        "cases": len(cases),
        "agreement": float(mean(mean(map(agreement, group)) for group in cases.values())),
        "unratable": sum(r["unratable"] for r in all_complete),
        "ordinal": {dimension: dict(sorted(Counter(str(r[dimension]) for r in all_complete).items()))
                    for dimension in DIMENSIONS},
    }


def contrasts(rows, excluded=frozenset()):
    result = {}
    for first, second in CONTRASTS:
        locator_differences = []
        case_differences = defaultdict(list)
        transitions = {dimension: Counter() for dimension in DIMENSIONS}
        for (case, repetition, arm), anchor in sorted(rows.items()):
            if arm != first or (case, repetition) in excluded:
                continue
            compared = rows[case, repetition, second]
            if complete(anchor) and complete(compared):
                locator_differences.append(compared["located"] - anchor["located"])
                case_differences[case].append(agreement(compared) - agreement(anchor))
                for dimension in DIMENSIONS:
                    transitions[dimension][f'{anchor[dimension]}->{compared[dimension]}'] += 1
        case_means = [mean(values) for values in case_differences.values()]
        result[f"{first}_vs_{second}"] = {
            "pairs": len(locator_differences),
            "cases": len(case_means),
            "located_signs": signs(locator_differences),
            "agreement_case_signs": signs(case_means),
            "agreement_difference": float(mean(case_means)),
            "ordinal_transitions": {name: dict(sorted(counts.items())) for name, counts in transitions.items()},
        }
    return result


def main():
    rows = read()
    assessed = [r for r in rows.values() if complete(r)]
    print(json.dumps({
        "scheduled": len(rows),
        "states": dict(Counter(r["terminal_status"] for r in rows.values())),
        "locator": {k: sum(r[k] for r in assessed) for k in ("opportunities", "located", "exact")},
        "focal_items": sum(r["focal_items"] for r in assessed),
        "unratable": sum(r["unratable"] for r in assessed),
        "conditions": {arm: condition_summary(rows, arm) for arm in ARMS},
        "paired": contrasts(rows),
        "host_sensitivity": {k: {"pairs": v["pairs"], "located_signs": v["located_signs"]}
                             for k, v in contrasts(rows, {("CASE15", 3), ("CASE17", 3)}).items()},
    }, indent=2))


if __name__ == "__main__":
    main()

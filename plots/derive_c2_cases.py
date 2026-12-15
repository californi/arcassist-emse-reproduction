"""Reproduce the C2 case comparison from the position ledger and preparation audit."""
import csv
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARMS = ("C0", "C1-T", "C1-V", "C2")
MEASURES = ("opportunities", "located", "exact", "focal_items", "reference_matches", "fidelity")


def read_csv(path):
    with path.open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def case_rows():
    complete = defaultdict(list)
    for row in read_csv(ROOT / "positions.csv"):
        if row["terminal_status"] == "COMPLETE":
            complete[row["case"], row["condition"]].append(row)
    for prep in read_csv(ROOT / "data/c2-preparation-audit.csv"):
        case = prep["case"]
        outcomes = {}
        for arm in ARMS:
            rows = complete[case, arm]
            metrics = {tuple(int(row[key]) for key in MEASURES) for row in rows}
            if len(metrics) != 1:
                raise ValueError(f"Missing or inconsistent metrics for {case} and {arm}")
            outcomes[arm] = dict(zip(MEASURES, metrics.pop(), strict=True))
            outcomes[arm]["complete_rounds"] = len(rows)
        for field in ("opportunities", "focal_items"):
            if len({result[field] for result in outcomes.values()}) != 1:
                raise ValueError(f"Different {field} across conditions for {case}")
        yield prep, outcomes


def main():
    novelty = {(row["case"],row["rule"]): row for row in read_csv(ROOT / "data/c2-citation-novelty.csv")}
    path = ROOT / "data/c2-case-comparison.csv"
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(("case", "repository", "condition", "complete_rounds", *MEASURES))
        for prep, outcomes in case_rows():
            for arm,result in outcomes.items():
                writer.writerow((prep["case"],prep["repository"],arm,result["complete_rounds"],
                                 *(result[field] for field in MEASURES)))
            baseline = outcomes["C0"]
            variant = outcomes["C2"]
            contained = novelty[prep["case"], "containment"]
            overlapping = novelty[prep["case"], "overlap"]
            if int(contained["c2_located"]) != variant["located"]:
                raise ValueError(f"C2 location count differs from the case audit for {prep['case']}")
            fields = (
                prep["repository"],
                f"{prep['facts_with_source_paths']}/{prep['facts']}",
                f"{variant['located']}/{variant['opportunities']}",
                f"{contained['c2_only']} / {overlapping['c2_only']}",
                fr"{baseline['reference_matches']} $\to$ {variant['reference_matches']} of {variant['focal_items']}",
                fr"{baseline['fidelity']} $\to$ {variant['fidelity']}",
            )
            print(" & ".join(fields) + r" \\")
    print(r"\bottomrule")


if __name__ == "__main__":
    main()

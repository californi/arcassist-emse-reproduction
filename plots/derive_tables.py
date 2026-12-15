"""Recreate Tables 3 to 7 from derived position records and aggregate counts.

The nine inputs in data/item-overlap.csv are the 'Both' subtotals from
Online Resource 1, Table 38, 'Which propositions an answer gained or lost'.
Each counts items matched by both answers, once per eligible case. Marginal
counts alone cannot identify these intersections. Verifying them independently
requires the controlled item records. This script checks their feasible bounds
and calculates all totals, gains, losses and unmatched items from the counts.
"""
import csv
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
ARMS = ("C0", "C1-T", "C1-V", "C2")
CONTRASTS = (("C0", "C1-T"), ("C1-T", "C1-V"), ("C0", "C2"))
TYPES = {"M5": "Written expectations (M5)", "M6": "Code (M6)", "remaining": "Remaining items"}


def read(filename):
    with (ROOT / filename).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write(number, columns, records):
    with (ROOT / f"data/table-{number}.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(columns.split())
        writer.writerows(records)


def directions(values):
    """Count higher, equal and lower, in that order."""
    counts = Counter((x > 0) - (x < 0) for x in values)
    return counts[1], counts[0], counts[-1]


def breakdown(row, counts):
    """For each group, return the number of items and the number matched."""
    groups = {}
    n, hits = row["focal_items"], row["reference_matches"]
    for metric in ("M5", "M6"):
        size = int(counts[metric + "_items"])
        count = int(counts[metric + "_matched"] or 0)
        groups[metric] = size, count
        n -= size
        hits -= count
    groups["remaining"] = n, hits
    if any(not 0 <= h <= t for t, h in groups.values()):
        raise ValueError("Inconsistent item counts")
    return groups


def transitions(first, second, cases, groups, overlaps):
    """Compute the matched-item transition table on unique answer pairs."""
    rows = []
    for key, label in TYPES.items():
        total = left = right = low = high = 0
        for case in cases:
            n, x = groups[case, first][key]
            m, y = groups[case, second][key]
            if n != m:
                raise ValueError(f"Item denominators differ for {case}")
            total += n
            left += x
            right += y
            low += max(0, x + y - n)
            high += min(x, y)
        both = overlaps[first, second, key]
        if not low <= both <= high:
            raise ValueError(f"Infeasible overlap for {first}, {second}, {key}")
        rows.append((label, total, both, right - both, left - both, total - left - right + both))
    all_items = tuple(map(sum, zip(*(row[1:] for row in rows))))
    return [("All focal items", *all_items), *rows]


def main():
    packages = read("data/repository-packages.csv")
    positions = read("positions.csv")
    complete = defaultdict(dict)
    distinct = {}
    fields = ("located", "exact", "opportunities", "reference_matches", "focal_items", "fidelity")
    for r in positions:
        if r["terminal_status"] != "COMPLETE":
            continue
        key = r["case"], r["condition"]
        record = {k: int(r[k]) for k in fields}
        if distinct.setdefault(key, record) != record or r["repetition"] in complete[key]:
            raise ValueError(f"Inconsistent or duplicate repetition for {key}")
        complete[key][r["repetition"]] = record
    # The archive established identical texts within a case and condition.
    # Only the equality of the reported measurements can be checked here.
    groups = {(r["case"], r["condition"]): breakdown(distinct[r["case"], r["condition"]], r)
              for r in read("data/case-item-counts.csv")}
    overlaps = {(r["first"], r["second"], r["item_group"]): int(r["both"])
                for r in read("data/item-overlap.csv")}
    cases = [p["case"] for p in packages]
    preparation, coverage, paired, joint, items = [], [], [], [], []
    for p in packages:
        c = p["case"]
        runs = [r for r in positions if (r["case"], r["condition"]) == (c, "C2")]
        runnable = sum(r["terminal_status"] != "NOT_STARTED" for r in runs)
        accepted = p["c2_preparation"] == "accepted"
        if runnable != (len(runs) if accepted else 0):
            raise ValueError(f"Inconsistent preparation outcome for {c}")
        answers = list(complete[c, "C2"].values())
        cited = sum(r["located"] > 0 for r in answers) if answers else ""
        preparation.append((p["repository"], "Accepted" if accepted else "No accepted description",
                            runnable, len(answers), cited))
    for arm in ARMS:
        rows = [r for (c, a), r in distinct.items() if a == arm]
        coverage.append((arm, len(rows), sum(r["located"] > 0 for r in rows),
                         sum(r["exact"] > 0 for r in rows),
                         *(sum(r[k] for r in rows) for k in ("opportunities", "located", "exact"))))
    for first, second in CONTRASTS:
        label = f"{first} / {second}"
        selected, changes, left, right, fidelity = [], [], [], [], []
        improvements = Counter()
        for case in cases:
            a, b = complete[case, first], complete[case, second]
            rounds = a.keys() & b.keys()
            if not rounds:
                continue
            selected.append(case)
            changes.extend(b[i]["located"] - a[i]["located"] for i in rounds)
            for arm, values in ((a, left), (b, right)):
                values.append(mean(Fraction(arm[i]["reference_matches"], arm[i]["focal_items"]) for i in rounds))
            x, y = distinct[case, first], distinct[case, second]
            improvements[y["located"] > x["located"], right[-1] > left[-1]] += 1
            fidelity.append(y["fidelity"] - x["fidelity"])
        pre, post = mean(left) * 100, mean(right) * 100
        paired.append((label, len(changes), len(selected), *directions(changes),
                       *(f"{float(x):.1f}" for x in (pre, post, post - pre))))
        joint.append((label, len(selected), *(improvements[x, y] for x in (True, False)
                                             for y in (True, False)), *directions(fidelity)))
        items.extend((label, *r) for r in transitions(first, second, selected, groups, overlaps))
    write(3, "repository preparation runnable_requests complete_answers answers_with_contained_citation", preparation)
    write(4, "contrast pairs cases location_higher location_equal location_lower first_pct second_pct change_pp", paired)
    write(5, "condition texts texts_contained texts_exact selected_ranges contained_ranges exact_ranges", coverage)
    write(6, "contrast cases both location_only agreement_only neither fidelity_higher fidelity_equal fidelity_lower", joint)
    write(7, "contrast items_compared total both gained lost neither", items)


if __name__ == "__main__":
    main()

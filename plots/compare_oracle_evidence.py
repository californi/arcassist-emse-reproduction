"""Post hoc case comparisons of existing answers. No execution verdicts are inferred."""
import csv
from fractions import Fraction
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
ARMS = ("C0", "C1-T", "C1-V", "C2")
CONTRASTS = (("C0", "C1-T"), ("C1-T", "C1-V"), ("C0", "C2"))
FIELDS = ("opportunities", "located", "exact", "reference_matches", "focal_items", "traceability", "fidelity")


def rows(file):
    with (ROOT / file).open(newline="", encoding="utf8") as source:
        return list(csv.DictReader(source))


def write(sheet, records):
    with (ROOT / "data" / sheet).open("w", newline="", encoding="utf8") as target:
        out = csv.DictWriter(target, fieldnames=list(records[0]))
        out.writeheader()
        out.writerows(records)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read():
    positions = rows("positions.csv")
    grouped = {}
    rounds = {}
    for row in positions:
        if row["terminal_status"] != "COMPLETE":
            continue
        key = row["case"], row["condition"]
        rep = int(row["repetition"])
        require(rep not in rounds.setdefault(key, set()), f"Duplicate repetition {key}")
        rounds[key].add(rep)
        record = {f: int(row[f]) for f in FIELDS}
        require(grouped.setdefault(key, record) == record, f"Inconsistent repetitions {key}")
    require((len(positions), sum(map(len, rounds.values())), len(grouped)) == (96, 85, 29),
            "Unexpected study cut")
    items = rows("data/case-item-counts.csv")
    require(len(items) == len(grouped) and
            {(r["case"], r["condition"]) for r in items} == set(grouped), "Item coverage")
    for r in items:
        key = r["case"], r["condition"]
        g = grouped[key]
        for metric in ("M5", "M6"):
            count = int(r[metric + "_items"])
            value = r[metric + "_matched"]
            require((value == "") == (count == 0), "Inapplicable item must be blank")
            g[metric] = int(value) if count else None
            g[metric + "_items"] = count
            require(0 <= (g[metric] or 0) <= count, "Invalid item count")
        require((g["M5"] or 0) + g["M6"] <= g["reference_matches"], "Item total")
    return grouped, rounds


def main():
    data, rounds = read()
    labels = {r["case"]: r["repository"] for r in rows("data/repository-packages.csv")}
    def pair(c, a, b):
        return rounds.get((c, a), set()) & rounds.get((c, b), set())
    changes = []
    for (a, b), expected in zip(CONTRASTS, (24, 23, 14), strict=True):
        cases = [c for c in labels if pair(c, a, b)]
        require(sum(len(pair(c, a, b)) for c in cases) == expected, "Pair count")
        for c in cases:
            left, right = data[c, a], data[c, b]
            for f in ("M5_items", "M6_items", "focal_items", "opportunities"):
                require(left[f] == right[f], f"Denominators differ for {c}")
            row = {"case": c, "repository": labels[c], "first": a, "second": b,
                   "pairs": len(pair(c, a, b))}
            for f in ("M5", "M6", "traceability", "fidelity"):
                x, y = left[f], right[f]
                row[f] = "not applicable" if x is None else "higher" if y > x else "lower" if y < x else "equal"
            changes.append(row)
    write("paired-evidence-directions.csv", changes)
    common = [c for c in labels if all(pair(c, a, b) for a, b in CONTRASTS)]
    require(len(common) == 5, "Expected five shared repository cases")
    outputs = []
    for a in ARMS:
        group = [data[c, a] for c in common]
        def pct(n, d):
            return f"{float(100 * mean(Fraction(r[n], r[d]) for r in group)):.1f}"
        row = {"condition": a, "cases": len(group),
               "contained_mean_pct": pct("located", "opportunities"),
               "exact_mean_pct": pct("exact", "opportunities"),
               "item_mean_pct": pct("reference_matches", "focal_items")}
        cells = [a] + [x + r"\%" for f, x in row.items() if f.endswith("_pct")]
        for m in ("M5", "M6"):
            part = [r for r in group if r[m] is not None]
            matches = sum(r[m] for r in part)
            total = sum(r[m+"_items"] for r in part)
            row.update({m+"_cases": len(part), m+"_matched": matches, m+"_items": total})
            cells.append(f"{matches}/{total}")
        for scale in ("traceability", "fidelity"):
            for level in (0, 1, 2):
                row[f"{scale}_{level}"] = sum(r[scale] == level for r in group)
            require(row[f"{scale}_2"] == 0, "Update table labels before reporting ratings of 2")
            cells.append(f"{row[scale + '_1']}/{len(group)}")
        outputs.append(row)
        print(" & ".join(cells) + r" \\")
    print(r"\bottomrule")
    write("shared-evidence-measures.csv", outputs)


if __name__ == "__main__":
    main()

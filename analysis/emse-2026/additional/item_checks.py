"""Descriptive item contrasts and retrospective checks on the recorded answers."""

import csv
from collections import Counter, defaultdict
from fractions import Fraction
from statistics import mean


CONDITIONS = ("C0", "C1-T", "C1-V", "C2")
CODES = tuple("OECSFXTPK")


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def load_inputs(root):
    results = root / "analysis/emse-2026/results"
    labels, fidelity = {}, {}
    for row in read(results / "failure_sources.csv"):
        answer, codes = row["answer"], row["codes"]
        if answer in labels or not codes or len(set(codes)) != len(codes) or set(codes) - set(CODES):
            raise ValueError(f"Invalid or duplicate assignments for {answer}")
        labels[answer] = codes
        fidelity[answer] = int(row["whole_answer_fidelity"])
        if fidelity[answer] not in (0, 1, 2):
            raise ValueError(f"Invalid fidelity score for {answer}")
    if sum(map(len, labels.values())) != 40 or set("".join(labels.values())) != set(CODES):
        raise ValueError("Expected 40 recorded assignments across nine categories")

    # Repeated positions can represent the same answer. Retain one observation
    # only after checking that repeated measurements agree.
    positions = {}
    slots = set()
    for row in read(root / "positions.csv"):
        answer = row["case"] + "-" + row["condition"]
        slot = (answer, row["repetition"])
        if slot in slots:
            raise ValueError(f"Duplicate position {slot}")
        slots.add(slot)
        if row["terminal_status"] == "COMPLETE":
            values = tuple(int(row[k]) for k in ("exact", "fidelity", "focal_items", "reference_matches"))
            if values != positions.setdefault(answer, values) or fidelity[answer] != values[1]:
                raise ValueError(f"Inconsistent scores for {answer}")
    cases = sorted({a.split("-", 1)[0] for a in labels})
    expected = {(f"{case}-{c}", r) for case in cases for c in CONDITIONS for r in "123"}
    if len(cases) != 8 or len(labels) != 29 or slots != expected or labels.keys() != positions.keys():
        raise ValueError("Expected eight cases, 96 positions and 29 distinct completed answers")

    items = defaultdict(dict)
    groups = {}
    for row in read(results / "judgments.csv"):
        answer, item, group = row["answer"], row["item"], row["overlap_group"]
        if group not in {"D", "P", "I"} or group != groups.setdefault(item, group):
            raise ValueError(f"Invalid or inconsistent overlap group for {item}")
        if item in items[answer] or row["outcome"] not in {"match", "disagreement", "omitted", "unratable"}:
            raise ValueError(f"Invalid or duplicate judgment for {answer}, {item}")
        items[answer][item] = row["outcome"] == "match"
    if len(groups) != 63 or items.keys() != labels.keys() or sum(map(len, items.values())) != 221:
        raise ValueError("Expected 221 judgments on 63 items covering all completed answers")
    for answer, judgments in items.items():
        if (len(judgments), sum(judgments.values())) != positions[answer][2:]:
            raise ValueError(f"Item counts differ from the recorded position for {answer}")
    exact = {answer: scores[0] > 0 for answer, scores in positions.items()}
    return cases, items, groups, labels, fidelity, exact


def agreement(cases, items, groups):
    header = ("case", "group", "cases", "items_per_condition", "C0_matches", "C1-T_matches",
              "C0_pct", "C1-T_pct", "change_pp")
    rows, gainers = [], []

    def percentages(x, y):
        return tuple(f"{float(100 * value):.2f}" for value in (x, y, y - x))

    for name, keep in (("D", "D"), ("P+I", "PI"), ("all", "DPI")):
        rates, counts = [], []
        for case in cases:
            left, right = items.get(case + "-C0"), items.get(case + "-C1-T")
            if not left or not right or left.keys() != right.keys():
                raise ValueError(f"Unpaired item sets for {case}")
            ids = [i for i in left if groups[i] in keep]
            if not ids:
                raise ValueError(f"No items for {case} in {name}")
            a, b = (sum(side[i] for i in ids) for side in (left, right))
            rates.append((Fraction(a, len(ids)), Fraction(b, len(ids))))
            counts.append((len(ids), a, b))
            rows.append((case, name, 1, *counts[-1], *percentages(*rates[-1])))
            if name == "all" and b > a:
                gainers.append(case)
        # Counts are totals. Each case contributes equally to the percentages.
        totals = tuple(map(sum, zip(*counts)))
        baseline, text = map(mean, zip(*rates))
        rows.append(("macro", name, len(cases), *totals, *percentages(baseline, text)))
    return (header, rows), gainers


def label_sensitivity(labels):
    header = ("scenario", "condition", "answers_retained", "answers_with_label", "assignments", *CODES)
    rows = []
    exclusions = (("CASE03-C0", "C"), ("CASE16-C1-V", "E"), ("CASE14-C1-V", "E"))
    for answer, code in exclusions:
        if code not in labels[answer]:
            raise ValueError(f"Missing recorded assignment {code} for {answer}")
    for scenario, drop in (("recorded", ()), ("omit_Turnex_NOMAD", exclusions[:2]),
                           ("omit_Turnex_NOMAD_Aiven", exclusions)):
        for condition in ("all", *CONDITIONS):
            answers = [a for a in labels if condition == "all" or a.split("-", 1)[1] == condition]
            kept = [(a, code) for a in answers for code in labels[a] if (a, code) not in drop]
            counts = Counter(code for a, code in kept)
            rows.append((scenario, condition, len(answers), len({a for a, code in kept}),
                         len(kept), *(counts[c] for c in CODES)))
    return header, rows


def fidelity_checks(gainers, fidelity, exact):
    gain_header = ("scenario", "overall_agreement_gains", "increases", "ties", "declines",
                   "increase_cases", "tie_cases", "decline_cases")
    exact_header = ("scenario", "exact_citations", "answers", "fidelity_0", "fidelity_1", "fidelity_2")
    gains, citations = [], []
    if fidelity["CASE03-C1-T"] != 0:
        raise ValueError("Expected recorded fidelity 0 for Turnex C1-T")
    hypothetical = {**fidelity, "CASE03-C1-T": 1}
    for scenario, scores in (("recorded", fidelity), ("hypothetical_Turnex_C1-T_1", hypothetical)):
        changes = defaultdict(list)
        for case in gainers:
            a, b = scores[case + "-C0"], scores[case + "-C1-T"]
            changes[(b > a) - (b < a)].append(case)
        groups = [changes[k] for k in (1, 0, -1)]
        gains.append((scenario, len(gainers), *map(len, groups), *map("|".join, groups)))
        for group, present in (("none", False), ("at_least_one", True), ("all", None)):
            counts = Counter(scores[a] for a in scores if present is None or exact[a] == present)
            citations.append((scenario, group, sum(counts.values()), *(counts[i] for i in range(3))))
    return (gain_header, gains), (exact_header, citations)


def calculate(root):
    """Return CSV headers and rows without modifying the source tables."""
    cases, items, groups, labels, fidelity, exact = load_inputs(root)
    contrasts, gainers = agreement(cases, items, groups)
    changes, citations = fidelity_checks(gainers, fidelity, exact)
    return {
        "rq2_item_agreement.csv": contrasts,
        "rq3_label_sensitivity.csv": label_sensitivity(labels),
        "fidelity_among_gains.csv": changes,
        "fidelity_by_exact_citation.csv": citations,
    }

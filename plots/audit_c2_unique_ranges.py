"""Compare selected ranges cited by C2 and the other conditions in the final EMSE cut."""
import argparse
import csv
import io
import json
import sys
from collections import defaultdict
from pathlib import Path
from zipfile import ZipFile

CONDITIONS = ("C0", "C1-T", "C1-V", "C2")
ROOT = Path(__file__).resolve().parents[1]


def load_cut(path):
    with ZipFile(path) as review, ZipFile(io.BytesIO(review.read("replication-package.zip"))) as archive:
        study = json.loads(archive.read("data/study.json"))
        locators = json.loads(archive.read("a3/locator-results.json"))
        anchors = json.loads(archive.read("a3/anchor-map.json"))
    if locators["checkpoint_utc"] != study["checkpoint_utc"]:
        raise ValueError("Study and citation audit refer to different cuts")
    return study["positions"], locators["answers"], anchors


def matched_ranges(answer, selected):
    contained, overlapping = set(), set()
    for anchor in selected:
        path = anchor["path"]
        first, last = anchor["lines"]
        interval = (path, first, last)
        citations = answer["locators"].get(path, ())
        if any(first <= start <= end <= last for start, end in citations):
            contained.add(interval)
        if any(start <= last and first <= end for start, end in citations):
            overlapping.add(interval)
    if len(contained) != sum(record["inside"] for record in answer["records"]):
        raise ValueError(f"Containment audit differs for {answer['slot']}")
    return frozenset(contained), frozenset(overlapping)


def count_coverage(positions, answers, anchors, public_counts):
    complete = {p["slot"]: p for p in positions if p["phase"] == "main" and p["state"] == "COMPLETE"}
    if len(answers) != len(complete) or {a["slot"] for a in answers} != set(complete):
        raise ValueError("Citation audit does not cover the complete main positions")
    by_condition = defaultdict(set)
    for answer in answers:
        case, condition, round_num = (answer[key] for key in ("case", "arm", "repetition"))
        position = complete[answer["slot"]]
        fields = ("case", "arm", "repetition", "answer_sha256")
        if any(answer[key] != position[key] for key in fields):
            raise ValueError(f"Citation audit and study ledger differ for {answer['slot']}")
        contained, overlapping = matched_ranges(answer, anchors[case])
        if len(contained) != public_counts[case,condition,round_num]:
            raise ValueError(f"Containment count differs from the public ledger for {answer['slot']}")
        by_condition[case,condition].add((answer["answer_sha256"], contained, overlapping))
    if any(len(variants) != 1 for variants in by_condition.values()):
        raise ValueError("Expected one distinct answer and citation profile per case and condition")
    return {key: next(iter(variants))[1:] for key, variants in by_condition.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("review_zip", type=Path, help="Frozen final author-review ZIP containing the replication archive")
    args = parser.parse_args()
    positions, answers, anchors = load_cut(args.review_zip)
    with (ROOT / "positions.csv").open(newline="", encoding="utf-8") as stream:
        counts = {(r["case"],r["condition"],int(r["repetition"])): int(r["located"])
                  for r in csv.DictReader(stream) if r["terminal_status"]=="COMPLETE"}
    locations = count_coverage(positions, answers, anchors, counts)
    with (ROOT / "data/c2-preparation-audit.csv").open(newline="", encoding="utf-8") as stream:
        accepted = list(csv.DictReader(stream))

    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("case","repository","rule","selected_ranges","c2_located","other_conditions_union",
                     "c2_only","shared_with_other_conditions"))
    for prep in accepted:
        case = prep["case"]
        for index, rule in enumerate(("containment","overlap")):
            others = frozenset.union(*(locations[case, arm][index] for arm in CONDITIONS[:3]))
            variant = locations[case, "C2"][index]
            writer.writerow((case,prep["repository"],rule,len(anchors[case]),len(variant),len(others),
                             len(variant - others),len(variant & others)))


if __name__ == "__main__":
    main()

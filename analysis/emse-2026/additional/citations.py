"""Recompute citation coverage and two cumulative syntax sensitivities from public answers."""

import csv
import json
import re
from collections import defaultdict
from fractions import Fraction
from hashlib import sha256
from pathlib import Path, PurePosixPath
from statistics import mean

from locator_audit import examine

HERE = Path(__file__).resolve().parent
EXTRACTOR_SHA256 = "b18c51facc339da685038c1dac1868d31df936364a9adb801f82341e22ec013a"
CONTRASTS = (("C0", "C1-T"), ("C1-T", "C1-V"), ("C0", "C2"))
SYNTAXES = ("archived", "plus_lists", "plus_lists_reverse")
RULES = ("containment", "overlap", "exact")


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def selected_ranges(portal):
    """Check every projected anchor against its public proposition row."""
    tables = portal / "05_Supplementary_Evidence/C1-T_Text_Tables"
    public = {}
    for table in sorted(tables.glob("*/C1-T.html")):
        case = table.parent.name.split("-", 1)[0]
        html = table.read_text(encoding="utf-8")
        for record, body in re.findall(r'<tr data-proposition-id="([^"]+)">(.*?)</tr>', html, re.S):
            fields = dict(re.findall(r'<td data-field="(path|line_range)"[^>]*><pre>([^<]+)</pre>', body))
            path = fields["path"].removeprefix(f"base/sources/{case[4:]}/").removeprefix("common/")
            if (case, record) in public:
                raise ValueError(f"Duplicate proposition {case} {record}")
            public[case, record] = (path, fields["line_range"])

    anchors = defaultdict(list)
    for row in read(HERE / "selected_ranges.csv"):
        case, record, path = row["case"], row["record"], row["path"]
        first, last = int(row["first"]), int(row["last"])
        envelope = {"true": True, "false": False}[row["selected_envelope"]]
        expected = (path + (".selected-lines.json" if envelope else ""), f"{first}-{last}")
        if public.pop((case, record), None) != expected or not 1 <= first <= last:
            raise ValueError(f"Selected range differs from {case} {record}")
        anchors[case].append(dict(record=record, path=path, lines=[first, last],
                                  selected_envelope=envelope))
    if public or len(anchors) != 8 or sum(map(len, anchors.values())) != 39:
        raise ValueError("Expected all 39 selected ranges in eight cases")
    return anchors


def extra_spans(text, path):
    """Recognize additional list entries and reversed references on the same line."""
    name = re.escape(PurePosixPath(path).name)
    span = r"(\d+)(?:[ \t]*[–—-][ \t]*(\d+))?"
    group = re.compile(r"(?<![\w.-])" + name + r"\s*\([Ll]ines?\s+([^)]*)\)")
    entry = re.compile(r"(?:,\s*(?:and\s+)?|;\s*[Ll]ines?\s+)" + span)
    reverse = re.compile(r"\b[Ll]ines?\s+" + span + r"\s+(?:in|of)\s+(?:[\w.-]+/)*" + name + r"(?!\w)")

    def pair(match):
        return int(match[1]), int(match[2] or match[1])

    lists, reversed_refs = set(), set()
    for line in text.replace("**", "").replace("`", "").splitlines():
        for content in group.findall(line):
            lists.update(pair(m) for m in entry.finditer(content))
        reversed_refs.update(pair(m) for m in reverse.finditer(line))
    return lists, reversed_refs


def audit_answer(answer, text, anchors, rows):
    """Only the frozen parser determines archived locators. Score each range once per rule."""
    original = examine(text, anchors)
    locators = {}
    for path in sorted({a["path"] for a in anchors}):
        archived = set(map(tuple, original["locators"].get(path, [])))
        lists, reverse = extra_spans(text, path)
        locators[path] = (archived, archived | lists, archived | lists | reverse)

    scores = {}
    for index, syntax in enumerate(SYNTAXES):
        counts = dict.fromkeys(RULES, 0)
        for anchor, recorded in zip(anchors, original["records"], strict=True):
            path, record = anchor["path"], anchor["record"]
            first, last = anchor["lines"]
            spans = locators[path][index]
            contained = any(first <= x <= y <= last for x, y in spans)
            overlap = any(x <= last and first <= y for x, y in spans)
            exact = (first, last) in spans
            if syntax == "archived" and recorded != dict(record=record, inside=contained, exact=exact):
                raise ValueError(f"Archived decision differs for {answer} {record}")
            hits = (int(contained), int(overlap), int(exact))
            for rule, hit in zip(RULES, hits, strict=True):
                counts[rule] += hit
            rows.append((syntax, answer, record, path, first, last, json.dumps(sorted(spans)), *hits))
        scores[syntax] = counts
    return scores


def calculate(root):
    """Return the range audit, matched case contrasts and equally weighted case means."""
    if sha256((HERE / "locator_audit.py").read_bytes()).hexdigest() != EXTRACTOR_SHA256:
        raise ValueError("Archived extractor checksum mismatch")
    portal = root / "docs/coauthor-review"
    anchors = selected_ranges(portal)
    positions = [p for p in read(root / "positions.csv") if p["terminal_status"] == "COMPLETE"]
    rounds = defaultdict(set)
    for p in positions:
        rounds[p["case"], p["condition"]].add(p["repetition"])
    if len(positions) != 85 or sum(map(len, rounds.values())) != 85 or len(rounds) != 29:
        raise ValueError("Expected 85 complete positions and 29 distinct case-condition answers")

    ranges, cases, summaries = [], [], []
    scores = {}
    for file in sorted(portal.glob("01_Original_Answers/*/*/*.txt")):
        key = tuple(file.stem.split("-", 1))
        data = file.read_bytes()
        relative = file.relative_to(portal / "01_Original_Answers")
        assessment = portal / "04_Individual_Assessments" / relative.with_suffix(".json")
        if key in scores or sha256(data).hexdigest() != json.loads(assessment.read_bytes())["answer_sha256"]:
            raise ValueError(f"Duplicate or changed answer {file.stem}")
        scores[key] = audit_answer(file.stem, data.decode("utf-8"), anchors[key[0]], ranges)
    if scores.keys() != rounds.keys():
        raise ValueError("Public answers differ from complete case-condition pairs")
    for p in positions:
        hits = scores[p["case"], p["condition"]]["archived"]
        observed = (len(anchors[p["case"]]), hits["containment"], hits["exact"])
        if observed != tuple(int(p[k]) for k in ("opportunities", "located", "exact")):
            raise ValueError(f"Position mismatch for {p['case']} {p['condition']} R{p['repetition']}")

    historical = {(r["case"], r["contrast"], r["rule"]): (int(r["selected_ranges"]), float(r["change_pp"]))
                  for r in read(root / "data/citation-sensitivity.csv")}
    if len(historical) != 42:
        raise ValueError("Incomplete archived citation sensitivity table")
    for syntax in SYNTAXES:
        for rule in RULES:
            for first, second in CONTRASTS:
                changes, pairs = [], 0
                for case in sorted(anchors):
                    left, right = (case, first), (case, second)
                    matched = rounds.get(left, set()) & rounds.get(right, set())
                    if not matched:
                        continue
                    n = len(anchors[case])
                    a, b = scores[left][syntax][rule], scores[right][syntax][rule]
                    change = Fraction(100 * (b - a), n)
                    if syntax == "archived" and rule != "exact":
                        key = (case, f"{first} / {second}", rule)
                        if historical.pop(key, None) != (n, float(change)):
                            raise ValueError(f"Historical case contrast differs for {key}")
                    changes.append(change)
                    pairs += len(matched)
                    cases.append((syntax, rule, first, second, case, len(matched), n, a, b, float(change)))
                summaries.append((syntax, rule, first, second, len(changes), pairs, float(mean(changes))))
    if historical:
        raise ValueError("Unmatched historical case contrasts")
    return {
        "citation_ranges.csv": (("syntax", "answer", "record", "path", "first", "last", "spans", *RULES), ranges),
        "citation_cases.csv": (("syntax", "rule", "first", "second", "case", "complete_pairs",
                                "selected_ranges", "first_hits", "second_hits", "change_pp"), cases),
        "citation_sensitivity.csv": (("syntax", "rule", "first", "second", "cases", "complete_pairs",
                                      "mean_change_pp"), summaries),
    }

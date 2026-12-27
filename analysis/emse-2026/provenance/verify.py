"""Check the published extracts with Python 3.10+, offline, from any directory."""
import csv
import hashlib
import html
import json
import re
from collections import Counter, defaultdict
from itertools import product
from math import isclose
from pathlib import Path
from statistics import mean, median

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
REVIEW = ROOT / "docs/coauthor-review"
RESULTS = HERE.parent / "results"
ARMS = ("C0", "C1-T", "C1-V", "C2")
ROUNDS = ("1", "2", "3")


def check(condition, message):
    if not condition:
        raise ValueError(message)


def rows(name):
    with (HERE / name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def index(records, *keys):
    result = {}
    for row in records:
        identity = tuple(row[k] for k in keys)
        check(identity not in result, f"Duplicate {keys}: {identity}")
        result[identity] = row
    return result


def sha(data):
    return hashlib.sha256(data).hexdigest()


def selection():
    hits = rows("search-results.csv")
    check(set(index(hits, "query", "rank")) ==
          set(product(ROUNDS, map(str, range(1, 21)))), "Search pages")
    urls = {h["pull_request"].lower() for h in hits}
    check(len(urls) == 60 and len({u.split("/pull/")[0] for u in urls}) == 58,
          "Distinct PRs and repositories")
    lo = 0
    totals = Counter()
    for batch in rows("screening-batches.csv"):
        hi = lo + int(batch["results"])
        counts = Counter(h["initial_screen"] for h in hits[lo:hi])
        for name in ("excluded", "unresolved", "candidates"):
            totals[name] += int(batch[name])
        check(counts["candidate"] == int(batch["candidates"]) and
              counts["excluded"] + counts["unresolved"] + counts["excluded_or_unresolved"]
              == int(batch["excluded"]) + int(batch["unresolved"]), "Screening batch totals")
        if not counts["excluded_or_unresolved"]:
            check(counts["excluded"] == int(batch["excluded"]), "Recorded exclusions")
        lo = hi
    check(lo == 60 and totals == dict(excluded=7, unresolved=35, candidates=18),
          "Screening flow")
    candidates = rows("candidates.csv")
    selected = {h["candidate"]: h["pull_request"] for h in hits if h["initial_screen"] == "candidate"}
    check(len(index(candidates, "candidate")) == len(selected) == 18 and
          len({u.split("/pull/")[0].lower() for u in selected.values()}) == 18, "Candidates")
    counts = Counter((c["pathway"], c["decision"]) for c in candidates)
    check(counts == {("pending", "pending"): 6, ("calibration", "calibration"): 2,
                     ("main_check", "excluded"): 2, ("main_check", "included"): 8}, "Decisions")
    packages = index(rows(ROOT / "data/repository-packages.csv"), "case")
    for c in candidates:
        case = c["candidate"]
        check(selected[case] == c["pull_request"] and c["recorded_license"], case)
        check((c["additional_context_recovered"] == "1") == (case in ("CASE12", "CASE16")), case)
        if c["decision"] == "included":
            row = packages[(case,)]
            check(row["pull_request"] == selected[case] and
                  row["base_revision"].endswith("/" + c["base_revision"]), case + " BASE")
    check(len(packages) == 8, "Main cases")
    print("Screening: 60 hits, 7 excluded, 35 unresolved, 18 candidates. "
          "10 main checks yielded 8 cases. 2 calibration and 6 pending.")
    return {c["candidate"] for c in candidates if c["decision"] == "calibration"}, {
        key[0]: rec["repository"] for key, rec in packages.items()}


def qualification(cases):
    budgets = rows(ROOT / "data/context-budgets.csv")
    for b in budgets:
        check(int(b["context_positions"]) - int(b["output_reserve_tokens"]) -
              int(b["margin_positions"]) == int(b["maximum_input_positions"]), "Budget")
    limits = {int(b["context_positions"]): int(b["maximum_input_positions"])
              for b in budgets if b["stage"] == "Test answering"}
    check(limits == {65536: 57328, 98304: 90096}, "Answering budgets")
    machines = ("A", "B")
    probes = index(rows("capacity-probes.csv"), "machine", "case", "trial")
    check(set(probes) == set(product(machines, cases, (*ARMS[:3], "C2_preparatory"))), "Trial grid")
    fields = index(rows("visual-checks.csv"), "machine", "case", "field")
    check(set(fields) == set(product(machines, cases, ("direction", "guard", "qualifier",
                                                      "uncertainty"))), "Visual grid")
    originals = index(rows(RESULTS / "propositions.csv"), "case", "proposition")
    for machine in machines:
        sample = [p for key, p in probes.items() if key[0] == machine]
        check(all(r["fits"] == "1" for r in sample) and
              [sum(int(r["input_tokens"]) <= limits[c] for r in sample)
               for c in (65536, 98304)] == [24, 32], "Capacity " + machine)
        for case in cases:
            records = [r for key, r in fields.items() if key[:2] == (machine, case)]
            prop, = {r["proposition"] for r in records}
            path = ROOT / originals[(case[4:], prop)]["source_path"]
            table = path.read_text(encoding="utf-8")
            block = table.split(f'data-proposition-id="{prop}"', 1)[1].split("</tr>", 1)[0]
            for r in records:
                cell = re.search(r'<td data-field="' + r["field"] + r'"[^>]*><pre>(.*?)</pre>',
                                 block, re.S)
                reference = html.unescape(cell[1])
                check(r["state"] == "returned" and r["exact"] == "1" and r["edits"] == "0" and
                      len(reference) == int(r["reference_length"]) == int(r["returned_length"]) and
                      sha(reference.encode("utf-8")) == r["normalized_return_sha256"],
                      f'{machine} {case} {prop} {r["field"]}')
    for (machine, case, trial), row in probes.items():
        other = probes["A", case, trial]
        check(all(row[k] == other[k] for k in ("input_tokens", "request_sha256")), case + trial)
    print("Per machine: 32/32 trial inputs fit. 32/32 normalized field digests match the tables.")
    return limits[98304]


def schedule(filename, cases, allowed):
    records = rows(filename)
    check(set(index(records, "case", "round", "condition")) == set(product(cases, ROUNDS, ARMS)),
          filename + " schedule")
    settings = json.loads((HERE / "answering-runtime.json").read_text(encoding="utf-8"))["settings"]
    check(settings["positions"] == 98304 and settings["max_output_tokens"] == 8192 and
          settings["requested_seeds"] == [17, 29, 43] and settings["temperature"] == 0, "Settings")
    groups = defaultdict(set)
    for r in records:
        slot = r["slot"]
        check(re.fullmatch(f'{r["case"]}-R{r["round"]}-P[1-4]', slot) and
              int(r["seed"]) == settings["requested_seeds"][int(r["round"])-1], slot)
        for k, required in (("request_sha256", r["status"] != "NOT_STARTED"),
                            ("answer_sha256", r["status"] == "COMPLETE"),
                            ("original_receipt_sha256", True)):
            check(re.fullmatch("[a-f0-9]{64}", r[k]) if required else r[k] == "", slot + " " + k)
        if r["input_tokens"]:
            check(0 < int(r["input_tokens"]) <= allowed, slot + " input")
        if r["status"] == "COMPLETE":
            check(r["finish_reason"] == "stop" and r["input_tokens"] and
                  0 < int(r["completion_tokens"]) <= settings["max_output_tokens"], slot + " output")
            groups[r["case"], r["condition"]].add(r["answer_sha256"])
        else:
            check(not r["completion_tokens"] and not r["finish_reason"], slot + " absent output")
    check(all(len(v) == 1 for v in groups.values()) and
          len({r["answer_sha256"] for r in records if r["answer_sha256"]}) == len(groups),
          "Repeated answers")
    return index(records, "slot"), len(groups)


def main_tokens(cases, limit):
    slots, distinct = schedule("main-tokens.csv", cases, limit)
    runs = index(rows(REVIEW / "02_Evidence_Packages/Run_Index.csv"), "slot")
    positions = index(rows(ROOT / "positions.csv"), "case", "repetition", "condition")
    check(slots.keys() == runs.keys() and distinct == 29 and len(positions) == 96, "Main schedule")
    check(Counter(r["status"] for r in slots.values()) ==
          dict(COMPLETE=85, INTERRUPTED_NO_RESPONSE=2, NOT_STARTED=9), "Status totals")
    paired, messages = defaultdict(dict), {}
    for key, row in slots.items():
        rec = runs[key]
        case, arm, rnd = row["case"], row["condition"], row["round"]
        check(all(rec[k] == row[k] for k in ("case", "condition", "round", "seed", "status")) and
              positions[case, rnd, arm]["terminal_status"] == row["status"], row["slot"])
        for label in ("request", "answer"):
            path = rec[label + "_path"]
            digest = row[label + "_sha256"]
            check((sha((REVIEW / path).read_bytes()) == digest) if path else not digest,
                  row["slot"] + " " + label)
        if rec["request_path"]:
            req = json.loads((REVIEW / rec["request_path"]).read_bytes())
            check(req["model"] == "emse-r8-resq6" and req["temperature"] == 0 and
                  req["max_tokens"] == 8192 and req["seed"] == int(row["seed"]), row["slot"])
            messages[case, rnd, arm] = req["messages"]
        if row["status"] == "COMPLETE":
            paired[case, rnd][arm] = int(row["input_tokens"])
    check(len(messages) == 87, "Request count")
    for (case, rnd, arm), msg in messages.items():
        base = messages[case, rnd, "C0"]
        common = base[1]["content"]
        check(msg[0] == base[0] and msg[1]["content"][:len(common)] == common, f"{case} {rnd} {arm}")
    check([max(int(r[k] or -1) for r in slots.values()) for k in
           ("input_tokens", "completion_tokens")] == [87130, 2378], "Main token maxima")
    differences = defaultdict(list)
    for (case, rnd), group in sorted(paired.items()):
        if {"C0", "C2"} <= group.keys():
            differences[case].append(group["C2"] - group["C0"])
    print("Main: 96 slots, 87 request hashes, 85 answer hashes, 29 distinct texts.")
    for case, values in differences.items():
        print(f"  {cases[case]}: {len(values)} complete C0/C2 pairs, differences {values}")
    check(len(differences) == 5 and sum(map(len, differences.values())) == 14 and
          all(len(set(v)) == 1 for v in differences.values()), "Paired token counts")
    value = median(mean(v) for v in differences.values())
    check(value == 3506, "Median C2 increment")
    print(f"Median of the five within-case increments: {value:,} input tokens.")


def turnex():
    items = rows(RESULTS / "judgments.csv")
    focal = [r for r in items if r["item"] == "EMSE-03-03"]
    check(len(focal) == 4 and {r["answer"] for r in focal} == {"CASE03-" + a for a in ARMS},
          "Turnex conditions")
    for r in focal:
        record = json.loads((ROOT / r["assessment_path"]).read_bytes())
        item, = (j for j in record["item_judgments"] if j["item_id"] == r["item"])
        check(item["stance"] == "SUPPORTED" and r["stance"] == "supported" and
              r["outcome"] == "match", r["answer"])
    scenarios = index(rows(RESULTS / "turnex_sensitivity.csv"), *ARMS)
    check(set(scenarios) == set(product("01", repeat=4)), "Turnex scenarios")
    values = [float(r["mean_change_pp"]) for r in scenarios.values()]
    check([round(min(values), 1), round(max(values), 1)] == [24.1, 28.2] and
          isclose(float(scenarios[("1",)*4]["mean_change_pp"]),
                  float(scenarios[("0",)*4]["mean_change_pp"])), "Sensitivity bounds")
    print("Turnex: four reconciled matches. 16 sensitivity scenarios, 24.1 to 28.2 pp.")


def main():
    for line in (HERE / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        digest, path = line.split("  ", 1)
        check(sha((HERE / path).read_bytes()) == digest, "Extract checksum mismatch: " + path)
    calibration, cases = selection()
    limit = qualification(cases)
    trials, distinct = schedule("calibration.csv", calibration, limit)
    check(len(trials) == 24 and all(r["status"] == "COMPLETE" for r in trials.values())
          and distinct == 8 and calibration.isdisjoint(cases), "Separate calibration")
    print("Calibration: 24 complete calls, 8 distinct answer digests, no main case.")
    main_tokens(cases, limit)
    turnex()


if __name__ == "__main__":
    main()

"""Rebuild the manuscript results from archived assessments and reviewed annotations."""
import argparse
import csv
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import product
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PORTAL = ROOT / "docs/coauthor-review"
sys.path.insert(0, str(ROOT / "plots"))
from reproduce_repository_contrasts import CONTRASTS, REPOSITORIES, analyse

CONDITIONS = ("C0", "C1-T", "C1-V", "C2")
STATES = ("match", "disagreement", "unratable", "omitted")


def require(test, message):
    if not test:
        raise ValueError(message)


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as source:
        return list(csv.DictReader(source))


def unique(rows, field):
    result = {r[field]: r for r in rows}
    require(len(result) == len(rows), f"Duplicate {field}")
    return result


def build(out):
    out.mkdir(parents=True, exist_ok=True)

    def save(name, columns, rows):
        with (out / (name + ".csv")).open("w", encoding="utf8", newline="") as dest:
            writer = csv.writer(dest, lineterminator="\n")
            writer.writerow(columns.split())
            writer.writerows(rows)

    items = unique([i for p in sorted(PORTAL.glob("03_Evaluation_References/CASE*.json"))
                    for i in json.loads(p.read_bytes())["items"]], "id")
    labels = unique(read(HERE / "provisional/overlap_codes.csv"), "item")
    require(items.keys() == labels.keys() and len(items) == 63, "Item annotation IDs")
    propositions = {}
    for p in sorted(PORTAL.glob("05_Supplementary_Evidence/C1-T_Text_Tables/*/C1-T.html")):
        for pid in re.findall(r'<tr data-proposition-id="([^"]+)">', p.read_text(encoding="utf8")):
            key = (p.parent.name[4:6], pid)
            require(key not in propositions, f"Duplicate proposition {key}")
            propositions[key] = p.relative_to(ROOT).as_posix()
    require(len(propositions) == 39, "Proposition count")
    save("propositions", "case proposition source_path", [(*k,v) for k,v in propositions.items()])
    for i, r in labels.items():
        require(r["case"] == items[i]["case_key"] and r["group"] in ("D","P","I")
                and all((r["case"], p) in propositions for p in r["relevant_rows"].split(",")), i)

    slots = read(ROOT / "positions.csv")
    require(len({(r["case"],r["condition"],r["repetition"]) for r in slots}) == len(slots) == 96, "Schedule IDs")
    complete = defaultdict(list)
    for r in slots:
        if r["terminal_status"] == "COMPLETE":
            complete[r["case"] + "-" + r["condition"]].append(r)
        else:
            require(not any(r[k] for k in ("focal_items","located","reference_matches","fidelity")), "Unavailable measurements")
    codes = unique(read(HERE / "provisional/failure_codes.csv"), "answer")
    def paths_by_id(pattern):
        paths = list(PORTAL.glob(pattern))
        indexed = {p.stem:p for p in paths}
        require(len(indexed)==len(paths), "Duplicate file ID in "+pattern)
        return indexed

    texts = paths_by_id("01_Original_Answers/*/*/*.txt")
    records = paths_by_id("04_Individual_Assessments/*/*/*.json")
    require(records.keys() == complete.keys() == codes.keys() == texts.keys() and len(records)==29, "Answer IDs")
    states, metrics, trace, ratings = {}, {}, [], defaultdict(list)
    failure_sources = []
    for aid,p in sorted(records.items()):
        a = json.loads(p.read_bytes())
        case, condition = aid.split("-",1)
        require((a["answer_id"],a["repository_case"],a["condition"]) == (aid,case,condition), aid)
        require(hashlib.sha256(texts[aid].read_bytes()).hexdigest() == a["answer_sha256"], aid+" hash")
        judges = unique(a["item_judgments"], "item_id")
        require(set(judges) == {i for i,r in items.items() if r["case_key"]==case[4:]}, aid+" focal IDs")
        scores = {r["dimension"]:r["score"] for r in a["whole_answer_ratings"]}
        require(all(v in (0,1,2) for v in scores.values()), aid+" rating scale")
        matched, totals = Counter(), Counter()
        for i,j in judges.items():
            ref = items[i]["final_author_label_English"]
            stance = j["stance"].lower()
            state = "match" if stance == ref else {"absent":"omitted","unratable":"unratable",
                      "supported":"disagreement","contradicted":"disagreement"}[stance]
            states[i,condition] = state
            kind = items[i]["kind_English"]
            metric = {"written_test_expectation":"written_expectation_agreement","static_fact":"code_agreement",
                      "static_relationship":"code_agreement"}.get(kind,"other")
            for k in ("overall_item_agreement",metric):
                matched[k] += state=="match"
                totals[k] += 1
            trace.append((aid,i,kind,ref,stance,state,labels[i]["group"],labels[i]["relevant_rows"],p.relative_to(ROOT).as_posix()))
        row = complete[aid][0]
        for repeat in complete[aid]:
            for field in ("exact","located","opportunities","focal_items","reference_matches","traceability","fidelity"):
                require(repeat[field]==row[field], aid+" repetitions differ")
        require(int(row["reference_matches"])==matched["overall_item_agreement"] and int(row["focal_items"])==len(judges)
                and all(int(row[k])==scores[k] for k in ("fidelity","traceability")),aid+" position/assessment discrepancy")
        metrics[aid] = {k:Fraction(matched[k],v) for k,v in totals.items()}
        metrics[aid].update(citation_coverage=Fraction(int(row["located"]),int(row["opportunities"])),fidelity=scores["fidelity"])
        precision = "exact" if int(row["exact"]) else "contained_only" if int(row["located"]) else "none"
        ratings[precision].append(scores)
        code = codes[aid]["codes"]
        require(set(code)<=set("OECSFXTPK") and len(code)==len(set(code)), aid+" failure codes")
        fidelity = unique(a["whole_answer_ratings"], "dimension")["fidelity"]
        failure_sources.append([aid,code,fidelity["score"],texts[aid].relative_to(ROOT).as_posix(),
                                json.dumps(fidelity["answer_lines_as_recorded"]),p.relative_to(ROOT).as_posix()])
    save("failure_sources","answer codes whole_answer_fidelity answer_path answer_lines_as_recorded assessment_path",failure_sources)
    save("judgments","answer item kind reference stance outcome overlap_group proposition_ids assessment_path",trace)
    save("answer_measures","answer citation_coverage overall_item_agreement written_expectation_agreement code_agreement fidelity",
         [(aid,*[m.get(k,"") for k in ("citation_coverage","overall_item_agreement","written_expectation_agreement","code_agreement","fidelity")]) for aid,m in metrics.items()])
    shared = {i for i in items if (i,"C2") in states}
    require(len(shared)==32 and len(states)==221,"Focal judgment denominators")
    outcomes = []
    for c in CONDITIONS:
        for scope,subset in (("all",items),("shared",shared)):
            if scope=="all" and c=="C2":
                continue
            counts = Counter(states[i,c] for i in subset)
            outcomes.append([scope,c,*[counts[s] for s in STATES],len(subset)])
    save("results-outcomes","scope condition match disagreement unratable omitted total",outcomes)
    moves = Counter((states[i,"C0"],states[i,"C1-T"]) for i in items)
    save("item_transitions","C0 C1-T items", [(*k,v) for k,v in sorted(moves.items())])
    save("results-fidelity","citation_precision answers traceability_0 traceability_1 traceability_2 fidelity_0 fidelity_1 fidelity_2",
         [(g,len(rs),*[sum(r[k]==n for r in rs) for k in ("traceability","fidelity") for n in range(3)]) for g,rs in ratings.items()])
    overlap = []
    for group in ("D","P","I","*"):
        subset = [i for i in items if group=="*" or labels[i]["group"]==group]
        overlap.append([group,len(subset),*[sum(states[i,c]=="match" for i in subset) for c in CONDITIONS[:3]],
                        *[sum((states[i,"C0"]=="match",states[i,"C1-T"]=="match")==pair for i in subset) for pair in [(False,True),(True,False)]]])
    save("results-overlap","group items C0 C1-T C1-V gained_T lost_T",overlap)
    save("results-failures","code answers C0 C1-T C1-V C2",
         [(k,sum(k in r["codes"] for r in codes.values()),*[sum(k in r["codes"] for aid,r in codes.items() if aid[7:]==c) for c in CONDITIONS]) for k in "OECSFXTPK"])
    contrasts, coincidence, transitions, case_rows = [],[],[],[]
    paired = analyse(ROOT / "positions.csv")
    for a,b in CONTRASTS:
        cases = [case for case in REPOSITORIES if case+"-"+b in metrics and case+"-"+a in metrics]
        pairs = [(metrics[case+"-"+a],metrics[case+"-"+b]) for case in cases]
        profile = paired[a+" / "+b]
        for case in cases:
            change = profile["cases"][REPOSITORIES[case]]
            case_rows.append([a,b,case,change["pairs"],float(change["reference_matches"]),float(change["located"])])
        contrasts.append([a,b,len(cases),profile["pairs"],*[round(100*float(mean(p[n]["overall_item_agreement"] for p in pairs)),1) for n in (0,1)],
                          *[round(float(mean(profile["cases"][REPOSITORIES[c]][k] for c in cases)),1) for k in ("reference_matches","located")]])
        for k in ("citation_coverage","overall_item_agreement","written_expectation_agreement","code_agreement"):
            eligible = [(x,y) for x,y in pairs if k in x and k in y]
            gains = [(x,y) for x,y in eligible if x[k]<y[k]]
            both = sum(x["fidelity"]<y["fidelity"] for x,y in gains)
            coincidence.append([a,b,k,both,len(gains),len(eligible),f"{both}/{len(gains)}" if gains else "-"])
        for k in "OECSFXTPK":
            changes = Counter((k in codes[c+"-"+a]["codes"],k in codes[c+"-"+b]["codes"]) for c in cases)
            transitions.append([k,a,b,len(cases),*[changes[p] for p in ((1,1),(1,0),(0,1),(0,0))]])
    save("results-contrasts","first second cases pairs first_item_pct second_item_pct item_change_pp citation_change_pp",contrasts)
    save("case_contrasts","first second case complete_pairs item_change_pp citation_change_pp",case_rows)
    save("results-fidelity-changes","first second metric both_improved metric_improved eligible ratio",coincidence)
    save("failure_transitions","code left right cases both left_only right_only neither",transitions)

    overlap_sensitivity = []
    for scope in ("all", "without_Railbench"):
        subset = [i for i in items if scope == "all" or items[i]["case_key"] != "13"]
        gains = [i for i in subset if states[i,"C0"] != "match" and states[i,"C1-T"] == "match"]
        inferred = [i for i in subset if labels[i]["group"] == "I"]
        overlap_sensitivity.append([scope,len(gains),sum(labels[i]["group"] == "D" for i in gains),
                                    len(inferred),*[sum(states[i,c] == "match" for i in inferred) for c in CONDITIONS[:2]]])
    save("overlap_sensitivity","scope gains direct_gains inference_items C0_inference_matches C1-T_inference_matches",overlap_sensitivity)
    sensitivity = []
    citation = read(ROOT / "data/citation-sensitivity.csv")
    host_exclusions = {("CASE15","3"), ("CASE17","3")}
    for a,b in CONTRASTS:
        changes = [r for r in case_rows if r[:2] == [a,b]]
        for _,_,case,*_ in changes:
            sensitivity.append([a,b,"overall_item_agreement","omit_"+case,
                                mean(r[4] for r in changes if r[2] != case)])
        for rule in ("overlap","containment"):
            values = [float(r["change_pp"]) for r in citation if r["contrast"] == f"{a} / {b}" and r["rule"] == rule]
            require(len(values) == len(changes), "Citation sensitivity case count")
            sensitivity.append([a,b,"citation_coverage",rule,mean(values)])
        host_changes = []
        for _,_,case,*_ in changes:
            def rounds(condition):
                return {r["repetition"] for r in complete[case+"-"+condition] if (case,r["repetition"]) not in host_exclusions}
            if rounds(a) & rounds(b):
                host_changes.append(metrics[case+"-"+b]["citation_coverage"] - metrics[case+"-"+a]["citation_coverage"])
        sensitivity.append([a,b,"citation_coverage","exclude_host_changes",float(100*mean(host_changes))])
    save("contrast_sensitivity","first second metric analysis change_pp",sensitivity)
    guarded = [i for i in items if items[i]["case_key"] == "03" and i != "EMSE-03-01"]
    require(sum((states[i,"C1-T"]=="match") - (states[i,"C0"]=="match") for i in guarded)==1, "Guarded seeder sensitivity")
    nonproduction_item = "EMSE-03-03"
    require(all(states[nonproduction_item, c] == "match" for c in CONDITIONS),
            "Non-production judgments")
    turnex = "CASE03"
    turnex_items = sum(item["case_key"] == turnex[4:] for item in items.values())
    baseline_vs_table = paired["C0 / C1-T"]
    turnex_change = baseline_vs_table["cases"][REPOSITORIES[turnex]]["reference_matches"]
    mean_change = mean(case["reference_matches"] for case in baseline_vs_table["cases"].values()
                       if case is not None)
    turnex_sensitivity = []
    # One distinct answer per condition supplies the judgment for all its complete rounds.
    # Each eligible case contributes equally to the overall contrast.
    for scenario in product((0, 1), repeat=len(CONDITIONS)):
        baseline_match, table_match = scenario[:2]
        turnex_delta = 100 * Fraction(table_match - baseline_match, turnex_items)
        turnex_sensitivity.append([
            nonproduction_item, *scenario, float(turnex_change + turnex_delta),
            float(mean_change + turnex_delta / baseline_vs_table["repositories"]),
        ])
    save("turnex_sensitivity", "item C0 C1-T C1-V C2 turnex_change_pp mean_change_pp",
         turnex_sensitivity)
    uncertain = [i for i in items if items[i]["final_author_label_English"] == "indeterminate"]
    require(len(uncertain)==2 and all(items[i]["case_key"]=="13" and state=="omitted"
            for (i,c),state in states.items() if i in uncertain), "Indeterminate items")
    require(Counter(r["terminal_status"] for r in slots) ==
            {"COMPLETE":85,"NOT_STARTED":9,"INTERRUPTED_NO_RESPONSE":2}, "Position status totals")
    require(all(r["condition"]=="C2" for r in slots if r["terminal_status"]=="NOT_STARTED"), "Preparation gaps")
    require(len({i for _,i,kind,*_ in trace if kind == "written_test_expectation"})==20
            and len({i for _,i,kind,*_ in trace if kind in ("static_fact","static_relationship")})==24,
            "Distinct item group sizes")
    expected_profile = {(r["case"],r["contrast"]):r for r in read(ROOT/"data/repository-contrasts.csv")}
    for first,second,case,n,item,citation_change in case_rows:
        historical = expected_profile[case,first+" / "+second]
        require((int(historical["complete_pairs"]),float(historical["item_agreement_change_pp"]),
                 float(historical["citation_change_pp"])) == (n,item,citation_change), case+" Figure 3")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=HERE/"results")
    parser.add_argument("--verify",action="store_true",help="Recalculate and compare every published CSV")
    args = parser.parse_args()
    if args.verify:
        with TemporaryDirectory() as temp:
            scratch = Path(temp)
            build(scratch)
            require({p.name for p in scratch.iterdir()}=={p.name for p in args.output.glob("*.csv")},"Output inventory")
            for p in scratch.iterdir():
                require(read(p)==read(args.output/p.name),p.name+" differs")
            print(f"Verified {len(list(scratch.iterdir()))} recalculated outputs.")
    else:
        build(args.output)

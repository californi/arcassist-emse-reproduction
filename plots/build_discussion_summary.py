"""Derive the denominators and render the Discussion's study-results map."""
import csv
from fractions import Fraction
from pathlib import Path
from statistics import mean

from reproduce_shared_cases import analyse

PACKAGE = Path(__file__).resolve().parents[1]

def read_csv(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))

def percentage(x):
    return f"{float(x):.1f}".removesuffix(".0") + r"\%"

def mean_pct(x):
    return f"{float(x):.1f}" + r"\%"

def pp(x):
    return f"{float(x):+.1f}"

def derive():
    positions = read_csv(PACKAGE / "positions.csv")
    complete = {(r["case"],r["condition"],r["repetition"]):r for r in positions if r["terminal_status"] == "COMPLETE"}
    first = {(k,a):record for (k,a,r),record in complete.items() if r=="1"}
    shared = analyse(PACKAGE / "positions.csv")
    eligible = shared["eligible_cases"]
    all_cases = sorted(k for (k,a) in first if a=="C0")
    assert (len(complete),len(first),len(all_cases),len(eligible)) == (85,29,8,5)
    repo_cases=read_csv(PACKAGE/"data/repository-packages.csv")
    assert sum(r["c2_preparation"]=="accepted" for r in repo_cases)==len(eligible)
    counts = {}
    entries=[]
    def record(key,n,den,scope,provenance):
        pct=Fraction(n*100,den)
        counts[key]=(n,den,pct)
        entries.append((key,scope,n,den,float(pct),"percent",provenance))
    def aggregate(key,amount,scope,unit,provenance):
        entries.append((key,scope,"","",float(amount),unit,provenance))
    with (PACKAGE/"data/source-record-summary.csv").open(newline="") as f:
        source={r["metric"]:r for r in csv.DictReader(f)}
    def source_pair(key):
        return int(source[key]["numerator"]),int(source[key]["denominator"])
    assert source_pair("saved_requests")==(len(complete),len(complete))
    record("saved_requests",*source_pair("saved_requests"),"complete main-study answers","Saved request audit")
    record("c2_available",len(eligible),len(all_cases),"repository evidence packages","Preparation outcomes and paired ledger")
    record("c2_fact_paths",*source_pair("c2_fact_paths"),"distinct fact entries from five accepted descriptions","Preparation fact audit")
    source_counts = {key:int(source[key]["numerator"]) for key in
                     ("source_paths","proposed_components","proposed_relationships")}
    matched, checked = source_pair("matching_variants")
    assert matched == checked
    source_counts["matching_variants"] = matched
    record("matching_variants",matched,checked,"runnable variants compared with C0 in the same case and round","Source audit (M2)")
    for key in ("source_paths","proposed_components","proposed_relationships"):
        aggregate(key,source_counts[key],source[key]["source"],"count","source-record-summary.csv")
    c2=[first[c,"C2"] for c in eligible]
    record("c2_citations",sum(int(r["located"])>0 for r in c2),len(c2),"distinct C2 texts","positions.csv")
    record("c2_fidelity_zero",sum(int(r["fidelity"])==0 for r in c2),len(c2),"distinct C2 texts","positions.csv")
    contrasts=(("C0","C1-T"),("C1-T","C1-V"),("C0","C2"))
    def share(r,n,d):
        return Fraction(int(r[n]),int(r[d]))
    pairs=[]
    item_results = {(r["metric"],r["first_condition"],r["second_condition"]):r
                    for r in read_csv(PACKAGE/"data/gqm-item-summary.csv")}
    comparison_counts=[]
    for left,right in contrasts:
        key=f"{left} / {right}"
        cases=all_cases if right!="C2" else eligible
        values=[Fraction(100)*mean(share(first[c,arm],"reference_matches","focal_items") for c in cases) for arm in (left,right)]
        delta=values[1]-values[0]
        n_pairs=sum(1 for c,a,r in complete if a==left and (c,right,r) in complete)
        pairs.append((key,len(cases),n_pairs,*values,delta))
        higher_fidelity = sum(int(first[c,right]["fidelity"])>int(first[c,left]["fidelity"]) for c in cases)
        comparison_counts.append((item_results["M5",left,right],item_results["M6",left,right],higher_fidelity))
        record("higher_fidelity",higher_fidelity,len(cases),key,"positions.csv (M7)")
        scope=f"{key}, {len(cases)} repository cases, {n_pairs} complete pairs"
        for measure,x in zip(("first agreement","second agreement","agreement change"),(*values,delta)):
            aggregate(measure,x,scope,"percentage points" if measure=="agreement change" else "percent","positions.csv")
    for arm,increments in shared["percentages_by_condition"].items():
        for metric,amount in increments.items():
            aggregate(metric,amount,f"{arm} on the five C2-eligible cases","percent","positions.csv")
    for example in ("item_agreement","contained_coverage"):
        aggregate(example,shared["baseline_other_cases"][example],"C0 on the other three cases","percent","positions.csv")
    record("table_items",sum(int(first[c,"C1-T"]["reference_matches"])>int(first[c,"C0"]["reference_matches"]) for c in all_cases),len(all_cases),"repository cases with a gain in item matches","positions.csv")
    record("table_fidelity",sum(int(first[c,"C1-T"]["fidelity"])>int(first[c,"C0"]["fidelity"]) for c in all_cases),len(all_cases),"repository cases with a gain in fidelity","positions.csv")
    for key,c,a,n,d in (
        ("gamers_c0","CASE15","C0","reference_matches","focal_items"),
        ("gamers_table","CASE15","C1-T","reference_matches","focal_items"),
        ("aiven_c2","CASE14","C2","reference_matches","focal_items"),
        ("turnex_exact","CASE03","C1-T","exact","opportunities"),
    ):
        r=first[c,a]
        record(key,int(r[n]),int(r[d]),f"{c}, {a}, round 1 representative of identical answers","positions.csv")
    assert counts["gamers_c0"]==counts["gamers_table"]
    with (PACKAGE/"data/discussion-summary.csv").open("w",newline="") as f:
        out=csv.writer(f)
        out.writerow(("measurement","scope","numerator","denominator","value","unit","provenance"))
        out.writerows(entries)
    return counts,pairs,shared,source_counts,comparison_counts


def render(counts,pairs,shared,source_counts,comparison_counts):
    def value(key):
        n,d,pct=counts[key]
        return f"{percentage(pct)} ({n}/{d})"

    lines = [r"\begin{tikzpicture}[x=1mm,y=1mm,",
             r" panel/.style={anchor=west,font=\sffamily\small\bfseries,inner sep=0pt},",
             r" left/.style={anchor=west,font=\sffamily\footnotesize,inner sep=0pt},",
             r" cell/.style={font=\sffamily\footnotesize,inner sep=0pt,align=center},",
             r" note/.style={anchor=north west,inner xsep=1.1mm,inner ysep=1.1mm,font=\sffamily\footnotesize,align=left,",
             r"   text width=40.4mm,draw=black!32,fill=black!5,line width=.4pt}]"]

    def put(x,y,copy,style="left"):
        lines.append(fr"\node[{style}] at ({x},{y}) {{{copy}}};")

    def rule(y):
        lines.append(fr"\draw[black!34,line width=.4pt] (0,{y})--(132,{y});")

    def shade(y1,y2):
        lines.append(fr"\fill[black!6] (0,{y1}) rectangle (132,{y2});")

    put(0,0,r"A. What the model received \enspace (RQ-A1 and RQ-A2)","panel")
    shade(-3,-20)
    put(1,-6.2,fr"\textbf{{M1}} {source_counts['source_paths']} code or test paths in C0")
    put(69,-6.2,fr"\textbf{{M2}} All {source_counts['matching_variants']} runnable variants kept their C0 sources")
    put(1,-11.15,fr"\textbf{{M3}} C2 descriptions accepted in {value('c2_available')} of cases")
    put(69,-11.15,fr"\textbf{{M4}} {source_counts['proposed_components']} proposed components and {source_counts['proposed_relationships']} relationships")
    put(1,-16.1,fr"{value('saved_requests')} of complete answers had requests")
    put(69,-16.1,fr"Source paths for {value('c2_fact_paths')} of C2 fact entries")

    put(0,-25,r"B. What the answers cited and matched on the same five cases \enspace (RQ-A3)","panel")
    column_centres=(51,74,97,120)
    for x,arm,addition in zip(column_centres,shared["percentages_by_condition"],
                              ("Baseline","Table","Images","Description"),strict=True):
        put(x,-32,fr"\textbf{{{arm}}}\\{addition}","cell")
    for y,label,key in (
        (-39,"Contained citation coverage","contained_coverage"),
        (-43,"Exact citation coverage","exact_coverage"),
        (-47,"Agreement on all scored items","item_agreement"),
    ):
        if y != -43:
            shade(y+1.8,y-1.8)
        put(1,y,label)
        for x,values in zip(column_centres,shared["percentages_by_condition"].values(),strict=True):
            put(x,y,mean_pct(values[key]),"cell")

    other=shared["baseline_other_cases"]
    put(1,-52,fr"C0 on the other three cases had {mean_pct(other['contained_coverage'])} contained coverage and {mean_pct(other['item_agreement'])} agreement.")

    put(0,-58,r"C. What changed between paired answers \enspace (RQ-A3)","panel")
    pair_centres=(62,89,116)
    for x,(key,cases,n_pairs,*_) in zip(pair_centres,pairs,strict=True):
        put(x,-65,fr"\textbf{{{key}}}\\{n_pairs} pairs, {cases} cases","cell")
    rule(-69.5)
    for y,label in (
        (-72.3,"All scored items (case mean)"),
        (-76.4,"Change in mean (points)"),
        (-80.5,r"\textbf{M5} Written expectations"),
        (-84.6,r"\textbf{M6} Code facts and relationships"),
        (-88.7,r"\textbf{M7} Cases with higher fidelity"),
    ):
        put(1,y,label)
    for x,(_,cases,_,before,after,delta),(m5,m6,higher_fidelity) in zip(pair_centres,pairs,comparison_counts,strict=True):
        put(x,-72.3,fr"{mean_pct(before)} $\to$ {mean_pct(after)}","cell")
        put(x,-76.4,pp(delta),"cell")
        for y,row in ((-80.5,m5),(-84.6,m6)):
            n=row["applicable_items"]
            put(x,y,fr"{row['first_matches']}/{n} $\to$ {row['second_matches']}/{n}","cell")
        put(x,-88.7,f"{higher_fidelity}/{cases}","cell")
    rule(-91)
    put(1,-94.4,fr"C1-T gained item matches in {value('table_items')} of cases, and fidelity in {value('table_fidelity')}.")
    put(1,-98.4,fr"In C2, {value('c2_citations')} of distinct texts had a contained citation. All five had fidelity~0.")

    for x,key,name,detail in (
        (0,"gamers_table","Gamers, C0 and C1-T","of items matched in both. The table gained a test item and lost a code item."),
        (44.8,"aiven_c2","Aiven, C2","of items matched. The answer put the check on the wrong object."),
        (89.6,"turnex_exact","Turnex, C1-T","of ranges cited exactly. The answer overstated what the guard ensured."),
    ):
        put(x,-102,fr"\textbf{{{name}}}\\{value(key)} {detail}","note")

    lines.append(r"\end{tikzpicture}")
    return "\n".join(lines)+"\n"


if __name__=="__main__":
    print(render(*derive()),end="")

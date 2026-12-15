"""Derive case-level figure inputs from the public positions and overlap audit counts."""
import csv
from fractions import Fraction
from pathlib import Path
from statistics import mean

from reproduce_repository_contrasts import REPOSITORIES, analyse

PACKAGE = Path(__file__).resolve().parents[1]
CONTRASTS = ("C0 / C1-T", "C1-T / C1-V", "C0 / C2")

def write(path, fields, rows):
    with path.open("w",newline="") as stream:
        out = csv.writer(stream)
        out.writerow(fields)
        out.writerows(rows)

def derive():
    case_report=analyse(PACKAGE/"positions.csv")
    with (PACKAGE/"positions.csv").open(newline="") as stream:
        reference = {r["case"]:int(r["opportunities"]) for r in csv.DictReader(stream)
                     if r["terminal_status"]=="COMPLETE"}
    data=PACKAGE/"data"
    with (data/"overlap-audit-counts.csv").open(newline="") as stream:
        overlap={(r["contrast"],r["repository"]):int(r["range_count_change"])
                 for r in csv.DictReader(stream)}
    out_citation = []
    out_repository = []
    out_omission = []
    for contrast in CONTRASTS:
        by_case=case_report[contrast]["cases"]
        for case_id,name in REPOSITORIES.items():
            result=by_case[name]
            if result is None:
                assert (contrast,name) not in overlap
                out_repository += [(case_id,name,contrast,0,"","")]
                continue
            out_repository += [(case_id,name,contrast,result["pairs"],float(result["located"]),float(result["reference_matches"]))]
            out_citation += [(case_id,name,contrast,"containment",reference[case_id],float(result["located"]))]
            d=overlap[contrast,name]
            out_citation += [(case_id,name,contrast,"overlap",reference[case_id],float(100*Fraction(d,reference[case_id])))]
    eligible={name:r["reference_matches"] for name,r in case_report["C0 / C2"]["cases"].items() if r is not None}
    for omission in (None,*eligible):
        retained=[v for name,v in eligible.items() if name!=omission]
        out_omission += [(omission or "None",len(retained),float(mean(retained)))]
    write(data/"citation-sensitivity.csv",
          ("case","repository","contrast","rule","selected_ranges","change_pp"),out_citation)
    write(data/"repository-contrasts.csv",
          ("case","repository","contrast","complete_pairs","citation_change_pp","item_agreement_change_pp"),out_repository)
    write(data/"omission-sensitivity.csv",
          ("omitted_repository","retained_cases","mean_change_pp"),out_omission)

if __name__=="__main__":
    derive()

"""Export the counts used by the Railbench and scheduled-position diagrams."""
from collections import Counter
import csv
from pathlib import Path

PACKAGE=Path(__file__).resolve().parents[1]
with (PACKAGE/"positions.csv").open(newline="") as input_csv:
    rows=list(csv.DictReader(input_csv))
states=Counter(row["terminal_status"] for row in rows)
assert states=={"COMPLETE":85,"INTERRUPTED_NO_RESPONSE":2,"NOT_STARTED":9}
complete={(row["case"], row["repetition"], row["condition"]): row
          for row in rows if row["terminal_status"]=="COMPLETE"}
result=[
    ("Scheduled positions","main","scheduled",len(rows),"positions"),
    ("Scheduled positions","main","runnable",len(rows)-states["NOT_STARTED"],"positions"),
    ("Scheduled positions","main","complete",states["COMPLETE"],"answers"),
    ("Scheduled positions","main","preparation gap",states["NOT_STARTED"],"positions"),
    ("Scheduled positions","main","interruption",states["INTERRUPTED_NO_RESPONSE"],"positions"),
]
for first,second in (("C0","C1-T"),("C1-T","C1-V"),("C0","C2")):
    eligible=[(case,rep) for case,rep,condition in complete if condition==first and (case,rep,second) in complete]
    result += [("Scheduled positions",f"{first} / {second}","eligible",len(eligible),"pairs"),
               ("Scheduled positions",f"{first} / {second}","eligible",len({case for case,_ in eligible}),"repository cases")]
for arm in ("C0","C1-T"):
    a=complete["CASE13","1",arm]
    result += [("Railbench round 1",arm,"cited within",int(a["located"]),"ranges"),
               ("Railbench round 1",arm,"selected",int(a["opportunities"]),"ranges"),
               ("Railbench round 1",arm,"citation coverage",100*int(a["located"])/int(a["opportunities"]),"percent")]
with (PACKAGE/"data/figure-counts.csv").open("w",newline="") as output_csv:
    writer=csv.writer(output_csv)
    writer.writerow(("figure","group","measure","value","unit"))
    writer.writerows(result)

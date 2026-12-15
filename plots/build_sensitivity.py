"""Render the manuscript sensitivity plot from the derived CSV files."""
import csv
from pathlib import Path
from statistics import median, quantiles

PACKAGE = Path(__file__).resolve().parents[1]
CONTRASTS = ("C0 / C1-T", "C1-T / C1-V", "C0 / C2")
RULES = ("containment", "overlap")

def read(name):
    with (PACKAGE / "data" / name).open(newline="") as stream:
        return list(csv.DictReader(stream))

def figure(citations, omission):
    lines = [
        r"\begin{tikzpicture}[x=1mm,y=1mm,",
        r"  label text/.style={font=\sffamily\footnotesize,inner sep=.5mm},",
        r"  pane/.style={label text,anchor=west,font=\sffamily\small\bfseries},",
        r"  guide/.style={draw=black!30,line width=.4pt}]",
        r"\node[pane] at (0,0) {A. Citation coverage};",
        r"\node[label text,anchor=west] at (0,-5) {Change in percentage points per repository case};",
        r"\node[pane] at (85,0) {B. C0/C2 item agreement};",
        r"\node[label text,anchor=west] at (85,-5) {Mean change after omitting one case};",
        r"\draw[guide] (82,3)--(82,-54);",
    ]

    def left(value):
        return 54 + value * .229

    for tick in (-100,-50,0,50,100):
        x = left(tick)
        lines += [fr"\draw[guide{' ,dashed' if tick == 0 else ''}] ({x:g},-10)--({x:g},-49.7);",
                  fr"\node[label text] at ({x:g},-53) {{{tick}}};"]
    for row, contrast in enumerate(CONTRASTS):
        subset = [r for r in citations if r["contrast"] == contrast]
        values = {rule:[float(r["change_pp"]) for r in subset if r["rule"] == rule] for rule in RULES}
        assert all(len(v) == (5 if row == 2 else 8) for v in values.values())
        y1 = -14 - row * 13
        lines.append(fr"\node[label text,anchor=west] at (0,{y1-2.75:g}) {{{contrast}}};")
        for index, rule in enumerate(RULES):
            samples = values[rule]
            low_q, _, high_q = quantiles(samples,n=4,method="inclusive")
            med = median(samples)
            y = y1 - 5.5 * index
            rule_label = "C" if index == 0 else "O"
            fill = "black!12" if index == 0 else "white"
            lines += [fr"\node[label text] at (25,{y:g}) {{{rule_label}}};",
                      fr"\draw[black!70] ({left(min(samples)):g},{y:g})--({left(max(samples)):g},{y:g});",
                      fr"\draw[fill={fill}] ({left(low_q):g},{y-1.75:g}) rectangle ({left(high_q):g},{y+1.75:g});",
                      fr"\draw[line width=.7pt] ({left(med):g},{y-1.75:g})--({left(med):g},{y+1.75:g});"]
            for k, value in enumerate(samples):
                jitter = (k % 4 - 1.5) * 0.52
                lines.append(fr"\fill[black!75] ({left(value):g},{y+jitter:g}) circle[radius=.46mm];")
    caption_labels = ("None", "Turnex", "Checkbox", "Aiven", "NOMAD", "Sambee")
    omission_values = {row["omitted_repository"]:float(row["mean_change_pp"]) for row in omission}
    assert set(omission_values) == set(caption_labels)
    def right(value):
        return 111 + value * 1.56
    lines.append(fr"\draw[dashed,black!50] ({right(0):g},-9)--({right(0):g},-49.7);")
    for i, name in enumerate(caption_labels):
        y=-12-i*7
        t="All five" if name=="None" else name
        x=right(omission_values[name])
        lines.append(fr"\node[label text,anchor=west] at (85,{y:g}) {{{t}}};")
        lines.append(fr"\draw[guide] (101,{y:g})--(132,{y:g});")
        cmd="draw[fill=white,line width=.65pt]" if name=="None" else "fill[black!75]"
        lines.append(fr"\{cmd} ({x:g},{y:g}) circle[radius=.9mm];")
    for tick in (-5,0,5,10):
        lines.append(fr"\node[label text] at ({right(tick):g},-53) {{{tick}}};")
    return "\n".join(lines + [r"\end{tikzpicture}", ""])

if __name__ == "__main__":
    print(figure(read("citation-sensitivity.csv"),read("omission-sensitivity.csv")),end="")

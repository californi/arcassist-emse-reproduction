"""Plot repository-level percentage-point changes for Figure 10."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HEADER = r"""\begin{tikzpicture}[x=1cm,y=.57cm,font=\small]
\tikzset{contrast heading/.style={font=\footnotesize\bfseries},
         contrast tick/.style={font=\scriptsize,inner sep=0pt},
         contrast row/.style={font=\footnotesize,anchor=east,inner sep=1pt},
         contrast missing/.style={font=\normalsize,inner sep=0pt}}
\node[contrast row] at (1.55,8.9) {\textbf{Repository}};"""
LEGEND = r"""\node[font=\footnotesize] at (6.13,-0.17) {Change from first condition to second (percentage points)};
\draw[semithick,fill=white] (2.55,-0.83) circle [radius=1.8pt];
\node[font=\footnotesize,anchor=west] at (2.67,-0.83) {Ranges located};
\fill (5.16,-0.83) ++(0,2.4pt) -- ++(2.4pt,-2.4pt) -- ++(-2.4pt,-2.4pt) -- ++(-2.4pt,2.4pt) -- cycle;
\node[font=\footnotesize,anchor=west] at (5.28,-0.83) {Items matched};
\node[contrast missing] at (7.76,-0.83) {$\boldsymbol{\times}$};
\node[font=\footnotesize,anchor=west] at (7.90,-0.83) {No C2 request};
\end{tikzpicture}"""
DIAMOND = r" ++(0,2.4pt) -- ++(2.4pt,-2.4pt) -- ++(-2.4pt,-2.4pt) -- ++(-2.4pt,2.4pt) -- cycle;"


def main():
    with (ROOT / 'data/repository-contrasts.csv').open(newline='', encoding='utf-8') as stream:
        rows = list(csv.DictReader(stream))
    names = list(dict.fromkeys(r['repository'] for r in rows))
    print(HEADER)
    for i, name in enumerate(names):
        print(fr'\node[contrast row] at (1.55,{8-i}) {{{name}}};')
    for x, arms in zip((3.05, 6.13, 9.21), ('C0 / C1-T', 'C1-T / C1-V', 'C0 / C2'), strict=True):
        group = {r['repository']:r for r in rows if r['contrast']==arms}
        count = sum(int(r['complete_pairs'])>0 for r in group.values())
        pairs = sum(int(r['complete_pairs']) for r in group.values())
        title = arms.replace('/', r'$\to$')
        label = f'{count} repositories' if count == len(names) else f'{{{count} cases, {pairs} pairs}}'
        print(fr'\node[contrast heading] at ({x},8.9) {{{title}}};')
        print(fr'\node[contrast tick] at ({x},8.48) {{{label}}};')
        # Break the zero line around crosses for cases without a pair.
        gaps = sorted(8-i for i, n in enumerate(names) if not int(group[n]['complete_pairs']))
        starts = [.56]+[g+.45 for g in gaps]
        ends = [g-.45 for g in gaps]+[8.28]
        spans = [f'({x},{a}) -- ({x},{b})' for a,b in zip(starts, ends, strict=True)]
        axis = spans[0] + ('\n  ' + ' '.join(spans[1:]) if gaps else '')
        print(r'\draw[black!55,dashed] ' + axis + ';')
        left, right = round(x-1.2, 2), round(x+1.2, 2)
        for i, name in enumerate(names):
            row, y = group[name], 8-i
            if not int(row['complete_pairs']):
                print(fr'\node[contrast missing] at ({x},{y}) {{$\boldsymbol{{\times}}$}};')
                continue
            circle = x + .012*float(row['citation_change_pp'])
            diamond = x + .012*float(row['item_agreement_change_pp'])
            print(fr'\draw[black!15] ({left},{y}) -- ({right},{y});')
            print(fr'\draw[semithick,fill=white] ({circle:.3f},{y+.13:.2f}) circle [radius=1.8pt];')
            print(fr'\fill ({diamond:.3f},{y-.13:.2f})'+DIAMOND)
        print(fr'\node[contrast tick,anchor=west] at ({left},0.30) {{$-100$}};')
        print(fr'\node[contrast tick] at ({x},0.30) {{0}};')
        print(fr'\node[contrast tick,anchor=east] at ({right},0.30) {{$+100$}};')
    print(LEGEND)


if __name__ == '__main__':
    main()

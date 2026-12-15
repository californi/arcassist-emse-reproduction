"""Compile the public figure-only LaTeX sources to individual PDFs."""
from concurrent.futures import ThreadPoolExecutor
import csv
from pathlib import Path
from shutil import copyfile
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PREAMBLE = r"""
\documentclass[10pt]{article}
\usepackage[T1]{fontenc}
\usepackage[utf8]{inputenc}
\usepackage{lmodern,microtype,xcolor,tikz,graphicx,booktabs,tabularx,listings,amsmath}
\usepackage[hidelinks]{hyperref}
\usetikzlibrary{arrows.meta,positioning,fit,calc}
\newcolumntype{Y}{>{\raggedright\arraybackslash}X}
\newcommand{\captionof}[2]{\par\smallskip{\footnotesize #2}\par}
\newcommand{\rqDesign}{Which code and test excerpts did the model receive?}
\newcommand{\rqReuse}{What did a source-linked architectural description add, and in how many repository cases could we reuse it?}
\newcommand{\rqClaims}{Across conditions, how well did answers identify what the test expects and justify it from the setup and code?}
\input{figures/support/source-listing-style.tex}
"""
BODY = r"""
\begin{document}
\setbox0=\hbox{\begin{minipage}{136mm}
\centering
\input{FIGURE_FILE}
\end{minipage}}
\setbox2=\vbox{\kern2mm\hbox{\kern2mm\box0\kern2mm}\kern2mm}
\pdfpagewidth=\wd2
\pdfpageheight=\dimexpr\ht2+\dp2\relax
\hoffset=-1in
\voffset=-1in
\shipout\box2
\end{document}
"""

def render(figure):
    style = figure["document"]
    source = figure["figure_source"]
    document = PREAMBLE + fr"\input{{figures/support/{style}-style.tex}}" + BODY.replace("FIGURE_FILE",source)
    with TemporaryDirectory(prefix="emse-figure-") as directory:
        build = Path(directory)
        tex = build / "figure.tex"
        tex.write_text(document)
        command = ["pdflatex","-no-shell-escape","-interaction=nonstopmode",
                   "-halt-on-error",f"-output-directory={build}",str(tex)]
        result = subprocess.run(command,cwd=ROOT,text=True,capture_output=True)
        if result.returncode:
            return source, result.stdout.splitlines()[-12:]
        copyfile(build/"figure.pdf",ROOT/figure["figure_pdf"])
    return source, []

def main():
    with (HERE/"inventory.csv").open(newline="") as stream:
        figures=list(csv.DictReader(stream))
    with ThreadPoolExecutor(max_workers=4) as pool:
        results=list(pool.map(render,figures))
    failures=[(source, log) for source,log in results if log]
    for source,log in failures:
        print(source,*log,sep="\n")
    print(f"{len(figures)-len(failures)}/{len(figures)} figures compiled")
    return bool(failures)

if __name__=="__main__":
    raise SystemExit(main())

# Why Should This Test Pass?

**An Empirical Study of LLM-Generated Test Explanations**

Bento Rafael Siqueira, Gustavo Andrade do Vale, Vanusa Rodrigues de Oliveira, Samira Santos da Silva and Diego Saqui

Federal University of Lavras, Brazil

This package recalculates the numerical results of a study of AI-assisted answers about existing tests. It covers eight repository cases, four conditions and three rounds. The two calibration cases were kept separate. The [citation metadata](CITATION.cff) identify the authors of this revision. The current manuscript analyses are available from this branch.

## Research-question analyses for the revised paper

The [Section 4 analysis guide](analysis/emse-2026/README.md) links each research question to its inputs, calculation and downloadable CSV. RQ1 covers paired agreement and citation changes. RQ2 examines whether these improvements coincide with fidelity and how much information the supplied material contains. RQ3 compares categories of mistakes in test interpretation across conditions.

Download the [complete repository ZIP](https://github.com/californi/arcassist-emse-reproduction/archive/refs/heads/main.zip), extract it, and run these commands from the directory that contains verify.py. All five checks use Python 3.10 or later and work offline.

    python3 -B analysis/emse-2026/analyse.py --verify
    python3 -I -B verify.py
    python3 -I -B analysis/emse-2026/provenance/verify.py
    python3 -I -B analysis/emse-2026/review_checks.py
    python3 -I -B analysis/emse-2026/additional/run.py

The first command recalculates the values for Tables 5–10, the data for Figure 3 and the sensitivity analyses, including the 16 Turnex scenarios. The second checks the schedule and the historical aggregate results. The third checks the [selection, calibration and token records](analysis/emse-2026/provenance/README.md), including the field transcription checks, the 3,506-token median increment for C2 and the distinction between reconciled Turnex judgments and sensitivity assumptions.

The fourth command recalculates the additional checks in Appendices F, G and P. It also checks the [RQ3 evidence spreadsheet](analysis/emse-2026/RQ3-evidence.csv) against Table 10 and the archived answers, code and tests. Each of the 40 rows links one category assignment to its evidence. See the [instructions for Appendix Q](analysis/emse-2026/README.md#trace-a-category-in-appendix-q).

The fifth command verifies [seven additional tables](analysis/emse-2026/additional/README.md). It recomputes citation coverage from the 29 answers, compares item agreement by information supplied and checks how alternative assumptions affect fidelity and category counts.

The [manuscript figure files](analysis/emse-2026/manuscript-figures) match the current article.

## Check the historical results

The earlier numerical release is linked below. The verifier also runs on the current main branch. From the directory containing `positions.csv`, run the following command with Python 3.10 or later. No model, network connection, TeX installation or third-party Python package is required for the numerical checks.

    python3 -I -B verify.py

The verifier checks the input digests, copies the inputs and scripts into a fresh temporary directory, and recalculates the results without access to precomputed outputs there. It compares the original JSON, 14 CSV files and five LaTeX sources with the archived values. A failed check returns a nonzero exit status. A successful run reports 96 positions, 85 complete answers and 24, 23 and 14 pairs in the order shown below.

| Comparison | What changed between two separate requests | Complete pairs | Repository cases |
|---|---|---:|---:|
| C0 / C1-T | Add a table of statements about the code and tests to the baseline | 24 | 8 |
| C1-T / C1-V | Present the same statements in images instead of the table | 23 | 8 |
| C0 / C2 | Add an accepted architectural description with source links to the baseline | 14 | 5 |

Each baseline included the test question, instructions and versioned sources. The runner paired complete answers from the same repository case and round. Nine scheduled C2 positions had no accepted input. Two calls ended without a recoverable answer.

## Historical paper-to-output map

| In the article | Reproduction files |
|---|---|
| Tables 3, 4, 5 and 6 | [Preparation](data/table-3.csv), [paired comparisons](data/table-4.csv), [citation coverage](data/table-5.csv) and [joint changes](data/table-6.csv) |
| Table 7 | [Item gains and losses](data/table-7.csv) from the category totals and the [nine shared counts](data/item-overlap.csv) in the supplement |
| Table 8 | [Five shared cases](data/shared-evidence-measures.csv) and [table rows](tables/shared-evidence-rows.tex) |
| Table 9 | [Case comparisons](data/c2-case-comparison.csv), [C2 citation counts](data/c2-citation-novelty.csv) and [table rows](tables/c2-case-comparison-rows.tex) |
| Figures 8 and 9 | [Pair and schedule counts](data/figure-counts.csv) |
| Figure 10 | [Changes by repository](data/repository-contrasts.csv) and [plot](figures/main/repository-contrast-profile.pdf) |
| Figure 12 | [Citation rules](data/citation-sensitivity.csv), [case omissions](data/omission-sensitivity.csv) and [plot](figures/main/sensitivity-results.pdf) |
| Figure 13 | [Summary](data/discussion-summary.csv), [item counts](data/gqm-item-summary.csv) and [plot](figures/main/discussion-results-map.pdf) |

See the [data dictionary](DATA.md) for the unit of analysis, input sources and limitations. The [figure inventory](figures/inventory.csv) lists public versions of the diagrams and plots. Some panels use descriptions or access labels in place of source excerpts, original stimuli, screenshots or individual decisions. To compile the public diagrams separately, use a copy of the repository with TeX Live, pdfLaTeX, TikZ, Latin Modern, microtype, listings, booktabs and tabularx installed.

    python3 -I -B figures/render.py

## What the package can verify

The numerical reproduction files validate calculations from derived measurements. The archived study established that complete repetitions within a case and condition had identical text. A reader can check equality of their reported measurements with the verifier and inspect the archived study material in the study review package. Repeating model inference requires the original software and model setup. The analysis recorded written test expectations.

## Study review package

The [review portal and five artifact folders](docs/coauthor-review) contain the 29 distinct answers, original requests and evidence, evaluation references, individual judgments and condition attachments. Use the [study artifacts page](https://californi.github.io/arcassist-emse-reproduction/coauthor-review/) to review directly in your browser or download the ZIP. This package is separate from the numerical release.


## Earlier release

The [original numerical release v1.0.0](https://github.com/californi/arcassist-emse-reproduction/releases/tag/v1.0.0) at [172ed6b7](https://github.com/californi/arcassist-emse-reproduction/commit/172ed6b76845737c4f657c630608ecb51e4f5848) retains its original metadata. The three files `positions.csv`, `reproduce.py` and `expected.json` are unchanged. The collection closed on 29 November 2026 at 23:28:22 UTC. The assessment records were completed on 1 December 2026. To recalculate just the original summaries, run the following commands.

    python3 -I -B reproduce.py > reproduced.json
    cmp expected.json reproduced.json

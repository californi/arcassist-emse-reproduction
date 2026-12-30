# Reproduce the revised EMSE research questions

Run these five offline checks from the repository root with Python 3.10 or later.

```sh
python3 -B analysis/emse-2026/analyse.py --verify
python3 -I -B verify.py
python3 -I -B analysis/emse-2026/provenance/verify.py
python3 -I -B analysis/emse-2026/review_checks.py
python3 -I -B analysis/emse-2026/additional/run.py
```

The first command recalculates the main results in a temporary directory and compares every row and column. The second checks the historical inputs, tables and figure calculations. The third verifies the [study records](provenance/README.md) against the published evidence. The fourth checks the supplementary appendix and RQ3 evidence. The fifth verifies [seven additional tables](additional/README.md) covering citation syntax and interval rules, agreement by information supplied, fidelity and alternative category counts.

To regenerate the main CSVs under `analysis/emse-2026/results/`, run `python3 -B analysis/emse-2026/analyse.py`. Append `--output DIRECTORY` to generate a separate copy instead. The [additional analysis guide](additional/README.md) explains how to export the seven additional CSVs separately.

## Section 4 results

| Question and manuscript label | Calculation and output |
|---|---|
| RQ1. How does evidence affect correctness and traceability? Table 5, `tab:results-contrasts` | Pair complete slots within case and round, then weight cases equally. The table improved agreement by 26.1 percentage points over baseline. Replacing text with images reduced it by 7.3 points. Adding the architectural description increased it by 6.7 points across five eligible cases. [Contrast means](results/results-contrasts.csv) and [per-case changes for Figure 3](results/case_contrasts.csv). |
| RQ1. Which item outcomes changed? Table 6, `tab:results-outcomes` | Pool one judgment per focal item per distinct answer. Of 18 new matches with text, nine had been omitted, six unratable and three explicitly wrong. Two previous matches were lost. [All cases and shared five](results/results-outcomes.csv) and [baseline-to-text transition counts](results/item_transitions.csv). |
| RQ2. Does better traceability or agreement coincide with higher fidelity? Table 7, `tab:results-fidelity-changes` | Among five cases gaining citation coverage with text, one gained fidelity. Among seven gaining overall agreement, two gained fidelity. Compute both changes within the same case. [All four measures and three contrasts](results/results-fidelity-changes.csv). |
| RQ2. How does fidelity vary with citation precision? Table 8, `tab:results-fidelity` | Group each distinct answer by its best citation. Seven of nine answers with an exact citation had a central reasoning error (fidelity 0). [Traceability and fidelity distributions](results/results-fidelity.csv). |
| RQ2. How much information did the evidence supply? Table 9, `tab:results-overlap` | Group focal items by how much information was supplied. Directly supplied items accounted for 17 of 18 gains with text, or 13 of 13 after removing Railbench. [Group counts](results/results-overlap.csv) and [Railbench sensitivity](results/overlap_sensitivity.csv). |
| RQ3. Which categories in the preliminary empirical taxonomy occur across conditions? Table 10, `tab:results-failures` | Count each category once per distinct answer. Nine answers misidentified an object, operation or fixture. Seven described expected or static behavior as observed. [Counts by condition](results/results-failures.csv), [paired category transitions](results/failure_transitions.csv), [answer IDs, source paths and recorded line references](results/failure_sources.csv) and [category definitions](provisional/RQ3_codebook.md). |

## Trace a category in Appendix Q

Open the [RQ3 evidence spreadsheet](RQ3-evidence.csv) as UTF-8 CSV. Import the **answer_lines** column as text to keep line ranges intact. Each row represents one category in one distinct answer. A single answer can receive several categories. The 40 rows therefore refer to 29 answers across nine categories.

1. Filter **answer** by case and condition. For example, CASE03-C0 is the baseline answer for Turnex. Look up its **code** in the [coding guide](provisional/RQ3_codebook.md).
2. Open **answer_url** at **answer_lines**. The short heading in **claim_paraphrase** summarises the claim. The **original_wording_without_markdown** field preserves the quoted words. A slash surrounded by spaces separates two excerpts.
3. Follow **source_urls** to the code or tests at the recorded revision. A vertical bar separates links. Compare the claim with the source before reading **assessment_note**. This column explains the recorded category retrospectively. A neighbouring category mentioned in the note contributes to the count only if it has its own row.
4. To check Table 10, count rows by **code** and condition. Compare the totals with [results-failures.csv](results/results-failures.csv). The line references in [failure_sources.csv](results/failure_sources.csv) concern whole-answer fidelity. The spreadsheet identifies the specific passage for each category.

The [review script](review_checks.py) uses the local archive to check assignments, totals by condition, quoted words, answer links and the 43 source intervals against the recorded revisions and files. It runs offline. The notes reconstruct the rationale for the existing assignments. They provide no additional independent ratings.

## Additional calculations in the supplement

| Appendix | What to look for in the output of the review script |
|---|---|
| F | Of the items unmatched at baseline, the text condition gained 17 of 37 directly supplied items and 1 of 13 requiring additional inference. Excluding seven conditional hypotheses changes the mean gain from 26.14 to 30.55 percentage points. |
| G | The 16 Turnex scenarios form four groups according to the C0 and C1-T scores. The mean gain stays positive in each group. The alternative scores are assumptions for sensitivity analysis. |
| P | Each of the five accepted descriptions is counted once. Among 24 relationships, 9, 5 and 10 respectively have zero, one and two references with paths and line bounds. These counts measure the availability of source locations. |

The script also reports descriptive checks on written expectations, baseline omissions and reference metadata. All calculations use the recorded decisions. Repeating model inference, reclassifying the answers or estimating raw agreement between independent evaluators is outside the scope of these checks.

## Evidence and CSV fields

Start with [judgments](results/judgments.csv). Each row gives the answer and item IDs, item kind, reference label, answer stance, derived outcome, overlap label, case-local proposition IDs and repository-relative assessment path. Follow the assessment for answer-line references and the [proposition index](results/propositions.csv) for source paths. A supported true proposition or a contradicted false proposition earns one match. Two Railbench items with indeterminate references remain in the denominator and were omitted in every applicable answer. The authors describe ten additional conditional items outside the focal set. The public focal references supply 20 written expectations, 24 code items and 19 other items.

[Answer measures](results/answer_measures.csv) records exact fractions per distinct answer and the archived ordinal fidelity score. Overall agreement uses all focal items. Written expectation agreement (historical M5) uses written test expectations. Code agreement (M6) uses static facts and relationships. Checkbox has no written expectation denominator. Whole-answer fidelity (M7) uses a 0–2 scale. Citation coverage divides located ranges by selected ranges. Source positions repeat measurements for identical answers. Repetitions count toward complete pairs, while judgments and failure types count once per distinct answer.

In contrast files, `first` and `second` give direction, `pairs` counts complete repetitions and `change_pp` fields use percentage points. Missing C2 has no contrast row. In Table 7, `eligible` counts cases with both measures available, `metric_improved` is the denominator and `both_improved` is the numerator. A dash denotes zero denominator. Table 8 suffixes 0, 1 and 2 identify rating levels. The outcome and overlap tables pool items. D, P and I mean directly supplied, partially supplied and additional inference required. An asterisk combines groups. Failure transition columns partition eligible cases by category presence in both answers, the first alone, the second alone or neither. Severity comes from the archived fidelity score.

[Contrast sensitivity](results/contrast_sensitivity.csv) reports leave-one-case-out agreement changes, alternative citation interval rules and containment after excluding the historical host-change rounds. The Turnex exclusion concerns guarded calls (EMSE-03-01). Removing it leaves one additional match under text. The [non-production sensitivity](results/turnex_sensitivity.csv) varies the match status for EMSE-03-03 independently across four conditions while holding all other judgments fixed. The four condition columns use 1 for a match and 0 for a non-match. The last two columns report the C0-to-C1-T gain for Turnex and the mean across eligible cases. Across the 16 scenarios the mean ranges from 24.1 to 28.2 percentage points, with the reported gain of 26.1 when C0 and C1-T have the same match status. [Shared-case means](../../data/shared-evidence-measures.csv) compare the same five cases. Two calibration cases lie outside the 96-slot schedule.

## Design and archive crosswalk

| Paper element | Available evidence |
|---|---|
| Table 1, `tab:related-work` | Literature synthesis in the paper. No study-generated table input is archived. |
| Table 2, `tab:case-design` | [Case inventory, revisions, scope and preparation](../../data/repository-packages.csv). |
| Table 3, `tab:experimental-conditions` | [Run index](../../docs/coauthor-review/02_Evidence_Packages/Run_Index.csv) identifies baseline material and attachments by condition. |
| Table 4, `tab:evaluation-metrics` | [Archived criteria](../../docs/coauthor-review/03_Evaluation_References/Evaluation_Criteria.json) and [data dictionary](../../DATA.md). |
| Figure 1, `fig:experimental-workflow` | [Study workflow image](manuscript-figures/study-workflow.png) used in the article. |
| Figure 2, `fig:daemon-table-image` | [DAEMON panel source](manuscript-figures/daemon-table-image.tex), [displayed detail image](manuscript-figures/daemon-p02-original.png) and [archived stimuli](../../docs/coauthor-review/05_Supplementary_Evidence). |
| Figure 3, `fig:repository-contrast-profile` | [Figure source](manuscript-figures/repository-contrast-profile.tex), [per-case values](results/case_contrasts.csv) and revised Table 5 share the case-level contrast calculation. |

Historical data/table-3.csv describes C2 preparation. Historical Tables 4–5 support revised Table 5 and citation counts, Table 6 summarizes joint changes and Table 7 summarizes item changes. Revised Tables 6–10 use the finer units above. The [historical review ZIP](../../docs/coauthor-review/EMSE_Artefatos_do_Estudo.zip) contains the review materials. Obtain the repository to run the revised analysis.

## Study records and interpretation

The [selection records](provenance/README.md) trace 60 search results to 18 candidates, two calibration cases and eight main cases. The guide distinguishes individual decisions from batch counts. It links the [24 calibration calls](provenance/calibration.csv), [capacity probes](provenance/capacity-probes.csv) and [visual checks](provenance/visual-checks.csv) to the procedure in Section 3. The [main token ledger](provenance/main-tokens.csv) supports the median C2 increment in Section 5.3. The host sensitivity uses the exclusions specified in the historical reproduction code.

The authors report two independent assessments followed by reconciliation. The archived first assessment and the reconciled decisions agree. For Turnex, the [evidence and sensitivity guide](provenance/README.md#4-turnex-reconciliation-and-sensitivity) distinguishes the four final matches from a stricter interpretation. Neither the alternative codes nor the four reported disagreements supply a second set of independent ratings for calculating agreement before reconciliation.

The [RQ3 categories](provisional/failure_codes.csv) and [RQ2 overlap labels](provisional/overlap_codes.csv) are retrospective and AI-assisted. The reviewed overlap map assigns RB11, RB15, RB17, and EMSE-16-06 to directly supplied information and adds P05 to the evidence for EMSE-16-06. The reported RQ3 counts retain the original category assignments. AI audit material cannot establish an independent human review.

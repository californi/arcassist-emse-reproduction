# Additional analyses for the three research questions

Run this command at the repository root with Python 3.10 or later. It uses the standard library and the files in this checkout.

```sh
python3 -I -B analysis/emse-2026/additional/run.py
```

The command recomputes seven tables in memory and compares each file byte for byte with the [published CSVs](results/). A missing, unexpected or changed CSV produces a nonzero exit status. A successful run reports `Verified 7 tables`. To generate a separate copy, choose a new or empty directory.

```sh
python3 -I -B analysis/emse-2026/additional/run.py --output emse-copy
```

This mode writes UTF-8 CSVs with LF line endings and skips the comparison. Both modes check the inputs. The [main analysis](../README.md) verifies the judgment and category tables used here against the archived assessments and annotations.

## RQ1. Which citations count?

[The citation script](citations.py) checks the 29 [answer texts](../../../docs/coauthor-review/01_Original_Answers/) against their [assessment hashes](../../../docs/coauthor-review/04_Individual_Assessments/). It checks the 39 [selected ranges](selected_ranges.csv) against the paths and line numbers in the eight [text tables](../../../docs/coauthor-review/05_Supplementary_Evidence/C1-T_Text_Tables/). Each case uses the same selected ranges in every condition. For a file supplied in a `.selected-lines.json` wrapper, the CSV gives the underlying path and sets `selected_envelope` to true.

**Recognition of citations.** The three settings are cumulative. Each identifies line numbers adjacent to a case-sensitive file name. Backticks and double asterisks are removed before parsing.

| Setting | Recognized forms |
|---|---|
| `archived` | The [archived extractor](locator_audit.py) reads a file name followed by a line number or interval, as in `Example.kt:12-18`, `Example.kt#L12-L18` or `Example.kt (lines 12–18)`. The script verifies the extractor's SHA-256 digest. |
| `plus_lists` | Adds subsequent entries in parenthesized line lists, as in `Example.kt (lines 12–18, 25–30)`. |
| `plus_lists_reverse` | Also recognizes references with the line number first, as in `line 15 in Example.kt` or `lines 12–18 of Example.kt`. |

**Interval rules.** Each selected range earns at most one hit per rule in each answer. Containment requires the cited interval to fall entirely inside the selected range. Overlap allows any shared line. Exact matching requires both endpoints to agree. A single line has equal endpoints. The historical coverage measure uses archived recognition and containment.

1. [Range decisions](results/citation_ranges.csv) give the file, inclusive bounds, extracted intervals as a JSON list in `spans`, and the three hit indicators. Filter by `answer`, `record` and `syntax`. For example, the [Sambee C2 answer](../../../docs/coauthor-review/01_Original_Answers/C2/CASE17-Sambee/CASE17-C2.txt#L1) lists 1513–1523 after another interval. Under `plus_lists`, P02 gains a contained citation within 1509–1526. Its exact score stays zero.
2. [Case contrasts](results/citation_cases.csv) pair complete positions within case and round using [the schedule](../../../positions.csv). Each change equals 100 times the difference in hits, second minus first, divided by the case's selected ranges. Complete repetitions share the same answer. The script checks archived containment and exact counts for all 85 complete positions and compares 42 case contrasts with the [historical containment and overlap results](../../../data/citation-sensitivity.csv).
3. [Mean changes](results/citation_sensitivity.csv) give each eligible case equal weight. C0 to C1-T has 24 pairs across eight cases, C1-T to C1-V has 23 across eight, and C0 to C2 has 14 across five. For C1-T to C1-V, archived recognition gives −15.31 percentage points under containment and +14.48 under overlap. A broad interval can overlap several ranges.

These checks measure how often a parser finds a selected location. A recognized interval can accompany an unsupported claim. The extra patterns cover specific formats and may miss other ways of citing a file.

## RQ2. Item agreement and whole-answer fidelity

[The item script](item_checks.py) reads the 221 [judgments](../results/judgments.csv) over 63 focal items. Each item counts once per distinct answer. Only a match earns credit. Omissions, disagreements and unratable outcomes remain in the denominator.

[Agreement by group](results/rq2_item_agreement.csv) compares baseline (C0) with the text table (C1-T) on the same items within each case. D covers directly supplied information. P+I combines partially supplied information and items requiring additional inference. In each `macro` row, counts sum across cases and percentages average the eight case rates equally. Changes use the unrounded rates.

| Group | Items per condition | C0 mean | C1-T mean | Change in percentage points |
|---|---:|---:|---:|---:|
| D | 46 | 22.39% | 55.17% | +32.78 |
| P+I | 17 | 0.00% | 1.56% | +1.56 |
| All | 63 | 17.32% | 43.47% | +26.14 |

Railbench accounts for the sole P+I gain. Its one match among eight such items gives a case rate of 12.5%. The other seven case rates are zero. The retrospective group labels describe the information supplied and cannot isolate its causal effect.

[Changes among gainers](results/fidelity_among_gains.csv) compare the recorded ordinal fidelity scores in the seven cases with higher overall item agreement. Fidelity rose in two, stayed level in four and fell in Turnex. [Fidelity by exact citation](results/fidelity_by_exact_citation.csv) counts each of the 29 answers once using the archived exact counts. Fidelity was zero for seven of nine answers with an exact citation and 16 of 20 without one.

The hypothetical rows change only Turnex C1-T fidelity from 0 to 1. The decline becomes a tie and six of nine answers with an exact citation have fidelity zero. This assumption leaves the item judgments and category assignments unchanged. It is separate from the [Turnex item sensitivity analysis](../results/turnex_sensitivity.csv).

## RQ3. Sensitivity to individual category assignments

[Category counts](results/rq3_label_sensitivity.csv) start from [recorded assignments](../results/failure_sources.csv). Each of the [nine categories](../provisional/RQ3_codebook.md) counts at most once per distinct answer. The file gives totals and a breakdown by condition. All scenarios retain the same 29 answers and their scores. An answer may have several categories or lose its only category.

| Scenario | Assignments omitted from the recorded set | Assignments remaining | Answers with a category |
|---|---|---:|---:|
| Recorded | None | 40 | 29 |
| Turnex and NOMAD | C for Turnex C0 and E for NOMAD C1-V | 38 | 28 |
| Turnex, NOMAD and Aiven | Both above plus E for Aiven C1-V | 37 | 27 |

C concerns an unsupported causal guarantee. E concerns treating a written expectation or static inference as an observed result. NOMAD C1-V retains F for the direction of the comparison. Consult the [passages and source locations](../RQ3-evidence.csv) to assess the readings. These retrospective checks quantify the consequences of specific coding choices. They supply no new ratings or estimate of agreement between evaluators.

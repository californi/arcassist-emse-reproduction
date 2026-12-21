# Data dictionary and reproduction boundaries

## Revised research-question analyses

The [current output dictionary and paper crosswalk](analysis/emse-2026/README.md) define the units for revised Tables 5–10, link the item and case calculations, and document provisional AI-assisted annotations. The files below retain historical names and calculations.

## Units

One row of [positions.csv](positions.csv) represents a scheduled combination of repository case, repetition and condition. A blank measurement indicates an unavailable answer. A measured zero is a result.

| Fields | Meaning |
|---|---|
| case, repetition, condition | Repository identifier, round 1, 2 or 3, and one of C0, C1-T, C1-V and C2 |
| terminal_status | COMPLETE, NOT_STARTED if preparation yielded no usable input, or INTERRUPTED_NO_RESPONSE |
| opportunities, located, exact | Selected ranges, ranges reached by a citation wholly inside the range, and ranges with both endpoints matched. An exact citation also counts as contained. Each range counts at most once per answer. |
| focal_items, reference_matches, unratable | Applicable items, items matching the reference judgment, and items that could not be rated. Unratable items remain in the denominator. |
| traceability, fidelity, coverage, clarity | Four separate ordinal ratings from 0 to 2. Fidelity 0 denotes a central error in the interpretation, 1 a local error or missing qualification, and 2 a faithful account including its limits. |

A pair contains two complete answers to the same test question in the same round. A change uses the second condition minus the first. Differences in percentages are reported in percentage points. Case means first average over matched rounds within each case, then assign equal weight to the contributing cases. The 85 complete positions represent 29 distinct texts, one per observed case and condition. Repeated answers do not provide independent interpretations.

## Inputs beyond the position records

[SHA256SUMS](SHA256SUMS) fixes the original three files and the following seven aggregate inputs. The numerical scripts work from these inputs. Their values originate in the study records and cannot all be inferred from the position table.

| File in data/ | Origin and use |
|---|---|
| [repository-packages.csv](data/repository-packages.csv) | Public pull requests and base revisions, test scope and recorded preparation outcomes. |
| [case-item-counts.csv](data/case-item-counts.csv) | Aggregate counts by case and condition for written expectations (M5) and code facts or relationships (M6). Blank match counts indicate no applicable items. Other item types contribute to the overall score. |
| [item-overlap.csv](data/item-overlap.csv) | Nine counts of items matched by both answers, grouped by contrast and item type, from the supplementary transition table. If the two answers match L and R items and B are shared, gains equal R minus B and losses equal L minus B. Neither equals the total minus L minus R plus B. Independent validation of B requires the item-level records. |
| [overlap-audit-counts.csv](data/overlap-audit-counts.csv) | Changes in the number of located ranges when any overlap in the same file suffices. This is an alternative to containment. |
| [source-record-summary.csv](data/source-record-summary.csv) | Source path counts, saved request checks and aggregate preparation audit. |
| [c2-preparation-audit.csv](data/c2-preparation-audit.csv) | Numbers of proposed components, relationships, facts and facts with paths in each accepted preparation. A structural check established availability. Architectural correctness was outside its scope. |
| [c2-citation-novelty.csv](data/c2-citation-novelty.csv) | Selected ranges reached by C2, the union across other conditions and their intersection. The optional script plots/audit_c2_unique_ranges.py requires authorised access to the separate review archive. |

[context-budgets.csv](data/context-budgets.csv) documents the two model configurations and their input and output allowances. It is a reference sheet, outside the recalculation.

## Calculations

The [verification script](verify.py) records the order of execution. Its clean run recreates the outputs listed below. The plotting scripts can also be run from a disposable copy of the repository using `python3 -B plots/script_name.py`. Some scripts rewrite their CSV exports.

| Script in plots/ | Output |
|---|---|
| derive_tables.py | Tables 3 through 7 |
| derive_figure_counts.py | Denominators and Railbench example |
| derive_figure_data.py | Repository contrasts, citation sensitivity and leave-one-case-out means |
| compare_oracle_evidence.py | Within-case directions, shared cases and Table 8 |
| derive_gqm.py | M5 and M6 totals across eligible cases for each comparison |
| derive_c2_cases.py | C2 cases and Table 9 |
| build_contrasts.py | Figure 10 |
| build_sensitivity.py | Figure 12, with inclusive quartiles and whiskers at the minimum and maximum |
| build_discussion_summary.py | Figure 13 and its underlying summary sheet |

The shared-case comparison uses the five cases with complete C0/C2 pairs. Only four have M5 items. The post hoc analyses reuse the original judgments. The scripts calculate changes in answers to test questions. They do not estimate the frequency of false-positive or false-negative test verdicts.

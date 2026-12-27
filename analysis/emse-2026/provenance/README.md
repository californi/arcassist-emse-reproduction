# Evidence behind the study design and sensitivity checks

The article reports eight repository cases. To trace a result, start with the saved search, follow the selected PR to its base revision, then use the execution slot to find the request and answer. The calibration and main schedules have separate files.

From the root of the [complete repository](../../../README.md), run this check with Python 3.10 or later. It uses the standard library and works offline.

    python3 -I -B analysis/emse-2026/provenance/verify.py

The [verifier](verify.py) checks the extracts and their links to the public evidence. Run the [paper analysis](../README.md) as well to regenerate the tables and sensitivity results. Neither check requires model inference.

## 1. How the eight cases entered the study

On 9 November 2026 the team saved the first page of each GitHub REST search (`GET /search/issues`, `per_page=20`). The `is:pr` filter selects pull requests. The main search used PR titles. A historical issue consulted for Shiro provided context for calibration only.

| Query | Search string | Saved results | Candidates |
|---|---|---:|---:|
| 1 | `is:pr is:merged in:title bugfix test` | 20 | 6 |
| 2 | `is:pr is:merged in:title regression test` | 20 | 5 |
| 3 | `is:pr is:merged in:title fix test` | 20 | 7 |

[Search results](search-results.csv) preserve the order returned within each query. Live searches may return different results. We checked for repeated PRs using repository and PR number. The 60 entries identify 60 distinct PRs across 58 repositories. Two repositories each appear with two different PRs. At most one candidate per repository advanced.

**Initial screen.** The team inspected PR descriptions and available patches for evidence relevant to a test. The [three recorded batches](screening-batches.csv) follow the processing order across query pages. Their sizes were 13, 27 and 20. Together they account for seven exclusions, 35 unresolved entries and 18 candidates. The first batch records individual decisions. Seven entries had unresolved licence metadata and one lacked a textual source patch showing the behaviour. The other two batches identify the candidates and count the remaining dispositions in aggregate. For those 34 non-candidates, `excluded_or_unresolved` preserves that limit. It would be misleading to assign an individual reason from the totals.

**Source inspection.** The [candidate inventory](candidates.csv) links each of the 18 candidates to a PR, BASE revision, recorded licence and outcome. The scope notes summarise the source checks in English. The recorded licence comes from repository metadata. The recovery flag identifies the two cases whose focal implementation was recovered in the follow-up source check. The team used four questions to check eligibility.

1. Is the repository public, with a recorded licence and an identifiable BASE?
2. Could we recover the focal code, test and necessary context at BASE?
3. Could we ask about a written expectation or a specific requirement gap visible in those sources?
4. Could we locate evidence of a link between the test and the implementation?

Ten candidates with identifiable test or harness expectations entered the main source check. Two separate cases were reserved for calibration. Six still needed evidence of a focal test or related context and remained pending. The three saved pages bounded this purposive sample. Search rank records retrieval order. The team did not score repositories by rank or by subsequent answer quality.

Seven of the ten initially met the criteria. For NOMAD, retrieving `general.py` at the same BASE exposed the implementation of the method called by the test, bringing the total to eight. The captured sources for CASE08 and CASE18 lacked the implementation context needed for their respective questions. This finding concerns what was available to the study. The [eight main packages](../../../data/repository-packages.csv) give the final scope. For example, query 1, position 9 leads to Turnex PR 116, CASE03. Its requests below use the corresponding BASE.

## 2. Qualification and calibration

**Could the answering model accept the inputs?** The [capacity probes](capacity-probes.csv) record the same 32 trial requests on machines A and B. Each machine tested four inputs per main case. The `C2_preparatory` row was a size probe. It cannot establish that a final architectural description passed validation. With the smaller input allowance, 24 of the 32 trial sizes would fit. All 32 fit the selected allowance on both machines.

**Could it transcribe selected image fields?** For one visual proposition per case, the [field checks](visual-checks.csv) record the direction, guard, qualifier and uncertainty on each machine. The verifier finds each corresponding field in the [C1-T reference tables](../../../docs/coauthor-review/05_Supplementary_Evidence/C1-T_Text_Tables), decodes the HTML and compares the UTF-8 digest with the normalized return digest. All 32 fields per machine matched. This check establishes transcription for the selected fields only. It cannot establish how the model interpreted a whole image or used it in an answer.

**What did calibration contribute?** The [calibration ledger](calibration.csv) covers two other cases, each with four conditions and three rounds. All 24 calls completed. Comparing answer digests yields eight distinct texts, one per case and condition. We checked the request construction, model identity, preservation of the answer and stop reason. For example, Vibeplace C1-V in round 1 (`CASE12-R1-P2`) used 4,589 input tokens and returned 364 output tokens with finish reason `stop`.

| Calibration case | What the source review checked | Consequence for assessment |
|---|---|---|
| Shiro (CASE04) | The test expects an exception after a timeout. An answer could identify that expectation while citing the wrong lines. | Check the cited interval separately from the stated expectation. An assertion alone cannot establish repeatable runtime behaviour. |
| Vibeplace (CASE12) | The test expects `waiting` first. The recovered `workflow.js` lists `new` first. | Credit a supported description of the mismatch. Deciding which file to change requires an independent requirement. |

The main study retained the request formats, [answering settings](answering-runtime.json) and [assessment criteria](../../../docs/coauthor-review/03_Evaluation_References/Evaluation_Criteria.json). It used eight new packages and started a separate 96-position schedule. Calibration answers contribute no observations to the main comparisons. The public calibration extract records counts and digests. The examples summarize the review. The original calibration conversations and full execution receipts are outside this extract.

## 3. How the input-token increment was calculated

The [context budgets](../../../data/context-budgets.csv) apply to two different operations. Qwen3-4B Q4_K_M prepared architectural descriptions. Its 8,192 positions allowed 5,104 for input after a 3,072-token output reserve and 16-position margin. Qwen3.5-4B Q6_K answered test questions. Its 98,304 positions allowed 90,096 for input after reserving 8,192 for output and 16 for the margin. The comparison below uses **only the answering model's input counts**.

1. Join [main token counts](main-tokens.csv) to the [run index](../../../docs/coauthor-review/02_Evidence_Packages/Run_Index.csv) by `slot`. For example, `CASE03-R1-P1` denotes the first scheduled position of Turnex round 1. The separate `condition` column identifies C0. The order rotated between rounds.
2. Check status and file digests. Nine C2 positions lacked an accepted description. Of 87 saved requests, 85 had complete answers. DAEMON C1-V and Sambee C2 both stopped without a recoverable answer in round 3. A blank count means unavailable. DAEMON retained its input count even though the answer was lost.
3. Pair complete C0 and C2 answers for the same case and round. Subtract C0 input tokens from C2 input tokens. The difference was constant across eligible rounds within each case.
4. Average the differences within each case, then take the median of those five case values. Each case contributes once, including Sambee with its two complete pairs.

| Case | Complete pairs | C0 input | C2 input | Added tokens |
|---|---:|---:|---:|---:|
| Aiven | 3 | 5,015 | 8,165 | 3,150 |
| Checkbox | 3 | 2,822 | 6,323 | 3,501 |
| Turnex | 3 | 12,292 | 15,798 | **3,506** |
| NOMAD | 3 | 29,134 | 32,996 | 3,862 |
| Sambee | 2 | 82,159 | 86,418 | 4,259 |

The 14 pairs give a median case increment of **3,506 input tokens**. These counts describe prompt length. They do not isolate the contribution of architectural content from length or placement. The verifier recalculates differences from logged counts and checks the original request and answer bytes against their digests. Independent tokenization would require the original runtime, tokenizer, template and image processing settings. For example, the Turnex C0 probe contained 12,265 input tokens, whereas the main C0 request contained 12,292. Substituting probe sizes would mix different requests.

## 4. Turnex reconciliation and sensitivity

The evaluators reported four disagreements about a single non-production item, `EMSE-03-03`, one per condition. The [test](../../../docs/coauthor-review/02_Evidence_Packages/Common_By_Repository/CASE03-Turnex/common/tests/Feature/Seeders/DatabaseSeedersTest.php#L70-L75) calls `seed(DatabaseSeeder::class)` on line 71 before checking for a business and a customer on lines 73 and 74. Each answer names the test and identifies the expected records. The evaluators accepted the implicit reference to the call. All four [reconciled judgments](../results/judgments.csv) retained `SUPPORTED`.

| Answer and relevant lines | Archived assessment |
|---|---|
| [C0, lines 25–28](../../../docs/coauthor-review/01_Original_Answers/C0/CASE03-Turnex/CASE03-C0.txt#L25-L28) | [C0 item record](../../../docs/coauthor-review/04_Individual_Assessments/C0/CASE03-Turnex/CASE03-C0.json) |
| [C1-T, lines 17–19](../../../docs/coauthor-review/01_Original_Answers/C1-T/CASE03-Turnex/CASE03-C1-T.txt#L17-L19) | [C1-T item record](../../../docs/coauthor-review/04_Individual_Assessments/C1-T/CASE03-Turnex/CASE03-C1-T.json) |
| [C1-V, lines 15 and 25](../../../docs/coauthor-review/01_Original_Answers/C1-V/CASE03-Turnex/CASE03-C1-V.txt#L15-L25) | [C1-V item record](../../../docs/coauthor-review/04_Individual_Assessments/C1-V/CASE03-Turnex/CASE03-C1-V.json) |
| [C2, lines 25–28](../../../docs/coauthor-review/01_Original_Answers/C2/CASE03-Turnex/CASE03-C2.txt#L25-L28) | [C2 item record](../../../docs/coauthor-review/04_Individual_Assessments/C2/CASE03-Turnex/CASE03-C2.json) |

The [16 scenarios](../results/turnex_sensitivity.csv) vary whether each answer earns this match. Requiring the class name explicitly would make all four judgments `UNRATABLE` under that stricter rule. Turnex would move from 2/6 versus 3/6 matches to 1/6 versus 2/6. Both comparisons yield a 16.7 percentage-point gain in Turnex and a 26.1-point mean gain across eight cases. Across all 16 scenarios, the mean gain ranges from 24.1 to 28.2 points.

The alternative code is a retrospective sensitivity assumption. The second evaluator's original item codes cannot be recovered from the final decisions. The released analysis uses reconciled records and makes no estimate of pre-reconciliation agreement. The separate sensitivity check involving guarded calls concerns `EMSE-03-01`.

## Scope of verification

[Source digests](source-digests.csv) identify the underlying author-held snapshots. [Extract checksums](SHA256SUMS) cover the data files in this directory. The execution tables retain SHA-256 digests for recorded requests, answers and receipts. The archived main requests and answers can be checked directly. A digest without the original file allows equality checks across records and cannot recover its content. These extracts omit private reviewer notes and original machine names.

# RQ3 coding guide for mistakes in test interpretation

This retrospective guide reconstructs the categories from the recorded fidelity reasons and the analysis mapping. The reported counts retain the original category assignments. The archived assessments separately record the fidelity ratings used in the analysis.

## Unit and counting rule

Read each distinct answer in the context of the test question, its versioned sources, and the reason for the fidelity rating. Identify the passage and the unsupported inference or incorrect statement. Record the case, condition, passage, source location, reason, and applicable codes. Count a category once per answer, regardless of repetition. Retain separate categories when the passage documents distinct errors. Keep severity at the whole-answer level. A missing citation or omitted item alone does not establish a reasoning error.

## Category boundaries

Examples paraphrase the archived assessments. The letters correspond to the analysis files.

| Code | Include when the answer… | Exclude or distinguish | Example |
|---|---|---|---|
| O | Attributes a check or effect to the wrong object, operation, or fixture. | Use X for two states or representations of the same entity treated as equivalent. | Aiven C2 transfers a check on the returned service to the manifest. |
| E | Presents a written expectation or static inference as an observed execution outcome. | Exclude explicit predictions and conditional descriptions. | NOMAD C0 infers passing tests from assertions without an execution record. |
| C | Claims that a particular cause suffices for a result or guarantees a pass or failure without support. | Use P for an assumed starting state alone. | Turnex C1-T claims that skipping the seeder calls ensures record absence. |
| S | Extends a conclusion beyond what the check or supplied sources establish. | Avoid adding S solely because another specific code applies. Identify a separate overstatement. | Gamers C0 rules out navigation despite missing dependency evidence. |
| F | Misstates an execution path, predicate, or order of operations. | Use O if the problem is solely the identity of the operation. | NOMAD C1-T gives an incomplete predicate as the sole condition for chaining. |
| X | Treats distinct parameter settings, configurations, or representations as interchangeable. | Use T for a single incorrect expected value without conflation. | Aiven C0 treats an omitted field as an explicitly empty list. |
| T | Misstates a written check or its expected value. | An accurate check followed by an unwarranted inference belongs under the relevant inference code. | Railbench C1-T misstates the fixture position and expected fit while also conflating configurations. |
| P | Assumes an initial state, default, or prerequisite without establishing it. | Use C for an unsupported guarantee about an outcome. | DAEMON C1-T overstates what signing out establishes about the setup. |
| K | Offers mutually incompatible explanations for the same case under the same conditions. | Exclude alternatives explicitly conditioned on different assumptions. | Checkbox C2 both asserts and denies that the clock readings are compared. |

## Comparison

Compare category presence only within cases with answers in both conditions. A shared category may concern different claims. Preserve the original reasoning and document any changes agreed during author review. The nine categories describe this corpus. No inference of theoretical saturation is warranted.

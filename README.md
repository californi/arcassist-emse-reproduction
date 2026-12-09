# ArcAssist derived position data and numerical reproduction

This dataset accompanies “Tracing Evidence in AI-Generated Explanations of Software Tests”. The collection cut is 29 November 2026, 23:28:22 UTC. Investigator assessments were completed on 1 December 2026. The package reproduces numerical summaries from the derived position data for the eight case episodes.

For the archived numerical reproduction package, use [release v1.0.0](https://github.com/californi/arcassist-emse-reproduction/releases/tag/v1.0.0) at commit [172ed6b7](https://github.com/californi/arcassist-emse-reproduction/commit/172ed6b76845737c4f657c630608ecb51e4f5848). The tagged README and the ZIP retain the title used at the time of release.

Run the reproduction script with Python 3.10 or later. It uses the standard library.

    python3 -I -B reproduce.py > reproduced.json
    cmp expected.json reproduced.json

The script reads `positions.csv` and emits JSON. `expected.json` records the output for this version. The script recomputes main-position completion, the citation audit, item agreement, unresolved mappings, ordinal distributions and transitions, paired contrasts, and the documented exclusion of CASE15 R3 and CASE17 R3 for the location sensitivity check.

## Position data

| Field | Definition |
|---|---|
| case | Study case code used to group and match positions. |
| condition | C0 shared sources, C1-T proposition table, C1-V visual presentation with detail images, or C2 source-bound ArcAssist preparation alongside the shared sources. |
| repetition | Scheduled repetition within the case and condition. |
| terminal_status | COMPLETE, NOT_STARTED for unavailable preparation, or INTERRUPTED_NO_RESPONSE. The analysis maps the two interruptions to uncertain terminal effect with a known attempt start. |
| opportunities, located, exact | Focal spans audited, spans with a contained citation, and spans with both endpoints matched. |
| focal_items, reference_matches, unratable | Applicable focal propositions, investigator codes matching the held-out reference, and unresolved item mappings. |
| traceability, fidelity, coverage, clarity | Separate ordinal ratings, on the adopted 0–2 scale. |

Metric fields are blank for positions without an answer. Condition-level agreement first averages positions within each case, then weights contributing cases equally. Paired differences compare the second condition with the first within the same case and repetition. The mean gives contributing cases equal weight. Full details and interpretation are in the manuscript and its supporting material.

The files allow numerical reproduction from derived records. Reassessing individual claims requires the separately kept response, source revision and held-out reference. The package contains derived counts and scores. For requests to examine evidence at the level of individual claims, contact the corresponding author, Bento Rafael Siqueira, at bento.siqueira@ufla.br. Requests are subject to the applicable rights and study permissions.

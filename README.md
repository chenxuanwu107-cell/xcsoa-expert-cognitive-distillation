# XCSOA — Expert Cognitive Distillation (ECD)

**Stops AI agents from mistaking hindsight outcomes for decision-time motives, double-counting retellings of one source as independent proof, and claiming a new heuristic helps without falsifying it against a full-strength `C0` baseline (`NO_EVALUABLE_DELTA`).**

`v0.1.0-rc.1` · `RESEARCH_CANDIDATE / NOT_ACTIVE / NOT_PRODUCTION_QUALIFIED` · `MODEL_BEHAVIOR_NOT_RUN`  
[简体中文](README.zh-CN.md) · [Quick Start](docs/QUICK_START.md) · [Worked Example](docs/EXAMPLES.md) · [Research Status](docs/RESEARCH_STATUS.md) · [License](LICENSE)

## 30-Second Mount (Standalone Skill · No Model-Weight Distillation)

Copy `skills/ecd` into your host's skills directory (requires no SE12 Skills or Xuanwu AI; produces traceable research records rather than training or distilling model weights):

```bash
git clone https://github.com/chenxuanwu107-cell/xcsoa-expert-cognitive-distillation.git
mkdir -p .agents/skills && cp -R xcsoa-expert-cognitive-distillation/skills/ecd .agents/skills/
# Codex / Gemini / Cursor / Claude Code: use .agents/skills/, .cursor/skills/, or .claude/skills/ as required by your host
```

## Decision Contrast: Without Skill vs. With ECD

> Prompt: *"Extract why a coordinator chose a modified session using a `07:50` shift note, `08:05` sign-in log, `17:00` attendance report, and next-day newsletter retelling."*

| Dimension | Without Skill (Common Failure) | With ECD (Grounded in [SKILL.md](skills/ecd/SKILL.md) · [evidence.md](skills/ecd/references/evidence.md) · [evaluation.md](skills/ecd/references/evaluation.md)) |
| --- | --- | --- |
| **Decision-Time vs. Hindsight** | Reads `17:00` attendance back into the `08:05` decision as the coordinator's motive; infers unrecorded intent. | **Restores the decision-time view**: uses only pre-choice `07:50` facts to reconstruct options; separates observed opening (`08:05`) from later outcomes (`17:00`); marks unrecorded preferences and safety outcomes `UNKNOWN`. |
| **Source-Family Grouping** | Counts the `17:00` report and next-day newsletter as two independent confirmations. | **Groups mirrors & retellings into one source family**: treats the newsletter as a retelling of the same `17:00` record, adding zero independent attestation. |
| **Strong-Baseline Falsification** | Proposes a new heuristic and claims gains against a strawman or without counterfactuals. | **Zero-delta falsification & counterfactual controls**: grants baseline `C0` full ordinary reasoning (records `NO_EVALUABLE_DELTA` if `C0` already covers it), and requires genuine reversal & invariance cases (`NOT_RUN` until executed). |

<details>
<summary>Skill contents, worked example prompt, and Post-F7 research status</summary>

- **Skill components**: [SKILL.md](skills/ecd/SKILL.md) · [Evidence rules](skills/ecd/references/evidence.md) · [Evaluation guide](skills/ecd/references/evaluation.md) · [Templates](skills/ecd/references/templates.md) · [Handoff rules](skills/ecd/references/handoff.md)
- **Example prompt** (for the fictional workshop bundle in [docs/EXAMPLES.md](docs/EXAMPLES.md)):
  ```text
  Use ECD to prepare a judgment case for the second workshop. Track which facts were
  available at decision time, which action was recorded, and what transfers safely.
  Identify a reversal condition and keep unrecorded motives UNKNOWN.
  ```
- **Research basis**: Built on the October 30, 2026 Post-F7 v0.1 research candidate (`ACCEPT_IN_REVIEWED_SCOPE`, `NO_CHANGE_CORE + ZERO_NEW_OPERATIONAL_METHOD`). M1 and M2-P remain separately pending evaluation. Researchers or experts whose work may be studied have no attributed participation, approval, or endorsement of ECD. See [Research Status](docs/RESEARCH_STATUS.md) and [Release Tests](docs/TESTS.md).

</details>

## Proposed License & Audit Index

- **Proposed custom source-available license**: [XCSOA Individual & Independent Professional Use License v0.1.0](LICENSE) (`PENDING_EXPRESS_ADOPTION_AND_AUTHORIZED_PUBLICATION`). Upon express adoption and authorized publication for the designated ECD release, eligible individual commercial use and ordinary work products are permitted under stated conditions; organizational operation and proxy access require separate permission. Applicable platform rights and legal exceptions remain in effect.

<details>
<summary>Legal documents, provenance ledger, and 31-file inventory</summary>

- **License & legal**: [LICENSE](LICENSE) · [Chinese reference](legal/LICENSE-CANDIDATE.zh-CN.md) · [License review](legal/REVIEW.md) · [Cloud processing](legal/CLOUD_PROCESSING.md) · [Rights audit](legal/RIGHTS_AUDIT.md)
- **Inventory & security**: [File list (31 files)](FILE_LIST.md) · [Source ledger](provenance/SOURCE_LEDGER.json) · [Adaptation map](provenance/ADAPTATION.md) · [Release manifest](release-manifest.json) · [Security reporting](SECURITY.md)

</details>

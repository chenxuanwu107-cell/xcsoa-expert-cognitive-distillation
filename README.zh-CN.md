# XCSOA — Expert Cognitive Distillation (ECD)

**制止 AI 在提炼专家判断时把“事后结果”倒推成“当时动机”、把同一事件的转述当成多份独立证据，以及未对完整基线 `C0` 做零差量证伪（`NO_EVALUABLE_DELTA`）就宣称新规则有效。**

`v0.1.0-rc.1` · `RESEARCH_CANDIDATE / NOT_ACTIVE / NOT_PRODUCTION_QUALIFIED` · `MODEL_BEHAVIOR_NOT_RUN`  
[English](README.md) · [快速开始](docs/QUICK_START.md) · [公开样例](docs/EXAMPLES.md) · [研究状态](docs/RESEARCH_STATUS.md) · [许可中文参考](legal/LICENSE-CANDIDATE.zh-CN.md)

## 30 秒零依赖挂载（独立 Skill · 不涉及模型权重蒸馏）

将 `skills/ecd` 复制到宿主的 skills 目录即可（不依赖其他 SE12 Skill 或玄武 AI；产出证据记录、判断案例、反例与方法候选，不训练或蒸馏模型权重）：

```bash
git clone https://github.com/chenxuanwu107-cell/xcsoa-expert-cognitive-distillation.git
mkdir -p .agents/skills && cp -R xcsoa-expert-cognitive-distillation/skills/ecd .agents/skills/
# Codex / Gemini / Cursor / Claude Code 按宿主规范放入 .agents/skills/、.cursor/skills/ 或 .claude/skills/
```

## 行为对比：不用 Skill vs. 使用 ECD

> 输入示例：*“根据 `07:50` 交班记录、`08:05` 签到日志、`17:00` 出勤报告与次日简报转述，提炼协调员选择改期开课的判断依据。”*

| 维度 | 不用 Skill（常见坏习惯） | 使用 ECD（严格对应 [SKILL.md](skills/ecd/SKILL.md) · [evidence.md](skills/ecd/references/evidence.md) · [evaluation.md](skills/ecd/references/evaluation.md)） |
| --- | --- | --- |
| **当时可见线索 vs. 事后归因** | 用 `17:00` 的出勤结果反推 `08:05` 决策时的主观动机，编造未记载偏好。 | **严格恢复决策时视图**：仅以选择前 `07:50` 的已知线索还原备选方案；将 `08:05` 实际开课与 `17:00` 事后结果分开记录；未记载的动机与安全后果标注 `UNKNOWN`。 |
| **同源转述去重** | 把 `17:00` 出勤报告与次日简报当成两条独立印证。 | **按来源家族归并**：将次日简报归入原出勤报告同一证据家族，不重复计为独立证明。 |
| **强基线零差量证伪与反事实** | 堆叠新规则并用弱基线对比宣称提升，不做条件反转检查。 | **强基线 `C0` 对照与反转/不变性负控**：允许 `C0` 使用常规推理，若已覆盖提案则记 `NO_EVALUABLE_DELTA`；要求真反转条件与无关条件不变性控制（实测前标 `NOT_RUN`）。 |

<details>
<summary>Skill 内部模块、样例提示词与 Post-F7 研究边界</summary>

- **内部模块**：[SKILL.md](skills/ecd/SKILL.md) · [证据保真](skills/ecd/references/evidence.md) · [评价与停止](skills/ecd/references/evaluation.md) · [四类模板](skills/ecd/references/templates.md) · [交接规则](skills/ecd/references/handoff.md)
- **样例提示词**（配合[公开样例](docs/EXAMPLES.md)中的虚构工坊记录）：
  ```text
  使用 ECD 为第二个工坊准备判断案例。区分决策当时已知事实、实际动作记录与可安全迁移的条件；
  给出一个会使结论反转的条件，并将未记载的原始动机保留为 UNKNOWN。
  ```
- **研究基础**：基于 2026 年 10 月 30 日 Post-F7 v0.1 研究候选（`ACCEPT_IN_REVIEWED_SCOPE`、`NO_CHANGE_CORE + ZERO_NEW_OPERATIONAL_METHOD`）。M1 与 M2-P 分别保留待评价；工作被研究的专家并无参与、认可或背书。详见[研究状态](docs/RESEARCH_STATUS.md)与[发布验证](docs/TESTS.md)。

</details>

## 拟采用许可与审计索引

- **拟采用定制 Source-Available 许可**：[XCSOA Individual & Independent Professional Use License v0.1.0](LICENSE)（`PENDING_EXPRESS_ADOPTION_AND_AUTHORIZED_PUBLICATION`）。须明确采用准确文本并按指定 ECD 发行范围获准公开发布后生效；允许符合条件的个人商业使用与普通工作成果交付，组织运行、间接运行及代理使用须另行授权。适用法律与平台权利独立有效。

<details>
<summary>法律文件、来源账本与 31 文件清单</summary>

- **许可与法务**：[英文正文](LICENSE) · [许可中文参考](legal/LICENSE-CANDIDATE.zh-CN.md) · [许可状态](legal/REVIEW.md) · [云端处理](legal/CLOUD_PROCESSING.md) · [权利审计](legal/RIGHTS_AUDIT.md)
- **清单与安全**：[文件清单（31 文件）](FILE_LIST.md) · [来源账本](provenance/SOURCE_LEDGER.json) · [适配说明](provenance/ADAPTATION.md) · [发布清单](release-manifest.json) · [安全报告](SECURITY.md)

</details>

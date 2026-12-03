# 成绩单（FIDELITY）

本文件过没过都照写。阈值在 [`holdout/history/PROTOCOL.md`](holdout/history/PROTOCOL.md) 和 [`holdout/future/PREDICTIONS.md`](holdout/future/PREDICTIONS.md) 里预先写死。

| 项目 | 状态 |
|---|---|
| 引文逐字一致 | **78/78 通过**（2026-12-02，`tools/check_quotes.py` 从公开出处现取原文全量核对，不是抽查） |
| 双标注 κ | **0.806**（91 条中 76 条一致，达到预注册的 κ ≥ 0.6） |
| 历史封存考题：方向命中率 vs 基线 | 评测进行中，数字尚未出 |
| 未来内容封存预测（2026-12-03 至 2027-02-28） | 已封存，窗口尚未结束，不能评分 |
| 熟悉她的人盲辨（≥5 人，≥60% 认为更像她） | **待做，未进行** |
| 她本人逐条确认（≥70%） | **待做，未进行** |
| 团队 A/B（30 天，返工次数、评审轮数） | **待做，未进行** |

## 双标注 κ（已完成）

- 题目：历史封存 91 条 React 评审评论，按 `eval/codebook.json` 的 7 类各选一个主类。
- 标注者一：Grok Bot（规则作者，人工阅读原文），见 `eval/labels_primary.jsonl`。
- 标注者二：agy。91 条里 30 条用 `Gemini 4 Hydrogen (High)`，24 条用 `(Medium)`，其余 37 条用 `(Low)`（High/Medium 当时出现 503，偏离已记在 `holdout/history/PROTOCOL.md`）。见 `eval/labels_agy.jsonl`。
- 一致 76/91，Cohen's κ = 0.806。类目表可用。
- 限制：两名都是 AI，标注者一同时是规则作者。κ 只说明类目是否清楚，不能替代人类双标。

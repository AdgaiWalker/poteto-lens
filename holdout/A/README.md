# 构念 A 题目（v1，已封存，未开考）

- `items_A_v1.jsonl`：71 题情境（只含她表态前的合法信息，不含她的话、状态与后续事件）
- `gold_A_v1.jsonl`：由 `eval/constructA/label.py` v1.1 从公开 PR 时间线自动推出的标签（存四类；主分析把 ask_evidence 并入 request_changes）
- `SHA256SUMS`：上面两个文件的哈希
- `spotcheck_A_v1.csv`：人工抽检 24 题模板（盲标，不含规则标签）
- `spotcheck_A_v1_blind.csv`：致盲表（无标签列）
- `spotcheck_A_v1_selfcheck.csv`：规则作者自检标签（**不是独立标注者，门槛变弱**）
- `spotcheck_A_v1_selfcheck_agreement.json`：自检 vs 金标准的 κ（四类 0.834，三类 0.878；均 ≥0.6）
- `labels_auto.json`：全部入池的 PR 与规则标签；`exclude_prs.json`：排除清单（v1/v2 旧题、evidence 与规则引用的 PR）

预注册：`eval/diagnostic/DRAFT_PREREG_NEXT.md`。开考需要哆啦点头。

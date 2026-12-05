# 构念 A 脚本

在一个工作目录里按顺序跑（需要 `gh` 已登录，只读）：
1. `fetch_list.py` → `candidates_raw.json`
2. `fetch_detail.py`（需 `exclude_prs.json`）→ `cache/`（公开 PR 原始时间线，不入仓）
3. `label.py` → `labels_auto.json`（规则 v1.1，无模型）
4. `build_items.py` → `items_A_v1.jsonl`、`gold_A_v1.jsonl`（分层每类最多 23 题，排除 `smoke_items.jsonl`）
5. `predict_A.py prompts <items> baseline|rules <outdir>`，再用 `run_pi.sh`（Pi → magpie/opencode-go/deepseek-v4.1-flash）以 `xargs -P2` 跑；`predict_A.py parse <outdir>` 只检查格式。
   **正式预测与计分须等哆啦点头**，按 `eval/diagnostic/DRAFT_PREREG_NEXT.md`。
6. `agreement.py`：Pi 辅助标注与规则标签的一致率（诊断，不是门槛）。

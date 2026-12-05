# 预注册：构念 A「预测 poteto 在 PR 上的下一步动作」

状态：**定稿，待哆啦点头开考**（2026-12-04 美东）。点头前不跑正式预测、不算正式成绩、不写 v3 规则、不加长规则。本文件的 git 提交时间即封存时间。

题目与金标准：`holdout/A/items_A_v1.jsonl`（71 题情境，无答案）、`holdout/A/gold_A_v1.jsonl`（规则标签）；sha256 见 `holdout/A/SHA256SUMS`。脚本：`eval/constructA/`。抽检自检：`holdout/A/spotcheck_A_v1_selfcheck.csv`、`holdout/A/spotcheck_A_v1_selfcheck_agreement.json`。

## 0. 与旧考的关系

- 不用 v1 的 91 条、v2 的 40 条，也不用 `evidence.jsonl` 与规则文件里引用过的 PR（共 89 个 PR，按 PR 级排除，清单 `holdout/A/exclude_prs.json`）。
- 已公布的 v1/v2 官方分冻结，不改。
- **12 条封存预测**（`holdout/future/PREDICTIONS.md`，窗口 2026-12-03 至 2027-02-28）：本题只取她第一次表态早于 2026-12-03 00:00（纽约时间）的 PR，与该窗口零重叠；建题全程没有读取窗口内任何内容，也不看、不碰那 12 条的答案。

## 1. 构念与标签

给定她第一次对一个 PR 表态**之前**的合法情境，预测她这一步的动作。

### 1.1 主分析：三类（2026-12-04 哆啦定）

把 `ask_evidence` 并入 `request_changes`：

| 标签 | 含义 | 判别要点 |
|---|---|---|
| ship | 放行 | 批准 / LGTM，最多附不阻塞的小建议 |
| request_changes | 要求修改（含要证据） | 合并前必须改；正式「Request changes」、事实型改动要求，或要测试/度量/复现等证据 |
| reject | 拒收整单 | 关闭、撤回、拆到别处 |

过线标准、主命中率、主 McNemar 均按此三类口径计算。多数类基线按三类重报（见第 6 节）。

### 1.2 次要分析：四类（原口径）

| 标签 | 含义 | 判别要点 |
|---|---|---|
| ship | 放行 | 批准 / LGTM，最多附不阻塞的小建议 |
| request_changes | 要求实质修改 | 合并前必须改；正式「Request changes」或事实上的改动要求 |
| reject | 拒收整单 | 关闭、撤回、拆到别处 |
| ask_evidence | 要证据 | 要测试、度量、复现、基准等，而不是直接要改代码 |

四类只作次要：报 4×4 混淆矩阵与各类命中，**不单独决定过不过线**。`ask_evidence` 只有 4 题，不单独报命中率。

## 2. 标签从她的真实后续动作自动推出（不靠模型判断）

单位：她没有作者身份的 PR 上，她的**第一次介入**（第一条 review、PR 评论或行内评论）。决策窗口：第一次介入后 60 分钟内她的所有动作。按以下优先级取第一条命中的（实现：`eval/constructA/label.py`）；金标准仍存四类，主分析时再把 ask_evidence 映射进 request_changes：

1. **reject**：窗口内她把 PR 关闭且未合并；或 7 天内她关闭、PR 从未合并、关闭前她没批准过。
2. **request_changes**：窗口内有她 state=changes_requested 的 review。
3. **ship**：窗口内有她 state=approved 的 review，或她合并了 PR。
4. **ask_evidence**：窗口内只有评论，且她某一句话（去掉代码块、行内代码、图片后）点名要证据（加测试 / 测试用例 / 复现 / 基准 / 度量 / profile / 性能数据 / 前后对比 / sandbox），并且是请求句（含「?」或 can you / could you / please 等）。
5. **request_changes（事实型）**：窗口内只有评论、没有批准，内容是实质性的（有行内 diff 评论或改动请求词），之后作者又推了提交，且后来她批准或 PR 合并。
6. 其余**不入题**：`comment_approving_no_state`（只写 LGTM / r+ 之类、没有正式 review 状态）与 `comment_other`，单独计数，不硬塞进四类。

**规则修订记录（如实披露）：** v1.0 规则跑过一轮 Pi 辅助标注后，发现两处规则错误：ask_evidence 把「tests are failing」、文件路径 tests/…、截图等误判成要证据；事实型 request_changes 收进了「@homu r+」「otherwise LGTM」之类的放行。于是改成 v1.1（上面的 4、5、6），只改了这一次。修订前没有跑任何预测。v1.0 的标签不用。

## 3. 题源与抽样

1. 候选：GitHub 搜索 `reviewed-by:poteto` / `commenter:poteto`（只读 API），排除她自己的仓库（poteto/*，主要是 hiring-without-whiteboards 的名单 PR）、她自己写的 PR，以及第 0 节的排除清单。共 405 个 PR，拉到 404 个（1 个 API 出错），打标后入池：ship 249、request_changes 30、reject 21、ask_evidence 4；不入题 98（LGTM 无状态 49、其它 49），没有介入记录的 2 个。
2. 分层抽样：每类按 sha256(repo#pr) 排序取前 23 题，不够就全取；格式冒烟用过的 8 个 PR 永不入题。**结果 71 题：ship 23、request_changes 23、reject 21、ask_evidence 4。不重抽。**
3. **ask_evidence 只有 4 题，没有凑数。** 三类口径下 request_changes 合计 27 题。
4. **必须按年代和仓库分片报告**（2026-12-04 哆啦定，保持 71 题不重抽）：时代与仓库并不均衡——react/react 37 题（ship 17、reject 14、request_changes 6），2016–2018 年的 Ember 仓集中在 request_changes。官方结果必须同时报全样本与切片（至少：≤2018 Ember 系、≥2020 React/Relay 系；按仓库 react/react vs 其它）。切片命中率不单独决定过不过线，但必须写进成绩报告，防止模型靠仓库或年份猜。

## 4. 预测者可见 / 不可见（只用 C0–C2 那种合法情境）

- **可见**：仓库、PR 标题、作者、PR 描述；她表态时 PR 的改动（她第一次介入前最后一个提交相对 base 的 compare，每个文件截断，有 17 题取不到）；她介入前别人已有的讨论（排除机器人，最多 15 条）。
- **不可见**：她这一步写的任何文字、review 状态，以及之后发生的任何事（作者回复、后续提交、合并或关闭）。情境文件里已核对：她的发言 0 条。
- 规则组另附冻结的 `rules/v1/compact.txt`（不写 v3，不加长）；基线组不附。两组同一模型、同一提示（`eval/constructA/predict_A.py`），经 Pi 调 `magpie/opencode-go/deepseek-v4.1-flash`，并发 ≤2，temperature 由 Pi 默认，每题一次，答案解析失败的记为错。主分析预测目标为三类；模型若输出 ask_evidence，评分时并入 request_changes。

## 5. 标注一致性

- 金标准 = 第 2 节的规则标签（存四类；主分析映射为三类）。
- **人工抽检（开考门槛）——规则作者自检（门槛因此变弱）**：
  - 2026-12-04 哆啦决定由本 bot（规则作者）自己盲标，**不是**独立标注者。所有报告必须写明：**这是规则作者自检，不是独立标注者，一致性门槛因此变弱。**
  - 致盲方式：从 `spotcheck_A_v1.csv` 生成 `spotcheck_A_v1_blind.csv`（去掉标签列，只留题号/URL/首小时原文提示）；标注者先只读 codebook（本文件第 1–2 节）与对应 PR 的公开时间线缓存，**在写下 24 个自检标签之前不打开** `gold_A_v1.jsonl`、`labels_auto.json`、Pi 辅助标注结果或答案哈希对照。
  - 题单：`holdout/A/spotcheck_A_v1.csv` 的 24 题（ship 7、request_changes 7、reject 6、ask_evidence 4）。自检标签见 `spotcheck_A_v1_selfcheck.csv`。
  - 结果（对答案后才计算，详见 `spotcheck_A_v1_selfcheck_agreement.json`）：
    - 四类（自检出现 2 题 `unclear`，作第 5 类参与计算，与金标准四类均不合意）：κ = 0.834，一致率 21/24 = 87.5%。
    - 三类（ask_evidence→request_changes；unclear 仍单独）：κ = 0.878，一致率 22/24 = 91.7%。
    - 不一致 3 题：`react/react#29656`（自检 unclear vs 金 request_changes：行内 FYI 是否算实质要改）、`adopted-ember-addons/ember-metrics#164`（自检 unclear vs 金 ask_evidence：叙述「I didn't add a test」是否算要证据）、`adopted-ember-addons/ember-changeset-validations#56`（自检 request_changes vs 金 ask_evidence：多条行内改动要求 vs 规则命中要证据句）。
  - **κ ≥ 0.6**：四类与三类均过自检关。因系规则作者自检，**仍须哆啦点头才开考**；不过线时不改标签凑 κ、不改规则、不重抽。
- 辅助（**不算门槛**）：Pi 只看她第一小时写的话、不看状态和后续事件，独立标了 71 题。20 题判为 unclear（多是没写字的直接批准）；其余 51 题与规则标签一致率 72.5%，κ = 0.617（`eval/constructA/pi_aux_agreement.json`）。这个 κ 偏乐观，因为 v1.1 规则是看过同一批 Pi 结果后修的。最弱的是事实型 request_changes（15 题里 8 题一致）。

## 6. 基线、过线与统计（先写死）

- 参照（主分析三类）：ship 23、request_changes 27、reject 21 → **多数类基线** = 27/71 = 38.0%（request_changes）；同时报告同模型无规则基线。四类次要口径下多数类仍为 23/71 = 32.4%。
- **过线**（主分析三类，三条同时满足）：
  1. 规则组命中率 ≥ 55%；
  2. 规则组比同模型基线高 ≥ 10 个百分点；
  3. 规则组 vs 基线的配对 **McNemar 精确检验（双侧）p < 0.05**。
- 另报（不影响过不过线）：规则组对多数类的单侧二项检验；三类混淆矩阵；**四类次要** 4×4 混淆矩阵；**按时代、仓库、有无 diff 切片**（见第 3.4 节，必须报告）。
- 统计功效提醒：n=71 时，+10 pt 只有不一致对足够偏向一边才显著，例如 18:6，p≈0.023。

## 7. 停止条件

- 同一预测步骤连续失败 2 次（Pi/网关不可用）→ 停下记录，不换未授权的模型。
- 抽检 κ 不达标（见第 5 节）→ 不开考。
- 发现与旧题、排除清单或封存窗口重叠 → 剔除重叠题，有效题数低于 60 就停，重新取样，不降过线标准。
- 哆啦没点头 → 不跑正式预测。

## 8. 仍由哆啦决定

- 是否开考（跑正式两组）。抽检已由规则作者自检完成（κ 过线但门槛变弱）；独立标注者是否补做由她决定。
- ~~ask_evidence 主/次~~：已定——三类为主、四类为次。
- ~~抽检由谁做~~：已定——本 bot 自检。
- ~~年代/仓库偏差~~：已定——保持 71 题，分片报告。
- 是否联系 poteto 本人；agent 优先服务哪一件团队任务；是否做 30 天团队 A/B。

## 附：格式冒烟（不是成绩）

用不入题的 8 个池外 PR（4 个 ship、4 个 request_changes），基线和规则两组各跑一次，16/16 都解析成合法标签（`eval/constructA/smoke/`）。没有计算命中率。

## 附：选择构念 A 的消融依据（据 `ABLATION_RESULTS.md`，诊断数字）

保持推荐 **构念 A**，不改写为 B/C。数字（v1 一致子集 n=76，DeepSeek V4.1 Flash，effort=low，基线 / 规则）：

| 条件 | 基线 | 规则 |
|---|---|---|
| C0 official-like | 31.6% | 39.5% |
| C1 +PR 描述 | 42.1% | 34.2% |
| C2 +既有线程 | 43.4% | 40.8% |
| C3 上限（见正文，非官方构念） | 90.8% | 90.8% |

- 测量失败成立：合法上下文下最高 43.4%，现行线（≥50% 且 +10 pt）不可达；C3 说明类目可测。
- 蒸馏失败未证实：规则无稳定优势（差 +7.9 / −7.9 / −2.6 / 0，p 均 > 0.2）。旧考法判不了蒸馏成败。
- 不选 C：v1 上「有 diff 更易预测」未复现（C2 基线 36.7% vs 无 diff 47.8%）。不选 B：消融无 B 的数字，标注成本高。
- 未验证事项：四类动作尚未被实验直接测过；多数类基线需在取样后、封存前报告，过线线是否随之调整由哆啦决定。本草案不改任何已公布的官方分。

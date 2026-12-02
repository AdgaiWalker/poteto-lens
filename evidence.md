# 证据清单

整理时间：2026-12-02（纽约时间）。只用公开资料。机器可读的引文表在 [`evidence.jsonl`](evidence.jsonl)（23 条规则共 78 条短引），`python3 tools/check_quotes.py` 会现取原文逐字核对。

## 一、一手材料（她在做事时留下的痕迹）

| 材料 | 规模 | 本仓怎么用 |
|---|---|---|
| [pstack 源码](https://github.com/cursor/plugins/tree/398a4386fc824cb5e5aa538b156fccc93c73857a/pstack)，MIT，署名 Lauren Tan，版本 0.15.50 | 60 个 skill、159 个 md；pstack 路径 178 次提交，172 次作者为 lauren | 原则与流程的原话；提交标题用来看她删了什么、改了什么主意 |
| [react/react](https://github.com/react/react) 中她的评审 | 她评审或评论过的他人 PR 292 个；取到她的评论 267 条（2022–2026）。按 PR 切出训练 176 条、封存 91 条 | 训练集用来归纳规则，封存集只用来考试 |
| 她的 skill 仓：[how](https://github.com/poteto/how)、[noodle](https://github.com/poteto/noodle)、[brainmaxxing](https://github.com/poteto/brainmaxxing) | 3 个仓的 README | 只用来确认 pstack 之前的思路（多模型批评、技能编排、反思与修剪循环），未单独立规则 |

## 二、二手材料（她对外讲，用来交叉印证）

来自公开原料仓 [AdgaiWalker/distill-sources](https://github.com/AdgaiWalker/distill-sources/tree/c2f6fc69a18424ebee8f4e4951f096a47d08a7d0/poteto)（固定在提交 `c2f6fc6`）：

- X 帖 2550 条（原创及长帖等主料 411 条）。
- AIE CODE 2026-11-11 演讲《All Code Is Slop (Except Mine)》[官方机器逐字稿](https://ai.engineer/api/code/reading-download/transcripts/lauren-tan.md)。
- 2026-09-21 视频讲座 [here's how i shipped 2,500 PRs](https://x.com/poteto/status/2102050467505430555) 的机器转写（未人工校对，例如把 2,500 听成 2,000）。

## 三、交叉印证

一条规则若同时有 2024–2025 年的 React 评审（她做事）和 2026 年的 pstack、帖子或演讲（她讲道理），说明这条判断跨时间、跨场合都成立。

| 印证情况 | 规则 |
|---|---|
| 做事 + 讲道理都有（React 评审 + pstack/X/演讲） | R03、R04、R05、R07、R08、R09、R10、R13、R15、R17、R19、R20、R23 |
| 只有讲道理（pstack/X/演讲，跨两种以上来源） | R06、R14、R16、R18 |
| 只有 pstack 一种来源 | R21、R22（权重较低） |
| 只有 React 评审 | R01、R02、R11、R12（2026 年材料里未见反例，也未见重申） |

## 四、时间演变（她改过主意或换了重心）

- **注释**：2024-11 她的标准是「只给不显然的地方写注释」（[来源](https://github.com/react/react/pull/31409#issuecomment-2463182571)）；2026-10 变成「禁掉并删除大多数注释」（[来源](https://x.com/poteto/status/2110149626133438732)），理由是 agent 会复制注释里的绕路。见 R10。
- **从评审人到环境设计者**：2024–2025 年她主要在评审里逐条指出问题；2026 年她主张把每次纠正变成结构或检查，最终让 agent 自己合 PR（[演讲](https://ai.engineer/api/code/reading-download/transcripts/lauren-tan.md)）。见 R06、R14。
- **pstack 一直在删**：178 次提交中有 14 次标题含 cut、delete、drop、remove、simplify 或 trim，例如「cut 19 more instructions Opus 5.5 does not need」（[b0b9c7a](https://github.com/cursor/plugins/commit/b0b9c7a)）。
- **评审文风变化（推断）**：2026-10 她在 react/react 的评审（例如 [#36921](https://github.com/react/react/pull/36921#discussion_r4244809120)）出现大段测量数据和结构化句式，和 2024–2025 年的短问句差别明显。可能用了 agent 辅助写评审，这一点未核实。语气层统计以 2025 年及以前为主。

## 五、没收或没用的

- React RFC 与工作组讨论：未读。
- 她 2021–2023 年的早期发言、博客：未盘点。
- 演讲原声：只用了机器逐字稿，未对原声校对。
- 她回复他人的 X 帖：只在原料仓里，本仓没有据此立规则。

# poteto-lens

> **非本人、非官方。** 这是一个根据公开资料整理的工程判断 skill，**不是** lauren（[@poteto](https://x.com/poteto)，Lauren Tan）本人，**不代表**她本人、她的雇主或她参与的任何项目（包括 React、Grok Bot、SpaceX AI、Cursor）。
> 每条规则都能点回公开出处（GitHub 评审、pstack 源码与提交、她的公开帖和演讲）。规则是我们的归纳，可能归纳错；出处才是她说过的话。
> **lauren 本人如果要求删除或修改，我们会照做**：在本仓库开 issue 即可。

## 这是什么

一个给团队用的「工程搭档」skill，按她公开表现出来的判断顺序，帮你做六件事：PR 评审、任务拆解、需求挑刺、验证方案、派活给 agent、事故复盘。

目标是提高团队做事的效率和质量，不是模仿她这个人。

- [`SKILL.md`](SKILL.md)：agent 直接加载用的入口。
- [`rules/`](rules/README.md)：当前是 v2（20 条）。v1 的 23 条冻结保留，官方成绩未通过。每条写明情境、她的选择、放弃了什么、反例、时间和出处。
- [`evidence.md`](evidence.md)：原料清单、交叉印证、时间演变；[`evidence.jsonl`](evidence.jsonl) 是机器可读的引文表。
- [`voice.md`](voice.md)：语气层，**默认关闭**，只改措辞不改判断。
- [`FIDELITY.md`](FIDELITY.md)：成绩单，过没过都照写。
- [`holdout/`](holdout/)：预注册的封存考题与预测。
- [`DISCLAIMER.md`](DISCLAIMER.md)：使用边界。

## 怎么用

把整个仓库放进你的 agent 技能目录（例如 `~/.cursor/skills/poteto-lens/` 或 `.claude/skills/poteto-lens/`），然后说「用 poteto-lens 评审这个 PR」之类的话。

## 怎么核对

```bash
python3 tools/check_quotes.py   # 从公开出处现取原文，逐字核对 evidence.jsonl 里的每条引文
```

## 许可

本仓库的文字用 MIT 许可。引用的 pstack 内容来自 [cursor/plugins](https://github.com/cursor/plugins/tree/main/pstack)，MIT 许可，版权归 Lauren Tan。引用的 React 评审评论来自 [react/react](https://github.com/react/react) 的公开讨论，只做短引并附链接。

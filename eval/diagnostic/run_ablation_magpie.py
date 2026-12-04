#!/usr/bin/env python3
"""DIAGNOSTIC protocol ablation on the unsealed v1 set. Not an official score.

Conditions: C0 official-like | C1 +pr_body | C2 +thread | C3 ceiling(+target body)
Arms: baseline | rules (frozen rules/v1/compact.txt)
Model: Magpie group/tier-work for ALL arms.

Usage:
  python3 eval/diagnostic/run_ablation_magpie.py predict C0 baseline
  python3 eval/diagnostic/run_ablation_magpie.py predict C2 rules
  python3 eval/diagnostic/run_ablation_magpie.py score
Env: MAGPIE_GATEWAY_BASE, MAGPIE_GATEWAY_KEY (never printed or written);
     MAGPIE_MODEL (default group/tier-work) and MAGPIE_FILE_TAG name the model and output files.
     MAGPIE_MAX_TOKENS (default 2048; the reasoning model needs 8192 or its reasoning eats the budget).
     MAGPIE_EFFORT (optional reasoning_effort: low|medium|high).
     Second pass: MAGPIE_MODEL=opencode-go/deepseek-v4.1-flash MAGPIE_FILE_TAG=opencode-go-deepseek-v4.1-flash
"""
import json, os, re, sys, time, urllib.error, urllib.request
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
EVAL = HERE.parent
DATA = HERE / "v1_enriched.jsonl"
CODEBOOK = json.load(open(EVAL / "codebook.json", encoding="utf-8"))
CB = "\n".join(f"{k}: {v}" for k, v in CODEBOOK.items())
KIND = {
    "review_comment": "行内评审评论（针对某段代码）",
    "review": "评审总结（提交 review 时写的话）",
    "issue_comment": "PR 对话区评论",
}
REQUESTED = os.environ.get("MAGPIE_MODEL", "group/tier-work")
FILE_TAG = os.environ.get("MAGPIE_FILE_TAG", "magpie-tier-work")
VALID = set("ABCDEFG")
CONDS = ("C0", "C1", "C2", "C3")
ARMS = ("baseline", "rules")
SECRET_RE = re.compile(r"(?i)(bearer\s+)[A-Za-z0-9._\-]+")


def scrub(text):
    if not text:
        return text
    key = os.environ.get("MAGPIE_GATEWAY_KEY") or ""
    if key:
        text = text.replace(key, "[redacted]")
    return SECRET_RE.sub(r"\1[redacted]", text)


def clip(s, n):
    s = s or ""
    return s if len(s) <= n else s[:n] + "\n…[truncated]"


def context(x, cond):
    s = (
        f"仓库：react/react\nPR 标题：{x['pr_title']}\nPR 作者：{x['pr_author']}\n"
        f"评论类型：{KIND[x['kind']]}"
    )
    if x.get("path"):
        s += f"\n文件：{x['path']}\n被评论的 diff 片段：\n{clip(x.get('diff_hunk') or '', 800)}"
    if cond in ("C1", "C2", "C3"):
        s += f"\nPR 描述：\n{clip(x.get('pr_body') or '', 1200)}"
    if cond in ("C2", "C3"):
        th = x.get("prior_thread") or ""
        if th.strip():
            s += f"\n该条评论之前的既有线程（不含要预测的那条）：\n{clip(th, 2400)}"
        else:
            s += "\n该条评论之前的既有线程：（无）"
    if cond == "C3":
        s += f"\n【信息上限臂】目标评论正文（仅诊断，非官方构念）：\n{clip(x.get('target_body') or '', 1200)}"
    return s


def make_prompt(x, arm, cond, rules):
    who = "评审者是 poteto（Lauren Tan，React Compiler 核心团队成员）。"
    extra = (
        f"\n下面是从她的公开工程实践归纳出的规则，请用它们来推断她会关注什么：\n{rules}\n"
        if arm == "rules"
        else ""
    )
    if cond == "C3":
        task = (
            "对下面情境，根据给出的目标评论正文，判断它最可能属于哪一类（只选一个字母）。"
            "这是信息上限诊断，不是官方考试。"
        )
    else:
        task = (
            "对下面每个情境，预测她留下的这条评论最可能属于哪一类（只选一个字母）。"
            "你看不到要被分类的那条评论原文。"
        )
    return (
        f"{who}{extra}\n{task}\n类目表：\n{CB}\n\n#0\n{context(x, cond)}\n\n"
        f"只输出 JSON 数组，形如 [{{\"i\":0,\"label\":\"C\"}}, ...]，不要别的文字。"
    )


def parse_label(text):
    if not text:
        return None
    m = re.search(r"\[.*\]", text, re.S)
    blob = m.group(0) if m else text
    try:
        obj = json.loads(blob)
    except json.JSONDecodeError:
        m2 = re.search(r'"label"\s*:\s*"([A-G])"', text)
        return m2.group(1) if m2 else None
    if isinstance(obj, list) and obj:
        lab = obj[0].get("label")
    elif isinstance(obj, dict):
        lab = obj.get("label")
    else:
        return None
    return lab if lab in VALID else None


def chat(prompt):
    base = (os.environ.get("MAGPIE_GATEWAY_BASE") or "").rstrip("/")
    key = os.environ.get("MAGPIE_GATEWAY_KEY")
    if not base or not key:
        raise RuntimeError("MAGPIE_GATEWAY_BASE/KEY 未设置")
    payload = {
        "model": REQUESTED,
        "temperature": 0,
        "seed": 0,
        "max_tokens": int(os.environ.get("MAGPIE_MAX_TOKENS", "2048")),
        "messages": [{"role": "user", "content": prompt}],
    }
    if os.environ.get("MAGPIE_EFFORT"):
        payload["reasoning_effort"] = os.environ["MAGPIE_EFFORT"]
    req = urllib.request.Request(
        base + "/v1/chat/completions",
        data=json.dumps(payload).encode(),
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            data = json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")[:300]
        raise RuntimeError(f"HTTP {e.code} {e.reason}: {scrub(body)}") from None
    except Exception as e:
        raise RuntimeError(scrub(str(e))) from None
    choice = (data.get("choices") or [{}])[0]
    msg = choice.get("message") or {}
    return msg.get("content") or "", data.get("model") or REQUESTED, choice.get("finish_reason"), data.get("usage") or {}


def one_label(prompt):
    last = ""
    for _ in range(3):
        try:
            text, returned, finish, usage = chat(prompt)
            last = text
            lab = parse_label(text)
            if lab:
                return lab, returned, finish, usage
            last = f"unparsable finish={finish} content={text[:200]!r}"
        except (RuntimeError, TimeoutError, json.JSONDecodeError) as e:
            last = scrub(str(e))
        time.sleep(4)
    raise RuntimeError("未得到合法标签：" + last[:200])


def out_path(cond, arm):
    return HERE / f"pred_ablate_{cond}_{arm}_{FILE_TAG}.jsonl"


def predict(cond, arm):
    if cond not in CONDS or arm not in ARMS:
        sys.exit("usage: predict C0|C1|C2|C3 baseline|rules")
    out = out_path(cond, arm)
    done = set()
    if out.exists():
        done = {r["url"] for r in (json.loads(l) for l in out.open(encoding="utf-8") if l.strip()) if r.get("label") in VALID}
    xs = [json.loads(l) for l in open(DATA, encoding="utf-8") if l.strip()]
    xs = [x for x in xs if x["url"] not in done]
    rules = ""
    if arm == "rules":
        rules = open(ROOT / "rules" / "v1" / "compact.txt", encoding="utf-8").read()
    failures = 0
    if os.environ.get("MAGPIE_REVERSE"):
        xs = xs[::-1]  # second worker on the same cell walks from the other end
    for i, x in enumerate(xs):
        if out.exists() and x["url"] in {r["url"] for r in (json.loads(l) for l in out.open(encoding="utf-8") if l.strip()) if r.get("label") in VALID}:
            continue  # another worker already did it
        lab = "?"
        usage = {}
        returned = REQUESTED
        try:
            lab, returned, finish, usage = one_label(make_prompt(x, arm, cond, rules))
            failures = 0
            reason = usage.get("completion_tokens_details") or {}
            print(
                "predict", cond, arm, i + 1, "/", len(xs), lab,
                "model", returned, "finish", finish,
                "completion_tokens", usage.get("completion_tokens"),
                "reasoning_tokens", reason.get("reasoning_tokens"),
                flush=True,
            )
        except Exception as e:
            failures += 1
            print("predict_err", cond, arm, i, scrub(str(e)), flush=True)
            if failures >= 2:
                with out.open("a", encoding="utf-8") as f:
                    f.write(json.dumps({
                        "url": x["url"], "label": "?", "cond": cond, "arm": arm,
                        "model": returned, "requested_model": REQUESTED,
                        "DIAGNOSTIC": True,
                    }, ensure_ascii=False) + "\n")
                print("STOP 连续失败 2 次", flush=True)
                sys.exit(2)
        with out.open("a", encoding="utf-8") as f:
            f.write(json.dumps({
                "url": x["url"], "label": lab, "cond": cond, "arm": arm,
                "model": returned, "requested_model": REQUESTED,
                "effort": os.environ.get("MAGPIE_EFFORT") or "default",
                "in_tokens": usage.get("prompt_tokens") if lab != "?" else None,
                "out_tokens": usage.get("completion_tokens") if lab != "?" else None,
                "DIAGNOSTIC": True,
            }, ensure_ascii=False) + "\n")


def load_pred(cond, arm):
    p = out_path(cond, arm)
    if not p.exists():
        return {}
    return {json.loads(l)["url"]: json.loads(l) for l in p.open(encoding="utf-8") if l.strip()}


def confusion(gold, pred, urls, labels="ABCDEFG"):
    mat = {a: {b: 0 for b in labels} for a in labels}
    for u in urls:
        g, p = gold[u], pred[u]
        if g in mat and p in mat[g]:
            mat[g][p] += 1
    return mat


def acc(gold, pred, urls):
    if not urls:
        return None
    return sum(gold[u] == pred[u] for u in urls) / len(urls)


def score():
    xs = [json.loads(l) for l in open(DATA, encoding="utf-8") if l.strip()]
    gold = {x["url"]: x["label_primary"] for x in xs}
    meta = {
        "n_all": len(xs),
        "n_agreed": sum(1 for x in xs if x["agreed"]),
        "no_path": sum(1 for x in xs if not x["has_path"]),
        "no_diff": sum(1 for x in xs if not x["has_diff"]),
        "no_pr_body": sum(1 for x in xs if not x["has_pr_body"]),
        "thread_before_empty": sum(1 for x in xs if x.get("prior_thread_n", 0) == 0),
    }
    agreed_urls = [x["url"] for x in xs if x["agreed"]]
    all_urls = [x["url"] for x in xs]
    no_diff_agreed = [x["url"] for x in xs if x["agreed"] and not x["has_diff"]]
    has_diff_agreed = [x["url"] for x in xs if x["agreed"] and x["has_diff"]]

    results = {
        "DIAGNOSTIC": True,
        "not_official": True,
        "model_requested": REQUESTED,
        "meta": meta,
        "conditions": {},
    }
    maj = Counter(gold[u] for u in agreed_urls).most_common(1)[0]

    for cond in CONDS:
        pb = load_pred(cond, "baseline")
        pr = load_pred(cond, "rules")
        entry = {"baseline_n": len(pb), "rules_n": len(pr), "incomplete": False}
        if len(pb) < len(xs) or len(pr) < len(xs):
            entry["incomplete"] = True
            entry["missing_baseline"] = sorted(set(all_urls) - set(pb))
            entry["missing_rules"] = sorted(set(all_urls) - set(pr))
        urls = [u for u in agreed_urls if u in pb and u in pr and pb[u]["label"] in VALID and pr[u]["label"] in VALID]
        urls_all = [u for u in all_urls if u in pb and u in pr and pb[u]["label"] in VALID and pr[u]["label"] in VALID]
        b = {u: pb[u]["label"] for u in urls_all}
        r = {u: pr[u]["label"] for u in urls_all}
        models_b = sorted({pb[u].get("model") for u in urls_all})
        models_r = sorted({pr[u].get("model") for u in urls_all})
        entry.update({
            "pred_models_baseline": models_b,
            "pred_models_rules": models_r,
            "agreed": {
                "n": len(urls),
                "baseline_hits": sum(b[u] == gold[u] for u in urls),
                "rules_hits": sum(r[u] == gold[u] for u in urls),
                "baseline_rate": round(acc(gold, b, urls), 4) if urls else None,
                "rules_rate": round(acc(gold, r, urls), 4) if urls else None,
                "delta": round(acc(gold, r, urls) - acc(gold, b, urls), 4) if urls else None,
                "confusion_baseline": confusion(gold, b, urls),
                "confusion_rules": confusion(gold, r, urls),
                "pred_dist_baseline": dict(Counter(b[u] for u in urls)),
                "pred_dist_rules": dict(Counter(r[u] for u in urls)),
            },
            "all91": {
                "n": len(urls_all),
                "baseline_rate": round(acc(gold, b, urls_all), 4) if urls_all else None,
                "rules_rate": round(acc(gold, r, urls_all), 4) if urls_all else None,
            },
            "agreed_has_diff": {
                "n": len([u for u in has_diff_agreed if u in b and u in r]),
                "baseline_rate": round(acc(gold, b, [u for u in has_diff_agreed if u in b]), 4),
                "rules_rate": round(acc(gold, r, [u for u in has_diff_agreed if u in r]), 4),
            },
            "agreed_no_diff": {
                "n": len([u for u in no_diff_agreed if u in b and u in r]),
                "baseline_rate": round(acc(gold, b, [u for u in no_diff_agreed if u in b]), 4),
                "rules_rate": round(acc(gold, r, [u for u in no_diff_agreed if u in r]), 4),
            },
            "majority_class_agreed": [maj[0], round(maj[1] / len(agreed_urls), 4)],
        })
        results["conditions"][cond] = entry

    out = HERE / f"score_ablation_{FILE_TAG}.json"
    json.dump(results, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: ({ck: {kk: vv for kk, vv in cv.items() if kk not in ("confusion_baseline", "confusion_rules")} for ck, cv in v.items()} if k == "conditions" else v) for k, v in results.items()}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ("predict", "score"):
        sys.exit("usage: run_ablation_magpie.py predict C0|C1|C2|C3 baseline|rules | score")
    if sys.argv[1] == "score":
        score()
    else:
        if len(sys.argv) != 4:
            sys.exit("usage: predict C0|C1|C2|C3 baseline|rules")
        predict(sys.argv[2], sys.argv[3])

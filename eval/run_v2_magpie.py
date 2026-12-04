#!/usr/bin/env python3
"""v2 官方集预测：走 Magpie 的 OpenAI 兼容 /v1/chat/completions。

提示词结构与 run_eval.py / run_v2_ollama.py 的 predict() 相同，不提供评论原文。

用法：
  python3 eval/run_v2_magpie.py baseline
  python3 eval/run_v2_magpie.py rules
  python3 eval/run_v2_magpie.py score

环境变量（在仓库外注入，不要把密钥文件拷进本仓）：
  MAGPIE_GATEWAY_BASE  例如 http://host:port（脚本会请求 {base}/v1/chat/completions）
  MAGPIE_GATEWAY_KEY   Bearer 密钥。本脚本不会打印、写入预测文件或成绩文件。

两组默认模型都是 group/tier-work，可用 MAGPIE_MODEL 覆盖（不要在正式跑分时静默换模型）。
输出：
  eval/pred_v2_{cond}_magpie-tier-work.jsonl
  eval/score_v2_magpie-tier-work.json
"""
import json, os, re, sys, time, urllib.error, urllib.request
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CANDIDATES = [
    os.path.join(ROOT, "holdout", "v2", "situations.jsonl"),
    os.path.join(HERE, "_data", "v2_holdout_situations.jsonl"),
]
DATA = next(p for p in CANDIDATES if os.path.exists(p))
CODEBOOK = json.load(open(os.path.join(HERE, "codebook.json"), encoding="utf-8"))
CB = "\n".join(f"{k}: {v}" for k, v in CODEBOOK.items())
KIND = {
    "review_comment": "行内评审评论（针对某段代码）",
    "review": "评审总结（提交 review 时写的话）",
    "issue_comment": "PR 对话区评论",
}
REQUESTED_MODEL = os.environ.get("MAGPIE_MODEL", "group/tier-work")
FILE_TAG = "magpie-tier-work"
VALID = set("ABCDEFG")
SECRET_RE = re.compile(r"(?i)(bearer\s+)[A-Za-z0-9._\-]+")


def scrub(text):
    if not text:
        return text
    key = os.environ.get("MAGPIE_GATEWAY_KEY") or ""
    if key:
        text = text.replace(key, "[redacted]")
    return SECRET_RE.sub(r"\1[redacted]", text)


def context(x):
    repo = x.get("repo") or "react/react"
    s = f"仓库：{repo}\nPR 标题：{x['pr_title']}\nPR 作者：{x['pr_author']}\n评论类型：{KIND[x['kind']]}"
    if x.get("path"):
        s += f"\n文件：{x['path']}\n被评论的 diff 片段：\n{x.get('diff_hunk','')[-800:]}"
    return s


def make_prompt(x, cond, rules):
    who = "评审者是 poteto（Lauren Tan，React Compiler 核心团队成员）。"
    extra = (
        f"\n下面是从她的公开工程实践归纳出的规则，请用它们来推断她会关注什么：\n{rules}\n"
        if cond == "rules"
        else ""
    )
    items = f"#0\n{context(x)}"
    return (
        f"{who}{extra}\n对下面每个情境，预测她留下的这条评论最可能属于哪一类（只选一个字母）。你看不到评论原文。\n类目表：\n{CB}\n\n{items}\n\n"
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


def gateway_url():
    base = (os.environ.get("MAGPIE_GATEWAY_BASE") or "").rstrip("/")
    if not base:
        raise RuntimeError("MAGPIE_GATEWAY_BASE 未设置")
    if not os.environ.get("MAGPIE_GATEWAY_KEY"):
        raise RuntimeError("MAGPIE_GATEWAY_KEY 未设置")
    return base + "/v1/chat/completions"


def chat(prompt):
    payload = {
        "model": REQUESTED_MODEL,
        "temperature": 0,
        "seed": 0,
        "max_tokens": 2048,
        "messages": [{"role": "user", "content": prompt}],
    }
    req = urllib.request.Request(
        gateway_url(),
        data=json.dumps(payload).encode(),
        headers={
            "Authorization": "Bearer " + os.environ["MAGPIE_GATEWAY_KEY"],
            "Content-Type": "application/json",
        },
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
    content = msg.get("content") or ""
    returned = data.get("model") or REQUESTED_MODEL
    usage = data.get("usage") or {}
    finish = choice.get("finish_reason")
    return content, returned, finish, usage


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


def out_path(cond):
    return os.path.join(HERE, f"pred_v2_{cond}_{FILE_TAG}.jsonl")


def append_row(path, row):
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def predict(cond):
    out = out_path(cond)
    done = set()
    if os.path.exists(out):
        done = {json.loads(l)["url"] for l in open(out, encoding="utf-8") if l.strip()}
    xs = [json.loads(l) for l in open(DATA, encoding="utf-8") if l.strip()]
    xs = [x for x in xs if x["url"] not in done]
    rules_path = os.path.join(ROOT, "rules", "v2", "compact.txt")
    rules = open(rules_path, encoding="utf-8").read() if cond == "rules" else ""
    failures = 0
    for i, x in enumerate(xs):
        lab = "?"
        returned = REQUESTED_MODEL
        try:
            lab, returned, finish, usage = one_label(make_prompt(x, cond, rules))
            failures = 0
            reason = usage.get("completion_tokens_details") or {}
            print(
                "predict",
                cond,
                i + 1,
                "/",
                len(xs),
                lab,
                "model",
                returned,
                "finish",
                finish,
                "completion_tokens",
                usage.get("completion_tokens"),
                "reasoning_tokens",
                reason.get("reasoning_tokens"),
                flush=True,
            )
        except Exception as e:
            failures += 1
            print("predict_err", cond, i, scrub(str(e)), flush=True)
            if failures >= 2:
                append_row(
                    out,
                    {
                        "url": x["url"],
                        "label": "?",
                        "cond": cond,
                        "model": returned,
                        "requested_model": REQUESTED_MODEL,
                    },
                )
                print("STOP 连续失败 2 次", flush=True)
                sys.exit(2)
        append_row(
            out,
            {
                "url": x["url"],
                "label": lab,
                "cond": cond,
                "model": returned,
                "requested_model": REQUESTED_MODEL,
            },
        )
        if lab == "?":
            print("predict", cond, i + 1, "/", len(xs), lab, flush=True)


def load_labels(path):
    rows = {}
    for line in open(path, encoding="utf-8"):
        if not line.strip():
            continue
        obj = json.loads(line)
        rows[obj["url"]] = obj
    return rows


def acc(pred, gold, us):
    return sum(pred[u] == gold[u] for u in us) / len(us) if us else None


def frac(n, d):
    return {"n": n, "d": d, "rate": round(n / d, 4) if d else None}


def score():
    gold_rows = load_labels(os.path.join(HERE, "labels_v2_primary.jsonl"))
    base_rows = load_labels(out_path("baseline"))
    rules_rows = load_labels(out_path("rules"))
    urls = [u for u in gold_rows if u in base_rows and u in rules_rows]
    pb = {u: base_rows[u]["label"] for u in urls}
    pr = {u: rules_rows[u]["label"] for u in urls}
    gold = {u: gold_rows[u]["label"] for u in urls}
    missing = {
        "baseline": sorted(set(gold_rows) - set(base_rows)),
        "rules": sorted(set(gold_rows) - set(rules_rows)),
    }
    n = len(urls)
    rules_hit = sum(pr[u] == gold[u] for u in urls)
    base_hit = sum(pb[u] == gold[u] for u in urls)
    rules_rate = rules_hit / n if n else None
    base_rate = base_hit / n if n else None
    delta = (rules_rate - base_rate) if n else None
    # pre-registered: rules >= 50% AND at least 10 percentage points above baseline
    passed = bool(n and rules_rate >= 0.50 and (delta is not None and delta >= 0.10))
    nonf = [u for u in urls if gold[u] != "F"]
    maj_label, maj_n = Counter(gold[u] for u in urls).most_common(1)[0] if n else (None, 0)
    models_b = sorted({base_rows[u].get("model") for u in urls})
    models_r = sorted({rules_rows[u].get("model") for u in urls})
    q = [u for u in urls if pb[u] == "?" or pr[u] == "?"]
    res = {
        "set": "v2-official-40",
        "gold": "labels_v2_primary.jsonl",
        "n": n,
        "n_gold": len(gold_rows),
        "missing": missing,
        "incomplete": bool(missing["baseline"] or missing["rules"]),
        "unparsed": len(q),
        "requested_model": REQUESTED_MODEL,
        "pred_models_baseline": models_b,
        "pred_models_rules": models_r,
        "rules_hits": rules_hit,
        "baseline_hits": base_hit,
        "rules_rate": round(rules_rate, 4) if rules_rate is not None else None,
        "baseline_rate": round(base_rate, 4) if base_rate is not None else None,
        "delta": round(delta, 4) if delta is not None else None,
        "pass": passed,
        "threshold": "rules >= 50% AND rules - baseline >= 10 percentage points, scored against annotator-1 (no independent second annotator, no kappa filter)",
        "majority_class": [maj_label, frac(maj_n, n)] if n else None,
        "nonF": {
            "n": len(nonf),
            "rules_rate": round(acc(pr, gold, nonf), 4) if nonf else None,
            "baseline_rate": round(acc(pb, gold, nonf), 4) if nonf else None,
            "rules_hits": sum(pr[u] == gold[u] for u in nonf),
            "baseline_hits": sum(pb[u] == gold[u] for u in nonf),
        },
        "label_dist_primary": dict(Counter(gold[u] for u in urls)),
        "pred_dist_rules": dict(Counter(pr[u] for u in urls)),
        "pred_dist_baseline": dict(Counter(pb[u] for u in urls)),
    }
    out = os.path.join(HERE, f"score_v2_{FILE_TAG}.json")
    json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ("baseline", "rules", "score"):
        sys.exit("usage: run_v2_magpie.py baseline|rules|score")
    cmd = sys.argv[1]
    if cmd == "score":
        score()
    else:
        predict(cmd)

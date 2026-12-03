#!/usr/bin/env python3
"""v2 官方集预测：结构与 run_eval.py 的 predict() 相同，不提供评论原文。
用法：python3 eval/run_v2_ollama.py baseline|rules
输出：eval/pred_v2_{cond}_qwen38-27b.jsonl
"""
import json, os, re, sys, time, urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
# situations may live in holdout/v2 when running from the repo, or next to the script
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
HOST = os.environ.get("OLLAMA_HOST", "127.0.0.1:11434")
MODEL_NAME = os.environ.get("OLLAMA_MODEL", "qwen3.8:27b")
MODEL_TAG = "ollama/qwen3.8:27b"
VALID = set("ABCDEFG")


def context(x):
    repo = x.get("repo") or "react/react"
    s = f"仓库：{repo}\nPR 标题：{x['pr_title']}\nPR 作者：{x['pr_author']}\n评论类型：{KIND[x['kind']]}"
    if x.get("path"):
        s += f"\n文件：{x['path']}\n被评论的 diff 片段：\n{x.get('diff_hunk','')[-800:]}"
    return s


def make_prompt(x, cond, rules):
    who = "评审者是 poteto（Lauren Tan，React Compiler 核心团队成员）。"
    extra = f"\n下面是从她的公开工程实践归纳出的规则，请用它们来推断她会关注什么：\n{rules}\n" if cond == "rules" else ""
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


def chat(prompt):
    payload = {
        "model": MODEL_NAME,
        "stream": False,
        "think": False,
        "options": {"temperature": 0, "seed": 0, "num_predict": 80, "num_ctx": 16384},
        "messages": [{"role": "user", "content": prompt}],
    }
    req = urllib.request.Request(
        f"http://{HOST}/api/chat",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=180) as r:
        d = json.loads(r.read().decode())
    return (d.get("message") or {}).get("content") or ""


def one_label(prompt):
    last = ""
    for _ in range(3):
        try:
            text = chat(prompt)
            last = text
            lab = parse_label(text)
            if lab:
                return lab
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
            last = str(e)
        time.sleep(4)
    raise RuntimeError("未得到合法标签：" + last[:200])


def predict(cond):
    out = os.path.join(HERE, f"pred_v2_{cond}_qwen38-27b.jsonl")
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
        try:
            lab = one_label(make_prompt(x, cond, rules))
            failures = 0
        except Exception as e:
            failures += 1
            print("predict_err", cond, i, e, flush=True)
            if failures >= 2:
                with open(out, "a", encoding="utf-8") as f:
                    f.write(json.dumps({"url": x["url"], "label": "?", "cond": cond, "model": MODEL_TAG}, ensure_ascii=False) + "\n")
                print("STOP 连续失败 2 次", flush=True)
                sys.exit(2)
        with open(out, "a", encoding="utf-8") as f:
            f.write(json.dumps({"url": x["url"], "label": lab, "cond": cond, "model": MODEL_TAG}, ensure_ascii=False) + "\n")
        print("predict", cond, i + 1, "/", len(xs), lab, flush=True)


if __name__ == "__main__":
    cond = sys.argv[1]
    if cond not in ("baseline", "rules"):
        sys.exit("usage: run_v2_ollama.py baseline|rules")
    predict(cond)

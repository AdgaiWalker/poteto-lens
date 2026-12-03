#!/usr/bin/env python3
"""历史封存考题评测。子命令：
  label2   用 agy 做第二标注者，按 codebook 给封存评论打主类
  predict  不给评论原文，只给情境（PR 标题、作者、评论类型、文件与 diff 片段），预测她的评论属于哪一类
           --cond baseline：只告诉模型这是 poteto（Lauren Tan，React Compiler 核心成员）的评审
           --cond rules：同上，另附 rules/compact.txt
  score    算 κ 与命中率
数据：eval/_data/holdout.jsonl（不入仓；由 holdout/history/holdout_urls.txt 里的公开链接取得）。
"""
import json, os, re, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(HERE, "_data", "holdout.jsonl")
AGY = os.environ.get("AGY", os.path.expanduser("~/.local/bin/agy"))
MODEL = os.environ.get("EVAL_MODEL", "Gemini 4 Hydrogen (Medium)")
LABEL_MODEL = os.environ.get("LABEL_MODEL", "Gemini 4 Hydrogen (High)")
CODEBOOK = json.load(open(os.path.join(HERE, "codebook.json"), encoding="utf-8"))
CB = "\n".join(f"{k}: {v}" for k, v in CODEBOOK.items())
KIND = {"review_comment": "行内评审评论（针对某段代码）", "review": "评审总结（提交 review 时写的话）", "issue_comment": "PR 对话区评论"}

def agy(prompt, model):
    last = ""
    for attempt in range(3):
        try:
            p = subprocess.run(
                [AGY, "-p", "不要调用任何工具，不要读文件、不要上网，直接根据下面的文字作答。\n\n" + prompt,
                 "--disable-slash-commands", "--model", model, "--print-timeout", "180s"],
                capture_output=True, text=True, timeout=200, cwd="/tmp")
        except subprocess.TimeoutExpired as e:
            last = "timeout " + str(e)
            time.sleep(8)
            continue
        last = (p.stdout or "") + (p.stderr or "")
        m = re.search(r"\[.*\]", p.stdout or "", re.S)
        if m:
            try:
                return json.loads(m.group(0))
            except json.JSONDecodeError:
                pass
        wait = 20 if "503" in last or "No capacity" in last or "UNAVAILABLE" in last else 6
        time.sleep(wait)
    raise RuntimeError("agy 未返回合法 JSON：" + last[-400:])

def one_label(make_prompt, x, model):
    r = agy(make_prompt([x]), model)
    if isinstance(r, list) and r:
        return r[0].get("label", "?")
    if isinstance(r, dict):
        return r.get("label", "?")
    return "?"

def load():
    return [json.loads(l) for l in open(DATA, encoding="utf-8")]

def context(x):
    s = f"PR 标题：{x['pr_title']}\nPR 作者：{x['pr_author']}\n评论类型：{KIND[x['kind']]}"
    if x.get("path"):
        s += f"\n文件：{x['path']}\n被评论的 diff 片段：\n{x.get('diff_hunk','')[-800:]}"
    return s

def batches(xs, n):
    for i in range(0, len(xs), n):
        yield xs[i:i + n]

def label2():
    out = os.path.join(HERE, "labels_agy.jsonl")
    done = {json.loads(l)["url"] for l in open(out)} if os.path.exists(out) else set()
    xs = [x for x in load() if x["url"] not in done]
    def mk(b):
        items = "\n\n".join(f"#{i}\n评论原文：{x['body'][:1200]}" for i, x in enumerate(b))
        return (f"你是独立标注者。下面是一位代码评审者在 GitHub PR 上写的评论。按类目表给每条评论选一个最主要的类别（只选一个字母）。\n类目表：\n{CB}\n\n"
                  f"{items}\n\n只输出 JSON 数组，形如 [{{\"i\":0,\"label\":\"C\"}}, ...]，不要别的文字。")
    for i, x in enumerate(xs):
        lab = "?"
        try:
            lab = one_label(mk, x, LABEL_MODEL)
        except Exception as e:
            print("label2_err", i, e, flush=True)
        with open(out, "a") as f:
            f.write(json.dumps({"url": x["url"], "label": lab, "by": LABEL_MODEL}, ensure_ascii=False) + "\n")
        print("label2", i + 1, "/", len(xs), lab, flush=True)

def predict(cond):
    out = os.path.join(HERE, f"pred_{cond}.jsonl")
    done = {json.loads(l)["url"] for l in open(out)} if os.path.exists(out) else set()
    xs = [x for x in load() if x["url"] not in done]
    rules = open(os.path.join(ROOT, "rules", "compact.txt"), encoding="utf-8").read() if cond == "rules" else ""
    who = "评审者是 poteto（Lauren Tan，React Compiler 核心团队成员）。"
    extra = f"\n下面是从她的公开工程实践归纳出的规则，请用它们来推断她会关注什么：\n{rules}\n" if rules else ""
    def mk(b):
        items = "\n\n".join(f"#{i}\n{context(x)}" for i, x in enumerate(b))
        return (f"{who}{extra}\n对下面每个情境，预测她留下的这条评论最可能属于哪一类（只选一个字母）。你看不到评论原文。\n类目表：\n{CB}\n\n{items}\n\n"
                  f"只输出 JSON 数组，形如 [{{\"i\":0,\"label\":\"C\"}}, ...]，不要别的文字。")
    for i, x in enumerate(xs):
        lab = "?"
        try:
            lab = one_label(mk, x, MODEL)
        except Exception as e:
            print("predict_err", cond, i, e, flush=True)
        with open(out, "a") as f:
            f.write(json.dumps({"url": x["url"], "label": lab, "cond": cond, "model": MODEL}, ensure_ascii=False) + "\n")
        print("predict", cond, i + 1, "/", len(xs), lab, flush=True)

def kappa(a, b):
    n = len(a); labels = sorted(set(a) | set(b))
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum((a.count(l) / n) * (b.count(l) / n) for l in labels)
    return (po - pe) / (1 - pe)

def score():
    rd = lambda p: {json.loads(l)["url"]: json.loads(l)["label"] for l in open(os.path.join(HERE, p))}
    l1, l2 = rd("labels_primary.jsonl"), rd("labels_agy.jsonl")
    pb, pr = rd("pred_baseline.jsonl"), rd("pred_rules.jsonl")
    urls = [u for u in l1 if u in l2 and u in pb and u in pr]
    k = kappa([l1[u] for u in urls], [l2[u] for u in urls])
    agree = [u for u in urls if l1[u] == l2[u]]
    from collections import Counter
    def acc(pred, gold, us): return sum(pred[u] == gold[u] for u in us) / len(us)
    maj = Counter(l1[u] for u in agree).most_common(1)[0]
    res = {"n_all": len(urls), "kappa": round(k, 3), "n_agree": len(agree),
           "agree_rules": round(acc(pr, l1, agree), 3), "agree_baseline": round(acc(pb, l1, agree), 3),
           "agree_majority_class": [maj[0], round(maj[1] / len(agree), 3)],
           "all_rules_vs_primary": round(acc(pr, l1, urls), 3), "all_baseline_vs_primary": round(acc(pb, l1, urls), 3),
           "all_rules_vs_agy": round(acc(pr, l2, urls), 3), "all_baseline_vs_agy": round(acc(pb, l2, urls), 3),
           "label_dist_primary": Counter(l1[u] for u in urls), "pred_dist_rules": Counter(pr[u] for u in urls),
           "pred_dist_baseline": Counter(pb[u] for u in urls)}
    # 按是否非 F（有实质意见）分开看
    sub = [u for u in agree if l1[u] != "F"]
    if sub:
        res["agree_nonF_n"] = len(sub); res["agree_nonF_rules"] = round(acc(pr, l1, sub), 3); res["agree_nonF_baseline"] = round(acc(pb, l1, sub), 3)
    json.dump(res, open(os.path.join(HERE, "score.json"), "w"), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    cmd = sys.argv[1]
    {"label2": label2, "score": score}.get(cmd, lambda: predict(sys.argv[3] if len(sys.argv) > 3 else "baseline"))()

#!/usr/bin/env python3
"""逐字复核 evidence.jsonl 里的每条引文：从公开出处现取原文，比较是否逐字包含。
用法：python3 tools/check_quotes.py [evidence.jsonl]
需要网络；有 gh CLI 时用它调 GitHub API（避免匿名限流），否则用 urllib（可设 GITHUB_TOKEN）。
比较前只做三件事：HTML 实体反转义、去掉逐字稿里的时间戳标记、把连续空白合成一个空格。"""
import html, json, os, re, shutil, subprocess, sys, urllib.request

DS = "https://raw.githubusercontent.com/AdgaiWalker/distill-sources/c2f6fc69a18424ebee8f4e4951f096a47d08a7d0/poteto"
X_JSON = DS + "/x-archive/raw/all_posts.json"
VIDEO = {"https://x.com/poteto/status/2102050467505430555": DS + "/videos/2102050467505430555/transcript.md"}
_cache = {}

def fetch(url):
    if url not in _cache:
        req = urllib.request.Request(url, headers={"User-Agent": "poteto-lens-check"})
        tok = os.environ.get("GITHUB_TOKEN")
        if tok and "api.github.com" in url:
            req.add_header("Authorization", "Bearer " + tok)
        _cache[url] = urllib.request.urlopen(req, timeout=60).read().decode("utf-8")
    return _cache[url]

def api(path):
    if shutil.which("gh"):
        r = subprocess.run(["gh", "api", path], capture_output=True, text=True)
        if r.returncode == 0:
            return json.loads(r.stdout)
    return json.loads(fetch("https://api.github.com/" + path))

def react_text(url):
    pr = re.search(r"/pull/(\d+)", url).group(1)
    if m := re.search(r"discussion_r(\d+)", url):
        return api(f"repos/react/react/pulls/comments/{m.group(1)}")["body"]
    if m := re.search(r"pullrequestreview-(\d+)", url):
        return api(f"repos/react/react/pulls/{pr}/reviews/{m.group(1)}")["body"]
    if m := re.search(r"issuecomment-(\d+)", url):
        return api(f"repos/react/react/issues/comments/{m.group(1)}")["body"]
    raise ValueError(url)

def x_text(pid):
    key = "x"
    if key not in _cache:
        _cache[key] = {p["id"]: p["text"] for p in json.loads(fetch(X_JSON))["data"]}
    return _cache[key][pid]

def source_text(e):
    t = e["type"]
    if t == "react":
        return react_text(e["url"])
    if t == "pstack":
        return fetch(f"https://raw.githubusercontent.com/cursor/plugins/{e['pstack_sha']}/{e['path']}")
    if t == "commit":
        return api(f"repos/cursor/plugins/commits/{e['sha']}")["commit"]["message"]
    if t == "x":
        return x_text(e["id"])
    if t == "talk":
        return fetch(e["url"])
    if t == "video":
        return fetch(VIDEO[e["url"]])
    raise ValueError(t)

def norm(s):
    s = html.unescape(s)
    s = re.sub(r"\[\d{1,2}(?::\d{2}){1,2}\](?:\([^)]*\))?:?", " ", s)
    return re.sub(r"\s+", " ", s).strip()

def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "evidence.jsonl")
    rows = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
    ok = 0
    for e in rows:
        try:
            hit = norm(e["quote"]) in norm(source_text(e))
        except Exception as ex:  # noqa: BLE001
            hit, e["error"] = False, str(ex)[:120]
        ok += hit
        print(("PASS" if hit else "FAIL"), e["rule"], e["url"], ("" if hit else e.get("error", "引文未在出处中逐字找到")))
    print(f"\n{ok}/{len(rows)} 条引文逐字一致")
    sys.exit(0 if ok == len(rows) else 1)

if __name__ == "__main__":
    main()

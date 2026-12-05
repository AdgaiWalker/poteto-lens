"""Stratified deterministic sample + C2-legal situations for construct A."""
import json,hashlib,subprocess,re
from datetime import datetime
from label import label,her_events,T,BOTS
import glob
CAP=23
rows=json.load(open("labels_auto.json"))
import os
# PRs the model has already seen in the format smoke test are never official items
SMOKE=set(json.loads(l)["id"] for l in open("smoke_items.jsonl")) if os.path.exists("smoke_items.jsonl") else set()
rows=[r for r in rows if f'{r["repo"]}#{r["pr"]}' not in SMOKE]
def h(r): return hashlib.sha256(f'{r["repo"]}#{r["pr"]}'.encode()).hexdigest()
by={}
for r in rows: by.setdefault(r["label"],[]).append(r)
sample=[];surplus=[]
for lab,rs in sorted(by.items()):
    rs=sorted(rs,key=h); sample+=rs[:CAP]; surplus+=rs[CAP:]
def gh(path):
    r=subprocess.run(["gh","api",path],capture_output=True,text=True)
    return json.loads(r.stdout) if r.returncode==0 else None
def clip(s,n): s=s or ""; return s if len(s)<=n else s[:n]+"\n…[truncated]"
def situation(r):
    d=json.load(open(f'cache/{r["repo"].replace("/","__")}#{r["pr"]}.json'))
    p=d["pull"]; t0=T(r["first_t"])
    commits=[e for e in d["timeline"] if e.get("event")=="committed" and (e.get("committer") or {}).get("date") and T(e["committer"]["date"])<=t0]
    head=commits[-1]["sha"] if commits else None
    files=[]
    if head:
        cmp=gh(f'repos/{r["repo"]}/compare/{p["base"]["sha"]}...{head}')
        if cmp:
            for f in cmp.get("files",[])[:30]:
                files.append({"path":f["filename"],"status":f["status"],"additions":f["additions"],"deletions":f["deletions"],"patch":clip(f.get("patch"),1500)})
    thread=[]
    for e in d["timeline"]:
        a=(e.get("actor") or e.get("user") or {}).get("login") or ""
        if a=="poteto" or BOTS.search(a): continue
        t=e.get("submitted_at") or e.get("created_at")
        if not t or T(t)>=t0: continue
        if e.get("event")=="commented": thread.append({"t":t,"who":a,"kind":"comment","body":clip(e.get("body"),800)})
        elif e.get("event")=="reviewed": thread.append({"t":t,"who":a,"kind":"review:"+str(e.get("state")),"body":clip(e.get("body"),800)})
    for c in d["review_comments"]:
        a=(c.get("user") or {}).get("login") or ""
        if a=="poteto" or BOTS.search(a) or T(c["created_at"])>=t0: continue
        thread.append({"t":c["created_at"],"who":a,"kind":"inline:"+(c.get("path") or ""),"body":clip(c.get("body"),600)})
    thread.sort(key=lambda x:x["t"])
    return {"id":f'{r["repo"]}#{r["pr"]}',"repo":r["repo"],"pr":r["pr"],"url":p["html_url"],
            "decision_time":r["first_t"],"pr_title":p["title"],"pr_author":(p.get("user") or {}).get("login"),
            "pr_created":p["created_at"],"pr_body":clip(p.get("body"),2000),"head_sha_at_decision":head,
            "files_at_decision":files,"prior_thread":thread[-15:]}
if __name__=="__main__":
    items=[situation(r) for r in sample]
    with open("items_A_v1.jsonl","w") as f:
        for it in items: f.write(json.dumps(it,ensure_ascii=False)+"\n")
    with open("gold_A_v1.jsonl","w") as f:
        for r in sample: f.write(json.dumps({"id":f'{r["repo"]}#{r["pr"]}',"label":r["label"],"rule":r["rule"],"decision_time":r["first_t"]},ensure_ascii=False)+"\n")
    json.dump(surplus,open("surplus_pool.json","w"),indent=0)
    from collections import Counter
    print(len(items),Counter(r["label"] for r in sample),"surplus",Counter(r["label"] for r in surplus))
    print("no diff at decision",sum(1 for i in items if not i["files_at_decision"]),"empty thread",sum(1 for i in items if not i["prior_thread"]))

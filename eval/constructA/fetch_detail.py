import json,subprocess,os,sys
from concurrent.futures import ThreadPoolExecutor
FRAME={"react/react","reactjs/react.dev","cursor/plugins"}
raw=json.load(open("candidates_raw.json"))
ex=set(json.load(open("exclude_prs.json")))
os.makedirs("cache",exist_ok=True)
def api(path):
    r=subprocess.run(["gh","api","--paginate",path],capture_output=True,text=True)
    if r.returncode: raise RuntimeError(r.stderr[:200])
    t=r.stdout.strip()
    # paginate concatenates arrays: ][ 
    if t.startswith("["): t="["+t[1:-1].replace("]\n[",",").replace("][",",")+"]" if "][" in t or "]\n[" in t else t
    return json.loads(t)
def one(k):
    v=raw[k]; f=f"cache/{k.replace('/','__')}.json"
    if os.path.exists(f): return "cached"
    repo,n=v["repo"],v["number"]
    try:
        d={"meta":v,"pull":api(f"repos/{repo}/pulls/{n}"),
           "timeline":api(f"repos/{repo}/issues/{n}/timeline?per_page=100"),
           "review_comments":api(f"repos/{repo}/pulls/{n}/comments?per_page=100")}
    except Exception as e: return "err "+str(e)[:100]
    json.dump(d,open(f,"w"))
    return "ok"
keys=[k for k,v in raw.items() if not v["repo"].lower().startswith("poteto/") and v["author"]!="poteto" and k.lower() not in ex]
print("frame",len(keys),flush=True)
from collections import Counter
with ThreadPoolExecutor(6) as p: res=list(p.map(one,keys))
print(Counter(r.split()[0] for r in res)); print([r for r in res if r.startswith("err")][:3])

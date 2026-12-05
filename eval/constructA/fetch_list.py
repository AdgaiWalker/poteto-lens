import json,subprocess
out={}
for q in ["repo:react/react is:pr reviewed-by:poteto","repo:react/react is:pr commenter:poteto","is:pr reviewed-by:poteto -repo:react/react","is:pr commenter:poteto -repo:react/react"]:
    for page in range(1,11):
        r=subprocess.run(["gh","api","-X","GET","search/issues","-f",f"q={q}","-f","per_page=100","-f",f"page={page}"],capture_output=True,text=True)
        d=json.loads(r.stdout or "{}"); items=d.get("items",[])
        for it in items:
            repo=it["repository_url"].split("repos/")[1]
            out[f'{repo}#{it["number"]}']={"repo":repo,"number":it["number"],"title":it["title"],"author":it["user"]["login"],"created":it["created_at"],"state":it["state"],"q":q}
        if len(items)<100: break
json.dump(out,open("candidates_raw.json","w"),indent=0)
from collections import Counter
print(len(out), Counter(v["repo"] for v in out.values()).most_common(15))

"""Construct A predictor prompts (C2-legal context only) and Pi runner. Never sees her target comment.
usage: predict_A.py prompts <items.jsonl> <arm baseline|rules> <outdir>
       predict_A.py parse <outdir>   -> prints parse stats only (no scoring here)
Model calls go through run_pi.sh (Pi -> Magpie opencode-go/deepseek-v4.1-flash), concurrency <=2."""
import json,sys,os,re,glob
LABELS=("ship","request_changes","reject","ask_evidence")
DEF=("ship = 放行 / LGTM / 批准，最多附不阻塞的小建议\nrequest_changes = 要求实质修改后才能合\n"
     "reject = 拒收整单，要求关闭、撤回或拆到别处\nask_evidence = 要求测试、度量、复现、基准或其它证据")
def ctx(it):
    s=[f"仓库：{it['repo']}  PR #{it['pr']}",f"PR 标题：{it['pr_title']}",f"PR 作者：{it['pr_author']}",f"PR 描述：\n{it['pr_body'] or '（空）'}"]
    if it["files_at_decision"]:
        s.append("她评审时 PR 的改动（截断）：")
        for f in it["files_at_decision"][:12]:
            s.append(f"- {f['path']} ({f['status']} +{f['additions']}/-{f['deletions']})\n{f['patch'] or ''}")
    else: s.append("她评审时 PR 的改动：（未取到）")
    if it["prior_thread"]:
        s.append("她之前别人已有的讨论：")
        for t in it["prior_thread"]: s.append(f"[{t['who']} {t['kind']}] {t['body']}")
    else: s.append("她之前别人已有的讨论：（无）")
    return "\n".join(s)[:9000]
def prompt(it,arm,rules=""):
    extra=f"\n下面是从她的公开工程实践归纳出的规则，请用来推断她的决定：\n{rules}\n" if arm=="rules" else ""
    return (f"评审者是 poteto（Lauren Tan）。{extra}\n她即将第一次对下面这个 PR 表态。你看不到她写了什么。预测她这一步的动作，只选一个：\n{DEF}\n\n{ctx(it)}\n\n"
            "只输出一个词：ship、request_changes、reject 或 ask_evidence。")
def parse(text):
    m=re.findall(r"\b(ship|request_changes|reject|ask_evidence)\b",text or "")
    return m[-1] if m else None
if __name__=="__main__":
    if sys.argv[1]=="prompts":
        items=[json.loads(l) for l in open(sys.argv[2])]; arm=sys.argv[3]; out=sys.argv[4]; os.makedirs(out,exist_ok=True)
        rules=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","..","rules","v1","compact.txt")).read() if arm=="rules" else ""
        for it in items: open(f"{out}/{it['id'].replace('/','__')}.prompt","w").write(prompt(it,arm,rules))
        print(len(items),"prompts")
    elif sys.argv[1]=="parse":
        outs=glob.glob(f"{sys.argv[2]}/*.out"); ok=sum(1 for o in outs if parse(open(o).read()))
        print("outputs",len(outs),"parsed",ok)

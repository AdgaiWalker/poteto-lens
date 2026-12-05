import json,re
from collections import Counter
L=["ship","request_changes","reject","ask_evidence"]
gold={json.loads(l)["id"]:json.loads(l) for l in open("gold_A_v1.jsonl")}
pi={}
for g in gold:
    t=open(f"pi_annot/{g.replace('/','__')}.out").read()
    m=re.findall(r"\b(ship|request_changes|reject|ask_evidence|unclear)\b",t); pi[g]=m[-1] if m else "PARSEFAIL"
both=[g for g in gold if pi[g] in L]
a=[gold[g]["label"] for g in both]; b=[pi[g] for g in both]
n=len(a); po=sum(x==y for x,y in zip(a,b))/n; ca,cb=Counter(a),Counter(b); pe=sum(ca[k]*cb[k] for k in L)/n/n
res={"n_total":len(gold),"pi_dist":Counter(pi.values()),"n_clear":n,"agree":round(po,3),"kappa":round((po-pe)/(1-pe),3),
     "by_rule":{r:[len([g for g in both if gold[g]["rule"]==r]),sum(1 for g in both if gold[g]["rule"]==r and gold[g]["label"]==pi[g])] for r in sorted({v["rule"] for v in gold.values()})},
     "confusion_rule_x_pi":{x:{y:sum(1 for g in gold if gold[g]["label"]==x and pi[g]==y) for y in L+["unclear"]} for x in L}}
print(json.dumps(res,ensure_ascii=False,indent=1))
json.dump({"DIAGNOSTIC":True,"annotator":"Pi -> magpie/opencode-go/deepseek-v4.1-flash, sees only her words (no review state, no later events)","labels":pi,**res},open("pi_aux_agreement.json","w"),ensure_ascii=False,indent=1)

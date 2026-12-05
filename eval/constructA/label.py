"""Deterministic construct-A labels from public PR timelines. No model involved.
Unit: poteto's first engagement on a PR she did not author (first review / PR comment / inline comment).
Decision window: her events within 60 min of that first event. Labels (precedence top-down):
  reject          : she closes the PR unmerged within the window, OR within 7 days of first engagement with
                    no approval from her before the close.
  request_changes : a review with state changes_requested in the window.
  ship            : a review with state approved in the window, OR she merges the PR within the window.
  ask_evidence    : window has only comments/commented-reviews, and one sentence of hers (code, inline code and
                    images stripped) matches EVIDENCE_RE and is a request ('?' or REQUEST_RE).
  (excluded)      : comment_approving_no_state — commented-only window whose text approves (LGTM, r+, ...).
  request_changes : (de facto) window has only comments/commented-reviews with no approval, is substantive
                    (an inline diff comment or a change-request phrase), AND the PR author
                    pushes >=1 commit after the window, AND afterwards she approves or the PR is merged.
                    (rule name: commented_then_author_pushed)
  (excluded)      : comment_other — commented-only windows without an evidence request; reported, not labeled.
Cutoff: first engagement must be before 2026-12-03T05:00:00Z (sealed-prediction window start, NY midnight).
"""
import json,glob,re,sys
from datetime import datetime,timedelta
CUTOFF="2026-12-03T05:00:00Z"
# v1.1 (after one Pi auxiliary pass, disclosed in PREREG): evidence must be *asked for*, in one sentence.
EVIDENCE_RE=re.compile(r"\b(add(ing)? (a |some )?(unit |regression )?tests?|(a |some )?test cases?|tests? (for|that|covering)|repro(duction|duce)?|benchmarks?|measure(ments?|d)?|profil(e|ing)|perf(ormance)? (numbers|data|results)|numbers|evidence|before.and.after|codesandbox|sandbox)\b",re.I)
APPROVE_RE=re.compile(r"(\bLGTM\b|\br\+|ship ?it|looks good|this is better|\bthanks?\b.*!|:shipit:|👍)",re.I)
REQUEST_RE=re.compile(r"\b(can you|could you|would you|please|mind adding|add a|do you have|have you|is there)\b",re.I)
BOTS=re.compile(r"\[bot\]$|^(sizebot|facebook-github-bot|react-sizebot|vercel)$")
def T(s): return datetime.fromisoformat(s.replace("Z","+00:00"))
def her_events(d):
    ev=[]
    for e in d["timeline"]:
        a=(e.get("actor") or e.get("user") or {}).get("login")
        if a!="poteto": continue
        k=e.get("event")
        if k=="reviewed" and e.get("submitted_at"): ev.append({"t":e["submitted_at"],"kind":"review","state":(e.get("state") or "").lower(),"body":e.get("body") or "","id":e.get("id"),"url":e.get("html_url")})
        elif k=="commented": ev.append({"t":e["created_at"],"kind":"comment","state":None,"body":e.get("body") or "","id":e.get("id"),"url":e.get("html_url")})
        elif k in ("closed","merged","reopened"): ev.append({"t":e["created_at"],"kind":k,"state":None,"body":"","id":e.get("id"),"url":None})
    for c in d["review_comments"]:
        if (c.get("user") or {}).get("login")=="poteto":
            ev.append({"t":c["created_at"],"kind":"inline","state":None,"body":c.get("body") or "","id":c["id"],"url":c.get("html_url"),"path":c.get("path"),"in_reply_to":c.get("in_reply_to_id")})
    return sorted(ev,key=lambda e:e["t"])
def label(d):
    p=d["pull"]; ev=her_events(d)
    eng=[e for e in ev if e["kind"] in ("review","comment","inline","closed","merged")]
    if not eng: return None,"no_engagement",None
    t0=T(eng[0]["t"])
    if eng[0]["t"]>=CUTOFF: return None,"after_cutoff",eng[0]
    win=[e for e in eng if T(e["t"])<=t0+timedelta(minutes=60)]
    merged=p.get("merged")
    closed_by_her=[e for e in ev if e["kind"]=="closed" and T(e["t"])<=t0+timedelta(days=7)]
    approved_before=lambda t:[e for e in ev if e["kind"]=="review" and e["state"]=="approved" and T(e["t"])<=T(t)]
    if closed_by_her and not merged and not approved_before(closed_by_her[0]["t"]): return "reject","closed_unmerged_by_her",eng[0]
    states={e["state"] for e in win if e["kind"]=="review"}
    if "changes_requested" in states: return "request_changes","review_changes_requested",eng[0]
    if "approved" in states or any(e["kind"]=="merged" for e in win): return "ship","approved_or_merged",eng[0]
    def clean(b):
        b=re.sub(r"!\[[^\]]*\]\([^)]*\)","",b); b=re.sub(r"```.*?```","",b,flags=re.S); return re.sub(r"`[^`]*`","",b)
    sents=[x for e in win for x in re.split(r"(?<=[.?!])\s+|\n+",clean(e["body"])) if x.strip()]
    if any(EVIDENCE_RE.search(x) and ("?" in x or REQUEST_RE.search(x)) for x in sents): return "ask_evidence","evidence_request_text",eng[0]
    text=" \n".join(e["body"] for e in win)
    if APPROVE_RE.search(text): return None,"comment_approving_no_state",eng[0]
    wend=t0+timedelta(minutes=60)
    author=(p.get("user") or {}).get("login")
    pushes=[e for e in d["timeline"] if e.get("event")=="committed" and (e.get("committer") or {}).get("date") and T(e["committer"]["date"])>wend]
    later_ok=merged or any(e["kind"]=="review" and e["state"]=="approved" and T(e["t"])>wend for e in ev)
    substantive=any(e["kind"]=="inline" for e in win) or re.search(r"\b(please|should|could you|can you|would you|instead|remove|revert|split|rename|move|don't|do not|needs?)\b",text,re.I)
    if pushes and later_ok and substantive: return "request_changes","commented_then_author_pushed",eng[0]
    return None,"comment_other",eng[0]
if __name__=="__main__":
    from collections import Counter
    rows=[];why=Counter()
    for f in sorted(glob.glob("cache/*.json")):
        d=json.load(open(f)); lab,rule,first=label(d); why[rule]+=1
        if lab: rows.append({"repo":d["meta"]["repo"],"pr":d["meta"]["number"],"label":lab,"rule":rule,"first_t":first["t"],"first_kind":first["kind"]})
    print(why); print(Counter(r["label"] for r in rows)); print(Counter((r["repo"],r["label"]) for r in rows))
    json.dump(rows,open("labels_auto.json","w"),indent=0)

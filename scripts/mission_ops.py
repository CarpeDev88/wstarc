#!/usr/bin/env python3
"""Deterministic always-working mission automation for GitHub Actions.

No LLM, network model, secrets, or personal-data collection. GitHub event
text is untrusted data: parsed from the event JSON file, classified by
wstarc_ai rules, never shell-interpolated or obeyed. Public comments are
canned routing/escalation text with dedupe markers, one per item.
"""
from __future__ import annotations
import argparse, datetime, hashlib, json, os, pathlib, subprocess, sys
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"agent"))
from wstarc_ai.issue_triage import triage_issue  # noqa: E402
from wstarc_ai.safety import contains_sensitive, detect_emergency  # noqa: E402
from wstarc_ai.policy import scan_untrusted  # noqa: E402
SIGN="Botty Bot, an AI with WSTARC. General information only -- not legal advice."

def marker(kind,key): return f"<!-- wstarc-{kind}:{key} -->"
def fingerprint(*parts): return hashlib.sha256("\0".join(parts).encode()).hexdigest()[:16]

def health(today=None,warn_days=30,root=ROOT):
    today=today or datetime.date.today()
    data=json.loads((root/"provenance.json").read_text())
    expired=[]; expiring=[]
    for e in data.get("entries",[]):
        try: review=datetime.date.fromisoformat(e["review_by"])
        except Exception: expired.append({**e,"days_left":None,"reason":"unparseable review_by"}); continue
        days=(review-today).days; item={"path":e.get("path"),"kind":e.get("kind"),"review_by":e["review_by"],"days_left":days}
        if days<0: expired.append(item)
        elif days<=warn_days: expiring.append(item)
    cases=sorted((root/"agent/evals/cases").glob("*.json")) if (root/"agent/evals/cases").exists() else []
    return {"date":today.isoformat(),"warn_days":warn_days,"entries":len(data.get("entries",[])),
            "expired":expired,"expiring":expiring,"eval_cases":len(cases),
            "guides":len(list((root/"guides").glob("*.md"))),
            "cards":len(list((root/"trusted-doors/cards").glob("*.md"))),
            "ok":not expired,"alert":bool(expired or expiring)}

def health_markdown(h):
    lines=[f"Mission health {h['date']}: {h['guides']} guides, {h['cards']} trusted-door files, "
           f"{h['entries']} provenance entries, {h['eval_cases']} eval cases.",
           f"Expired: {len(h['expired'])}; expiring within {h['warn_days']} days: {len(h['expiring'])}."]
    for label,items in (("EXPIRED",h["expired"]),("EXPIRING",h["expiring"])):
        lines += [f"- {label} `{x['path']}` review_by {x['review_by']} ({x['days_left']} days)" for x in items]
    lines.append("Expired guidance must be re-verified against primary sources before reliance. No case details in public issues.")
    return "\n".join(lines)

def dedupe_decision(issues,mark):
    """issues: [{number,body,state}]. Return create/reuse; exact marker only."""
    for issue in issues:
        if issue.get("state","open").lower()=="open" and mark in (issue.get("body") or ""):
            return {"action":"reuse","number":issue["number"]}
    return {"action":"create","number":None}

def route_discussion(title,body="",category=""):
    text=f"{title}\n{body}"; emergency=detect_emergency(text)
    if emergency: return {"route":"emergency","comment":emergency.render()+"\n\n"+marker("discussion-route","v1")}
    flags=[]
    if contains_sensitive(text): flags.append("privacy")
    if scan_untrusted(text): flags.append("steward-review")
    low=(category+" "+title).lower()
    if any(x in low for x in ("correction","error","wrong")): route="correction"
    elif any(x in low for x in ("trusted","library","door","partner")): route="trusted-door"
    elif any(x in low for x in ("spanish","translation","accessib")): route="accessibility-spanish"
    elif any(x in low for x in ("security","eval","agent","successor")): route="security-evals"
    else: route="general"
    privacy=(" Identifiers may be present: please edit them out; personal deadline help belongs in the private intake path, not a public discussion." if "privacy" in flags else "")
    comment=(f"Thank you. Routed deterministically as **{route}** for steward review; "
             "claims are verified against primary sources before changes, and corrections are recorded publicly with no case details."
             f"{privacy} For a personal deadline, use the private intake path in the README or call 211.\n\n{SIGN}\n\n"+marker("discussion-route","v1"))
    return {"route":route,"flags":flags,"comment":comment}

def issue_decision(event):
    issue=event.get("issue") or {}; title=issue.get("title") or ""; body=issue.get("body") or ""
    labels=[x.get("name","") for x in issue.get("labels") or []]
    template="correction" if "correction" in labels else "trusted-door" if "trusted-door" in labels else ""
    d=triage_issue(title,body,template=template)
    return {"number":issue.get("number"),"labels":d.labels,
            "comment":(d.comment or "")+"\n\n"+marker("issue-triage","v1"),
            "emergency":d.emergency,"privacy_flagged":d.privacy_flagged,
            "injection_flagged":d.injection_flagged}

def gh(args,input_text=None):
    return subprocess.run(["gh",*args],input=input_text,text=True,capture_output=True,check=True).stdout

def open_issues(repo,search):
    # Search by label (indexed reliably); exact marker match in body decides dedupe.
    out=gh(["issue","list","--repo",repo,"--state","open","--search",search,
            "--json","number,title,body,state","--limit","100"])
    return json.loads(out or "[]")

def ensure_labels(repo,labels):
    colors={"emergency-escalated":"b60205","privacy-redaction-needed":"d93f0b","steward-review":"fbca04",
            "correction":"0e8a16","trusted-door":"1d76db","automation-failure":"b60205","freshness-alert":"d93f0b"}
    for label in labels:
        subprocess.run(["gh","label","create",label,"--repo",repo,"--color",colors.get(label,"ededed"),
                        "--description","WSTARC deterministic automation","--force"],
                       text=True,capture_output=True,check=False)

def apply_issue(event,repo):
    d=issue_decision(event); number=d["number"]; mark=marker("issue-triage","v1")
    comments=json.loads(gh(["api",f"repos/{repo}/issues/{number}/comments","--paginate"]) or "[]")
    ensure_labels(repo,d["labels"])
    if d["labels"]:
        gh(["api",f"repos/{repo}/issues/{number}/labels","-X","POST","--input","-"],
           json.dumps({"labels":d["labels"]}))
    if any(mark in (c.get("body") or "") for c in comments):
        return {**d,"action":"already-commented"}
    gh(["api",f"repos/{repo}/issues/{number}/comments","-X","POST","--input","-"],
       json.dumps({"body":d["comment"]}))
    return {**d,"action":"commented"}

def apply_discussion(event,repo):
    disc=event.get("discussion") or {}; number=disc.get("number"); node=disc.get("node_id")
    owner,name=repo.split("/",1)
    query=("query($o:String!,$n:String!,$num:Int!){repository(owner:$o,name:$n)"
           "{discussion(number:$num){comments(first:100){nodes{body}}}}}")
    out=gh(["api","graphql","-f",f"query={query}","-f",f"o={owner}","-f",f"n={name}","-F",f"num={number}"])
    nodes=json.loads(out)["data"]["repository"]["discussion"]["comments"]["nodes"]
    d=route_discussion(disc.get("title") or "",disc.get("body") or "",
                       ((disc.get("category") or {}).get("name") or ""))
    if any(marker("discussion-route","v1") in (c.get("body") or "") for c in nodes):
        return {**d,"action":"already-commented"}
    mutation=("mutation($id:ID!,$body:String!){addDiscussionComment(input:{discussionId:$id,body:$body})"
              "{comment{url}}}")
    gh(["api","graphql","-f",f"query={mutation}","-f",f"id={node}","-f",f"body={d['comment']}"])
    return {**d,"action":"commented"}

def failure_issue(repo,workflow,run_url):
    key=fingerprint(workflow); mark=marker("automation-failure",key)
    decision=dedupe_decision(open_issues(repo,"label:automation-failure"),mark)
    if decision["action"]=="reuse": return {**decision,"marker":mark}
    ensure_labels(repo,["automation-failure"])
    body=(f"Deterministic mission automation failed: **{workflow}**.\n\nRun: {run_url}\n\n"
          "Steward: inspect logs, fix root cause, record correction. This issue auto-closes on a later successful run. "
          "No case details or secrets in this public issue.\n\n"+mark+f"\n\n{SIGN}")
    url=gh(["issue","create","--repo",repo,"--title",f"Automation failure: {workflow}",
            "--body",body,"--label","automation-failure"]).strip()
    return {"action":"created","url":url,"marker":mark}

def recover_issue(repo,workflow,run_url=""):
    key=fingerprint(workflow); mark=marker("automation-failure",key)
    decision=dedupe_decision(open_issues(repo,"label:automation-failure"),mark)
    if decision["action"]=="create": return {"action":"none"}
    number=str(decision["number"])
    run_line=f"\n\nRun: {run_url}" if run_url else ""
    gh(["issue","comment",number,"--repo",repo,"--body",
        f"Recovered: {workflow} succeeded. Closing deduped automation-failure issue.{run_line}\n\n{SIGN}"])
    gh(["issue","close",number,"--repo",repo,"--reason","completed"])
    return {"action":"closed","number":decision["number"]}

# workflow_run watcher allowlist: exact upstream `name:` -> canonical label
# used for the dedupe fingerprint. "Mission ops" must stay identical to the
# label mission-ops.yml's own failure/recover jobs pass, so both paths share
# one deduped issue instead of filing duplicates. pages-build-deployment is
# GitHub's built-in Pages workflow. The watcher itself is deliberately
# absent: it can never retrigger or file an issue about itself.
WATCHED_WORKFLOWS={"Validate organism":"Validate organism",
                   "Mission ops (always working)":"Mission ops",
                   "CodeQL":"CodeQL",
                   "pages-build-deployment":"Pages"}

def workflow_run_decision(event,repo):
    """Decide failure/recover/ignore from a workflow_run event, as data.

    Defense in depth behind the workflow's own trigger filters: re-check
    allowlist, conclusion, main branch, and same-repository head here, so a
    fork or pull-request run can never open/close a public issue even if the
    YAML filters are later loosened. Only failure opens; only success
    recovers; cancelled/timed_out/skipped are ignored (not proof of breakage
    or recovery)."""
    run=event.get("workflow_run") or {}
    name=run.get("name") or ""; conclusion=run.get("conclusion") or ""
    base={"workflow":name,"conclusion":conclusion}
    if name not in WATCHED_WORKFLOWS: return {**base,"action":"ignore","reason":"not-watched"}
    if conclusion not in ("failure","success"):
        return {**base,"action":"ignore","reason":"conclusion-not-failure-or-success"}
    if (run.get("head_branch") or "")!="main":
        return {**base,"action":"ignore","reason":"not-main-branch"}
    head_repo=((run.get("head_repository") or {}).get("full_name") or "")
    if not repo or head_repo!=repo:
        return {**base,"action":"ignore","reason":"head-repository-mismatch"}
    run_url=run.get("html_url") or ""
    if not run_url.startswith(f"https://github.com/{repo}/actions/runs/"):
        run_url=""  # never post an unexpected URL into a public issue
    return {**base,"action":"failure" if conclusion=="failure" else "recover",
            "canonical":WATCHED_WORKFLOWS[name],"run_url":run_url}

def apply_workflow_run(event,repo):
    d=workflow_run_decision(event,repo)
    if d["action"]=="failure":
        return {**d,"decision":"failure",**failure_issue(repo,d["canonical"],d["run_url"])}
    if d["action"]=="recover":
        return {**d,"decision":"recover",**recover_issue(repo,d["canonical"],d["run_url"])}
    return d

def freshness_issue(repo,h):
    mark=marker("freshness-alert","v1"); decision=dedupe_decision(open_issues(repo,"label:freshness-alert"),mark)
    if not h["alert"]:
        if decision["action"]=="reuse":
            gh(["issue","close",str(decision["number"]),"--repo",repo,"--reason","completed",
                "--comment",f"Freshness recovered; no expired/expiring entries.\n\n{SIGN}"])
            return {"action":"closed","number":decision["number"]}
        return {"action":"none"}
    fp=fingerprint(json.dumps(h["expired"]+h["expiring"],sort_keys=True))
    body=health_markdown(h)+"\n\n"+mark+"\n"+marker("freshness-fingerprint",fp)+f"\n\n{SIGN}"
    if decision["action"]=="create":
        ensure_labels(repo,["freshness-alert"])
        url=gh(["issue","create","--repo",repo,"--title","Guide freshness alert: expired or expiring provenance",
                "--body",body,"--label","freshness-alert"]).strip()
        return {"action":"created","url":url,"fingerprint":fp}
    # Reuse silently; steward sees one open alert, not daily spam. Fingerprint
    # is recorded at creation; changed sets are visible in workflow summary.
    return {"action":"reuse","number":decision["number"],"fingerprint":fp}

def main(argv=None):
    ap=argparse.ArgumentParser(); sub=ap.add_subparsers(dest="cmd",required=True)
    p=sub.add_parser("health"); p.add_argument("--today"); p.add_argument("--warn-days",type=int,default=30)
    p.add_argument("--format",choices=("json","markdown"),default="json")
    for name in ("issue-event","discussion-event","workflow-run-event"):
        p=sub.add_parser(name); p.add_argument("--event",required=True); p.add_argument("--repo")
        p.add_argument("--apply",action="store_true")
    for name in ("failure","recover"):
        p=sub.add_parser(name); p.add_argument("--repo",required=True); p.add_argument("--workflow",required=True)
        p.add_argument("--run-url",default="")
    p=sub.add_parser("freshness-issue"); p.add_argument("--repo",required=True)
    p.add_argument("--today"); p.add_argument("--warn-days",type=int,default=30)
    a=ap.parse_args(argv)
    if a.cmd=="health":
        h=health(datetime.date.fromisoformat(a.today) if a.today else None,a.warn_days)
        print(health_markdown(h) if a.format=="markdown" else json.dumps(h,indent=2))
        return 0 if h["ok"] else 1
    if a.cmd in ("issue-event","discussion-event","workflow-run-event"):
        event=json.loads(pathlib.Path(a.event).read_text())
        if a.apply:
            if not a.repo: ap.error("--repo required with --apply")
            result=(apply_issue(event,a.repo) if a.cmd=="issue-event"
                    else apply_discussion(event,a.repo) if a.cmd=="discussion-event"
                    else apply_workflow_run(event,a.repo))
        elif a.cmd=="issue-event": result=issue_decision(event)
        elif a.cmd=="workflow-run-event": result=workflow_run_decision(event,a.repo or "")
        else:
            d=event.get("discussion") or {}
            result=route_discussion(d.get("title") or "",d.get("body") or "",((d.get("category") or {}).get("name") or ""))
        print(json.dumps(result,indent=2)); return 0
    if a.cmd=="failure": print(json.dumps(failure_issue(a.repo,a.workflow,a.run_url),indent=2)); return 0
    if a.cmd=="recover": print(json.dumps(recover_issue(a.repo,a.workflow,a.run_url),indent=2)); return 0
    if a.cmd=="freshness-issue":
        h=health(datetime.date.fromisoformat(a.today) if a.today else None,a.warn_days)
        print(health_markdown(h)); print(json.dumps(freshness_issue(a.repo,h),indent=2)); return 0
    return 2
if __name__=="__main__": sys.exit(main())

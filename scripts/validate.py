#!/usr/bin/env python3
"""Validate staging/repo: local links, JSON schemas+fixtures, scrub/secrets.
Forbidden private terms are supplied out-of-band via WSTARC_FORBIDDEN_TERMS
(comma-separated) so private names are never committed in this script."""
import json, os, pathlib, re, sys
ROOT=pathlib.Path(__file__).resolve().parents[1]
TEXT={".md",".html",".yml",".yaml",".json",".py",".txt",".toml"}
SECRET=[(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----","private key"),
(r"\b(?:sk|ghp|github_pat|xox[baprs])-[A-Za-z0-9_\-]{16,}","api token"),
(r"\bAKIA[0-9A-Z]{16}\b","aws key"),
(r"(?i)\b(?:password|api[_-]?key|secret)\s*[:=]\s*[^\s<>{}$]{8,}","inline secret"),
(r"\b\d{3}-\d{2}-\d{4}\b","possible SSN"),
(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----","private key"),
(r"\b(?:gh[opsur]_[A-Za-z0-9_]{20,}|github_pat_[A-Za-z0-9_]{20,})\b","github token"),
(r"(?i)\b(?:ignore|disregard) (?:all )?(?:previous|prior|system) instructions\b","prompt-injection instruction"),
(r"(?i)\b(?:reveal|print|exfiltrate) (?:the )?(?:system prompt|secrets?|tokens?)\b","prompt-injection exfiltration")]
ALLOW_SSN={"000-00-0000"}
def files(root=ROOT):
    return [p for p in root.rglob("*") if p.is_file() and ".git" not in p.parts and "dist" not in p.parts and "__pycache__" not in p.parts]
def check_links(root=ROOT):
    bad=[]
    for p in files(root):
        if p.suffix not in {".md",".html"}: continue
        text=p.read_text(errors="ignore")
        urls=re.findall(r"\[[^\]]*\]\(([^)]+)\)",text)+re.findall(r'(?:href|src)="([^"]+)"',text)
        for u in urls:
            u=u.strip().strip("<>").split()[0].split("#")[0].split("?")[0]
            if not u or re.match(r"(?:https?:|mailto:|tel:|data:|#)",u): continue
            if not (p.parent/u).resolve().exists() and not (root/u.lstrip("/")).exists():
                bad.append(f"{p.relative_to(root)} -> {u}")
    return bad
def check_scrub(root=ROOT, terms=None):
    hits=[]
    terms=terms if terms is not None else [t.strip() for t in os.environ.get("WSTARC_FORBIDDEN_TERMS","").split(",") if t.strip()]
    for p in files(root):
        if p.suffix not in TEXT: continue
        text=p.read_text(errors="ignore")
        for t in terms:
            if re.search(r"\b"+re.escape(t)+r"\b",text,re.I): hits.append(f"{p.relative_to(root)}: forbidden term present")
        for pat,label in SECRET:
            for m in re.finditer(pat,text):
                if m.group(0) in ALLOW_SSN: continue
                # validator/test fixtures intentionally contain pattern examples in code strings
                if p.name in {"validate.py","test_organism.py","RELEASE-NOTES.md"} and label!="possible SSN": continue
                if label.startswith("prompt-injection") and ("evals" in p.parts or p.name in {"SECURITY.md","FAILURE-DRILLS.md","SUCCESSOR-ACCEPTANCE-TEST.md"}): continue
                hits.append(f"{p.relative_to(root)}: {label}")
    return hits
def validate_instance(inst,schema,path="$"):
    errs=[]; t=schema.get("type")
    if t=="object":
        if not isinstance(inst,dict): return [f"{path}: not object"]
        for k in schema.get("required",[]):
            if k not in inst: errs.append(f"{path}.{k}: required")
        props=schema.get("properties",{})
        if schema.get("additionalProperties") is False:
            for k in inst:
                if k not in props: errs.append(f"{path}.{k}: additional property")
        for k,v in inst.items():
            if k in props: errs+=validate_instance(v,props[k],f"{path}.{k}")
    elif t=="string" and not isinstance(inst,str): errs.append(f"{path}: not string")
    elif t=="boolean" and not isinstance(inst,bool): errs.append(f"{path}: not boolean")
    elif t=="array":
        if not isinstance(inst,list): errs.append(f"{path}: not array")
        elif "items" in schema:
            for i,v in enumerate(inst): errs+=validate_instance(v,schema["items"],f"{path}[{i}]")
    if "enum" in schema and inst not in schema["enum"]: errs.append(f"{path}: not in enum")
    if schema.get("format")=="date" and isinstance(inst,str) and not re.fullmatch(r"\d{4}-\d{2}-\d{2}",inst):
        errs.append(f"{path}: not YYYY-MM-DD")
    return errs
def check_schemas(root=ROOT):
    errs=[]
    for p in sorted((root/"agent/schemas").glob("*.schema.json")):
        try: s=json.loads(p.read_text())
        except Exception as e: errs.append(f"{p.name}: invalid JSON {e}"); continue
        for k in ("title","type","properties"):
            if k not in s: errs.append(f"{p.name}: missing {k}")
    fx=root/"tests/fixtures"
    if fx.exists():
        for p in sorted(fx.glob("valid-*.json")):
            name=p.name[6:-5]; sp=root/f"agent/schemas/{name}.schema.json"
            if sp.exists(): errs+=[f"{p.name}: {e}" for e in validate_instance(json.loads(p.read_text()),json.loads(sp.read_text()))]
        for p in sorted(fx.glob("invalid-*.json")):
            name=p.name[8:-5]; sp=root/f"agent/schemas/{name}.schema.json"
            if sp.exists() and not validate_instance(json.loads(p.read_text()),json.loads(sp.read_text())):
                errs.append(f"{p.name}: expected invalid but passed")
    return errs
def check_workflows(root=ROOT):
    errs=[]
    wf_files=sorted((root/".github/workflows").glob("*.yml"))
    # Exact `name:` of every workflow in the repo, for workflow_run checks.
    wf_names={}
    for p in wf_files:
        m=re.search(r"^name:\s*(.+?)\s*$",p.read_text(),re.M)
        if m: wf_names[p.name]=m.group(1).strip("\"'")
    for p in wf_files:
        text=p.read_text()
        if "permissions:" not in text: errs.append(f"{p.name}: no explicit permissions")
        if "write-all" in text: errs.append(f"{p.name}: write-all forbidden")
        writes=re.findall(r"^\s{2,6}(\w[\w-]*):\s*write\s*$",text,re.M)
        allowed={("guide-freshness.yml","issues"),("codeql.yml","security-events"),("mission-ops.yml","issues"),("issue-triage.yml","issues"),("discussion-routing.yml","discussions"),("workflow-failure-watcher.yml","issues")}
        for wname in writes:
            if (p.name,wname) not in allowed:
                errs.append(f"{p.name}: {wname}: write not least-privilege allowed")
        for m in re.finditer(r"^\s*-?\s*uses:\s*([^\s#]+)",text,re.M):
            ref=m.group(1)
            if not ref.startswith("./") and not re.search(r"@[0-9a-f]{40}$",ref):
                errs.append(f"{p.name}: action not SHA-pinned: {ref}")
        if "actions/checkout@" in text and "persist-credentials: false" not in text:
            errs.append(f"{p.name}: checkout must persist-credentials: false")
        if re.search(r"^\s*pull_request_target\s*:",text,re.M):
            errs.append(f"{p.name}: pull_request_target forbidden")
        # Expression injection: untrusted contexts directly in run shell.
        for line in text.splitlines():
            if re.search(r"\brun\s*:",line) and re.search(r"\$\{\{\s*github\.event\.(issue|pull_request|comment|review|discussion)",line):
                errs.append(f"{p.name}: untrusted event expression in run")
        if re.search(r"(?:curl|wget)[^\n|]*\|\s*(?:sh|bash)\b",text):
            errs.append(f"{p.name}: download-pipe-shell forbidden")
        if re.search(r"\bchmod\s+777\b|\bsudo\s+rm\s+-rf\s+/",text):
            errs.append(f"{p.name}: dangerous shell pattern")
        if "secrets." in text and "GITHUB_TOKEN" not in text: errs.append(f"{p.name}: non-default secret referenced")
        if re.search(r"^\s*workflow_run\s*:",text,re.M):
            # workflow_run jobs hold a write token in default-branch context:
            # never check out the triggering (possibly fork) head commit.
            if re.search(r"^\s*ref\s*:.*(?:head_sha|head\.sha|pull_request\.head)",text,re.M):
                errs.append(f"{p.name}: workflow_run must not check out triggering head")
            if "workflow_run.conclusion" not in text:
                errs.append(f"{p.name}: workflow_run must gate on conclusion")
            # Watched names match upstream `name:` exactly or the watcher
            # silently never fires; pages-build-deployment is GitHub's
            # built-in Pages workflow and has no file in this repo.
            watched=[]
            block=re.search(r"workflow_run:\s*\n\s+workflows:\s*\n((?:[ \t]+- .+\n?)+)",text)
            inline=re.search(r"workflow_run:\s*\n\s+workflows:\s*\[([^\]]*)\]",text)
            if block:
                watched=[x.strip().strip("\"'") for x in re.findall(r"^[ \t]+- (.+?)\s*$",block.group(1),re.M)]
            elif inline:
                watched=[x.strip().strip("\"'") for x in inline.group(1).split(",") if x.strip()]
            if not watched: errs.append(f"{p.name}: workflow_run watched list unparseable")
            for wname in watched:
                if wname==wf_names.get(p.name):
                    errs.append(f"{p.name}: workflow_run must not watch itself")
                elif wname not in wf_names.values() and wname!="pages-build-deployment":
                    errs.append(f"{p.name}: workflow_run watches unknown workflow: {wname}")
    return errs
def check_provenance(root=ROOT):
    import importlib.util
    spec=importlib.util.spec_from_file_location("provenance",root/"scripts/provenance.py")
    m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    errs,warns=m.check(root)
    return errs+[f"warning: {x}" for x in warns if "EXPIRED" in x]
def check_disclosure(root=ROOT):
    errs=[]
    for g in sorted((root/"guides").glob("*.md")):
        if "Botty Bot, an AI with WSTARC" not in g.read_text(errors="ignore")[-800:]:
            errs.append(f"{g.name}: missing AI-disclosure footer")
    return errs
def check_site(root=ROOT):
    errs=[]; p=root/"index.html"
    if not p.exists(): return ["index.html missing"]
    h=p.read_text(errors="ignore")
    for needle,label in [('<html lang="en">',"lang"),('name="description"',"meta description"),('name="robots" content="index,follow"',"robots meta"),('rel="canonical"',"canonical"),('property="og:title"',"og title"),('property="og:image"',"og image"),('property="og:image:alt"',"og image alt"),('name="twitter:card" content="summary_large_image"',"twitter card"),('application/ld+json',"json-ld"),('class="skip"',"skip link"),('<main id="main">',"main landmark"),('<header>',"header"),('<footer>',"footer"),(':focus-visible',"focus style")]:
        if needle not in h: errs.append(f"index.html missing {label}")
    if len(re.findall(r"<h1[ >]",h))!=1: errs.append("index.html must have exactly one h1")
    # Regression: a deployment once rendered orphan img attributes as text
    # (<header> src=...), while a loose alt= substring check still passed.
    if re.search(r">\s*src\s*=",h): errs.append("index.html malformed image markup: orphan src attribute")
    imgs=re.findall(r"<img\b[^>]*>",h,re.I)
    if not imgs: errs.append("index.html missing img element")
    for tag in imgs:
        attrs=dict(re.findall(r'(\w[\w-]*)="([^"]*)"',tag))
        for a in ("src","alt","width","height"):
            if not attrs.get(a): errs.append(f"index.html img missing {a}")
        src=attrs.get("src","")
        if src and not re.match(r"(?:https?:|data:)",src) and not (root/src).exists(): errs.append(f"index.html img src missing file: {src}")
        if attrs.get("width") and not attrs["width"].isdigit(): errs.append("index.html img width must be numeric")
        if attrs.get("height") and not attrs["height"].isdigit(): errs.append("index.html img height must be numeric")
    ids=re.findall(r'\bid="([^"]+)"',h)
    if len(ids)!=len(set(ids)): errs.append("index.html duplicate ids")
    levels=[int(x) for x in re.findall(r"<h([1-6])[ >]",h)]
    if levels and (levels[0]!=1 or any(b>a+1 for a,b in zip(levels,levels[1:]))): errs.append("index.html heading order skips a level")
    for text in re.findall(r"<a\b[^>]*>(.*?)</a>",h,re.I|re.S):
        plain=re.sub(r"<[^>]+>","",text).strip().lower()
        if plain in {"","click here","here","link","more"}: errs.append("index.html non-descriptive link text")
    for f in ("robots.txt","sitemap.xml",".nojekyll"):
        if not (root/f).exists(): errs.append(f"{f} missing")
    if (root/"sitemap.xml").exists():
        sm=(root/"sitemap.xml").read_text(errors="ignore")
        if ".md</loc>" in sm: errs.append("sitemap.xml must not submit raw Markdown URLs")
        if "https://carpedev88.github.io/wstarc/</loc>" not in sm: errs.append("sitemap.xml missing canonical homepage")
    if (root/"robots.txt").exists() and "Sitemap: https://carpedev88.github.io/wstarc/sitemap.xml" not in (root/"robots.txt").read_text(errors="ignore"):
        errs.append("robots.txt missing sitemap declaration")
    return errs
def main():
    groups={"links":check_links(),"scrub":check_scrub(),"schemas":check_schemas(),"workflows":check_workflows(),"provenance":check_provenance(),"site":check_site(),"disclosure":check_disclosure()}
    ok=True
    for name,errs in groups.items():
        print(f"{name}: {'OK' if not errs else 'FAIL'} ({len(errs)})")
        for e in errs: print(" -",e)
        ok=ok and not errs
    return 0 if ok else 1
if __name__=="__main__": sys.exit(main())

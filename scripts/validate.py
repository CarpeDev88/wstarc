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
(r"\b\d{3}-\d{2}-\d{4}\b","possible SSN")]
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
                if p.name in {"validate.py","test_organism.py"} and label!="possible SSN": continue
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
    for p in sorted((root/".github/workflows").glob("*.yml")):
        text=p.read_text()
        if "permissions:" not in text: errs.append(f"{p.name}: no explicit permissions")
        if "write-all" in text: errs.append(f"{p.name}: write-all forbidden")
        writes=re.findall(r"^\s{2}(\w[\w-]*):\s*write\s*$",text,re.M)
        for wname in writes:
            if not (p.name=="guide-freshness.yml" and wname=="issues"):
                errs.append(f"{p.name}: {wname}: write not least-privilege allowed")
        if "secrets." in text and "GITHUB_TOKEN" not in text: errs.append(f"{p.name}: non-default secret referenced")
    return errs
def check_provenance(root=ROOT):
    import importlib.util
    spec=importlib.util.spec_from_file_location("provenance",root/"scripts/provenance.py")
    m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    errs,warns=m.check(root)
    return errs+[f"warning: {x}" for x in warns if "EXPIRED" in x]
def main():
    groups={"links":check_links(),"scrub":check_scrub(),"schemas":check_schemas(),"workflows":check_workflows(),"provenance":check_provenance()}
    ok=True
    for name,errs in groups.items():
        print(f"{name}: {'OK' if not errs else 'FAIL'} ({len(errs)})")
        for e in errs: print(" -",e)
        ok=ok and not errs
    return 0 if ok else 1
if __name__=="__main__": sys.exit(main())

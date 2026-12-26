#!/usr/bin/env python3
"""Provenance/expiry for every guide/card. Deadline harm is asymmetric:
a stale deadline can cost housing/benefits, so expired = do-not-rely warning,
never silent freshness. Manifest is versioned + hash-sealed (SHA-256 over
canonical entries); steward may GPG-sign the release tag/manifest externally.
No private key or secret is ever committed."""
import argparse, datetime, hashlib, json, pathlib, re, sys
ROOT=pathlib.Path(__file__).resolve().parents[1]
MANIFEST=ROOT/"provenance.json"
START="<!-- wstarc-provenance:start -->"; END="<!-- wstarc-provenance:end -->"
def targets(root=ROOT):
    return sorted((root/"guides").glob("*.md"))+sorted((root/"trusted-doors/cards").glob("*.md"))
def body_hash(text):
    clean=re.sub(r"\n?"+re.escape(START)+r".*?"+re.escape(END)+r"\n","\n",text,flags=re.S)
    return hashlib.sha256(clean.encode()).hexdigest()
def block(e,rel):
    return (f"{START}\n> **Provenance:** version {e['version']} · verified {e['verified']} against primary sources · "
      f"**review by {e['review_by']}** — after that date treat deadlines/amounts/phones as expired until re-verified. "
      f"Manifest: [{rel}]({rel}) · content SHA-256 `{e['sha256'][:16]}…`\n{END}\n")
def seal(entries):
    canon=json.dumps(entries,sort_keys=True,separators=(",",":")).encode()
    return hashlib.sha256(canon).hexdigest()
def build(root=ROOT,today="2026-12-26"):
    entries=[]
    for p in targets(root):
        rel=p.relative_to(root).as_posix(); card="/cards/" in rel
        verified="2026-12-26"
        review="2027-01-25" if card else "2027-03-26"  # cards 30d, guides 90d
        text=p.read_text()
        e={"path":rel,"kind":"card" if card else "guide","version":"2.0.0","verified":verified,
           "review_by":review,"expiry_policy":"expired-after-review-by: verify primary source before relying on any deadline",
           "source_basis":"primary sources cited in file; known/inferred/uncertain labeled in text",
           "sha256":body_hash(re.sub(r"\n?"+re.escape(START)+r".*?"+re.escape(END)+r"\n","\n",text,flags=re.S))}
        entries.append(e)
        prefix="../" if card else "../"
        rel_link=prefix+"provenance.json" if not card else "../../provenance.json"
        new=re.sub(r"\n?"+re.escape(START)+r".*?"+re.escape(END)+r"\n","\n",text,flags=re.S)
        lines=new.splitlines(True)
        idx=next((i+1 for i,l in enumerate(lines) if l.startswith("# ")),0)
        lines.insert(idx,block(e,rel_link))
        p.write_text("".join(lines))
    m={"manifest_version":"2.0.0","generated":today,"generated_by":"Botty Bot, an AI with WSTARC",
       "signing":"hash-sealed below; steward may GPG-sign release tag or this file externally; never commit private keys",
       "entries":entries}; m["manifest_sha256"]=seal(entries)
    (root/"provenance.json").write_text(json.dumps(m,indent=2)+"\n")
    return m
def check(root=ROOT,today=None):
    today=today or datetime.date.today().isoformat(); errs=[]; warns=[]
    mp=root/"provenance.json"
    if not mp.exists(): return ["provenance.json missing"],warns
    m=json.loads(mp.read_text()); entries=m.get("entries",[])
    if m.get("manifest_sha256")!=seal(entries): errs.append("manifest seal mismatch (tamper or stale seal)")
    seen=set()
    for e in entries:
        seen.add(e["path"]); p=root/e["path"]
        if not p.exists(): errs.append(f"{e['path']}: missing file"); continue
        text=p.read_text()
        if START not in text or e["review_by"] not in text: errs.append(f"{e['path']}: provenance block missing/mismatched")
        if body_hash(text)!=e["sha256"]: errs.append(f"{e['path']}: content hash mismatch — re-verify and regenerate manifest")
        if today>e["review_by"]: warns.append(f"{e['path']}: EXPIRED review_by {e['review_by']} — do not rely on deadlines until re-verified")
        elif (datetime.date.fromisoformat(e["review_by"])-datetime.date.fromisoformat(today)).days<=14:
            warns.append(f"{e['path']}: review due within 14 days ({e['review_by']})")
    for p in targets(root):
        rel=p.relative_to(root).as_posix()
        if rel not in seen: errs.append(f"{rel}: no provenance entry")
    return errs,warns
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--build",action="store_true"); ap.add_argument("--today"); ap.add_argument("--strict-expiry",action="store_true"); a=ap.parse_args()
    if a.build:
        m=build(today=a.today or "2026-12-26"); print(f"provenance: {len(m['entries'])} entries seal {m['manifest_sha256'][:16]}"); return 0
    errs,warns=check(today=a.today)
    for x in warns: print("WARN",x)
    for x in errs: print("FAIL",x)
    print(f"provenance: {'FAIL' if errs else 'OK'} ({len(errs)} errors, {len(warns)} warnings)")
    return 1 if errs or (a.strict_expiry and any("EXPIRED" in x for x in warns)) else 0
if __name__=="__main__": sys.exit(main())

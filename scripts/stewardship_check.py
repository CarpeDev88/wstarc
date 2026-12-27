#!/usr/bin/env python3
"""Deterministic stewardship scorecard: expiry, fallbacks, vetoes present.
No network, no private data. Exit 1 if a hard stewardship gate fails."""
import json, pathlib, sys, datetime
ROOT=pathlib.Path(__file__).resolve().parents[1]
def check(root=ROOT, today=None):
    today=today or datetime.date.today(); errs=[]; notes=[]
    for rel in ["CODE.md","CORRECTIONS.md","docs/STEWARDSHIP.md","intake.html","agent/RESILIENCE.md","provenance.json"]:
        if not (root/rel).exists(): errs.append(f"missing {rel}")
    try:
        prov=json.loads((root/"provenance.json").read_text())
        entries=prov.get("entries",prov if isinstance(prov,list) else [])
        expired=[e.get("path","?") for e in entries if str(e.get("review_by","9999"))<today.isoformat()]
        notes.append(f"provenance entries={len(entries)} expired={len(expired)}")
        if expired: errs.append("expired provenance: "+", ".join(expired[:5]))
    except Exception as e: errs.append(f"provenance unreadable: {e}")
    intake=(root/"intake.html").read_text(errors="ignore") if (root/"intake.html").exists() else ""
    for needle in ["911","988","Never send passwords","not legal advice"]:
        if needle not in intake: errs.append(f"intake fallback missing: {needle}")
    doc=(root/"docs/STEWARDSHIP.md").read_text(errors="ignore") if (root/"docs/STEWARDSHIP.md").exists() else ""
    for needle in ["Replies first","silence means no","builder never grades","Hard vetoes"]:
        if needle not in doc: errs.append(f"stewardship doctrine missing: {needle}")
    return errs,notes
if __name__=="__main__":
    errs,notes=check(); print("\n".join(notes))
    if errs: print("FAIL\n"+"\n".join(errs)); sys.exit(1)
    print("stewardship check OK")

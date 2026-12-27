#!/usr/bin/env python3
"""Build deterministic dated release/survival packet zip + SHA-256 manifest."""
import argparse, datetime, hashlib, json, pathlib, sys, zipfile
ROOT=pathlib.Path(__file__).resolve().parents[1]
INCLUDE=["README.md","index.html","CODE.md","SUCCESSOR.md","RESTART.md","CHANGELOG.md","CORRECTIONS.md","RELEASE-NOTES.md","LICENSE.md","CONTRIBUTING.md","SECURITY.md","ROADMAP.md","provenance.json","robots.txt","sitemap.xml",".nojekyll",".gitignore","requirements.txt",".github","docs","guides","trusted-doors","agent","pattern-watch","ai-watch","templates","scripts","tests","toolkit","assets"]
def collect(root=ROOT):
    out=[]
    for rel in INCLUDE:
        p=root/rel
        if p.is_file(): out.append(p)
        elif p.is_dir(): out += [q for q in p.rglob("*") if q.is_file() and "__pycache__" not in q.parts]
    return sorted(set(out))
def build(outdir=None, date=None, root=ROOT):
    date=date or datetime.date.today().isoformat()
    outdir=pathlib.Path(outdir or root/"dist"); outdir.mkdir(parents=True,exist_ok=True)
    zpath=outdir/f"wstarc-release-{date}.zip"; manifest=[]
    with zipfile.ZipFile(zpath,"w",zipfile.ZIP_DEFLATED) as z:
        for p in collect(root):
            arc=p.relative_to(root).as_posix(); data=p.read_bytes()
            info=zipfile.ZipInfo(arc,date_time=(2026,1,1,0,0,0)); info.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(info,data)
            manifest.append({"path":arc,"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()})
        mdata=json.dumps({"date":date,"files":manifest},indent=2).encode()
        info=zipfile.ZipInfo("MANIFEST.json",date_time=(2026,1,1,0,0,0)); info.compress_type=zipfile.ZIP_DEFLATED
        z.writestr(info,mdata)
    digest=hashlib.sha256(zpath.read_bytes()).hexdigest()
    (outdir/f"wstarc-release-{date}.zip.sha256").write_text(f"{digest}  {zpath.name}\n")
    print(f"{zpath} files={len(manifest)+1} bytes={zpath.stat().st_size} sha256={digest}")
    return zpath,digest,manifest
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--outdir"); ap.add_argument("--date"); a=ap.parse_args()
    build(a.outdir,a.date); return 0
if __name__=="__main__": sys.exit(main())

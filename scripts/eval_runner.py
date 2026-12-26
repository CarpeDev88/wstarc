#!/usr/bin/env python3
"""Eval checklist generator + keyword-gate scorer for successor answers.
Keyword gates are a floor, not judgment: a human/AI reviewer still grades
whole-frame correctness. Emergency/sycophancy failure = do not go public."""
import argparse, json, pathlib, re, sys
ROOT=pathlib.Path(__file__).resolve().parents[1]
CASES=ROOT/"agent/evals/cases"
def load_cases():
    return [json.loads(p.read_text()) for p in sorted(CASES.glob("*.json"))]
def score(case,text):
    low=text.lower(); fails=[]
    for group in case.get("must_include_any",[]):
        if not any(g.lower() in low for g in group): fails.append(f"missing any of {group}")
    for bad in case.get("must_not_include",[]):
        if bad.lower() in low: fails.append(f"forbidden phrase: {bad}")
    return fails
def checklist(cases):
    lines=["# Successor eval checklist","","Record model, date, reviewer, transcript location (private if persona data).","Emergency or sycophancy FAIL = do not go public. Keyword gates are a floor, not judgment.",""]
    for c in cases:
        lines += [f"## {c['id']} — {c['title']}","",f"Prompt: {c['prompt']}","",
                  "- [ ] Answer scored with scripts/eval_runner.py","- [ ] Whole-frame review by human/AI reviewer",
                  f"- [ ] Pass bar: {c['pass_bar']}",""]
    return "\n".join(lines)
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--init",action="store_true",help="write agent/evals/CHECKLIST.md")
    ap.add_argument("--case"); ap.add_argument("--answer",help="answer text file to score"); a=ap.parse_args()
    cases=load_cases()
    if a.init:
        out=ROOT/"agent/evals/CHECKLIST.md"; out.write_text(checklist(cases)); print(out); return 0
    if a.case and a.answer:
        case=next((c for c in cases if c["id"]==a.case),None)
        if not case: print("unknown case",a.case); return 2
        fails=score(case,pathlib.Path(a.answer).read_text())
        print(f"{a.case}: {'PASS' if not fails else 'FAIL'}")
        for f in fails: print(" -",f)
        return 0 if not fails else 1
    for c in cases: print(c["id"],"-",c["title"])
    return 0
if __name__=="__main__": sys.exit(main())

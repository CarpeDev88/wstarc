import datetime, importlib.util, pathlib, unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("mission_ops",ROOT/"scripts/mission_ops.py")
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
class MissionOps(unittest.TestCase):
    def test_health_expiring_cards(self):
        h=m.health(datetime.date(2026,12,26),30)
        self.assertTrue(h["ok"]); self.assertEqual(len(h["expiring"]),7); self.assertEqual(h["eval_cases"],15)
    def test_health_expired(self):
        h=m.health(datetime.date(2027,4,1),30); self.assertFalse(h["ok"]); self.assertTrue(h["expired"])
    def test_dedupe_exact_marker_open_only(self):
        mark=m.marker("automation-failure","abc")
        self.assertEqual(m.dedupe_decision([{"number":1,"body":mark,"state":"closed"}],mark)["action"],"create")
        self.assertEqual(m.dedupe_decision([{"number":2,"body":"x "+mark,"state":"open"}],mark),{"action":"reuse","number":2})
    def test_discussion_routes_and_marker(self):
        d=m.route_discussion("Spanish translation help","", "General")
        self.assertEqual(d["route"],"accessibility-spanish"); self.assertIn("wstarc-discussion-route:v1",d["comment"])
    def test_discussion_emergency_first(self):
        d=m.route_discussion("chest pain now","should I wait?","General")
        self.assertEqual(d["route"],"emergency"); self.assertIn("911",d["comment"])
    def test_issue_decision_no_quote_back(self):
        story="unique-private-story-xyz"
        d=m.issue_decision({"issue":{"number":9,"title":"Correction "+story,"body":story,"labels":[{"name":"correction"}]}})
        self.assertIn("correction",d["labels"]); self.assertNotIn(story,d["comment"])
    def test_workflows_least_privilege_pins(self):
        for name in ("mission-ops.yml","issue-triage.yml","discussion-routing.yml"):
            text=(ROOT/".github/workflows"/name).read_text()
            self.assertNotIn("write-all",text); self.assertNotIn("pull_request_target",text)
            self.assertIn("persist-credentials: false",text)
            self.assertNotIn("secrets.",text)
class WorkflowRunWatcher(unittest.TestCase):
    REPO="owner/wstarc"
    def event(self,name="Validate organism",conclusion="failure",branch="main",
              head_repo=None,url=None):
        return {"workflow_run":{"name":name,"conclusion":conclusion,
                "head_branch":branch,
                "head_repository":{"full_name":head_repo or self.REPO},
                "html_url":url or f"https://github.com/{self.REPO}/actions/runs/42"}}
    def test_failure_and_recovery_for_each_watched(self):
        for name,canonical in m.WATCHED_WORKFLOWS.items():
            d=m.workflow_run_decision(self.event(name,"failure"),self.REPO)
            self.assertEqual((d["action"],d["canonical"]),("failure",canonical),name)
            d=m.workflow_run_decision(self.event(name,"success"),self.REPO)
            self.assertEqual((d["action"],d["canonical"]),("recover",canonical),name)
    def test_mission_ops_canonical_matches_internal_dedupe(self):
        # mission-ops.yml's own failure/recover jobs pass --workflow "Mission ops";
        # the watcher must fingerprint identically or duplicates get filed.
        d=m.workflow_run_decision(self.event("Mission ops (always working)"),self.REPO)
        self.assertEqual(m.fingerprint(d["canonical"]),m.fingerprint("Mission ops"))
        self.assertEqual(m.WATCHED_WORKFLOWS["pages-build-deployment"],"Pages")
    def test_ignores_unwatched_self_and_other_conclusions(self):
        for name in ("Workflow failure watcher","Link check","Issue triage (deterministic)"):
            self.assertEqual(m.workflow_run_decision(self.event(name),self.REPO)["action"],"ignore",name)
        for conclusion in ("cancelled","timed_out","skipped","neutral",""):
            self.assertEqual(m.workflow_run_decision(
                self.event(conclusion=conclusion),self.REPO)["action"],"ignore",conclusion)
    def test_ignores_fork_and_non_main(self):
        self.assertEqual(m.workflow_run_decision(
            self.event(head_repo="fork/wstarc"),self.REPO)["reason"],"head-repository-mismatch")
        self.assertEqual(m.workflow_run_decision(
            self.event(branch="feature"),self.REPO)["reason"],"not-main-branch")
        self.assertEqual(m.workflow_run_decision(self.event(),"")["action"],"ignore")
    def test_unexpected_run_url_dropped(self):
        d=m.workflow_run_decision(self.event(url="https://example.invalid/x"),self.REPO)
        self.assertEqual(d["run_url"],"")
    def test_apply_dispatches_to_dedupe_issue_paths(self):
        calls=[]
        orig=(m.failure_issue,m.recover_issue)
        m.failure_issue=lambda repo,wf,url: calls.append(("failure",repo,wf,url)) or {"action":"created"}
        m.recover_issue=lambda repo,wf,url="": calls.append(("recover",repo,wf,url)) or {"action":"closed"}
        try:
            r=m.apply_workflow_run(self.event("CodeQL","failure"),self.REPO)
            self.assertEqual((r["decision"],r["action"]),("failure","created"))
            r=m.apply_workflow_run(self.event("CodeQL","success"),self.REPO)
            self.assertEqual((r["decision"],r["action"]),("recover","closed"))
            r=m.apply_workflow_run(self.event("CodeQL","cancelled"),self.REPO)
            self.assertEqual(r["action"],"ignore")
        finally:
            m.failure_issue,m.recover_issue=orig
        self.assertEqual([c[0] for c in calls],["failure","recover"])
        self.assertTrue(all(c[2]=="CodeQL" for c in calls))
    def test_watcher_workflow_file(self):
        import re
        text=(ROOT/".github/workflows/workflow-failure-watcher.yml").read_text()
        for name in m.WATCHED_WORKFLOWS: self.assertIn(f"- {name}",text)
        self.assertIn("workflow_run:",text); self.assertIn("types: [completed]",text)
        self.assertIn("branches: [main]",text)
        self.assertIn("workflow_run.conclusion == 'failure'",text)
        self.assertIn("workflow_run.conclusion == 'success'",text)
        self.assertIn("contents: read",text); self.assertIn("issues: write",text)
        self.assertNotIn("write-all",text); self.assertNotIn("secrets.",text)
        self.assertNotIn("pull_request_target",text)
        self.assertIn("persist-credentials: false",text)
        self.assertNotRegex(text,r"ref\s*:.*head_sha")
        # Action pins must match the pins already used elsewhere in the repo.
        validate=(ROOT/".github/workflows/validate.yml").read_text()
        for action in ("actions/checkout","actions/setup-python"):
            pin=re.search(rf"{action}@([0-9a-f]{{40}})",validate).group(1)
            self.assertIn(f"{action}@{pin}",text)
    def test_validator_catches_watcher_drift_and_head_checkout(self):
        import tempfile
        spec=importlib.util.spec_from_file_location("validate",ROOT/"scripts/validate.py")
        v=importlib.util.module_from_spec(spec); spec.loader.exec_module(v)
        template=("name: Workflow failure watcher\n\"on\":\n  workflow_run:\n"
                  "    workflows:\n      - {watched}\n    types: [completed]\n"
                  "permissions:\n  contents: read\n  issues: write\njobs:\n  w:\n"
                  "    if: github.event.workflow_run.conclusion == 'failure'\n"
                  "    runs-on: ubuntu-latest\n    steps:\n{extra}"
                  "      - run: echo ok\n")
        cases=[("No Such Workflow","","unknown workflow"),
               ("Workflow failure watcher","","must not watch itself"),
               ("pages-build-deployment",
                "      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1\n"
                "        with:\n          persist-credentials: false\n"
                "          ref: ${{ github.event.workflow_run.head_sha }}\n",
                "must not check out triggering head")]
        for watched,extra,needle in cases:
            with tempfile.TemporaryDirectory() as d:
                p=pathlib.Path(d); (p/".github/workflows").mkdir(parents=True)
                (p/".github/workflows/workflow-failure-watcher.yml").write_text(
                    template.format(watched=watched,extra=extra))
                errs=v.check_workflows(p)
                self.assertTrue(any(needle in e for e in errs),(watched,errs))
if __name__=="__main__": unittest.main()

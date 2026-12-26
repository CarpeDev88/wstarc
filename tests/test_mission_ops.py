import datetime, importlib.util, pathlib, unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("mission_ops",ROOT/"scripts/mission_ops.py")
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
class MissionOps(unittest.TestCase):
    def test_health_expiring_cards(self):
        h=m.health(datetime.date(2026,12,26),30)
        self.assertTrue(h["ok"]); self.assertEqual(len(h["expiring"]),7); self.assertEqual(h["eval_cases"],12)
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
if __name__=="__main__": unittest.main()

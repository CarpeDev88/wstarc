import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from toolkit.accessibility_spanish_workflow import accessibility_issues, spanish_parity
from toolkit.chapter_fork import generate, validate_config
from toolkit.correction_bounty import append_ledger, score, verify_ledger
from toolkit.deadline_simulator import Scenario, compare, simulate
from toolkit.offline.build_offline import build_packet
from toolkit.pattern_watch_schema import publishable, validate_record
from toolkit.trusted_door_map import load, nearest, to_geojson, validate_door

TODAY = date(2026, 12, 26)
DOOR = {"id": "lib1", "name": "Example Library", "category": "library",
        "lat": 45.52, "lon": -122.68, "permission": "granted",
        "source_url": "https://example.org/lib", "verified_on": "2026-12-26",
        "review_by": "2027-01-25", "services": ["printing"]}


class SimulatorTests(unittest.TestCase):
    def test_calendar_and_warning(self):
        r = simulate(Scenario("x", date(2026, 12, 26), 10), today=TODAY)
        self.assertTrue(r["hypothetical"])
        self.assertIn("2027-01-05", str(r["milestones"]))
        self.assertIn("Verify", r["warning"])

    def test_business_skips_weekend(self):
        # Fri 2026-12-25 + 1 business day = Mon 2026-12-28
        r = simulate(Scenario("x", date(2026, 12, 25), 1, "business"), today=TODAY)
        self.assertEqual(r["milestones"][2]["date"], "2026-12-28")

    def test_unknown_shift_and_late_plan_red(self):
        r = simulate(Scenario("x", date(2026, 12, 26), 1, filing_delay_days=9),
                     today=TODAY)
        self.assertEqual(r["risk"], "red")
        self.assertTrue(any("UNKNOWN" in a for a in r["assumptions"]))

    def test_compare_worst_first_and_validation(self):
        out = compare([Scenario("late", TODAY, 30), Scenario("soon", TODAY, 3)],
                      today=TODAY)
        self.assertEqual(out[0]["scenario"], "soon")
        with self.assertRaises(ValueError):
            simulate(Scenario("bad", TODAY, -1), today=TODAY)


class DoorTests(unittest.TestCase):
    def test_permission_gate_and_geojson(self):
        pending = {**DOOR, "id": "p", "permission": "pending"}
        self.assertEqual(len(nearest([DOOR, pending], 45.52, -122.68, today=TODAY)), 1)
        self.assertEqual(len(to_geojson([DOOR, pending], TODAY)["features"]), 1)

    def test_expired_and_personal_rejected(self):
        self.assertTrue(validate_door({**DOOR, "review_by": "2026-01-01"}, TODAY))
        self.assertTrue(validate_door({**DOOR, "person_name": "Someone"}, TODAY))

    def test_example_loads_but_hidden_pending(self):
        doors = load(Path(__file__).parents[1] / "data/trusted-doors.example.json")
        self.assertEqual(nearest(doors, 45.5, -122.6, today=TODAY), [])


class BountyTests(unittest.TestCase):
    SUB = {"file": "guides/x.md", "claim": "deadline is 30 days",
           "severity": "wrong_deadline",
           "primary_source_url": "https://www.oregonlegislature.gov/laws",
           "where_spread": ["card"], "self_correction": True}

    def test_score_bonuses_no_money(self):
        r = score(self.SUB, set())
        self.assertTrue(r["accepted"])
        self.assertEqual(r["points"], 30)
        self.assertIn("no money", r["reward"])

    def test_duplicate_and_case_details_rejected(self):
        fp = score(self.SUB, set())["fingerprint"]
        self.assertFalse(score(self.SUB, {fp})["accepted"])
        self.assertFalse(score({**self.SUB, "contains_case_details": True}, set())["accepted"])
        self.assertFalse(score({**self.SUB, "primary_source_url": "https://blog.example"},
                               set())["accepted"])

    def test_ledger_tamper_evident(self):
        entries = append_ledger([], {"claim": "a", "points": 5})
        entries = append_ledger(entries, {"claim": "b", "points": 1})
        self.assertTrue(verify_ledger(entries))
        entries[0]["points"] = 999
        self.assertFalse(verify_ledger(entries))


class ChapterTests(unittest.TestCase):
    CFG = {"chapter_name": "Example Chapter", "locale": "en-US",
           "jurisdiction": "Example County", "languages": ["en"],
           "local_reviewer_role": "legal aid reviewer",
           "correction_route": "issues", "trusted_doors": ["library"]}

    def test_generate_sets_expiry(self):
        files = generate(self.CFG, TODAY)
        self.assertIn("Review by: 2027-03-26", files["README.md"])

    def test_spanish_without_reviewer_refused(self):
        cfg = {**self.CFG, "languages": ["en", "es"]}
        self.assertTrue(validate_config(cfg, TODAY))
        with self.assertRaises(ValueError):
            generate(cfg, TODAY)


class OfflineTests(unittest.TestCase):
    def test_packet_escapes_and_warns_expired(self):
        packet = build_packet([{"title": "<b>x</b>", "body": "call <now>"}],
                              "2026-01-01", TODAY)
        self.assertIn("EXPIRED", packet["index.html"])
        self.assertNotIn("<b>x</b>", packet["index.html"])
        self.assertIn("serviceWorker", packet["index.html"])
        self.assertIn("standalone", packet["manifest.webmanifest"])


class AccessSpanishTests(unittest.TestCase):
    def test_accessibility(self):
        bad = "## No H1\n\n![](x.png)\n\n[click here](https://example.org)\n"
        issues = accessibility_issues(bad)
        self.assertGreaterEqual(len(issues), 3)
        good = "# Title\n\nGeneral information, not legal advice.\n\n## Step\n\nCall 211.\n"
        self.assertEqual(accessibility_issues(good), [])

    def test_spanish_parity_gate(self):
        en = "Call 503-555-0100 within 30 days. Not legal advice."
        es = "BORRADOR Llame al 503-555-0100 en 30 dias. No es asesoria legal."
        r = spanish_parity(en, es, native_reviewed=False)
        self.assertFalse(r["publishable"])
        drift = spanish_parity(en, es.replace("30", "45"), native_reviewed=True)
        self.assertIn("numbers", drift["mismatches"])
        clean = spanish_parity(en, es.replace("BORRADOR ", ""), native_reviewed=True)
        self.assertTrue(clean["publishable"])


class PatternTests(unittest.TestCase):
    REC = {"id": "pw1", "title": "Example", "target_type": "institution",
           "status": "investigation", "jurisdiction": "OR",
           "sources": [{"url": "https://example.gov/report",
                        "independence_group": "gov", "authority_published": True}],
           "evidence_level": 3, "first_seen": "2026-12-26",
           "opportunity_to_respond": "offered"}

    def test_authority_publishable(self):
        self.assertTrue(publishable(self.REC)["publishable"])

    def test_below_threshold_and_individual_blocked(self):
        weak = {**self.REC, "status": "allegation",
                "opportunity_to_respond": "not_yet",
                "sources": [{"url": "https://example.org/a", "independence_group": "a"}],
                "evidence_level": 1}
        self.assertFalse(publishable(weak)["publishable"])
        self.assertTrue(validate_record({**self.REC, "individual_recipient": True}))


if __name__ == "__main__":
    unittest.main()

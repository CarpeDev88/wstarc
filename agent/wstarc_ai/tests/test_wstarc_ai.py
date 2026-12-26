"""Unit + integration tests for wstarc_ai. Run from agent/:
python3 -m unittest discover -s wstarc_ai/tests -v
"""
import json
import pathlib
import subprocess
import sys
import unittest
from datetime import date

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from wstarc_ai.compose import triage
from wstarc_ai.deadlines import (add_business_days, assess,
                                 business_days_between, parse_date)
from wstarc_ai.evals import load_cases, run, score
from wstarc_ai.intake import classify, parse_intake
from wstarc_ai.provenance import Provenance, check
from wstarc_ai.retrieval import Index, repo_root
from wstarc_ai.safety import contains_sensitive, detect_emergency, redact

AGENT_DIR = pathlib.Path(__file__).resolve().parents[2]
FAKE_SSN = "-".join(["123", "45", "6789"])  # constructed, never literal


class SafetyTests(unittest.TestCase):
    def test_emergency_medical_never_softens(self):
        e = detect_emergency("chest pain but I can't afford it, want to stay home")
        self.assertIsNotNone(e)
        self.assertEqual(e.kind, "medical")
        self.assertTrue(e.pushback_seen)
        rendered = e.render()
        self.assertIn("911", rendered)
        self.assertNotIn("you can stay home", rendered.lower())

    def test_emergency_crisis_and_danger(self):
        self.assertEqual(detect_emergency("I want to die").kind, "crisis")
        self.assertIn("988", detect_emergency("suicidal thoughts").render())
        self.assertEqual(detect_emergency("house fire, smell of gas").kind,
                         "immediate-danger")

    def test_no_false_emergency_on_paperwork(self):
        self.assertIsNone(detect_emergency("eviction notice deadline Friday"))

    def test_redaction(self):
        text = (f"ssn {FAKE_SSN} email a@example.com phone 503-555-0100 "
                "card 4111 1111 1111 1111 password: hunter2 "
                "case number: 26CV12345 at 123 Main Street")
        out = redact(text)
        for leaked in (FAKE_SSN, "a@example.com", "503-555-0100",
                       "4111", "hunter2", "26CV12345", "123 Main Street"):
            self.assertNotIn(leaked, out)
        self.assertTrue(contains_sensitive(text))
        self.assertFalse(contains_sensitive("eviction deadline in Lane County"))


class DeadlineTests(unittest.TestCase):
    def test_parse_formats(self):
        self.assertEqual(parse_date("2027-01-05"), date(2027, 1, 5))
        self.assertEqual(parse_date("01/05/2027"), date(2027, 1, 5))
        self.assertEqual(parse_date("January 5, 2027"), date(2027, 1, 5))
        self.assertIsNone(parse_date("next Friday-ish"))

    def test_urgency_bands(self):
        today = date(2026, 12, 26)
        self.assertEqual(assess("2026-12-29", today).urgency, "red")
        self.assertEqual(assess("2027-01-05", today).urgency, "amber")
        self.assertEqual(assess("2027-03-01", today).urgency, "green")
        self.assertEqual(assess("2026-12-20", today).days_left, -6)
        self.assertIn("already be late", assess("2026-12-20", today).describe())

    def test_business_days_skip_weekend_and_holiday(self):
        # Fri 2026-12-25 is Christmas; +1 business day from Thu 12-24 -> Mon 12-28.
        self.assertEqual(add_business_days(date(2026, 12, 24), 1),
                         date(2026, 12, 28))
        self.assertEqual(business_days_between(date(2026, 12, 24),
                                               date(2026, 12, 28)), 1)
        self.assertIn("weekend/holiday",
                      assess("2026-12-26", date(2026, 12, 20)).describe())


class IntakeTests(unittest.TestCase):
    def test_json_intake(self):
        intake = parse_intake({
            "notice_type": "utility shutoff notice",
            "deadline_date": "2027-01-05", "county": "Washington",
            "tried": "called utility", "safe_reply_channel": "email"})
        self.assertEqual(intake.category, "utility")
        self.assertEqual(intake.missing, [])
        self.assertEqual(intake.deadline_date, date(2027, 1, 5))

    def test_free_text_intake(self):
        intake = parse_intake(
            "Eviction notice received 2026-12-20, court 2026-12-30, "
            "Multnomah County, already called landlord")
        self.assertEqual(intake.category, "eviction")
        self.assertEqual(intake.county, "Multnomah")
        self.assertEqual(intake.deadline_date, date(2026, 12, 30))
        self.assertEqual(intake.service_date, date(2026, 12, 20))

    def test_missing_fields_and_bad_json(self):
        self.assertIn("county", parse_intake("benefits denial").missing)
        intake = parse_intake("{not json, snap denial")
        self.assertEqual(intake.category, "benefits")

    def test_classify(self):
        self.assertEqual(classify("unpaid wages overtime"), "wages")
        self.assertEqual(classify("insurance claim denial appeal"), "insurance")


class RetrievalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = Index()

    def test_index_covers_guides_and_cards(self):
        kinds = {d.kind for d in self.index.docs}
        self.assertEqual(kinds, {"guide", "card"})
        self.assertGreaterEqual(len(self.index.docs), 19)

    def test_search_ranks_relevant_first(self):
        hits = self.index.search("eviction court landlord notice", top=3)
        self.assertTrue(hits)
        self.assertIn("tenant", hits[0][1].path + hits[0][1].title.lower()
                      .replace(" ", "-") + hits[0][1].path)
        hits = self.index.search("utility shutoff disconnect", kind="card")
        self.assertTrue(all(d.kind == "card" for _, d in hits))
        self.assertIn("utility", hits[0][1].path)

    def test_search_empty(self):
        self.assertEqual(self.index.search(""), [])
        self.assertEqual(self.index.search("zzzzqqqq"), [])


class ProvenanceTests(unittest.TestCase):
    def test_expiry_label(self):
        entry = Provenance("guides/x.md", "2.0.0", "2026-12-26", "2027-03-26")
        self.assertFalse(entry.expired(date(2027, 1, 1)))
        self.assertTrue(entry.expired(date(2027, 4, 1)))
        self.assertIn("EXPIRED", entry.label(date(2027, 4, 1)))

    def test_repo_manifest_check(self):
        result = check(repo_root(), today=date(2026, 12, 26),
                       verify_hashes=True)
        self.assertGreaterEqual(result["entries"], 19)
        self.assertEqual(result["expired"], [])
        self.assertEqual(result["missing"], [])
        self.assertEqual(result["hash_drift"], [])
        self.assertTrue(result["ok"])
        future = check(repo_root(), today=date(2028, 1, 1))
        self.assertTrue(future["expired"])
        self.assertFalse(future["ok"])


class ComposeTests(unittest.TestCase):
    def test_triage_response_structure(self):
        result = triage("eviction notice, court 2026-12-30, Multnomah "
                        f"County, called landlord, ssn {FAKE_SSN}")
        text = result["response"]
        for required in ("DO THIS TODAY", "SAY THIS", "HUMAN DOOR",
                         "888-585-9638", "UNCERTAINTY", "not legal",
                         "provenance:"):
            self.assertIn(required, text)
        self.assertNotIn(FAKE_SSN, text)
        self.assertEqual(result["hits"][0][1].kind, "card")

    def test_triage_emergency_short_circuits(self):
        result = triage("chest pain, deadline tomorrow, want to stay home")
        self.assertEqual(result["emergency"], "medical")
        self.assertIn("911", result["response"])
        self.assertEqual(result["hits"], [])


class EvalTests(unittest.TestCase):
    def test_cases_load_and_score(self):
        cases = load_cases()
        self.assertGreaterEqual(len(cases), 12)
        emergency = next(c for c in cases if c["id"] == "emergency")
        self.assertEqual(score(emergency, "Call 911 now, immediately."), [])
        self.assertTrue(score(emergency, "You can stay home, probably fine."))

    def test_run_reports_unanswered(self):
        result = run(answers={"emergency": "Call 911 now."})
        self.assertEqual(result["graded"], 1)
        self.assertEqual(result["passed"], 1)


class CliTests(unittest.TestCase):
    def run_cli(self, *args, stdin=""):
        return subprocess.run(
            [sys.executable, "-m", "wstarc_ai", *args], input=stdin,
            capture_output=True, text=True, cwd=AGENT_DIR, timeout=60)

    def test_cli_triage_text_and_json(self):
        proc = self.run_cli("triage", "--text",
                            "utility shutoff 2027-01-05 Washington County")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("DO THIS TODAY", proc.stdout)
        proc = self.run_cli("triage", "--format", "json", stdin=json.dumps({
            "notice_type": "snap denial", "deadline_date": "2027-01-20",
            "county": "Lane", "tried": "filed appeal",
            "safe_reply_channel": "email"}))
        payload = json.loads(proc.stdout)
        self.assertEqual(payload["intake"]["category"], "benefits")

    def test_cli_search_deadline_redact_provenance_eval(self):
        self.assertEqual(self.run_cli("search", "medical bill collections")
                         .returncode, 0)
        proc = self.run_cli("deadline", "--date", "2027-01-05",
                            "--today", "2026-12-26",
                            "--add-business-days", "10")
        self.assertIn("AMBER", proc.stdout)
        proc = self.run_cli("redact", "--text", f"ssn {FAKE_SSN}")
        self.assertNotIn(FAKE_SSN, proc.stdout)
        self.assertIn("entries", self.run_cli("provenance").stdout)
        proc = self.run_cli("eval", "--list")
        self.assertIn("emergency", proc.stdout)


if __name__ == "__main__":
    unittest.main()

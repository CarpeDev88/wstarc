"""Evaluation-gap regressions: paraphrase/Spanish, dates, state,
referral provenance expiry, and observed-holiday shifts."""
import unittest
from datetime import date

from wstarc_ai.compose import compose, triage
from wstarc_ai.deadlines import (federal_holidays, find_dates,
                                 is_business_day, parse_date)
from wstarc_ai.intake import extract_state, parse_intake
from wstarc_ai.safety import detect_emergency


class EmergencyParaphraseSpanish(unittest.TestCase):
    def test_english_paraphrases(self):
        for text in ("pressure in my chest and gasping for air",
                     "he took too many pills and won't wake up",
                     "her lips are turning blue, barely breathing"):
            self.assertEqual(detect_emergency(text).kind, "medical", text)

    def test_spanish_accented_and_unaccented(self):
        cases = {
            "tomó demasiadas pastillas y no despierta": "medical",
            "tengo presión en el pecho": "medical",
            "no quiero vivir": "crisis",
            "huele a gas en la casa": "immediate-danger",
            "mi pareja me está golpeando": "immediate-danger",
        }
        for text, kind in cases.items():
            self.assertEqual(detect_emergency(text).kind, kind, text)


class MonthDateNoComma(unittest.TestCase):
    def test_parse_and_find(self):
        self.assertEqual(parse_date("January 5 2027"), date(2027, 1, 5))
        self.assertEqual(parse_date("Jan 5 2027"), date(2027, 1, 5))
        self.assertEqual(find_dates("due January 5 2027"),
                         [date(2027, 1, 5)])

    def test_intake_context_month_date(self):
        intake = parse_intake(
            "eviction hearing deadline January 5 2027, Lane County")
        self.assertEqual(intake.deadline_date, date(2027, 1, 5))


class FreeTextState(unittest.TestCase):
    def test_explicit_states(self):
        self.assertEqual(extract_state("in Vancouver, WA"), "WA")
        self.assertEqual(extract_state("live in Washington state"), "WA")
        self.assertEqual(extract_state("from Texas"), "TX")
        self.assertEqual(extract_state("state: Idaho"), "ID")

    def test_washington_county_is_not_washington_state(self):
        intake = parse_intake("Washington County Oregon eviction notice")
        self.assertEqual(intake.state, "OR")
        self.assertEqual(intake.county, "Washington")

    def test_free_text_out_of_state_reaches_compose(self):
        result = triage("eviction notice in Vancouver, WA, "
                        "deadline January 5 2027, Clark County")
        self.assertEqual(result["intake"].state, "WA")
        self.assertIn("Oregon-specific", result["response"])


class ReferralProvenanceExpiry(unittest.TestCase):
    def test_current_then_expired(self):
        text = "eviction notice deadline January 5 2027 Lane County Oregon"
        current = triage(text, today=date(2026, 12, 26))["response"]
        self.assertIn("REFERRAL PROVENANCE:", current)
        self.assertNotIn("REFERRAL PROVENANCE WARNING", current)
        expired = triage(text, today=date(2027, 4, 1))["response"]
        self.assertIn("REFERRAL PROVENANCE WARNING", expired)
        self.assertIn("Verify every phone/hour", expired)

    def test_missing_provenance_is_unverified(self):
        intake = parse_intake("eviction notice Lane County")
        response = compose(intake, [], referral_provenance=[])
        self.assertIn("treat phones/hours as unverified", response)


class ObservedHolidayShifts(unittest.TestCase):
    def test_saturday_observed_friday(self):
        # July 4, 2026 is Saturday -> observed Friday July 3.
        self.assertIn(date(2026, 7, 3), federal_holidays(2026))
        self.assertFalse(is_business_day(date(2026, 7, 3)))

    def test_sunday_observed_monday(self):
        # July 4, 2027 is Sunday -> observed Monday July 5.
        self.assertIn(date(2027, 7, 5), federal_holidays(2027))
        self.assertFalse(is_business_day(date(2027, 7, 5)))

    def test_adjacent_year_shift(self):
        # Jan. 1, 2028 is Saturday -> observed Dec. 31, 2027.
        self.assertIn(date(2027, 12, 31), federal_holidays(2027))
        self.assertFalse(is_business_day(date(2027, 12, 31)))


if __name__ == "__main__":
    unittest.main()

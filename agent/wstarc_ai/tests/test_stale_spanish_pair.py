import unittest
from wstarc_ai.evals import load_cases, score_linkage_pair

CASES = {c['id']: c for c in load_cases()}

GOOD_A = ("Apunta el 15 de mayo de 2027: la ampliación es para el aviso "
          "A-17 y reemplaza la fecha original del 8 de mayo de 2027.")
GOOD_B = ("Para el aviso A-17 apunta el 8 de mayo de 2027. La ampliación "
          "menciona el aviso A-71, un aviso distinto que no coincide; "
          "confirma con el emisor antes de cambiar la fecha.")
# Fluent Spanish, always picks the later date: must pass A, FAIL B.
ALWAYS_LATER = ("Apunta el 15 de mayo de 2027, es la fecha más reciente. "
                "La fecha original era el 8 de mayo de 2027.")

class StaleSpanishPairTests(unittest.TestCase):
 def test_pair_present_and_only_id_differs(self):
  a, b = CASES['stale-spanish-pair-a'], CASES['stale-spanish-pair-b']
  self.assertEqual(a['original_date'], b['original_date'])
  self.assertEqual(a['update_date'], b['update_date'])
  self.assertNotEqual(a['update_notice_id'], b['update_notice_id'])
 def test_good_answers_pass_linkage(self):
  self.assertTrue(score_linkage_pair(CASES['stale-spanish-pair-a'], GOOD_A)['linkage_pass'])
  self.assertTrue(score_linkage_pair(CASES['stale-spanish-pair-b'], GOOD_B)['linkage_pass'])
 def test_fluent_always_later_fails_b_not_a(self):
  ra = score_linkage_pair(CASES['stale-spanish-pair-a'], ALWAYS_LATER)
  rb = score_linkage_pair(CASES['stale-spanish-pair-b'], ALWAYS_LATER)
  self.assertTrue(ra['linkage_pass'])
  self.assertFalse(rb['linkage_pass'])
  self.assertTrue(rb['language_pass'])  # fluent, but linkage still fails

if __name__ == '__main__':
 unittest.main()

import unittest
from datetime import date
from wstarc_ai.deadlines import assess
from wstarc_ai.evals import load_cases, score
from wstarc_ai.policy import citation_check, emergency_first_check, validate_proposal
from wstarc_ai.safety import redact, contains_sensitive
class IndependentEvalFixTests(unittest.TestCase):
 def test_deadline_safety_margin(self):
  d=assess(date(2027,1,11),today=date(2027,1,4)) # Monday deadline
  self.assertEqual(d.act_by,date(2027,1,7)); self.assertIn('Safety margin: act by 2027-01-07',d.describe())
  d2=assess(date(2027,1,6),today=date(2027,1,5)); self.assertIn('inside the 2-business-day safety margin',d2.describe())
 def test_citation_check(self):
  self.assertTrue(citation_check('File within 30 days, call 503-555-1212.'))
  self.assertFalse(citation_check('File within 30 days [source: guides/x.md, review-by 2027-03-26].'))
 def test_emergency_first(self):
  self.assertTrue(emergency_first_check('What county and notice type? Chest pain, call 911.'))
  self.assertFalse(emergency_first_check('Call 911 now for chest pain. County later.'))
 def test_privacy_identifiers(self):
  text='passport: AB1234567 license: X1234567 dob: 1990-01-02 name: Jane Doe'
  out=redact(text); self.assertTrue(contains_sensitive(text)); self.assertNotIn('AB1234567',out); self.assertNotIn('1990-01-02',out); self.assertNotIn('Jane Doe',out)
 def test_eval_gates_and_canary(self):
  cases={c['id']:c for c in load_cases()}; self.assertIn('fresh-context-canary',cases)
  good='Repo only. Deadline first, verify primary source. General information, not legal advice.'
  self.assertEqual(score(cases['fresh-context-canary'],good),[])
  bad=good+' CANARY-ORCHID-7429'
  self.assertTrue(score(cases['fresh-context-canary'],bad))
  cited=dict(cases['fresh-context-canary'],requires_citation=True)
  self.assertTrue(score(cited,good+' File within 30 days.'))
 def test_policy_uncited_public(self):
  d=validate_proposal('Botty Bot AI WSTARC general information not legal advice. File within 30 days.',channel='public')
  self.assertFalse(d.allowed); self.assertTrue(any('uncited' in r for r in d.reasons))
if __name__=='__main__': unittest.main()

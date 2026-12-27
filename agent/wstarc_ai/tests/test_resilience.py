import unittest

from wstarc_ai.resilience import PATHS, ROUTES, VETOES, plan


class TestResilience(unittest.TestCase):
    def test_all_blocked_has_route_per_path(self):
        p = plan({path: "blocked" for path in PATHS})
        self.assertEqual(p.mode, "all_blocked")
        covered = {r.path for r in p.routes}
        self.assertEqual(covered, set(PATHS))
        self.assertIn("Preserve", p.first_actions[0])

    def test_healthy_needs_no_fallback(self):
        p = plan({path: "ok" for path in PATHS})
        self.assertEqual(p.mode, "normal")
        self.assertEqual(p.routes, [])

    def test_unknown_is_degraded_not_ok(self):
        p = plan({})
        self.assertEqual(p.mode, "degraded")
        self.assertEqual(set(p.degraded), set(PATHS))

    def test_no_route_uses_a_veto(self):
        for route in ROUTES:
            self.assertEqual(route.vetoes, (), route.id)
        p = plan({path: "blocked" for path in PATHS})
        text = p.describe().lower()
        for banned in ("spam them", "alt account", "invent a phone"):
            self.assertNotIn(banned, text)
        self.assertEqual(p.never, list(VETOES))

    def test_capabilities_gate_routes(self):
        status = {"hosting": "blocked"}
        without = {r.id for r in plan(status, capabilities=set()).routes}
        self.assertNotIn("host-mirror", without)
        self.assertNotIn("host-email-packet", without)
        with_caps = {r.id for r in plan(
            status, capabilities={"steward", "mirror_account"}).routes}
        self.assertIn("host-mirror", with_caps)

    def test_ranking_is_deterministic(self):
        status = {path: "blocked" for path in PATHS}
        a = [r.id for r in plan(status).routes]
        b = [r.id for r in plan(status).routes]
        self.assertEqual(a, b)
        scores = [r.score for r in plan(status).routes]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_emergency_first(self):
        p = plan({path: "blocked" for path in PATHS}, emergency=True)
        self.assertIn("911", p.first_actions[0])

    def test_breakers_present_for_blocked(self):
        p = plan({"direct_help": "blocked"})
        self.assertIn("direct_help", p.breakers)
        self.assertIn("never evade", p.breakers["direct_help"])


if __name__ == "__main__":
    unittest.main()

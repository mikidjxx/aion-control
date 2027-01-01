import unittest
from brain_router_25d import BrainLedger, PREFERENCE, route, status

ENV = {"GROQ_API_KEY": "x", "AION_GROQ_FREE_VERIFIED": "true",
       "OPENROUTER_API_KEY": "y", "AION_OPENROUTER_FREE_VERIFIED": "true"}


class BrainRouterTest(unittest.TestCase):
    def test_tasks_route_with_zero_spend_guard(self):
        for task in PREFERENCE:
            r = route(task, ENV)
            self.assertIn(r["provider"], ("groq", "openrouter", "internal"))
            if r["provider"] == "openrouter":
                self.assertIn("max_price=0", r["zero_spend_guard"])
                self.assertTrue(r["model"].endswith("free"))

    def test_missing_keys_fall_back_internal(self):
        for task in PREFERENCE:
            self.assertEqual(route(task, {})["provider"], "internal")

    def test_quota_ledger_caps_below_provider_limits(self):
        led = BrainLedger()
        led.used = {"groq": 90, "openrouter": 47}
        self.assertEqual(route("storyboard", ENV, led)["provider"], "internal")

    def test_status_never_exposes_keys(self):
        s = str(status(ENV))
        self.assertNotIn("'x'", s)
        self.assertFalse(status(ENV)["groq"]["card_required"])
        self.assertFalse(status(ENV)["openrouter"]["card_required"])


if __name__ == "__main__":
    unittest.main()

import unittest
import free_cpu_router_25d as cpu

class TestFreeCpu(unittest.TestCase):
    def test_batch3(self):
        self.assertEqual(len(cpu.totals()["batch3"]), 3)
    def test_encode_fallback_internal_until_kaggle_unlock(self):
        r = cpu.route("encode")
        self.assertEqual(r["provider"], "interno-vm")
        self.assertEqual(r["skipped"][0]["provider"], "kaggle-cpu")
    def test_github_only_ci_guard(self):
        r = cpu.route("qa")
        self.assertEqual(r["provider"], "github-actions")
        self.assertIn("solo CI", r["guard"])
        self.assertIn("vietato", cpu.CPU_PROVIDERS["github-actions"]["commercial"])
    def test_cloudflare_not_encode(self):
        self.assertNotIn("cloudflare-workers", cpu.CHAINS["encode"])
        self.assertEqual(cpu.route("orchestrazione")["provider"], "cloudflare-workers")
    def test_oracle_card_honest(self):
        self.assertTrue(cpu.CPU_PROVIDERS["oracle-arm"]["card"])
        self.assertIn("2 OCPU", cpu.CPU_PROVIDERS["oracle-arm"]["cpu"])
    def test_exclusions(self):
        self.assertEqual(cpu.CPU_PROVIDERS["deno-vercel"]["status"], "esclusi")
        self.assertEqual(cpu.CPU_PROVIDERS["hf-spaces-cpu"]["status"], "bloccato-creazione-pro")

if __name__ == "__main__":
    unittest.main()

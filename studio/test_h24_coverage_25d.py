import unittest
from datetime import datetime
from zoneinfo import ZoneInfo
from h24_coverage_25d import coverage, watchdog, simulate_day, next_reset, pacing_cap

ROME = ZoneInfo("Europe/Rome")
NOON = datetime(2027, 1, 2, 12, 0, tzinfo=ROME)


class H24(unittest.TestCase):
    def test_all_capabilities_covered_empty(self):
        cov = coverage(NOON, {})
        self.assertEqual({c.capacita for c in cov},
                         {"cervello", "immagini", "video", "audio", "cpu", "gpu"})
        self.assertTrue(all(c.nodo_attivo for c in cov))

    def test_quota_exhausted_falls_back_local_never_uncovered(self):
        used = {n: 10**9 for n in
                ["gemini-famiglia", "groq", "clod", "vaaya", "openrouter",
                 "clod-immagini", "hf-zerogpu-zimage", "hf-zerogpu-qwen",
                 "hf-zerogpu-ltx-hero", "hf-zerogpu-wan", "flow-manuale",
                 "vaaya-tts-en", "groq-whisper-tts", "hf-zerogpu"]}
        cov = coverage(NOON, used)
        self.assertTrue(all(c.nodo_attivo for c in cov))
        self.assertTrue(all(c.degradato for c in cov if c.capacita != "cpu"))

    def test_pacing_reserves_quota(self):
        early = datetime(2027, 1, 2, 2, 0, tzinfo=ROME)
        self.assertLess(pacing_cap(100, early), 15)
        self.assertEqual(pacing_cap(100, datetime(2027, 1, 2, 23, tzinfo=ROME)), 100)

    def test_resets_staggered_timezones(self):
        # Vaaya (IST) resetta la sera Roma, Gemini (Pacifico) la mattina Roma:
        # i reset scaglionati sono cio' che rende H24 possibile.
        vaaya = next_reset("vaaya", NOON)
        gemini = next_reset("gemini-famiglia", NOON)
        self.assertEqual(vaaya.hour, 19)
        self.assertIn(gemini.hour, (8, 9))

    def test_watchdog_flow_peak_and_runner_off(self):
        w = watchdog(datetime(2027, 1, 2, 16, tzinfo=ROME), {}, runner_online=False)
        self.assertTrue(w["h24_coperto"])
        self.assertTrue(any("Flow" in a for a in w["azioni"]))
        self.assertTrue(any("runner spento" in a for a in w["azioni"]))

    def test_simulate_day_24_of_24(self):
        sim = simulate_day({"cervello": 40, "immagini": 1, "video": 30,
                            "audio": 200, "cpu": 0, "gpu": 20})
        self.assertTrue(all(v == 24 for v in sim["ore_coperte"].values()))


if __name__ == "__main__":
    unittest.main()

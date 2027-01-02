import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
from ram_optimizer_25d import (ByteLRU, NEW_NODES, node_guard, plan_parallelism,
                               rss_guard, sequential_segment_commands)


class TestRamOptimizer(unittest.TestCase):
    def test_minterpolate_always_sequential(self):
        p = plan_parallelism("minterpolate-720x1280", total_mib=65536, available_mib=60000)
        self.assertEqual(p["max_parallel"], 1)
        self.assertTrue(p["sequential"])

    def test_low_ram_blocks_heavy(self):
        p = plan_parallelism("blender-cycles-cpu", total_mib=7800, available_mib=544)
        self.assertLessEqual(p["max_parallel"], 1)

    def test_sequential_commands_one_minterpolate_each(self):
        cmds = sequential_segment_commands(["a.mp4", "b.mp4", "c.mp4"], "/tmp/x")
        self.assertEqual(len(cmds), 3)
        for c in cmds:
            joined = " ".join(c)
            self.assertEqual(joined.count("minterpolate"), 1)
            self.assertIn("-filter_threads", c)

    def test_byte_lru_evicts_by_bytes(self):
        cache = ByteLRU(100)
        self.assertTrue(cache.put("a", b"x" * 60))
        self.assertTrue(cache.put("b", b"y" * 60))
        self.assertIsNone(cache.get("a"))
        self.assertLessEqual(cache.size_bytes, 100)
        self.assertFalse(cache.put("big", b"z" * 101))

    def test_rss_guard(self):
        self.assertTrue(rss_guard(500, 1000)["ok"])
        self.assertFalse(rss_guard(1500, 1000)["ok"])

    def test_akash_quarantine_and_no_spend(self):
        self.assertFalse(node_guard("akash-trial")["ok"])
        self.assertFalse(node_guard("render-network-blender", spend=1)["ok"])
        self.assertFalse(node_guard("onnxruntime-cpu", card=True)["ok"])
        self.assertTrue(node_guard("onnxruntime-cpu")["ok"])

    def test_nodes_have_guard_and_license(self):
        for n in NEW_NODES:
            self.assertTrue(n["guard_it"] and n["license"] and n["cost"] == 0)


if __name__ == "__main__":
    unittest.main()

#!/usr/bin/env python3
"""Test leggeri per power_rack_25d: nessun render pesante, nessuna rete."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from power_rack_25d import (  # noqa: E402
    FrameCache, Profiler, RenderFarmQueue, adapt_profile, best_encoder,
    detect_hardware_encode, detect_software_gl, detect_system, get_profile,
    hash_key, parallel_map, plan_incremental, recommend_workers,
    simd_info, supersampling_factor, tile_plan, PROFILES,
)


class TestSystemAndWorkers(unittest.TestCase):
    def test_detect_system_shape(self):
        info = detect_system()
        self.assertGreaterEqual(info.cpu_count, 1)
        self.assertGreater(info.ram_total_mb, 0)
        self.assertIsInstance(info.has_gpu_device, bool)

    def test_workers_bounded_by_ram_and_cpu(self):
        # RAM libera minuscola -> 1 worker anche con tanti core
        self.assertEqual(recommend_workers(cpu_count=16, ram_available_mb=700,
                                           ram_per_worker_mb=350), 1)
        # RAM abbondante -> tetto = core
        self.assertEqual(recommend_workers(cpu_count=4, ram_available_mb=64000,
                                           ram_per_worker_mb=350), 4)
        # cap esplicito rispettato, mai sotto 1
        self.assertEqual(recommend_workers(cpu_count=8, ram_available_mb=64000, cap=2), 2)
        self.assertGreaterEqual(recommend_workers(cpu_count=1, ram_available_mb=0), 1)
        # thread a RAM condivisa: più worker a parità di RAM libera
        self.assertGreater(
            recommend_workers(cpu_count=4, ram_available_mb=1400,
                              ram_per_worker_mb=350, shared_memory=True),
            recommend_workers(cpu_count=4, ram_available_mb=1400,
                              ram_per_worker_mb=350))

    def test_simd_info_dict(self):
        info = simd_info()
        self.assertIsInstance(info["simd_flags"], list)
        self.assertIn("numpy_available", info)


class TestTiles(unittest.TestCase):
    def test_tiles_cover_frame_exactly(self):
        tiles = tile_plan(1080, 1920, tile_size=256)
        self.assertEqual(sum(t.w * t.h for t in tiles), 1080 * 1920)
        self.assertEqual([t.index for t in tiles], list(range(len(tiles))))
        for t in tiles:
            self.assertGreater(t.w, 0)
            self.assertGreater(t.h, 0)

    def test_forced_grid_and_invalid(self):
        self.assertEqual(len(tile_plan(640, 360, cols=4, rows=2)), 8)
        with self.assertRaises(ValueError):
            tile_plan(0, 100)


class TestCache(unittest.TestCase):
    def test_hash_key_stable_and_sensitive(self):
        self.assertEqual(hash_key("scena", {"a": 1, "b": 2}),
                         hash_key("scena", {"b": 2, "a": 1}))
        self.assertNotEqual(hash_key("scena", 1), hash_key("scena", 2))

    def test_get_or_compute_and_lru_eviction(self):
        cache = FrameCache(max_ram_mb=1)
        calls = []
        data, hit = cache.get_or_compute("k1", lambda: calls.append(1) or b"x" * 100)
        self.assertFalse(hit)
        data2, hit2 = cache.get_or_compute("k1", lambda: calls.append(1) or b"y")
        self.assertTrue(hit2)
        self.assertEqual(data, data2)
        self.assertEqual(len(calls), 1)
        # riempi oltre 1 MB: la voce più vecchia deve uscire
        for i in range(6):
            cache.put(f"big{i}", b"z" * (300 * 1024))
        self.assertLessEqual(cache.stats()["ram_mb"], 1.0)
        self.assertGreater(cache.stats()["hit_rate"], 0)

    def test_disk_cache_survives_new_instance(self):
        with tempfile.TemporaryDirectory() as tmp:
            FrameCache(disk_dir=tmp).put("frame-1", b"pixels")
            fresh = FrameCache(disk_dir=tmp)
            self.assertEqual(fresh.get("frame-1"), b"pixels")
            self.assertEqual(fresh.stats()["disk_hits"], 1)
            self.assertIsNone(fresh.get("mai-visto"))


class TestIncrementalAndSsaa(unittest.TestCase):
    def test_plan_incremental(self):
        plan = plan_incremental(["a", "b", "c", "d"], ["a", "B", "c", "d"])
        self.assertEqual(plan["dirty"], [1])
        self.assertEqual(plan["reuse_ratio"], 0.75)
        # griglia cambiata -> tutto dirty, mai riuso rischioso
        self.assertEqual(plan_incremental(["a"], ["a", "b"])["dirty_ratio"], 1.0)

    def test_supersampling_policy(self):
        premium = get_profile("premium")
        self.assertEqual(supersampling_factor(premium, region="hero"), 2)
        self.assertEqual(supersampling_factor(premium, region="background"), 1)
        self.assertEqual(supersampling_factor(premium, region="hero",
                                              motion_px_per_frame=40), 1)
        self.assertEqual(supersampling_factor(get_profile("bozza"), region="hero"), 1)


class TestDetection(unittest.TestCase):
    def test_software_gl_returns_dict(self):
        det = detect_software_gl()
        for key in ("mesa_llvmpipe_driver", "swiftshader", "libegl",
                    "physical_gpu_device", "note"):
            self.assertIn(key, det)

    def test_hardware_encode_returns_dict_with_fallback_logic(self):
        det = detect_hardware_encode()  # probe=False: nessun encode nei test
        self.assertIn("hardware_candidates", det)
        self.assertIn("usable_hardware_encoders", det)
        for cand in det["hardware_candidates"]:
            self.assertTrue(cand["listed_in_ffmpeg"])
            self.assertIsNone(cand["probe_ok"])
            # utilizzabile solo se il device esiste davvero
            if cand["encoder"] in det["usable_hardware_encoders"]:
                self.assertTrue(cand["device_present"])
        enc = best_encoder(get_profile("standard"), detection=det)
        self.assertIn("-c:v", enc["ffmpeg_args"])
        self.assertEqual(enc["hardware"], bool(det["usable_hardware_encoders"]) and enc["hardware"])


class TestProfiles(unittest.TestCase):
    def test_all_profiles_present_and_sane(self):
        self.assertEqual(set(PROFILES), {"bozza", "standard", "premium", "fluido60"})
        self.assertEqual(PROFILES["fluido60"].fps, 60)
        self.assertEqual(PROFILES["premium"].ssaa, 2)
        with self.assertRaises(ValueError):
            get_profile("inesistente")

    def test_adapt_profile(self):
        self.assertEqual(adapt_profile("premium", measured_fps=5), "standard")
        self.assertEqual(adapt_profile("fluido60", measured_fps=20), "standard")
        self.assertEqual(adapt_profile("bozza", measured_fps=100), "standard")
        self.assertEqual(adapt_profile("standard", measured_fps=30), "standard")
        self.assertEqual(adapt_profile("bozza", measured_fps=1), "bozza")  # pavimento


class TestProfiler(unittest.TestCase):
    def test_bottleneck_is_slowest_stage(self):
        prof = Profiler()
        prof.record("encode", 0.2)
        prof.record("tile_render", 0.8)
        with prof.stage("cache_lookup"):
            pass
        report = prof.bottleneck_report()
        self.assertEqual(report["bottleneck"], "tile_render")
        self.assertAlmostEqual(sum(s["share_pct"] for s in report["stages"]), 100.0, delta=1.0)


class TestRenderFarmQueue(unittest.TestCase):
    def test_claim_complete_fail_and_resume_after_crash(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp) / "queue.jsonl"
            q = RenderFarmQueue(state, max_attempts=2)
            q.add_range(total_frames=180, segment_frames=60)
            self.assertEqual(q.stats()["segments"], 3)
            # idempotenza: riaggiungere non duplica
            q.add_segment("seg-0000", 0, 60)
            self.assertEqual(q.stats()["segments"], 3)

            first = q.claim("worker-a")
            second = q.claim("worker-b")
            self.assertNotEqual(first.segment_id, second.segment_id)
            q.complete(first.segment_id, "seg0.mp4", checksum="abc")
            q.fail(second.segment_id, "boom")  # tentativo 1 -> torna pending
            self.assertEqual(q.get(second.segment_id).status, "pending")

            # "crash": nuova istanza sullo stesso file, un claimed orfano
            orphan = q.claim("worker-morto")
            q2 = RenderFarmQueue(state, max_attempts=2)
            self.assertEqual(q2.stats()["done"], 1)       # il done sopravvive
            self.assertEqual(q2.resume(), 1)              # l'orfano torna in coda
            reclaimed = q2.claim("worker-c")
            self.assertEqual(reclaimed.segment_id, orphan.segment_id)

            # esauriti i tentativi -> failed definitivo
            q2.fail(reclaimed.segment_id, "boom2")
            self.assertEqual(q2.get(reclaimed.segment_id).status, "failed")
            stats = q2.stats()
            self.assertEqual(stats["frames_done"], 60)
            self.assertEqual(stats["frames_total"], 180)
            # lo stato è davvero JSONL leggibile
            for line in state.read_text().splitlines():
                json.loads(line)

    def test_resume_respects_stale_threshold(self):
        with tempfile.TemporaryDirectory() as tmp:
            q = RenderFarmQueue(Path(tmp) / "q.jsonl")
            q.add_segment("s1", 0, 30)
            q.claim("vivo")
            self.assertEqual(q.resume(stale_after_s=3600), 0)  # appena claimed: intatto
            self.assertEqual(q.resume(stale_after_s=0), 1)


class TestParallelMap(unittest.TestCase):
    def test_order_preserved_and_serial_fallback(self):
        self.assertEqual(parallel_map(lambda x: x * x, range(10), workers=4),
                         [x * x for x in range(10)])
        self.assertEqual(parallel_map(lambda x: x + 1, [1], workers=4), [2])


if __name__ == "__main__":
    unittest.main(verbosity=2)

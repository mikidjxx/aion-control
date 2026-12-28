import contextlib
import io
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "studio"))
from motion_runtime import GIB, arguments, check_cuda, select_scenes
from audio_timing import fit_pauses


class MotionRuntimeTests(unittest.TestCase):
    def reject(self, args):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            arguments(args)

    def test_cpu_default(self):
        args = arguments(["weights", "job"])
        self.assertEqual(args.device, "cpu")
        self.assertIsNone(args.max_scenes)
        self.assertEqual(check_cuda(None, "cpu"), {"device": "cpu"})

    def test_gpu_requires_confirmation_and_defaults_to_one(self):
        self.reject(["weights", "job", "--device", "cuda"])
        args = arguments(["weights", "job", "--device", "cuda", "--confirm-free-gpu"])
        self.assertEqual(args.max_scenes, 1)

    def test_scene_args_and_limits(self):
        args = arguments(["weights", "job", "--device", "cuda", "s02", "--confirm-free-gpu", "--max-scenes", "2"])
        self.assertEqual(args.scenes, ["s02"])
        self.assertEqual(args.max_scenes, 2)
        self.reject(["weights", "job", "../escape"])
        self.reject(["weights", "job", "--max-scenes", "0"])

    def test_gpu_admission_fail_closed(self):
        def fake(available, bf16, free):
            return SimpleNamespace(cuda=SimpleNamespace(is_available=lambda: available,
                is_bf16_supported=lambda: bf16, mem_get_info=lambda: (free * GIB, 24 * GIB)))
        for inputs in [(False, True, 24), (True, False, 24), (True, True, 19)]:
            with self.assertRaises(RuntimeError):
                check_cuda(fake(*inputs), "cuda")
        self.assertEqual(check_cuda(fake(True, True, 22), "cuda")["free_gib"], 22)

    def test_checkpoint_and_limit(self):
        rows = [{"name": "s01", "motion": "run"}, {"name": "s02", "motion": "jump"},
                {"name": "s03", "motion": "turn"}, {"name": "s04"}]
        exists = lambda name: name == "s01"
        self.assertEqual([x["name"] for x in select_scenes(rows, set(), exists, 1)], ["s02"])
        self.assertEqual([x["name"] for x in select_scenes(rows, {"s01"}, exists, only_selected=True)], ["s01"])
        self.assertEqual([x["name"] for x in select_scenes(rows, {"s01"}, exists)], ["s01", "s02", "s03"])
        self.assertEqual([x["name"] for x in select_scenes(rows, set(), exists)], ["s02", "s03"])
        with self.assertRaises(ValueError):
            select_scenes([{"name": "../x", "motion": "x"}], set(), exists)

class AudioTimingTests(unittest.TestCase):
    def test_short_timing_is_distributed_within_natural_bounds(self):
        pauses = [0.2] * 23 + [1.6] * 7
        silent = [False] * 23 + [True] * 7
        fitted = fit_pauses(33, pauses, silent)
        self.assertAlmostEqual(33 + 2.8 + sum(fitted), 62.5, places=5)
        self.assertTrue(all(0.2 <= p <= 1.25 for p in fitted[:23]))
        self.assertTrue(all(1.6 <= p <= 4.0 for p in fitted[23:]))

    def test_valid_timing_is_unchanged(self):
        pauses = [0.3] * 20 + [2.0] * 8
        self.assertEqual(fit_pauses(44, pauses, [False] * 20 + [True] * 8), pauses)

    def test_impossible_timing_and_invalid_values_fail_before_encoding(self):
        for spoken, pauses in [(1, [0.1]), (121, [0.1]), (float("nan"), [0.1])]:
            with self.assertRaises(ValueError):
                fit_pauses(spoken, pauses, [False])

    def test_long_timing_is_rebalanced_without_cutting_speech(self):
        fitted = fit_pauses(105, [1.0] * 20, [False] * 20)
        self.assertAlmostEqual(105 + 2.8 + sum(fitted), 115, places=5)
        self.assertTrue(all(p >= 0.05 for p in fitted))

if __name__ == "__main__":
    unittest.main()

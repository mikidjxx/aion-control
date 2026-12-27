import contextlib
import io
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "studio"))
from motion_runtime import GIB, arguments, check_cuda, select_scenes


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

if __name__ == "__main__":
    unittest.main()

"""Test motore FILM v3: piano, rig, frame, audio, hook AI, integrazione."""
import json
import sys
import tempfile
import unittest
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import film_25d as film
import autonomous_25d as engine


class FilmPlanTest(unittest.TestCase):
    def test_plan_acts_shots_dialogue(self):
        plan = film.film_plan({"duration": 60})
        self.assertEqual(plan["acts"],
                         ["setup", "escalation", "climax", "payoff", "cliffhanger"])
        self.assertGreaterEqual(len(plan["shots"]), 18)
        self.assertAlmostEqual(plan["shots"][-1]["until"], 60, delta=0.05)
        kinds = {s["kind"] for s in plan["shots"]}
        self.assertTrue({"title", "establishing", "tracking", "closeup", "wide",
                         "insert", "outro"} <= kinds)
        dialogue = [d for s in plan["shots"] for d in s["dialogue"]]
        self.assertGreaterEqual(len(dialogue), 10)
        fx = {f[1] for s in plan["shots"] for f in s["fx"]}
        self.assertTrue({"impact", "beam", "projectile", "debris", "confetti",
                         "lightning", "shadow_eyes"} <= fx)
        lights = {s["light"] for s in plan["shots"]}
        self.assertTrue({"giorno", "tramonto", "tempesta", "alba", "notte"} <= lights)

    def test_plan_scales_duration(self):
        for dur in (30, 45, 90):
            plan = film.film_plan({"duration": dur})
            self.assertAlmostEqual(plan["shots"][-1]["until"], dur, delta=0.05)

    def test_validate_clamps(self):
        p = film.validate_film({"duration": 999, "episode": 0, "fps": 99})
        self.assertEqual(p["duration"], 120)
        self.assertEqual(p["episode"], 1)
        self.assertEqual(p["fps"], 30)

    def test_direct_film_brief(self):
        out = film.direct_film("epico: Il Ritorno del Drago 4")
        self.assertEqual(out["params"]["duration"], 84)
        self.assertEqual(out["params"]["episode"], 4)
        self.assertIn("Drago", out["params"]["title"])
        self.assertGreaterEqual(len(out["shot_list"]), 18)


class RigTest(unittest.TestCase):
    def test_skeleton_joints_move_with_pose(self):
        idle = film.skeleton("ugo", film.POSES["idle"], 1)
        punch = film.skeleton("ugo", film.POSES["pugno"], 1)
        self.assertGreater(punch["handF"][0], idle["handF"][0] + 60)
        for cid in film.CAST:
            J = film.skeleton(cid, film.POSES["pronto"], 1)
            for joint in ("hip", "neck", "head", "handF", "footF", "kneeB", "elB"):
                self.assertIn(joint, J)

    def test_pose_interpolation(self):
        mid = film.pose_at("idle", "vittoria", 0.5)
        self.assertGreater(mid["shF"], film.POSES["idle"]["shF"])
        self.assertLess(mid["shF"], film.POSES["vittoria"]["shF"] + 30)

    def test_track_state_and_remap(self):
        plan = film.film_plan({"duration": 60})
        shot = plan["shots"][7]
        st = film._track_state(shot["actors"]["ugo"], 0.5)
        self.assertIn(st["expr"], film.EXPRESSIONS)
        freeze_shot = plan["shots"][14]
        a, b = freeze_shot["freeze"]
        self.assertEqual(film._remap_k(freeze_shot, (a + b) / 2), a)
        slow = plan["shots"][13]
        self.assertLess(film._remap_k(slow, 0.8), 0.8)


class RenderTest(unittest.TestCase):
    def test_frames_all_shots_not_blank(self):
        font = film._font_fn()
        p = film.validate_film({"duration": 60, "width": 360, "height": 640})
        p["_plan"] = film.film_plan(p)
        for shot in p["_plan"]["shots"]:
            img = film.frame_film(p, (shot["at"] + shot["until"]) / 2, font)
            self.assertEqual(img.size, (360, 640))
            px = list(img.resize((36, 64)).getdata())
            mean = sum(sum(c) for c in px) / (len(px) * 3)
            self.assertGreater(mean, 25, f"shot {shot['index']} troppo scuro")
            self.assertLess(mean, 245, f"shot {shot['index']} bianco")

    def test_frame_deterministic(self):
        font = film._font_fn()
        p = film.validate_film({"duration": 60, "width": 360, "height": 640})
        a = film.frame_film(p, 22.0, font).tobytes()
        b = film.frame_film(p, 22.0, font).tobytes()
        self.assertEqual(a, b)

    def test_audio_loudness_and_length(self):
        with tempfile.TemporaryDirectory() as tmp:
            wav = Path(tmp) / "a.wav"
            loud = film.film_audio_wav(wav, {"duration": 12})
            self.assertGreater(loud["rms_db"], -22)
            self.assertLessEqual(loud["peak"], 0.97)
            with wave.open(str(wav)) as w:
                self.assertEqual(w.getnchannels(), 2)
                self.assertAlmostEqual(w.getnframes() / w.getframerate(), 12, delta=0.1)

    def test_qa_report(self):
        report = film.qa_film({"duration": 30})
        self.assertTrue(report["ok"], report["black_shots"])
        self.assertGreaterEqual(report["dialogue_lines"], 8)


class HybridTest(unittest.TestCase):
    def test_export_shot_list(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = film.export_shot_list({"duration": 30, "width": 360, "height": 640}, tmp)
            self.assertGreaterEqual(len(data["shots"]), 18)
            first = data["shots"][0]
            self.assertIn("prompt", first)
            self.assertTrue((Path(tmp) / first["reference_frame"]).exists())
            saved = json.loads((Path(tmp) / "shotlist.json").read_text())
            self.assertEqual(saved["shots"][0]["file"], "shot-00.mp4")

    def test_metadata(self):
        meta = film.metadata_film({"duration": 60}, "film.mp4")
        self.assertIn("#aionfilm", meta["hashtags"])
        self.assertEqual(len(meta["cast"]), 6)


class IntegrationTest(unittest.TestCase):
    def test_engine_film_mode(self):
        p = engine.validate({"mode": "film", "duration": 75})
        self.assertEqual(p["mode"], "film")
        self.assertEqual(p["duration"], 75)
        spec = engine.scene_spec({"mode": "film", "duration": 60})
        self.assertEqual(spec["mode"], "film")
        self.assertGreaterEqual(len(spec["scenes"]), 18)
        info = engine.info()
        self.assertIn("film", info["modes"])
        self.assertIn("film", info)

    def test_existing_modes_intact(self):
        for mode, extra in (("presentazione", {}), ("arena", {}),
                            ("cartone", {"story_template": "caccia"}),
                            ("gara", {})):
            spec = engine.scene_spec({"mode": mode, "duration": 12, **extra})
            self.assertTrue(spec["scenes"])


if __name__ == "__main__":
    unittest.main()

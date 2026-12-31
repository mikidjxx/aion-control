"""Test Director System: le 7 regole di regia sono enforced, non consigli."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import director_system_25d as director
import autonomous_25d as engine


def _plan(duration=40):
    return director.plan_episode(
        "Scontro epico e spettacolare: La Sfida delle Tre Stelle",
        duration=duration)


class PhysicsNotAdjectivesTest(unittest.TestCase):
    def test_linter_flags_and_rewrites(self):
        out = director.lint_brief(
            "Un duello epico, bellissimo e incredibile nell'arena!")
        self.assertFalse(out["ok"])
        self.assertEqual(set(out["banned"]),
                         {"epic", "bellissim", "incredibil"})
        self.assertEqual(director.find_banned(out["rewritten"]), [])
        for word in ("sabbia", "attrito", "polvere", "peso"):
            self.assertIn(word, out["rewritten"])

    def test_physics_context_water_and_fire(self):
        self.assertIn("acqua", director.rewrite_physics(
            "Salto spettacolare nella pozzanghera"))
        self.assertIn("braci", director.rewrite_physics(
            "Fiamma epica del vulcano"))

    def test_generated_prompts_have_no_banned_adjectives(self):
        for clip in _plan()["clips"]:
            self.assertEqual(director.find_banned(clip["prompt"]), [])
            self.assertIn("nessun testo", clip["prompt"])


class PlannerEnforcementTest(unittest.TestCase):
    def test_clips_short_one_action_max_two_protagonists(self):
        plan = _plan(40)
        self.assertEqual(len(plan["clips"]), 6)
        for clip in plan["clips"]:
            self.assertGreaterEqual(clip["duration"], 5)
            self.assertLessEqual(clip["duration"], 10)
            self.assertEqual(len(director.action_verbs_in(clip["action"])), 1)
            self.assertLessEqual(len(clip["protagonists"]), 2)
            self.assertTrue(clip["background"])
        self.assertAlmostEqual(plan["duration"], 40, delta=0.01)

    def test_split_duration_rule(self):
        for total in (10, 20, 30, 40, 45, 60):
            durations = director.split_duration(total)
            self.assertAlmostEqual(sum(durations), total, delta=0.01)
            self.assertTrue(all(5 <= d <= 10 for d in durations), durations)

    def test_multi_action_is_split(self):
        self.assertEqual(
            director.split_actions("Ugo corre e salta poi Goro ruggisce"),
            ["Ugo corre", "Ugo salta", "Goro ruggisce"])
        plan = director.plan_episode(
            "test", duration=20,
            actions=["Ugo corre verso Goro e salta sopra la sabbia"])
        self.assertGreaterEqual(len(plan["clips"]), 2)
        for clip in plan["clips"]:
            self.assertEqual(len(director.action_verbs_in(clip["action"])), 1)

    def test_third_protagonist_demoted_to_background(self):
        plan = director.plan_episode(
            "test", duration=10,
            actions=[{"action": "Ugo corre verso Goro e Luna",
                      "protagonists": ["ugo", "goro"]}])
        clip = plan["clips"][0]
        self.assertEqual(clip["protagonists"], ["ugo", "goro"])
        self.assertIn("luna", clip["background"])

    def test_validator_rejects_each_violation(self):
        base = _plan()["clips"][0]
        cases = []
        clip = copy.deepcopy(base); clip["duration"] = 14
        cases.append(("durata", clip))
        clip = copy.deepcopy(base); clip["action"] = "Ugo corre e salta"
        cases.append(("verbi", clip))
        clip = copy.deepcopy(base)
        clip["protagonists"] = ["ugo", "goro", "luna"]
        cases.append(("protagonisti", clip))
        clip = copy.deepcopy(base)
        clip["camera_moves"] = ["tracking_laterale", "push_in_lento"]
        cases.append(("movimenti camera", clip))
        clip = copy.deepcopy(base); clip["beats"] = clip["beats"][:2]
        cases.append(("beat", clip))
        clip = copy.deepcopy(base)
        del clip["constraints"]["nessun_testo_in_scena"]
        cases.append(("vincoli mancanti", clip))
        clip = copy.deepcopy(base); clip["physics"]["friction"] = ""
        cases.append(("fisica incompleta", clip))
        clip = copy.deepcopy(base); clip["prompt"] += " duello epico"
        cases.append(("aggettivi vuoti", clip))
        clip = copy.deepcopy(base); clip["assets"]["keyframe_end"] = ""
        cases.append(("asset mancante", clip))
        for label, clip in cases:
            errors = director.validate_clip(clip)
            self.assertTrue(any(label in e for e in errors), (label, errors))
        plan = _plan()
        plan["clips"][0]["duration"] = 14
        with self.assertRaises(director.DirectorError):
            director.validate_plan(plan)


class BeatsCameraConstraintsTest(unittest.TestCase):
    def test_beats_scaled_0_3_6_10(self):
        beats = director.make_beats(10, "Ugo corre", {"particles": "polvere"})
        self.assertEqual([(b["from_s"], b["to_s"]) for b in beats],
                         [(0.0, 3.0), (3.0, 6.0), (6.0, 10.0)])
        for clip in _plan()["clips"]:
            self.assertEqual(len(clip["beats"]), 3)
            self.assertTrue(all(b["cause"] and b["effect"]
                                for b in clip["beats"]))
            self.assertAlmostEqual(clip["beats"][-1]["to_s"],
                                   clip["duration"], delta=0.01)

    def test_exactly_one_simple_camera_move(self):
        for clip in _plan()["clips"]:
            self.assertEqual(len(clip["camera_moves"]), 1)
            self.assertIn(clip["camera"], director.CAMERA_MOVES)
        clip = copy.deepcopy(_plan()["clips"][0])
        states = {c: {"x": 0.3} for c in clip["protagonists"]}
        clip["camera"] = "push_in_lento"
        z0, cx0 = director.camera_at(clip, 0, states)
        z1, cx1 = director.camera_at(clip, clip["duration"], states)
        self.assertLess(z0, z1); self.assertEqual(cx0, cx1)  # zoom solo
        clip["camera"] = "tracking_laterale"
        states = {c: {"x": 0.2} for c in clip["protagonists"]}
        z0, cx0 = director.camera_at(clip, 0, states)
        states = {c: {"x": 0.8} for c in clip["protagonists"]}
        z1, cx1 = director.camera_at(clip, clip["duration"], states)
        self.assertEqual(z0, z1); self.assertLess(cx0, cx1)  # laterale solo
        clip["camera"] = "statico"
        self.assertEqual(director.camera_at(clip, 0, states),
                         director.camera_at(clip, clip["duration"], states))

    def test_constraints_block_on_every_clip(self):
        for clip in _plan()["clips"]:
            self.assertEqual(set(clip["constraints"]),
                             set(director.REQUIRED_CONSTRAINTS))
            self.assertIn("NESSUN testo",
                          clip["constraints"]["nessun_testo_in_scena"])


class ImagesFirstTest(unittest.TestCase):
    def test_sheets_plate_keyframes_generated(self):
        plan = _plan(20)
        with tempfile.TemporaryDirectory() as tmp:
            manifest = director.build_assets(plan, tmp)
            self.assertEqual(len(manifest["keyframes"]),
                             2 * len(plan["clips"]))
            for cid, sheet in manifest["character_sheets"].items():
                self.assertTrue(Path(sheet["file"]).exists())
                self.assertEqual(sheet["views"], ["fronte", "lato", "retro"])
                self.assertTrue(sheet["palette_ok"], sheet["palette_pixels"])
                self.assertEqual(sheet["fingerprint"]["hash"],
                                 plan["cast_fingerprints"][cid]["hash"])
            for plate in manifest["environment_plates"].values():
                self.assertTrue(Path(plate["file"]).exists())
                self.assertTrue(plate["empty"])
                self.assertEqual(plate["characters"], [])
            for keyframe in manifest["keyframes"]:
                self.assertTrue((Path(tmp) / keyframe["file"]).exists())

    def test_fingerprint_stable_and_distinct(self):
        hashes = {c: director.character_fingerprint(c)["hash"]
                  for c in director.film.CAST}
        self.assertEqual(len(set(hashes.values())), len(hashes))
        self.assertEqual(hashes["ugo"],
                         director.character_fingerprint("ugo")["hash"])


class SegmentRegenAndQaTest(unittest.TestCase):
    def test_produce_regen_one_segment_contact_sheet_qa(self):
        with tempfile.TemporaryDirectory() as tmp:
            prod = Path(tmp) / "produzione"
            out = Path(tmp) / "episodio.mp4"
            result = director.produce(
                "Scontro epico: Prova Regia", prod, out, duration=10,
                width=360, height=640, fps=12, workers=2,
                prove_regen_segment=1)
            self.assertTrue(out.exists() and out.stat().st_size > 10000)
            proof = result["regen_proof"]
            self.assertTrue(proof["proof_ok"], proof)
            self.assertEqual(proof["rendered"], [1])
            self.assertEqual(proof["unchanged_others"], [0])
            self.assertEqual(result["contact_sheet"]["frames"], 5)  # ogni 2s
            self.assertTrue(Path(result["contact_sheet"]["file"]).exists())
            self.assertTrue(result["qa"]["ok"], result["qa"]["checks"])
            self.assertEqual(result["qa"]["defective_segments"], [])
            plan = json.loads((prod / "piano-regia.json").read_text())
            self.assertEqual(len(plan["clips"]), 2)
            self.assertTrue(Path(result["thumbnail"]).exists())
            self.assertIn("#shorts", result["metadata"]["hashtags"])


class IntegrationTest(unittest.TestCase):
    def test_engine_regia_mode(self):
        spec = engine.scene_spec({"mode": "regia", "duration": 40})
        self.assertEqual(spec["mode"], "regia")
        self.assertEqual(len(spec["clips"]), 6)
        self.assertEqual(len(spec["scenes"]), 6)
        info = engine.info()
        self.assertIn("regia", info["modes"])
        self.assertIn("film", info["modes"])  # modi esistenti intatti


if __name__ == "__main__":
    unittest.main()

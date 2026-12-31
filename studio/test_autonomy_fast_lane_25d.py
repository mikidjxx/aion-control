#!/usr/bin/env python3
"""Test fast lane autonoma ORBIT: parsing piano, gate QA, bible, template.
Niente render pesanti. Esegui: python3 -m unittest studio.test_autonomy_fast_lane_25d
oppure: python3 studio/test_autonomy_fast_lane_25d.py"""
import json, os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import autonomy_fast_lane_25d as fl

HERE = os.path.dirname(os.path.abspath(__file__))

class TestBible(unittest.TestCase):
    def test_bible_loads_and_rules(self):
        b = fl.load_bible()
        self.assertEqual(b["series"], "AION ORBIT")
        self.assertFalse(b["rules"]["voices"])
        self.assertIn("excluded", b["rules"]["youtube"])
        self.assertEqual(b["engine_preset"]["fps"], 60)
        self.assertIn("Livello 2", b["character_standard"]["name"])
        names = [c["name"] for c in b["cast"]]
        self.assertIn("Carota vivente", names)
        self.assertTrue(all(c["standard"] == "livello2" for c in b["cast"]))

    def test_season_status(self):
        b = fl.load_bible()
        done = [p["ep"] for p in b["planets"] if p["status"] == "done"]
        self.assertEqual(done, [1, 2, 3, 4])
        nxt = fl.next_planned_planet(b)
        self.assertEqual(nxt["id"], "lumache-turbo")

class TestPlanParsing(unittest.TestCase):
    def test_lumache(self):
        plan = fl.parse_description(
            "astronauta teleportato sul pianeta Lumache Turbo, "
            "gara contro una lumaca con casco")
        self.assertEqual(plan["episode"], 5)
        self.assertEqual(plan["critter_kind"], "snail")
        self.assertTrue(plan["chase"])
        self.assertFalse(plan["voices"])
        self.assertEqual(len(plan["beats"]), 12)
        phases = [b["phase"] for b in plan["beats"]]
        self.assertEqual(phases[0], "arrival")
        self.assertEqual(phases[-1], "cliffhanger")

    def test_gravita_and_bolle(self):
        self.assertEqual(fl.parse_description(
            "pianeta Gravità Pazza, cade in su")["critter_kind"], "gravity_prop")
        self.assertEqual(fl.parse_description(
            "pesci in bolle lo inseguono")["episode"], 4)

    def test_unknown_goes_next_planned_not_repeat(self):
        plan = fl.parse_description("astronauta in un posto strano")
        self.assertFalse(plan["matched_keyword"])
        self.assertEqual(plan["planet_id"], "lumache-turbo")

    def test_episode_json_valid(self):
        plan = fl.parse_description("pianeta Lumache Turbo gara")
        ep = fl.plan_to_episode(plan, boost=1.35)
        self.assertEqual(fl.validate_episode(ep), [])
        self.assertEqual(ep["boost"], 1.35)
        self.assertGreaterEqual(len(ep["camera_shots"]), 10)
        bad = dict(ep, voices=True)
        self.assertTrue(fl.validate_episode(bad))

class TestQAGate(unittest.TestCase):
    def _m(self, **kw):
        m = dict(frozen_pct=0.0, low_motion_pct=0.0, motion_energy_mean=20.0,
                 shots=12, camera_path_units=60.0, duration_s=24.0)
        m.update(kw); return m

    def test_pass(self):
        gate, passed = fl.evaluate_qa(self._m())
        self.assertTrue(passed)
        self.assertEqual(gate["music_sync_bpm"], 140)
        self.assertTrue(gate["no_voices"])

    def test_frozen_fails(self):
        _, passed = fl.evaluate_qa(self._m(frozen_pct=12.0))
        self.assertFalse(passed)

    def test_static_camera_fails(self):
        _, passed = fl.evaluate_qa(self._m(shots=2, camera_path_units=1.0))
        self.assertFalse(passed)

    def test_weak_motion_fails(self):
        _, passed = fl.evaluate_qa(self._m(motion_energy_mean=7.8))  # livello Ep2
        self.assertFalse(passed)

class TestTemplates(unittest.TestCase):
    def test_template_files_exist(self):
        base = os.path.join(HERE, "orbit_beat_templates")
        for rel in ["episode.schema.json", "episode.example.json", "README.md",
                    "godot/main.gd", "godot/main.tscn", "godot/project.godot",
                    "godot/episode.json", "threejs/beat_template.html"]:
            self.assertTrue(os.path.exists(os.path.join(base, rel)), rel)

    def test_example_episode_valid_and_60fps(self):
        ep = json.load(open(os.path.join(
            HERE, "orbit_beat_templates", "episode.example.json")))
        self.assertEqual(fl.validate_episode(ep), [])
        self.assertEqual(ep["fps"], 60)
        self.assertFalse(ep["voices"])

    def test_godot_template_features(self):
        gd = open(os.path.join(HERE, "orbit_beat_templates", "godot",
                               "main.gd")).read()
        for needle in ["episode=", "camlog=", "whip", "orbit", "shake",
                       "blob_shadow", "fog_enabled", "Livello 2",
                       "build_race_set", "apply_critters"]:
            self.assertIn(needle, gd)

    def test_threejs_template_features(self):
        html = open(os.path.join(HERE, "orbit_beat_templates", "threejs",
                                 "beat_template.html")).read()
        for needle in ["MeshToonMaterial", "episode.example.json",
                       "fluido60", "blobShadow", "shotPose"]:
            self.assertIn(needle, html)

class TestSlugQueue(unittest.TestCase):
    def test_slug(self):
        plan = fl.parse_description("pianeta Lumache Turbo")
        self.assertEqual(fl.slug_for(plan),
                         "aion-orbit-ep5-pianeta-lumache-turbo")

if __name__ == "__main__":
    unittest.main(verbosity=2)

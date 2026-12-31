"""Prove del motore 2.5D autonomo: nessuna rete, nessuna chiave."""
import random
import unittest

import autonomous_25d as engine
import race_25d


class Autonomous25dTest(unittest.TestCase):
    def test_params_are_bounded(self):
        p = engine.validate({"duration": 999, "fog": 5, "sparks": 9999, "width": 721})
        self.assertEqual(p["duration"], 60)
        self.assertEqual(p["fog"], 1)
        self.assertEqual(p["sparks"], 300)
        self.assertEqual(p["width"] % 2, 0)
        with self.assertRaises(ValueError):
            engine.validate({"mood": "spazio"})

    def test_scene_spec_has_no_external_services(self):
        spec = engine.scene_spec({"lines": ["Uno", "Due"], "duration": 8})
        self.assertEqual(spec["external_services"], [])
        self.assertEqual([s["action"] for s in spec["scenes"]], ["saluta", "presenta"])
        self.assertEqual(spec["scenes"][-1]["until"], 8)

    def test_frame_renders_cartoon_aion(self):
        p = engine.validate({"width": 360, "height": 640, "duration": 6})
        img = engine.frame(p, engine.scene_spec(p), 1.0, random.Random(7))
        self.assertEqual(img.size, (360, 640))
        colours = img.getcolors(maxcolors=100000)
        self.assertGreater(len(colours), 40)  # scena ricca, non uno sfondo vuoto

    def test_info_declares_no_keys(self):
        info = engine.info()
        self.assertEqual(info["keys"], [])
        self.assertEqual(info["external_services"], [])



class Race25dTest(unittest.TestCase):
    def test_winner_wins_by_a_nose_and_order_changes(self):
        p = engine.validate({"mode": "gara", "theme": "vulcano", "winner": "criceto", "duration": 25})
        plan = race_25d.race_plan(p)
        self.assertEqual(race_25d.ranking_at(plan, 1.0)[0], "criceto")
        self.assertEqual(race_25d.ranking_at(plan, 1.0)[1], "papera")
        leaders = {race_25d.ranking_at(plan, x / 20)[0] for x in range(21)}
        self.assertGreater(len(leaders), 2)  # sorpassi veri: il leader cambia
        prog = race_25d.progress_at(plan, 1.0)
        self.assertLess(prog["criceto"] - prog["papera"], 0.02)  # fotofinish

    def test_progress_is_monotonic_and_deterministic(self):
        p = engine.validate({"mode": "gara", "seed": 42})
        plan = race_25d.race_plan(p)
        self.assertEqual(plan, race_25d.race_plan(p))
        prev = {r: -9 for r in plan["racers"]}
        for i in range(101):
            prog = race_25d.progress_at(plan, i / 100)
            for r in plan["racers"]:
                self.assertGreaterEqual(prog[r], prev[r] - 1e-9)
            prev = prog

    def test_race_params_validated(self):
        with self.assertRaises(ValueError):
            engine.validate({"mode": "gara", "theme": "spazio"})
        with self.assertRaises(ValueError):
            engine.validate({"mode": "gara", "winner": "drago"})
        with self.assertRaises(ValueError):
            engine.validate({"mode": "gara", "racers": ["criceto"]})
        p = engine.validate({"mode": "gara", "racers": "criceto,papera,aion", "winner": "papera"})
        self.assertEqual(p["racers"], ["criceto", "papera", "aion"])

    def test_race_frames_render_all_phases(self):
        p = engine.validate({"mode": "gara", "theme": "fantasy", "duration": 20,
                             "width": 360, "height": 640, "title": "GARA FANTASY"})
        spec = engine.scene_spec(p)
        self.assertEqual(spec["race"]["winner"], "criceto")
        self.assertEqual(spec["external_services"], [])
        for t in (0.8, 3.2, 9.0, 15.5, 19.0):
            img = engine.frame(p, spec, t, random.Random(7))
            self.assertEqual(img.size, (360, 640))
            self.assertGreater(len(img.getcolors(maxcolors=100000)), 40)


if __name__ == "__main__":
    unittest.main()


class Tools25dTest(unittest.TestCase):
    def test_tool_options_validated_and_presets(self):
        p = engine.validate({"mode": "gara", "theme": "neon", "hud": "completo",
                             "replay": "si", "format_preset": "quadrato",
                             "racer_names": "criceto=Turbo",
                             "racer_colors": "criceto=#ff8800,papera=rotto"})
        self.assertEqual((p["width"], p["height"]), (1080, 1080))
        self.assertTrue(p["replay"])
        self.assertEqual(p["racer_names"], {"criceto": "Turbo"})
        self.assertEqual(p["racer_colors"], {"criceto": (255, 136, 0)})
        with self.assertRaises(ValueError):
            engine.validate({"grading": "arcobaleno"})
        with self.assertRaises(ValueError):
            engine.validate({"mode": "gara", "theme": "spazio"})

    def test_all_themes_and_replay_frames(self):
        for theme in race_25d.THEMES:
            p = engine.validate({"mode": "gara", "theme": theme, "duration": 25,
                                 "width": 360, "height": 640, "hud": "completo",
                                 "replay": True, "weather": "neve",
                                 "grading": "cinema", "lighting": "notte",
                                 "vignette": True, "captions": True})
            spec = engine.scene_spec(p)
            self.assertIn("replay", [s["action"] for s in spec["scenes"]])
            for t in (1.0, 4.0, 10.0, 16.0, 20.0, 23.5):
                img = engine.frame(p, spec, t, random.Random(7))
                self.assertEqual(img.size, (360, 640))
                self.assertGreater(len(img.getcolors(maxcolors=100000)), 40)

    def test_tournament_and_batch_deterministic(self):
        import engine_tools_25d as tools
        racers = list(race_25d.DEFAULT_RACERS)
        a = tools.tournament(racers, races=5, seed=7)
        self.assertEqual(a, tools.tournament(racers, races=5, seed=7))
        self.assertEqual(sum(x["points"] for x in a["standings"]),
                         5 * sum(tools.POINTS))
        self.assertEqual(a["champion"], a["standings"][0]["racer"])
        specs = tools.batch_specs({"seed": 7, "racers": racers, "title": "GARA"}, 3)
        self.assertEqual([s["theme"] for s in specs], ["vulcano", "fantasy", "neon"])
        self.assertEqual(len({s["seed"] for s in specs}), 3)

    def test_export_sidecars_and_audio_modes(self):
        import engine_tools_25d as tools
        import tempfile, wave
        from pathlib import Path
        p = engine.validate({"mode": "gara", "duration": 6, "width": 360, "height": 640})
        spec = engine.scene_spec(p)
        img = engine.frame(p, spec, 5.6, random.Random(7))
        with tempfile.TemporaryDirectory() as tmp:
            thumb = tools.make_thumbnail(img, "GARA", "Criceto", engine.font,
                                         str(Path(tmp) / "t.png"))
            sheet = tools.make_contact_sheet([img, img], str(Path(tmp) / "c.png"))
            meta = tools.write_metadata(p, spec, "gara.mp4", str(Path(tmp) / "g.json"))
            for path in (thumb, sheet, meta):
                self.assertGreater(Path(path).stat().st_size, 100)
            import json
            data = json.loads(Path(meta).read_text())
            self.assertEqual(data["winner"], "criceto")
            self.assertEqual(data["purpose"], "publish")
            for mode in ("completo", "musica", "motori", "muto"):
                wav = Path(tmp) / (mode + ".wav")
                race_25d.race_audio_wav(wav, {**p, "audio_mode": mode})
                with wave.open(str(wav)) as fh:
                    frames = fh.readframes(fh.getnframes())
                if mode == "muto":
                    self.assertTrue(all(b == 0 for b in frames))
                else:
                    self.assertTrue(any(b != 0 for b in frames))


class AnimationQualityTest(unittest.TestCase):
    def test_principles_math(self):
        import animation_quality_25d as anim
        self.assertEqual(len(anim.PRINCIPLES), 12)
        self.assertAlmostEqual(anim.ease_out_cubic(1), 1)
        self.assertGreater(anim.ease_out_back(0.7), 1)  # overshoot elastico
        self.assertAlmostEqual(anim.arc_height(0.5, 100), 100)
        sx, sy = anim.squash_stretch(speed=1.4, turbo=True)
        self.assertGreater(sx, 1.1); self.assertLess(sy, 1)  # allunga e schiaccia
        sx, sy = anim.squash_stretch(anticipation=1.0)
        self.assertLess(sx, 1); self.assertGreater(sy, 1)  # si comprime prima del turbo
        self.assertAlmostEqual(anim.anticipation_amount(0.859), 1.0, places=2)
        self.assertTrue(anim.smear_offsets(1.4))
        self.assertFalse(anim.smear_offsets(0.3))

    def test_quality_presets_and_supersample(self):
        import animation_quality_25d as anim
        self.assertEqual(anim.quality_preset("premium")["supersample"], 2.0)
        self.assertLess(anim.quality_preset("premium")["crf"],
                        anim.quality_preset("bozza")["crf"])
        from PIL import Image
        img = anim.supersample_frame(lambda w, h: Image.new("RGB", (w, h), (200, 40, 90)),
                                     180, 320, 2.0)
        self.assertEqual(img.size, (180, 320))
        p = engine.validate({"render_quality": "premium"})
        self.assertEqual(p["render_quality"], "premium")
        with self.assertRaises(ValueError):
            engine.validate({"render_quality": "ultra"})

    def test_premium_race_frame_rich(self):
        p = engine.validate({"mode": "gara", "theme": "neon", "duration": 25,
                             "width": 360, "height": 640, "hud": "completo",
                             "replay": True, "render_quality": "premium"})
        spec = engine.scene_spec(p)
        img = engine.frame(p, spec, 16.0, random.Random(7))
        self.assertGreater(len(img.getcolors(maxcolors=200000)), 2000)


class Arena25dTest(unittest.TestCase):
    def test_battle_plan_winner_and_ko(self):
        import arena_25d
        for winner in ("umano", "mostro"):
            p = engine.validate({"mode": "arena", "winner": winner, "duration": 25})
            plan = arena_25d.battle_plan(p)
            self.assertEqual(plan, arena_25d.battle_plan(p))  # deterministico
            self.assertTrue(plan["exchanges"][-1]["ko"])
            hp = arena_25d.health_at(plan, 1.0)
            loser = "mostro" if winner == "umano" else "umano"
            self.assertEqual(hp[loser], 0.0)
            self.assertGreater(hp[winner], 0)
            self.assertEqual(plan["arena"], "AION ARENA")  # arena sempre uguale

    def test_arena_all_matchups_frames(self):
        import arena_25d
        for human in arena_25d.HUMANS:
            for monster in arena_25d.MONSTERS:
                p = engine.validate({"mode": "arena", "human": human, "monster": monster,
                                     "duration": 20, "width": 360, "height": 640,
                                     "hud": "completo", "render_quality": "premium"})
                spec = engine.scene_spec(p)
                for t in (1.0, 7.0, 13.0, 17.5, 19.2):
                    img = engine.frame(p, spec, t, random.Random(7))
                    self.assertEqual(img.size, (360, 640))
        with self.assertRaises(ValueError):
            engine.validate({"mode": "arena", "human": "robot"})

    def test_arena_audio_and_metadata(self):
        import arena_25d, engine_tools_25d as tools, tempfile, wave
        from pathlib import Path
        p = engine.validate({"mode": "arena", "duration": 6, "winner": "mostro"})
        spec = engine.scene_spec(p)
        meta = tools.metadata_sidecar(p, spec, "arena.mp4")
        self.assertEqual(meta["winner"], "gorilla")
        self.assertIn("#arena", meta["hashtags"])
        with tempfile.TemporaryDirectory() as tmp:
            wav = Path(tmp) / "a.wav"
            arena_25d.arena_audio_wav(wav, p)
            with wave.open(str(wav)) as fh:
                self.assertTrue(any(b != 0 for b in fh.readframes(fh.getnframes())))


class AutonomousToolsTest(unittest.TestCase):
    def test_shot_system_and_joints(self):
        import arena_25d
        self.assertEqual(arena_25d.shot_at(0.01)["name"], "wide_establishing")
        self.assertEqual(arena_25d.shot_at(0.10)["name"], "face_off_closeup")
        special = {"special": True, "attacker": "umano", "defender": "mostro"}
        self.assertEqual(arena_25d.shot_at(0.5, special, 0.1)["name"], "special_closeup")
        self.assertEqual(arena_25d.shot_at(0.95)["name"], "winner_low_angle")
        j = arena_25d.joint_position((0, 0), (100, 0), 0.5)
        self.assertEqual(j[0], 50.0)
        self.assertGreater(abs(j[1]), 5)

    def test_director_from_brief(self):
        import autonomous_tools_25d as auto
        out = auto.direct("arena cavaliere contro drago, vince il mostro, notte, 20 secondi")
        self.assertEqual(out["params"]["human"], "cavaliere")
        self.assertEqual(out["params"]["monster"], "drago")
        self.assertEqual(out["params"]["winner"], "mostro")
        self.assertEqual(out["params"]["lighting"], "notte")
        self.assertGreater(len(out["shot_list"]), 10)
        self.assertEqual(out["shot_list"][-1]["shot"], "winner_low_angle")

    def test_asset_pack_and_qa_and_resume(self):
        import autonomous_tools_25d as auto, tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp:
            man = auto.make_asset_pack(Path(tmp) / "pack", seed=3, variants=1)
            self.assertGreater(len(man["assets"]), 37)
            self.assertEqual(len(man["rigs"]), 10)
            loaded = auto.load_asset_pack(Path(tmp) / "pack")
            self.assertEqual(loaded["seed"], 3)
            # QA rileva frame vuoto
            from PIL import Image
            blank = Path(tmp) / "blank.png"
            Image.new("RGB", (64, 64), (10, 10, 10)).save(blank)
            self.assertFalse(auto.qa_frames([str(blank)])["ok"])
            # Pipeline con ripresa: secondo render riusa i frame
            params = {"mode": "arena", "human": "mago", "monster": "orco",
                      "duration": 3, "width": 270, "height": 480, "fps": 12,
                      "render_quality": "bozza", "title": "Mago vs Orco"}
            out = Path(tmp) / "mini.mp4"
            r1 = auto.render_pipeline(params, out, workers=2)
            self.assertTrue(out.exists() and r1["qa"]["ok"])
            r2 = auto.render_pipeline(params, out, workers=2)
            self.assertEqual(r2["reused_frames"], r2["frames"])


class CartoonEngineTest(unittest.TestCase):
    def test_episode_structure_all_templates(self):
        import cartoon_25d
        for tpl in cartoon_25d.TEMPLATES:
            p = engine.validate({"mode": "cartone", "story_template": tpl,
                                 "duration": 22, "episode": 3, "width": 360, "height": 640})
            spec = engine.scene_spec(p)
            self.assertEqual(spec["scenes"][0]["kind"], "title_card")
            self.assertEqual(spec["scenes"][-1]["kind"], "outro")
            self.assertTrue(any(s.get("climax") for s in spec["scenes"]))
            for t in (0.5, 8.0, 15.0, 21.0):
                img = engine.frame(p, spec, t, random.Random(7))
                self.assertEqual(img.size, (360, 640))

    def test_director_cartoon_brief_and_sidecar(self):
        import autonomous_tools_25d as auto, cartoon_25d, tempfile
        from pathlib import Path
        out = auto.direct("episodio caccia cavernicolo contro gorilla, chi mangia stasera, 25 secondi")
        self.assertEqual(out["params"]["mode"], "cartone")
        self.assertEqual(out["params"]["story_template"], "caccia")
        p = engine.validate({**out["params"], "duration": 12})
        with tempfile.TemporaryDirectory() as tmp:
            data = cartoon_25d.episode_sidecar(p, Path(tmp) / "ep.json")
            self.assertIn("#caccia", data["hashtags"])
            wav = Path(tmp) / "a.wav"
            cartoon_25d.cartoon_audio_wav(wav, p)
            self.assertGreater(wav.stat().st_size, 1000)

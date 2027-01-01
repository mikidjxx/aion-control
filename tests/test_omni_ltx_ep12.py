import json, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "studio"))
import ltx_tech_25d as ltx
import omni_reference_25d as omni
import orbit_ep12_ombrelli as ep12
import pattern_layout_25d as pl
from PIL import Image


class TestReferencePack(unittest.TestCase):
    def test_limits_and_tags(self):
        pack = omni.ReferencePack("omni", "t")
        for i in range(9):
            pack.add("image", "identity", f"char/{i}")
        self.assertEqual(pack.slots[-1].tag, "@Image9")
        with self.assertRaises(omni.ReferenceError_):
            pack.add("image", "identity", "char/extra")
        with self.assertRaises(omni.ReferenceError_):
            pack.tags_in("usa @Image42 per favore")
        self.assertEqual(pack.tags_in("usa @Image1 e @Image2"),
                         ["@Image1", "@Image2"])

    def test_role_validation(self):
        pack = omni.ReferencePack("omni-extended", "t")
        with self.assertRaises(omni.ReferenceError_):
            pack.add("audio", "identity", "x")
        with self.assertRaises(omni.ReferenceError_):
            pack.add("image", "ruolo-inventato", "x")

    def test_roundtrip(self):
        pack2 = omni.ReferencePack.from_dict(ep12.PACK.to_dict())
        self.assertEqual(pack2.summary()["tags"],
                         ep12.PACK.summary()["tags"])


class TestTimeline(unittest.TestCase):
    def test_ep12_timeline_qa(self):
        self.assertEqual(ep12.TIMELINE.duration, 20.0)
        self.assertEqual(len(ep12.TIMELINE.shots), 7)
        qa = omni.qa_pack(ep12.PACK, ep12.TIMELINE, ep12.AUDIO)
        self.assertTrue(qa["ok"], qa["issues"])
        scales = [s.scale for s in ep12.TIMELINE.shots]
        self.assertIn("ecu", scales)
        self.assertIn("wide", scales)
        self.assertIn("medium", scales)

    def test_camera_and_physics_drive_render(self):
        cam = ep12.TIMELINE.camera_at(13.3)
        self.assertEqual(cam["shot"].camera, "rack-focus")
        self.assertGreater(cam["zoom"], 1.1)
        self.assertLess(omni.physics("rain-under-umbrella").gravity, 0)
        self.assertGreater(omni.physics("parachute-lift").drag, 0.8)
        self.assertEqual(omni.physics("umbrella-boat").buoyancy, 1.0)

    def test_edit_and_extend(self):
        plan = ep12.TIMELINE.edit_segment(9.2, 12.0,
                                          new_action="barca piu veloce")
        self.assertEqual(len(plan["regenerate"]), 1)
        self.assertTrue(plan["keep"])
        regen = ep12.TIMELINE.regeneration_plan([10.0, 10.5, 15.0])
        self.assertEqual(len(regen), 2)
        pack = omni.ReferencePack("omni", "t")
        pack.add("image", "identity", "char/criceto")
        tl = omni.DirectorTimeline(pack, "omni")
        tl.add(omni.Shot(0, 15, "a", "push-in", "wide", ("criceto",),
                         "calm-after-rain", ("@Image1",), "f", "l"))
        tl.extend([omni.Shot(0, 5, "b", "static-wide", "wide",
                             ("criceto",), "calm-after-rain",
                             ("@Image1",), "f", "l")])
        self.assertEqual(tl.duration, 20.0)

    def test_max_two_protagonists(self):
        with self.assertRaises(omni.ReferenceError_):
            omni.Shot(0, 3, "x", "push-in", "wide",
                      ("a", "b", "c")).validate()


class TestAudioAndClay(unittest.TestCase):
    def test_audio_plan_no_voices(self):
        rep = ep12.AUDIO.sync_report(ep12.TIMELINE)
        self.assertEqual(rep["shots_without_sync"], [])
        self.assertFalse(rep["voices_enabled"])
        self.assertEqual(rep["by_track"]["voice"], 0)
        with self.assertRaises(omni.ReferenceError_):
            ep12.AUDIO.add(omni.AudioCue(1.0, "voice", "chime"))
        lip = omni.LipSyncInterface(enabled=False)
        self.assertFalse(lip.viseme_timeline("ciao")["enabled"])

    def test_clay_blockout(self):
        sheet, spec = ep12.clay_sheet()
        self.assertEqual(sheet.size, (1440, 640))
        self.assertEqual(len(spec), 7)


class TestLtxTechInternal(unittest.TestCase):
    def test_beat_and_sync(self):
        self.assertAlmostEqual(ltx.beat_accent(0.0), 1.0)
        sync = ltx.av_sync_map(ep12.TIMELINE, ep12.AUDIO,
                               ep12.POPS + ep12.LANDINGS)
        self.assertEqual(sync["max_offset_ms"], 0.0)

    def test_finishing_measurable(self):
        img = ep12.render_frame(7.6)
        out, m = ltx.finishing_chain(img, measure=True)
        self.assertEqual(out.size, (720, 1280))
        self.assertGreater(m["sharpness_after"], m["sharpness_before"])
        self.assertEqual(ltx.upscale2x(img.resize((180, 320))).size,
                         (360, 640))

    def test_matte_and_replacement(self):
        spr = ep12.sprite("criceto", "wave", 400)
        matte, info = ltx.alpha_matte(spr)
        self.assertGreater(info["coverage"], 0.1)
        bg = Image.new("RGBA", (720, 1280), (90, 160, 240, 255))
        out, _ = ltx.character_replacement(
            bg, ep12.sprite("alieno", "wave", 400), 360, 1100)
        self.assertEqual(out.size, (720, 1280))

    def test_latent_and_lastframe(self):
        frames = [ep12.render_frame(t) for t in (1.5, 7.6, 15.8)]
        lat = ltx.LayoutLatent().fit(frames)
        self.assertLess(lat.reconstruction_error(frames[1]), 30)
        self.assertEqual(lat.interpolate(frames[0], frames[2], 0.5).size,
                         (36, 64))
        cmp_ = ltx.last_frame_compare(frames[0], frames[1])
        self.assertIn(cmp_["continuity"], ("alta", "media", "cut netto"))

    def test_manual_space_package_is_extra(self):
        pkg = ltx.manual_space_package("ltx25-video-audio", ep12.PACK,
                                       ep12.TIMELINE)
        self.assertEqual(pkg["status"], "extra-manuale")
        self.assertTrue(all(s["t1"] - s["t0"] <= 5.0
                            for s in pkg["segments"]))
        self.assertFalse(ltx.qa()["full_ltx_internal"])


class TestEp12AndGrowth(unittest.TestCase):
    def test_frames(self):
        for t in (0.9, 4.6, 7.6, 10.6, 13.8, 15.8, 19.4):
            img = ep12.render_frame(t)
            self.assertEqual(img.size, (720, 1280), t)

    def test_pattern_grew(self):
        stats = pl.stats()
        self.assertGreater(stats["total"], 59020)
        self.assertGreaterEqual(stats["motifs"], 76)
        self.assertGreaterEqual(stats["themes"], 19)
        for motif in ["raindrop", "puddle", "rainbow", "umbrella-boat",
                      "parachute", "splash-crown", "storm-cloud",
                      "wind-swirl", "umbrella"]:
            spr = pl.draw_motif(motif, 140, "ombrelli", seed=1)
            self.assertIsNotNone(spr.split()[3].getbbox(), motif)
        self.assertTrue(pl.search("ombrelli umbrella-boat puddle"))

    def test_bible_and_manifest(self):
        base = os.path.join(os.path.dirname(__file__), "..", "studio")
        bible = json.load(open(os.path.join(base, "orbit_bible.json")))
        ep12_entry = bible["planets_season2"][1]
        self.assertEqual(ep12_entry["id"], "ombrelli")
        self.assertEqual(ep12_entry["status"], "done")
        manifest = json.load(open(os.path.join(
            base, "asset_library", "manifest.json")))
        self.assertGreaterEqual(len(manifest["assets"]), 564)
        ids = [a["id"] for a in manifest["assets"]]
        self.assertEqual(len(ids), len(set(ids)))


if __name__ == "__main__":
    unittest.main()


class TestWanZeroGPUNode(unittest.TestCase):
    def test_inputs_and_guard(self):
        import wan_zerogpu_node_25d as wan
        data = wan.build_inputs({"path": "x.png"}, "prompt", steps=6,
                                duration=3.5, seed=42)
        self.assertEqual(len(data), 9)
        with self.assertRaises(wan.WanNodeError):
            wan.build_inputs({}, "p", steps=20)
        with self.assertRaises(wan.WanNodeError):
            wan.build_inputs({}, "p", duration=9)
        guard = wan.QuotaGuard(state_path="/tmp/wan-quota-test.json",
                               max_per_day=1)
        if os.path.exists("/tmp/wan-quota-test.json"):
            os.remove("/tmp/wan-quota-test.json")
        self.assertTrue(guard.check())
        guard.record(dict(ok=True, seconds=1, out="x.mp4"))
        with self.assertRaises(wan.WanNodeError):
            guard.check()
        pkg = wan.keyshot_package(ep12.PACK, ep12.TIMELINE)
        self.assertEqual(pkg["space"],
                         "zerogpu-aoti/wan2-2-fp8da-aoti-faster")
        self.assertFalse(wan.qa()["inside_vm"])
        self.assertFalse(wan.qa()["token_default"])


class TestGpuOrchestrator(unittest.TestCase):
    def test_routing_and_fallback(self):
        import gpu_orchestrator_25d as orch_mod
        path = "/tmp/gpu-ledger-test.json"
        if os.path.exists(path):
            os.remove(path)
        orch = orch_mod.Orchestrator(
            ledger=orch_mod.QuotaLedger(path),
            configured={"internal-cpu", "hf-zerogpu-wan"})
        job = orch.submit("keyshot-i2v", {"shot": 2})
        chain = orch.route(job)
        self.assertEqual(chain[0], "hf-zerogpu-wan")
        self.assertEqual(chain[-1], "internal-cpu")
        self.assertNotIn("kaggle", chain)  # non configurato senza secret
        # Wan fallisce -> fallback interno
        out = orch.run_next({
            "hf-zerogpu-wan": lambda j: (_ for _ in ()).throw(
                RuntimeError("quota")),
            "internal-cpu": lambda j: "frame-interno"})
        self.assertEqual(out["job"].status, "done")
        self.assertEqual(out["job"].provider, "internal-cpu")

    def test_quota_ledger_and_manual_only(self):
        import gpu_orchestrator_25d as orch_mod
        path = "/tmp/gpu-ledger-test2.json"
        if os.path.exists(path):
            os.remove(path)
        ledger = orch_mod.QuotaLedger(path)
        self.assertEqual(ledger.remaining("hf-zerogpu-wan"), 1)
        ledger.spend("hf-zerogpu-wan")
        self.assertEqual(ledger.remaining("hf-zerogpu-wan"), 0)
        orch = orch_mod.Orchestrator(ledger=ledger,
                                     configured={"internal-cpu"})
        job = orch.submit("keyshot-i2v")
        self.assertNotIn("hf-zerogpu-wan", orch.route(job))
        survey = orch.survey()
        self.assertIn("VIETATA", survey["colab-free"]["automation"])
        self.assertIn("VIETATA", survey["vidnoz-gen-manual"]["automation"])
        self.assertTrue(orch_mod.qa()["ok"])

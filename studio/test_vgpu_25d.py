"""Test scheda video virtuale: detection, tile/cache/incrementale, coda."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import film_25d as film
import progress_25d
import studio_rack_25d as rack_mod
import vgpu_25d as vgpu


class TestDetection(unittest.TestCase):
    def test_fallback_cpu_senza_gpu(self):
        caps = vgpu.detect_capabilities(_which=lambda _: None,
                                        _dri="/nonexistent-dri")
        self.assertFalse(caps["gpu_reale"])
        self.assertFalse(caps["nvidia"]["presente"])
        self.assertFalse(caps["encoder_hardware"])
        self.assertIn(caps["encoder_scelto"], ("libx264", None))
        self.assertIn("nessuna scheda video", caps["verdetto_it"])
        self.assertIn("modal_gpu", caps["esterne_manuali"])
        json.dumps(caps)  # serializzabile per CLI/monitor

    def test_encoder_args_cpu(self):
        args = vgpu.encoder_args({"encoder_scelto": "libx264"}, threads=2)
        self.assertIn("libx264", args)
        self.assertEqual(args[args.index("-threads") + 1], "2")
        nv = vgpu.encoder_args({"encoder_scelto": "h264_nvenc"})
        self.assertIn("h264_nvenc", nv)

    def test_worker_adattivi_ram(self):
        self.assertEqual(vgpu.recommended_workers(cores=4, ram_mb=100), 1)
        self.assertEqual(vgpu.recommended_workers(cores=4, ram_mb=4000), 4)
        self.assertEqual(vgpu.recommended_workers(requested=2, cores=4), 2)


class TestSimdTileCache(unittest.TestCase):
    def test_grade_lut_identica_alla_formula(self):
        for light in film.LIGHTS.values():
            lut = vgpu.grade_lut(light["tint"], light["amb"])
            self.assertEqual(len(lut), 1024)
            vals = np.arange(256, dtype=np.float32)
            tint = np.array(light["tint"], dtype=np.float32) / 255.0
            for ch in range(3):
                arr = vals * ((0.72 + 0.28 * tint[ch]) * light["amb"])
                expect = np.clip((arr - 128) * 1.07 + 128, 0, 255)
                got = np.frombuffer(lut[ch * 256:(ch + 1) * 256], np.uint8)
                self.assertTrue(np.array_equal(
                    got, expect.astype(np.uint8)), f"canale {ch}")

    def test_composite_tiled_vs_pil(self):
        rng = np.random.default_rng(3)
        base = Image.fromarray(rng.integers(0, 256, (90, 70, 3),
                                            dtype=np.uint8)).convert("RGBA")
        ov = Image.fromarray(rng.integers(0, 256, (90, 70, 4),
                                          dtype=np.uint8))
        ref = base.copy()
        ref.alpha_composite(ov)
        got = vgpu.composite_tiled(base, ov, tiles=4)
        diff = np.abs(np.asarray(ref.convert("RGB")).astype(int) -
                      np.asarray(got).astype(int))
        self.assertLessEqual(int(diff.max()), 1)

    def test_layer_stack_incrementale_esatto(self):
        size = (60, 80)
        stack = vgpu.LayerStack(size)
        bg = Image.new("RGBA", size, (30, 60, 120, 255))
        mid = Image.new("RGBA", size, (0, 0, 0, 0))
        ImageDraw.Draw(mid).ellipse([10, 10, 40, 40], fill=(255, 200, 0, 180))
        fg = Image.new("RGBA", size, (0, 0, 0, 0))
        for name, img in (("bg", bg), ("mid", mid), ("fg", fg)):
            stack.set_layer(name, img)
        first = stack.render()
        self.assertEqual(stack.recomputed, 3)
        # Cambio solo in primo piano: si ricompone 1 strato, pixel esatti.
        fg2 = fg.copy()
        ImageDraw.Draw(fg2).rectangle([5, 60, 55, 75], fill=(255, 0, 0, 200))
        self.assertTrue(stack.set_layer("fg", fg2))
        self.assertFalse(stack.set_layer("bg", bg))  # identico: no-op
        got = stack.render()
        self.assertEqual(stack.recomputed, 4)
        ref = Image.new("RGBA", size, (0, 0, 0, 255))
        for img in (bg, mid, fg2):
            ref.alpha_composite(img)
        self.assertEqual(got.tobytes(), ref.tobytes())
        self.assertNotEqual(first.tobytes(), got.tobytes())

    def test_byte_lru_eviction_e_statistiche(self):
        cache = vgpu.ByteLRU(max_bytes=3 * 10 * 10 * 4)
        img = Image.new("RGBA", (10, 10))
        for i in range(5):
            cache.put(i, img)
        self.assertLessEqual(cache.bytes, cache.max_bytes)
        self.assertGreater(cache.evictions, 0)
        cache.get(4)
        cache.get("assente")
        stats = cache.stats()
        self.assertEqual(stats["hit"], 1)
        self.assertGreater(stats["hit_rate"], 0)

    def test_particelle_vettoriali_nei_limiti(self):
        rng = np.random.default_rng(1)
        pos = rng.uniform(0, 100, (500, 2)).astype(np.float32)
        vel = rng.uniform(-300, 300, (500, 2)).astype(np.float32)
        for _ in range(30):
            vgpu.particles_step(pos, vel, 1 / 24, (100, 100), gravity=900)
        self.assertTrue((pos >= 0).all() and (pos <= 100).all())
        arr = np.zeros((100, 100, 3), np.uint8)
        vgpu.splat_particles(arr, pos, (255, 180, 60))
        self.assertGreater(int(arr.sum()), 0)

    def test_changed_tiles(self):
        a = Image.new("RGB", (240, 240), (10, 10, 10))
        b = a.copy()
        ImageDraw.Draw(b).rectangle([130, 10, 140, 20], fill=(255, 255, 255))
        tiles = vgpu.changed_tiles(a, b, tile=120)
        self.assertEqual(tiles, [(120, 0, 240, 120)])
        self.assertEqual(vgpu.changed_tiles(a, a), [])

    def test_scale_profili(self):
        self.assertEqual(vgpu.scale_for("battle", "draft"), 0.5)
        self.assertEqual(vgpu.scale_for("battle", "standard"), 1.0)
        self.assertEqual(vgpu.scale_for("battle", "premium"), 1.0)
        self.assertEqual(vgpu.scale_for("closeup", "premium"), 1.5)
        self.assertEqual(vgpu.scale_for("insert", "premium"), 1.5)


class TestQueue(unittest.TestCase):
    def test_resume_regen_e_hash(self):
        with tempfile.TemporaryDirectory() as td:
            segs = vgpu.plan_segments(480, 240)
            self.assertEqual(segs, [(0, 240), (240, 480)])
            queue = vgpu.RenderQueue(td, "testkey", segs)
            calls = []

            def job_for(i):
                def run(_i, i=i):
                    calls.append(i)
                    queue.seg_path(i).write_bytes(b"x" * 20000)
                return run

            res = queue.run(job_for, workers=1)
            self.assertEqual((res["rendered"], res["reused"]), (2, 0))
            # Ripresa: niente da rifare.
            queue2 = vgpu.RenderQueue(td, "testkey", segs)
            res2 = queue2.run(job_for, workers=1)
            self.assertEqual((res2["rendered"], res2["reused"]), (0, 2))
            # Rigenerazione per segmento.
            res3 = queue2.run(job_for, workers=1, regen=(1,))
            self.assertEqual(res3["rendered"], 1)
            self.assertEqual(calls, [0, 1, 1])
            # File manomesso: hash non combacia -> torna in coda.
            queue2.seg_path(0).write_bytes(b"y" * 20000)
            self.assertEqual(queue2.pending(), [0])
            manifest = json.loads(queue2.manifest_path.read_text())
            self.assertEqual(manifest["key"], "testkey")


class TestFilmIntegration(unittest.TestCase):
    def test_rr_angoli_arrotondati_veri(self):
        img = Image.new("RGBA", (100, 100), (0, 0, 0, 0))
        d = ImageDraw.Draw(img, "RGBA")
        film._rr(d, [10, 10, 90, 90], radius=30, fill=(255, 0, 0, 255))
        self.assertEqual(img.getpixel((11, 11))[3], 0)    # angolo tagliato
        self.assertEqual(img.getpixel((50, 50))[3], 255)

    def test_frame_deterministico_piccolo(self):
        p = film.validate_film({"duration": 12, "width": 180, "height": 320})
        p["_plan"] = film.film_plan(p)
        font = film._font_fn()
        a = film.frame_film(p, 5.0, font).tobytes()
        b = film.frame_film(p, 5.0, font).tobytes()
        self.assertEqual(a, b)
        for profile in vgpu.PROFILES:
            img = vgpu.frame_at_profile(film, p, 5.0, font, profile)
            self.assertEqual(img.size, (180, 320))

    def test_export_package_manuale(self):
        with tempfile.TemporaryDirectory() as td:
            p = {"duration": 8, "width": 180, "height": 320}
            manifest = vgpu.export_external_package(p, td, film=film)
            self.assertEqual(manifest["tipo"],
                             "pacchetto-gpu-esterna-manuale")
            self.assertTrue((Path(td) / "manifest.json").exists())
            self.assertTrue((Path(td) / "ISTRUZIONI.md").exists())
            shot = manifest["shots"][0]
            self.assertTrue((Path(td) / shot["reference_start"]).exists())
            self.assertTrue((Path(td) / shot["reference_end"]).exists())
            self.assertIn("BLOCCATA", manifest["rotte"]["modal_gpu"])


class TestRackLiveIntegration(unittest.TestCase):
    def test_rack_status_onesto_e_json(self):
        caps = vgpu.detect_capabilities(_which=lambda _: None,
                                        _dri="/nonexistent-dri")
        st = vgpu.rack_status(caps, quality="draft", workers=2,
                              cache={"fg": {"hit": 1}})
        self.assertFalse(st["gpu_reale"])
        self.assertFalse(st["encoder_hardware"])
        self.assertEqual(st["quality"], "draft")
        self.assertEqual(st["workers"], 2)
        self.assertEqual(vgpu.rack_status(caps, quality="ultra")["quality"],
                         "standard")
        json.dumps(st)

    def test_encoder_input_args_vaapi_prima_input(self):
        self.assertEqual(
            vgpu.encoder_input_args({"encoder_scelto": "h264_vaapi"}),
            ["-vaapi_device", "/dev/dri/renderD128"])
        self.assertNotIn("-vaapi_device",
                         vgpu.encoder_args({"encoder_scelto": "h264_vaapi"}))
        for enc in ("libx264", "h264_nvenc", "h264_qsv", None):
            self.assertEqual(
                vgpu.encoder_input_args({"encoder_scelto": enc}), [])

    def test_progress_reporter_vgpu(self):
        rep = progress_25d.ProgressReporter(job="t", endpoint="off")
        st = vgpu.rack_status(quality="standard", workers=1)
        rep.update(phase="render", frame=1, vgpu=st, force=True)
        self.assertEqual(rep.state()["vgpu"]["backend"], st["backend"])
        self.assertEqual(rep.payload()["vgpu"]["encoder"], st["encoder"])

    def test_studio_rack_mostra_vgpu(self):
        gpu = rack_mod.VirtualGPU()
        self.assertEqual(gpu.backend, "vgpu_25d")
        status = gpu.status()
        self.assertIn("vgpu", status)
        self.assertEqual(status["vgpu"]["backend"],
                         "vgpu_25d (software-GPU)")
        self.assertEqual(status["real_gpu"], status["vgpu"]["gpu_reale"])
        caps = gpu.capabilities()
        self.assertEqual(caps["real_gpu"], caps["vgpu"]["gpu_reale"])

    def test_software_bridges_onesti_e_gate_ram(self):
        bridges = vgpu.software_bridges()
        by_id = {t["id"]: t for t in bridges["tools"]}
        self.assertEqual(by_id["ffmpeg"]["stato"], "running")
        self.assertTrue(by_id["ffmpeg"]["filtri"]["minterpolate"])
        self.assertIn("pillow_numpy", bridges["running"])
        for tool in ("opencv", "imagemagick", "blender"):
            if by_id[tool]["stato"] == "contratto":
                self.assertIn("install_gate_ram_mb", by_id[tool])
                self.assertEqual(
                    by_id[tool]["installabile_ora"],
                    bridges["ram_disponibile_mb"]
                    >= by_id[tool]["install_gate_ram_mb"])
        json.dumps(bridges)

    def test_finish_e_smooth_solo_opt_in(self):
        self.assertIsNone(vgpu.ffmpeg_finish_filter("standard"))
        self.assertIsNone(vgpu.ffmpeg_finish_filter("draft"))
        self.assertIn("unsharp", vgpu.ffmpeg_finish_filter("premium"))
        self.assertIn("minterpolate=fps=48", vgpu.motion_smooth_filter(24))
        args = vgpu.encoder_args({"encoder_scelto": "h264_vaapi"},
                                 vf=vgpu.ffmpeg_finish_filter("premium"))
        chain = args[args.index("-vf") + 1]
        self.assertTrue(chain.endswith("format=nv12,hwupload"))
        self.assertIn("unsharp", chain)

    def test_queue_seriale_chiama_on_poll(self):
        with tempfile.TemporaryDirectory() as td:
            queue = vgpu.RenderQueue(td, "pollkey",
                                     vgpu.plan_segments(240, 240))
            polls = []

            def job_for(i):
                def run(_i, i=i):
                    queue.seg_path(i).write_bytes(b"x" * 20000)
                return run

            queue.run(job_for, workers=1,
                      on_poll=lambda: polls.append(1))
            self.assertEqual(len(polls), 1)


class TestQaBudgetStorage(unittest.TestCase):
    def test_frame_quality_nero_vs_ricco(self):
        black = Image.new("RGB", (120, 120), (0, 0, 0))
        rich = Image.new("RGB", (120, 120), (200, 80, 40))
        d = ImageDraw.Draw(rich)
        for x in range(0, 120, 12):
            d.rectangle([x, 0, x + 6, 120], fill=(40, 180, 220))
        self.assertLess(vgpu.frame_quality_metrics(black)["score"], 40)
        self.assertGreater(vgpu.frame_quality_metrics(rich)["score"],
                           vgpu.frame_quality_metrics(black)["score"])

    def test_storage_e_cleanup_sicuro(self):
        with tempfile.TemporaryDirectory() as td:
            work = Path(td)
            (work / "seg-k-00.mp4").write_bytes(b"x" * 20000)
            (work / "prog-k-00.json").write_text("{}")
            (work / "prev-k-00.jpg").write_bytes(b"y" * 1000)
            (work / "importante.txt").write_text("non toccare")
            st = vgpu.storage_budget(work, budget_mb=1)
            self.assertGreater(st["totale_mb"], 0)
            dry = vgpu.cleanup_intermediates(work, dry_run=True)
            self.assertEqual(sorted(dry["rimossi"]),
                             ["prev-k-00.jpg", "prog-k-00.json"])
            self.assertTrue((work / "prog-k-00.json").exists())
            done = vgpu.cleanup_intermediates(work, dry_run=False)
            self.assertFalse((work / "prog-k-00.json").exists())
            self.assertTrue((work / "seg-k-00.mp4").exists())
            self.assertTrue((work / "importante.txt").exists())

    def test_render_budget_avvisi(self):
        caps = {"worker_consigliati": 1, "ram_disponibile_mb": 200}
        b = vgpu.render_budget({"duration": 36, "fps": 24, "width": 720,
                                "height": 1280}, workers=4,
                               quality="premium", caps=caps, smooth=True)
        self.assertEqual(b["frames"], 864)
        self.assertGreaterEqual(len(b["avvisi"]), 3)
        self.assertGreater(b["secondi_stimati"], 0)

    def test_segment_qa_trend(self):
        import subprocess
        with tempfile.TemporaryDirectory() as td:
            queue = vgpu.RenderQueue(td, "qakey", [(0, 24)])
            subprocess.run(
                ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
                 "testsrc2=s=180x320:r=24:d=1", "-c:v", "libx264",
                 "-pix_fmt", "yuv420p", str(queue.seg_path(0))],
                check=True)
            qa1 = vgpu.segment_qa(td, "qakey", [(0, 24)])
            self.assertIsNotNone(qa1["media"])
            self.assertIsNone(qa1["trend_vs_precedente"])
            qa2 = vgpu.segment_qa(td, "qakey", [(0, 24)])
            self.assertIsNotNone(qa2["trend_vs_precedente"])
            self.assertEqual(len(qa2["storico"]), 2)
            self.assertTrue(Path(qa2["qa_file"]).exists())


if __name__ == "__main__":
    unittest.main()

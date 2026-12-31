"""Test bridge software: detection/routing/fallback/adapter (mock, leggeri).

Nessuna installazione, nessun render: subprocess sempre mockato tranne un
probe ffmpeg minuscolo opzionale se ffmpeg e' presente.
"""
import json
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import software_studio_25d as sw


def fake_env(present_bins=(), present_mods=(), flite=True):
    def which(b):
        return f"/fake/bin/{b}" if b in present_bins else None
    def module(m):
        return m in present_mods
    def runner(cmd, timeout, env):
        if "-filters" in cmd:
            out = " .. flite |->A Synthesize\n" if flite else " .. null V->V\n"
            return {"returncode": 0, "stdout": out, "stderr": ""}
        if "-version" in cmd:
            return {"returncode": 0, "stdout": "ffmpeg version 9.1 test\n",
                    "stderr": ""}
        return {"returncode": 0, "stdout": "ok", "stderr": ""}
    return which, module, runner


class TestDetection(unittest.TestCase):
    def test_solo_ffmpeg_e_pillow_pronti(self):
        which, module, runner = fake_env({"ffmpeg"}, {"PIL"})
        tools = sw.detect_tools(which, module, runner, avail_ram_mb=4000)
        self.assertEqual(tools["ffmpeg"]["status"], "pronto")
        self.assertIn("9.1", tools["ffmpeg"]["version"])
        self.assertEqual(tools["ffmpeg_flite"]["status"], "pronto")
        self.assertEqual(tools["pillow_numpy"]["status"], "pronto")
        for tid in ("blender", "opentoonz", "krita", "natron", "opencv",
                    "kokoro", "piper", "manim", "audacity"):
            self.assertEqual(tools[tid]["status"], "mancante", tid)
        # Verificati davvero in questo ambiente (portable, remake Ep.1):
        for tid in ("blender", "opencv", "pencil2d"):
            self.assertTrue(tools[tid]["verified_here"], tid)
        for tid in ("opentoonz", "krita", "natron", "kokoro", "manim"):
            self.assertFalse(tools[tid]["verified_here"], tid)

    def test_flite_assente_non_finto_pronto(self):
        which, module, runner = fake_env({"ffmpeg"}, set(), flite=False)
        tools = sw.detect_tools(which, module, runner, avail_ram_mb=4000)
        self.assertEqual(tools["ffmpeg_flite"]["status"], "mancante")
        self.assertIn("flite", tools["ffmpeg_flite"]["note_it"])

    def test_troppo_pesante_con_poca_ram(self):
        which, module, runner = fake_env({"ffmpeg", "blender"}, {"PIL"})
        tools = sw.detect_tools(which, module, runner, avail_ram_mb=400)
        self.assertEqual(tools["blender"]["status"], "troppo_pesante")
        self.assertEqual(tools["ffmpeg"]["status"], "pronto")
        # con RAM abbondante Blender presente sarebbe pronto
        tools = sw.detect_tools(which, module, runner, avail_ram_mb=8000)
        self.assertEqual(tools["blender"]["status"], "pronto")

    def test_gui_senza_cli_da_verificare(self):
        which, module, runner = fake_env({"ffmpeg", "audacity", "pencil2d"},
                                         {"PIL"})
        tools = sw.detect_tools(which, module, runner, avail_ram_mb=8000)
        self.assertEqual(tools["audacity"]["status"], "da_verificare")
        # Pencil2D: export CLI verificato via Xvfb -> pronto se presente
        self.assertEqual(tools["pencil2d"]["status"], "pronto")

    def test_catalogo_completo_zero_spesa(self):
        for tid in ("blender", "opentoonz", "synfig", "pencil2d", "krita",
                    "natron", "kdenlive", "shotcut", "audacity", "ffmpeg",
                    "gimp", "inkscape", "imagemagick", "opencv", "manim",
                    "kokoro", "piper", "espeak_ng"):
            t = sw.CATALOG[tid]
            self.assertEqual(t["cost_eur"], 0, tid)
            self.assertTrue(t["license"] and t["install_it"] and t["use_it"], tid)
            self.assertTrue(set(t["phases"]) <= set(sw.PHASES), tid)


class TestRouting(unittest.TestCase):
    def setUp(self):
        which, module, runner = fake_env({"ffmpeg"}, {"PIL"})
        self.tools = sw.detect_tools(which, module, runner, avail_ram_mb=4000)

    def test_fasi_con_ffmpeg(self):
        for phase in ("compositing", "editing", "audio", "export"):
            r = sw.route_phase(phase, self.tools)
            self.assertEqual(r["chosen"], "ffmpeg", phase)

    def test_animazione_fallback_dichiarato(self):
        r = sw.route_phase("animation", self.tools)
        self.assertIsNone(r["chosen"])
        self.assertIn("fallback interno", r["chosen_label_it"])
        self.assertTrue(all(c["status"] == "mancante" for c in r["chain"]))

    def test_voce_flite_con_avviso(self):
        r = sw.route_phase("voice", self.tools)
        self.assertEqual(r["chosen"], "ffmpeg_flite")
        self.assertIn("robotica", r["reason_it"])

    def test_blender_presente_vince_animazione(self):
        which, module, runner = fake_env({"ffmpeg", "blender"}, {"PIL"})
        tools = sw.detect_tools(which, module, runner, avail_ram_mb=8000)
        self.assertEqual(sw.route_phase("animation", tools)["chosen"], "blender")
        # ma con poca RAM torna al fallback, non lo avvia
        tools = sw.detect_tools(which, module, runner, avail_ram_mb=400)
        self.assertIsNone(sw.route_phase("animation", tools)["chosen"])

    def test_fase_invalida_e_piano_completo(self):
        with self.assertRaises(ValueError):
            sw.route_phase("magia", self.tools)
        plan = sw.plan_pipeline(self.tools)
        self.assertEqual([r["phase"] for r in plan], list(sw.PHASES))


class TestGuardie(unittest.TestCase):
    def test_allowlist_e_niente_shell(self):
        with self.assertRaises(sw.AdapterUnavailable):
            sw.run_guarded(["rm", "-rf", "/"], runner=lambda *a: None)
        with self.assertRaises(ValueError):
            sw.run_guarded("ffmpeg -i x", runner=lambda *a: None)

    def test_ram_guard_non_esegue(self):
        called = []
        res = sw.run_guarded(["blender", "-b", "x.blend"], est_ram_mb=2000,
                             avail_ram_mb=400,
                             runner=lambda *a: called.append(a))
        self.assertFalse(res["ran"])
        self.assertEqual(res["error"], "troppo_pesante_ora")
        self.assertEqual(called, [])

    def test_timeout_e_thread_env(self):
        seen = {}
        def runner(cmd, timeout, env):
            seen.update(timeout=timeout, env=env)
            raise subprocess.TimeoutExpired(cmd, timeout)
        res = sw.run_guarded(["ffmpeg", "-i", "x"], timeout_s=7,
                             avail_ram_mb=4000, runner=runner)
        self.assertEqual(res["error"], "timeout")
        self.assertEqual(seen["timeout"], 7)
        self.assertIn(seen["env"]["OMP_NUM_THREADS"], ("1", "2"))

    def test_job_tool_mancante_non_esegue(self):
        which, module, runner = fake_env({"ffmpeg"}, {"PIL"})
        tools = sw.detect_tools(which, module, runner, avail_ram_mb=4000)
        res = sw.run_tool_job("blender", {"input": "a.blend", "output": "o_"},
                              tools=tools, runner=runner, avail_ram_mb=4000)
        self.assertFalse(res["ran"])
        self.assertEqual(res["error"], "tool_non_pronto")


class TestAdapterCommand(unittest.TestCase):
    def test_ffmpeg_costruzioni(self):
        ff = sw.FFmpegAdapter()
        cmd = ff.cmd_encode_frames("f-%05d.png", "out.mp4", fps=24, crf=19)
        self.assertEqual(cmd[0], "ffmpeg")
        self.assertIn("libx264", cmd)
        cmd = ff.cmd_composite_chroma("plate.mp4", "char.mp4", "out.mp4")
        self.assertTrue(any("chromakey=0x00FF00" in c for c in cmd))
        cmd = ff.cmd_xfade("a.mp4", "b.mp4", "out.mp4", offset_s=2.0)
        self.assertTrue(any("xfade=transition=fade" in c for c in cmd))
        cmd = ff.cmd_mix_loudnorm("v.mp4", "m.wav", "out.mp4", voice="voce.wav")
        self.assertTrue(any("loudnorm=I=-14" in c for c in cmd))
        cmd = ff.cmd_contact_sheet("v.mp4", "sheet.png", every_s=2)
        self.assertTrue(any("tile=4x10" in c for c in cmd))
        with self.assertRaises(ValueError):
            ff.cmd_encode_frames("f.png", "o.mp4", fps=999)
        with self.assertRaises(ValueError):
            ff.cmd_xfade("a", "b", "o", transition="esplosione")

    def test_tts_flite_pulisce_testo(self):
        cmd = sw.FFmpegAdapter().cmd_tts_flite("Ciao: sono AION; via!", "v.wav")
        joined = " ".join(cmd)
        self.assertIn("flite=text='Ciao sono AION via", joined)
        self.assertNotIn(";", joined.split("flite=")[1])

    def test_contratti_tool_esterni(self):
        casi = {
            "blender": ({"input": "a.blend", "output": "o_####", "animation": True},
                        ["blender", "-b", "a.blend"]),
            "opentoonz": ({"input": "s.tnz", "output": "o.mp4"}, ["tcomposer"]),
            "synfig": ({"input": "s.sif", "output": "o.gif"}, ["synfig", "-o"]),
            "krita": ({"input": "a.kra", "output": "o.png"}, ["krita", "--export"]),
            "natron": ({"input": "p.ntp", "output": "o.mp4"}, ["NatronRenderer"]),
            "kdenlive": ({"input": "p.mlt", "output": "o.mp4"}, ["melt"]),
            "shotcut": ({"input": "p.mlt", "output": "o.mp4"}, ["melt"]),
            "inkscape": ({"input": "a.svg", "output": "o.png", "width": 720},
                         ["inkscape", "a.svg", "--export-type=png"]),
            "imagemagick": ({"input": "a.png", "output": "o.png", "resize": "50%"},
                            ["magick", "a.png", "-resize"]),
            "manim": ({"input": "s.py", "output": "o.mp4", "scene": "Titolo"},
                      ["manim", "render"]),
            "espeak_ng": ({"output": "v.wav", "text": "Ciao Mirko"},
                          ["espeak-ng", "-v", "it"]),
            "piper": ({"model": "it.onnx", "output": "v.wav", "text": "Ciao"},
                      ["piper", "--model"]),
        }
        for tid, (job, prefix) in casi.items():
            cmd = sw.build_command(tid, job)
            self.assertEqual(cmd[:len(prefix)], prefix, tid)
            self.assertTrue(all(isinstance(c, str) for c in cmd), tid)

    def test_audacity_e_librerie_senza_subprocess(self):
        with self.assertRaises(sw.AdapterUnavailable):
            sw.build_command("audacity", {"input": "a.wav", "output": "o.wav"})
        for tid in ("opencv", "kokoro", "pillow_numpy"):
            with self.assertRaises(sw.AdapterUnavailable):
                sw.build_command(tid, {"input": "a", "output": "o"})
        with self.assertRaises(ValueError):
            sw.build_command("blender", {"input": "a.blend"})  # manca output


class TestRackJson(unittest.TestCase):
    def test_software_rack_compatibile_monitor(self):
        which, module, runner = fake_env({"ffmpeg"}, {"PIL"})
        tools = sw.detect_tools(which, module, runner, avail_ram_mb=4000)
        state = sw.software_rack_status(tools=tools, avail_ram_mb=4000)
        for key in ("job", "mode", "phase", "percent", "status", "log",
                    "preview", "updated_at", "software_rack"):
            self.assertIn(key, state)
        rack = state["software_rack"]
        self.assertEqual(rack["counts"]["pronto"], 3)
        json.dumps(state)  # serializzabile per pannello/monitor
        labels = {t["id"]: t["status_label_it"] for t in rack["tools"]}
        self.assertEqual(labels["ffmpeg"], "PRONTO")
        self.assertEqual(labels["blender"], "mancante")

    def test_status_testo_italiano(self):
        which, module, runner = fake_env({"ffmpeg"}, {"PIL"})
        status = sw.tools_status(which, module, runner, avail_ram_mb=4000)
        text = sw.format_tools_status_it(status)
        self.assertIn("SOFTWARE STUDIO AION", text)
        self.assertIn("Routing fasi", text)
        self.assertIn("Nessuna installazione", text)
        json.dumps(status)


if __name__ == "__main__":
    unittest.main()

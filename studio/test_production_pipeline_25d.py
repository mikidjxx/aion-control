"""Test pipeline produzione 8 fasi: gate, tecniche, animatic, xsheet, crediti."""
import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import production_pipeline_25d as pp
import progress_25d as prog


class PipelineTest(unittest.TestCase):
    def test_otto_fasi_in_ordine_e_ruoli(self):
        self.assertEqual([p["numero"] for p in pp.PHASES], list(range(1, 9)))
        self.assertEqual(pp.PHASE_IDS[2], "animatic")
        self.assertEqual(len(pp.ROLES), 11)
        for role in pp.ROLES.values():
            self.assertTrue(role["input"] and role["output"] and role["qa"])
        for phase in pp.PHASES:
            self.assertTrue(phase["gate"] and phase["ruoli"])

    def test_gate_impedisce_salto_e_revisione_torna_indietro(self):
        job = pp.PipelineJob("corsa", scene=pp.SAMPLE_SCENE)
        with self.assertRaises(pp.PipelineError):
            job.advance({})  # manca storyboard
        job.advance({"pannelli_storyboard": "sb.png"})
        job.advance({"scratch_track": "s.wav"})
        state = job.revise("timing lento")  # animatic -> scrittura
        self.assertEqual(state["production_phase"], "scrittura_storyboard")
        self.assertEqual(state["revisioni"], 1)

    def test_scene_tagliate_mai_animate(self):
        panels = pp.script_to_panels(pp.SAMPLE_SCENE)
        job = pp.PipelineJob("x", scene=pp.SAMPLE_SCENE)
        self.assertEqual(job.live_state()["scene_tagliate"], 1)
        rows = pp.xsheet(panels)
        self.assertNotIn("P04", {r["pannello"] for r in rows})
        self.assertTrue(all(r["camera"] for r in rows))

    def test_tecniche_selettore_e_timing(self):
        self.assertEqual(pp.select_technique("pupazzi di plastilina a scatti"), "stop_motion")
        self.assertEqual(pp.select_technique({"tecnica": "tradizionale"}), "tradizionale")
        self.assertEqual(pp.select_technique("rotoscoping dal vero"), "rotoscoping")
        self.assertEqual(pp.select_technique("corsa semplice"), "cut_out")
        stepped = pp.technique_timing("stop_motion", 9)
        self.assertEqual(stepped, [0, 0, 0, 3, 3, 3, 6, 6, 6])
        self.assertEqual(pp.technique_timing("cut_out", 4), [0, 1, 2, 3])

    def test_rotoscoping_traccia_riferimento(self):
        poses = pp.motion_trace([{"t": 0, "x": 0, "y": 10, "angolo": 0},
                                 {"t": 1, "x": 100, "y": 30, "angolo": 20}], fps=10)
        self.assertEqual(len(poses), 11)
        self.assertAlmostEqual(poses[0]["x"], 0)
        self.assertAlmostEqual(poses[-1]["x"], 100)
        with self.assertRaises(ValueError):
            pp.motion_trace([{"t": 0, "x": 0, "y": 0}])

    def test_competenze_palette_prospettiva_principi_scadenze(self):
        self.assertEqual(len(pp.PRINCIPLES_12), 12)
        self.assertNotEqual(pp.palette("inverno", "mattina")["terreno"],
                            pp.palette("estate", "tramonto")["terreno"])
        guides = pp.perspective_guides(640, 360)
        self.assertTrue(guides["fughe"] and guides["terzi"]["verticali"])
        plan = pp.deadline_plan(10)
        self.assertEqual(len(plan), 8)
        self.assertAlmostEqual(plan[-1]["fine_giorno"], 10.0, places=1)

    def test_xsheet_json_csv_e_crediti(self):
        rows = pp.xsheet(pp.script_to_panels(pp.SAMPLE_SCENE), tecnica="stop_motion")
        self.assertTrue(any(r["pose"] == "tenuta" for r in rows))
        self.assertTrue(any(r["sfx_livello_separato"] for r in rows))
        with tempfile.TemporaryDirectory() as tmp:
            out = pp.xsheet_export(rows, Path(tmp) / "x.json", Path(tmp) / "x.csv")
            self.assertEqual(len(json.loads(Path(out["json"]).read_text())), len(rows))
            self.assertEqual(len(list(csv.DictReader(Path(out["csv"]).open()))), len(rows))
        cred = pp.credits(post_credits=True)
        self.assertIn("Key animator", cred["testo"])
        self.assertIsNotNone(cred["post_credits"])
        self.assertIsNone(pp.credits()["post_credits"])

    def test_live_monitor_fase_e_troupe(self):
        job = pp.PipelineJob("corsa")
        reporter = prog.ProgressReporter(job="t")
        state = reporter.update(pipeline_state=job.live_state(), force=True)
        self.assertEqual(state["production_phase"], "scrittura_storyboard")
        self.assertEqual(state["crew_role"], "Storyboard artist")
        self.assertEqual(state["tecnica"], "cut_out")

    def test_prova_leggera_animatic_e_artefatti(self):
        scene = [dict(s, durata=0.6) for s in pp.SAMPLE_SCENE[:2]]
        with tempfile.TemporaryDirectory() as tmp:
            manifest = pp.run_proof(tmp, scene=scene)
            for name in ("storyboard", "animatic", "final_contact", "model_sheet",
                         "color_script", "xsheet_json", "xsheet_csv", "credits",
                         "background", "manifest"):
                self.assertTrue(Path(manifest["files"][name]).exists(), name)
            self.assertGreater(Path(manifest["files"]["animatic"]).stat().st_size, 2000)
            self.assertEqual(manifest["stato_live"]["production_phase"], "completata")
            self.assertEqual(len(manifest["storia_fasi"]), 8)


if __name__ == "__main__":
    unittest.main()

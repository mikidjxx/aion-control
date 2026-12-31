"""Test del parser descrizione (specchio di tests/describe-plan.test.mjs)."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import describe_25d as describe  # noqa: E402


class DescribeExamplesTest(unittest.TestCase):
    def test_example_arena_special_move(self):
        p = describe.parse_description(
            "cavernicolo contro gorilla nell'arena, vince il cavernicolo "
            "con una mossa speciale, 25 secondi")
        self.assertEqual(p["mode"], "arena")
        self.assertEqual((p["human"], p["monster"]), ("cavernicolo", "gorilla"))
        self.assertEqual(p["setting"]["id"], "arena")
        self.assertEqual(p["winner"]["id"], "cavernicolo")
        self.assertEqual(p["special_move"], "mossa speciale")
        self.assertEqual(p["duration"], 25)
        self.assertEqual(p["params"]["winner"], "umano")
        self.assertEqual(p["beats"][-1]["until"], 25)
        self.assertIsNone(p["question"])

    def test_example_volcano_photo_finish(self):
        p = describe.parse_description(
            "gara nel vulcano, il criceto vince al fotofinish")
        self.assertEqual(p["mode"], "gara")
        self.assertEqual(p["setting"]["id"], "vulcano")
        self.assertEqual(p["winner"]["id"], "criceto")
        self.assertIn("fotofinish", p["outcome"])
        self.assertEqual(p["params"]["theme"], "vulcano")
        self.assertTrue(p["params"]["replay"])

    def test_example_hunt_episode_roles(self):
        p = describe.parse_description(
            "episodio caccia: due cavernicoli, bufalo, tigre che guarda, "
            "scimmie che rubano la preda")
        self.assertEqual((p["mode"], p["template"]), ("cartone", "caccia"))
        by_id = {c["id"]: c for c in p["characters"]}
        self.assertEqual(by_id["cavernicolo"]["count"], 2)
        self.assertEqual(by_id["bufalo"]["role"], "preda")
        self.assertEqual(by_id["tigre"]["role"], "osserva e aspetta")
        self.assertEqual(by_id["scimmie"]["role"], "rubano la preda")
        self.assertNotIn("gorilla", by_id)
        self.assertEqual(p["params"]["story_template"], "caccia")
        # I metadati job portano descrizione + piano (senza params annidati).
        self.assertIn("caccia", p["params"]["description"])
        self.assertEqual(p["params"]["plan"]["template"], "caccia")
        self.assertNotIn("params", p["params"]["plan"])

    def test_variants_typos_numbers_loser(self):
        typo = describe.parse_description(
            "caverniccolo contro gorila, vince il gorila, venticinque secondi")
        self.assertEqual((typo["mode"], typo["winner"]["id"], typo["duration"]),
                         ("arena", "gorilla", 25))
        lose = describe.parse_description(
            "cavaliere contro drago di notte, perde il cavaliere, "
            "mezzo minuto, orizzontale")
        self.assertEqual(lose["winner"]["id"], "drago")
        self.assertEqual((lose["lighting"], lose["duration"], lose["format"]),
                         ("notte", 30, "orizzontale"))
        duck = describe.parse_description(
            "corsa nelle caramelle, la papera vince con lo scatto finale, "
            "divertente, corto")
        self.assertEqual((duck["mode"], duck["winner"]["id"], duck["duration"]),
                         ("gara", "papera", 15))
        contest = describe.parse_description("gara di ballo nelle caramelle")
        self.assertEqual(contest["template"], "contest")

    def test_never_blocks_and_overrides(self):
        vague = describe.parse_description("fai un video bello")
        self.assertEqual(vague["mode"], "presentazione")
        self.assertTrue(vague["question"]["options"])
        answered = describe.parse_description(
            "fai un video bello", vague["question"]["options"][1]["overrides"])
        self.assertEqual(answered["mode"], "gara")
        chips = describe.parse_description(
            "gara nel vulcano, il criceto vince al fotofinish",
            {"duration": 15, "format": "quadrato", "winner": "papera"})
        self.assertEqual((chips["duration"], chips["format"],
                          chips["winner"]["id"]), (15, "quadrato", "papera"))

    def test_direct_brief_parity_and_plan(self):
        import autonomous_tools_25d as auto
        out = auto.direct("arena cavaliere contro drago, vince il mostro, "
                          "notte, 20 secondi")
        self.assertEqual(out["params"]["human"], "cavaliere")
        self.assertEqual(out["params"]["winner"], "mostro")
        self.assertEqual(out["plan"]["mode"], "arena")
        self.assertGreater(len(out["shot_list"]), 10)
        hunt = auto.direct("episodio caccia cavernicolo contro gorilla, "
                           "chi mangia stasera, 25 secondi")
        self.assertEqual(hunt["params"]["story_template"], "caccia")

    def test_cli_json_and_plan_only(self):
        out = subprocess.run(
            [sys.executable, str(HERE / "describe_25d.py"), "--brief",
             describe.EXAMPLES[1], "--json"],
            capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        plan = json.loads(out.stdout)
        self.assertEqual(plan["winner"]["id"], "criceto")
        out = subprocess.run(
            [sys.executable, str(HERE / "autonomous_25d.py"), "--brief",
             describe.EXAMPLES[0], "--plan-only"],
            capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        data = json.loads(out.stdout)
        self.assertEqual(data["plan"]["duration"], 25)
        self.assertEqual(data["params"]["winner"], "umano")
        self.assertTrue(data["shot_list"])

    def test_params_renderable_by_engine_validate(self):
        import autonomous_25d as engine
        for example in describe.EXAMPLES:
            plan = describe.parse_description(example)
            p = engine.validate(plan["params"])  # non deve esplodere
            self.assertEqual(p["mode"], plan["mode"])


if __name__ == "__main__":
    unittest.main()

import unittest

from movement_levels_25d import BEATS, LEVELS, choreography, motion_qa


class MovementLevelsTest(unittest.TestCase):
    def test_levels_l0_l5(self):
        self.assertEqual(sorted(LEVELS), ["L0", "L1", "L2", "L3", "L4", "L5"])
        self.assertEqual(len(BEATS), 4)

    def test_choreography_character_moves_every_beat(self):
        for i, beat in enumerate(BEATS):
            samples = [choreography(i, beat["dur"] * k / 20) for k in range(21)]
            dy = [s["hamster_dy"] for s in samples]
            self.assertGreater(max(dy) - min(dy), 0.01, beat["name"])
            self.assertTrue(all(abs(s["arm_wave"]) <= 1.01 for s in samples))
            # camera follows hero root, opposite sign, never random shake
            for s in samples:
                self.assertAlmostEqual(s["cam_dx"], -0.45 * s["hamster_dx"])

    def test_qa_rejects_environment_only(self):
        qa = motion_qa(char_energy=2.0, env_energy=2.5, face_energy=1.0,
                       contact_energy=0.8, root_sign_flips_per_s=1.0,
                       frozen_ratio=0.0)
        self.assertFalse(qa["pass"])
        self.assertTrue(any("ambiente domina" in r for r in qa["reasons"]))

    def test_qa_rejects_frozen_and_confused(self):
        qa = motion_qa(0.5, 0.1, 0.05, 0.02, 6.0, 0.4)
        self.assertFalse(qa["pass"])
        self.assertGreaterEqual(len(qa["reasons"]), 4)

    def test_qa_passes_move_in_action(self):
        qa = motion_qa(3.8, 0.9, 1.8, 1.2, 1.5, 0.0)
        self.assertTrue(qa["pass"], qa)
        self.assertLess(qa["env_char_ratio"], 0.85)


if __name__ == "__main__":
    unittest.main()

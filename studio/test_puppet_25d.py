"""Small software fixture for the soft puppet and the layers, not a production cartoon."""
import json
import tempfile
import unittest
import wave
from pathlib import Path
try:
    import cv2
    import numpy as np
except ImportError:
    raise unittest.SkipTest("opencv and numpy are not installed")
import cut_25d
import puppet_25d


class Puppet(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)
        figure = np.zeros((320, 180, 4), np.uint8)
        figure[60:300, 70:110] = (40, 60, 200, 255)
        cv2.imwrite(str(self.folder / "figure.png"), figure)
        cv2.imwrite(str(self.folder / "background.png"), np.full((320, 180, 3), (160, 120, 60), np.uint8))

    def scene(self, **more):
        path = self.folder / "s01.json"
        path.write_text(json.dumps({"duration": .5, "figure": "figure.png", "background": "background.png", **more}))
        return path

    def test_a_bend_moves_the_figure_and_leaves_no_copy_behind(self):
        bend = {"pivot": [90, 300], "area": [[0, 0], [180, 0], [180, 320], [0, 320]], "soft": 2, "keys": [[0, 0, 0, 0], [.4, 40, 0, 0]]}
        film = list(puppet_25d.frames(self.scene(bends=[bend])))
        self.assertEqual((len(film), film[0].shape), (12, (1920, 1080, 3)))
        red = lambda f: np.flatnonzero(f[960, :, 0].astype(int) - f[960, :, 2] > 90)
        self.assertGreater(red(film[-1]).min(), red(film[0]).min() + 200)
        self.assertAlmostEqual(len(red(film[-1])), len(red(film[0])), delta=12)

    def test_a_figure_at_the_edge_is_not_stretched_by_the_camera(self):
        figure = np.zeros((320, 180, 4), np.uint8)
        figure[60:300, 0:40] = (40, 60, 200, 255)
        cv2.imwrite(str(self.folder / "figure.png"), figure)
        film = list(puppet_25d.frames(self.scene(camera=[[0, -30, 0, 1]])))
        self.assertAlmostEqual(int((film[0][960, :, 0] > 150).sum()), 40 * 6, delta=12)

    def test_blink_and_mouth_change_only_their_moment(self):
        film = list(puppet_25d.frames(self.scene(blinks=[{"eye": [90, 100, 10, 6], "times": [.1]}],
                                                 mouth={"at": [90, 140], "width": 16, "levels": [[0, 0], [.35, 0], [.45, 1]]})))
        still = film[0].astype(int)
        moved = lambda i, y0, y1: np.abs(film[i].astype(int) - still)[y0 * 6:y1 * 6].max() > 40
        self.assertEqual((moved(5, 90, 112), moved(5, 130, 155)), (True, False))
        self.assertEqual((moved(11, 90, 112), moved(11, 130, 155)), (False, True))

    def test_the_mouth_follows_the_voice(self):
        with wave.open(str(self.folder / "v.wav"), "wb") as f:
            f.setnchannels(1); f.setsampwidth(2); f.setframerate(12000)
            f.writeframes(np.concatenate([np.zeros(6000), np.sin(np.arange(6000)) * 9000]).astype(np.int16).tobytes())
        levels = puppet_25d.loudness(self.folder / "v.wav", 1)
        at = lambda t: np.interp(t, [k[0] for k in levels], [k[1] for k in levels])
        self.assertLess(at(1.2), .05)
        self.assertGreater(at(1.8), .8)

    def test_files_outside_the_scene_are_refused(self):
        with self.assertRaises(ValueError):
            next(puppet_25d.frames(self.scene(figure="../figure.png")))

    def test_small_holes_in_a_character_are_closed(self):
        alpha = np.zeros((400, 400), np.float32)
        alpha[50:350, 50:350] = 1
        alpha[100:106, 100:106] = 0
        alpha[200:300, 200:300] = 0
        done = cut_25d.solid(alpha)
        self.assertEqual((done[103, 103], done[250, 250], done[10, 10]), (1, 0, 0))


if __name__ == "__main__":
    unittest.main()

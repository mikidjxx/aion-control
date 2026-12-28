import unittest,tempfile
from pathlib import Path
from lighting_25d import light_layer
from physics_25d import ballistic
from motion_memory import save,load
from facial_25d import eye_assets,blink_keys
from particles_25d import particles
class Extensions(unittest.TestCase):
    def test_assets(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(len(eye_assets(d)),3)
            self.assertEqual(len(particles(d,2,count=4)),4)
            self.assertTrue(Path(d,light_layer(d,(64,64),(32,32),30)["image"]).exists())
            self.assertEqual(len(blink_keys(0,0,20,1)),4)
    def test_physics(self):
        k=ballistic(2,(0,0),(10,0),floor=100)
        self.assertTrue(all(v[2]<=100 for v in k))
    def test_memory(self):
        with tempfile.TemporaryDirectory() as d:
            recipe={"duration":2}
            self.assertEqual(load(d,save(d,recipe)),recipe)
if __name__=="__main__": unittest.main()

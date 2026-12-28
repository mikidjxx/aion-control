"""Small software fixture, not a production cartoon."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from PIL import Image,ImageDraw
from facial_25d import eye_assets,blink_keys
from lighting_25d import light_layer
from particles_25d import particles
from physics_25d import ballistic
from motion_memory import load
from camera_25d import camera_track
from continuity_25d import fingerprint,compare

class Workshop(unittest.TestCase):
    def test_local_workshop(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            img=Image.new("RGBA",(32,32),(230,90,35,255))
            img.save(p/"body.png")
            eye_assets(p,size=(40,24))
            f=particles(p,2,size=(160,240),kind="embers",count=4)
            f.append(light_layer(p,(160,240),(80,70),80))
            rig={"size":[160,240],"duration":2,
                 "camera":camera_track(2,[0,0],[8,0]),
                 "background":[29,45,56,255],
                 "joints":[{"name":"body","image":"body.png","keys":ballistic(2,[40,30],[30,0],floor=160)},
                           {"name":"eye","parent":"body","image":"eye.png","keys":[[0,0,-12,0]]},
                           {"name":"lid","parent":"body","image":"lid.png","keys":blink_keys(0,-12,24,.5)}],
                 "front_layers":f}
            (p/"s01.rig.json").write_text(json.dumps(rig))
            workshop=Path(__file__).with_name("workshop.py")
            result=json.loads(subprocess.check_output([sys.executable,str(workshop),"render25d",str(p)],text=True))
            self.assertEqual(result[0]["status"],"technical_pass",result)
            self.assertEqual(load(p/"motion_memory",result[0]["recipe_id"]),rig)
            self.assertTrue((p/"s01.mp4").exists())
            hashes=fingerprint(p,["body.png","eye.png"])
            self.assertEqual(compare(hashes,fingerprint(p,["body.png","eye.png"])),[])
if __name__=="__main__": unittest.main()

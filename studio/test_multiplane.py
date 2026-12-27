"""Offline smoke test: articulated child follows parent and a real MP4 is encoded."""
import json, tempfile, subprocess, unittest
from pathlib import Path
from PIL import Image, ImageChops
from rig2d import compile_rig
from multiplane import render

class Smoke(unittest.TestCase):
    def test_rig_and_video(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            Image.new("RGBA",(20,10),(255,100,20,255)).save(p/"part.png")
            cfg={"size":[160,240],"duration":1,"joints":[
                {"name":"body","keys":[[0,50,100,0],[1,90,100,90]]},
                {"name":"limb","parent":"body","image":"part.png","pivot":[0,5],"keys":[[0,20,0,0],[1,20,0,0]]}]}
            scene=compile_rig(cfg)
            k=scene["layers"][0]["keys"]
            self.assertAlmostEqual(k[0][1],70)
            self.assertAlmostEqual(k[-1][1],90)
            self.assertAlmostEqual(k[-1][2],120)
            (p/"scene.json").write_text(json.dumps(scene))
            render(p/"scene.json",p/"s01.mp4")
            raw=subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=width,height,nb_frames","-of","json",str(p/"s01.mp4")])
            stream=json.loads(raw)["streams"][0]
            self.assertEqual((stream["width"],stream["height"],int(stream["nb_frames"])),(160,240,24))
            frames=subprocess.check_output(["ffmpeg","-v","error","-i",str(p/"s01.mp4"),"-f","rawvideo","-pix_fmt","rgb24","-"])
            n=160*240*3
            a=Image.frombytes("RGB",(160,240),frames[:n])
            b=Image.frombytes("RGB",(160,240),frames[-n:])
            self.assertIsNotNone(ImageChops.difference(a,b).getbbox())

if __name__=="__main__": unittest.main()

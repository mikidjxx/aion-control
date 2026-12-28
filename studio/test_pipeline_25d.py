import unittest,tempfile,json,subprocess
from pathlib import Path
from PIL import Image
from batch_25d import batch
from asset_registry import register,resolve

class Pipeline(unittest.TestCase):
    def test_pipeline(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            asset=p/"body.png"
            Image.new("RGBA",(64,64),(220,130,40,255)).save(asset)
            digest=register(p/"registry",asset,{"role":"test"})
            self.assertEqual(resolve(p/"registry",digest).read_bytes(),asset.read_bytes())
            rig={"size":[160,240],"duration":2,"joints":[{"name":"body","image":"body.png","motion":{"name":"run_body","base":[50,100,0],"drift":[30,0,0]},"actions":[{"kind":"jump","start":0.5,"end":1.5,"offset":[0,-30,0]}]}]}
            (p/"s01.rig.json").write_text(json.dumps(rig))
            result=batch(p)
            self.assertEqual(result[0]["status"],"technical_pass",result)
            clip=p/"s01.mp4"
            data=json.loads(subprocess.check_output(["ffprobe","-v","error","-count_frames","-select_streams","v:0","-show_entries","stream=nb_read_frames","-of","json",str(clip)]))
            self.assertEqual(int(data["streams"][0]["nb_read_frames"]),48)
            self.assertEqual(batch(p)[0]["status"],"existing_preserved")

if __name__=="__main__": unittest.main()

"""Synthetic chase diagnostic, not final artwork. Run in the local laboratory."""
import json,sys
from pathlib import Path
from PIL import Image,ImageDraw
from render_25d import main
from qa_25d import inspect

def demo(folder):
    p=Path(folder);p.mkdir(parents=True,exist_ok=True)
    def asset(name,size,draw):
        im=Image.new("RGBA",size);draw(ImageDraw.Draw(im));im.save(p/name)
    asset("forest.png",(800,1024),lambda d:(d.rectangle((0,0,800,1024),fill="#78969b"),[d.polygon([(x,800),(x+50,100),(x+100,800)],fill="#456c60") for x in range(0,800,110)],d.rectangle((0,800,800,1024),fill="#354b39")))
    asset("body.png",(180,100),lambda d:d.ellipse((0,0,179,99),fill="#71934e"))
    asset("head.png",(100,70),lambda d:(d.rounded_rectangle((0,0,99,69),15,fill="#71934e"),d.ellipse((70,12,80,22),fill="black")))
    asset("leg.png",(35,100),lambda d:d.rounded_rectangle((0,0,34,99),12,fill="#4b6938"))
    joints=[]
    for name,x,y,phase in [("rex",70,650,0),("runner",290,720,1)]:
        joints.append({"name":name,"image":"body.png","motion":{"name":"run_body","base":[x,y,0],"drift":[30,0,0],"phase":phase}})
        joints.append({"name":name+"_head","parent":name,"image":"head.png","motion":{"name":"head_scan","base":[85,-55,0],"strength":0.3}})
        for i in range(2):
            joints.append({"name":name+"_leg"+str(i),"parent":name,"image":"leg.png","pivot":[17,5],"motion":{"name":"run_leg","base":[-35+i*65,35,0],"phase":phase+i*3.14159}})
    cfg={"size":[576,1024],"duration":5,"camera":[[0,0,0,0],[5,100,0,0]],"back_layers":[{"image":"forest.png","depth":0.3,"keys":[[0,288,512,0]]}],"joints":joints}
    rig=p/"chase.rig.json";rig.write_text(json.dumps(cfg))
    main(rig,p/"chase.mp4")
    print(json.dumps(inspect(p/"chase.mp4"),indent=2))
if __name__=="__main__": demo(sys.argv[1])

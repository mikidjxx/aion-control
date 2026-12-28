import json
def cues(path):
    data=json.load(open(path,encoding="utf-8"))
    out=[]
    for cue in data["mouthCues"]:
        start,end=float(cue["start"]),float(cue["end"])
        if start<0 or end<=start: raise ValueError("cue")
        out.append({"start":start,"end":end,"sprite":"mouth_"+cue["value"]+".png"})
    return out

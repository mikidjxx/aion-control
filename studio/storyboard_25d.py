def storyboard(scenes):
    out=[];t=0
    for i,s in enumerate(scenes):
        d=float(s["duration"])
        if not 0<d<=30: raise ValueError("scene duration")
        out.append({**s,"id":f"s{i+1:02}","start":t,"end":t+d});t+=d
    return out

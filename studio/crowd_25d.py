import copy,random
def crowd(template,count,area,seed=42):
    if not 1<=count<=64: raise ValueError("count")
    r=random.Random(seed);out=[]
    for i in range(count):
        layer=copy.deepcopy(template);x=r.uniform(area[0],area[2]);y=r.uniform(area[1],area[3])
        layer["keys"]=[[t,px+x,py+y,a] for t,px,py,a in layer["keys"]]
        out.append(layer)
    return out

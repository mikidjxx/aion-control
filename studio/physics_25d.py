import math
def ballistic(duration,origin,velocity,gravity=300,floor=900,bounce=.3):
    if not 0<duration<=30 or gravity<0 or not 0<=bounce<=1: raise ValueError("Invalid physics")
    x,y=origin;vx,vy=velocity;out=[]
    for i in range(math.ceil(duration*24)+1):
        out.append([i/24,x,y,0])
        x+=vx/24;vy+=gravity/24;y+=vy/24
        if y>floor:
            y=floor;vy=-abs(vy)*bounce
            if abs(vy)<gravity/24: vy=0
    return out

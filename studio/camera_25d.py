def camera_track(duration,start,end):
    if not 0<duration<=30: raise ValueError("duration")
    return [[0,*start,0],[duration,*end,0]]

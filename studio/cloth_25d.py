import math
def sway(duration,base,amplitude=12,frequency=1,phase=0):
    return [[i/24,base[0],base[1],base[2]+amplitude*math.sin(2*math.pi*frequency*i/24+phase)] for i in range(math.ceil(duration*24)+1)]

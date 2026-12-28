from particles_25d import particles
from atmosphere_25d import fog
def weather(folder,duration,size,kind):
    if kind=="rain": return particles(folder,duration,size,kind="rain")
    if kind=="fog": return [fog(folder,size)]
    if kind=="clear": return []
    raise ValueError("Unknown weather")

def overlaps(a,b):
    return a[0]<b[2] and b[0]<a[2] and a[1]<b[3] and b[1]<a[3]
def contacts(boxes):
    return [(a,b) for i,a in enumerate(boxes) for b in list(boxes)[i+1:] if overlaps(boxes[a],boxes[b])]

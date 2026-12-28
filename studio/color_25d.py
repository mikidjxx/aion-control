from PIL import Image,ImageEnhance
def grade(source,target,saturation=1,contrast=1,brightness=1):
    im=Image.open(source).convert("RGBA");alpha=im.getchannel("A")
    for cls,value in [(ImageEnhance.Color,saturation),(ImageEnhance.Contrast,contrast),(ImageEnhance.Brightness,brightness)]:
        if not 0<=value<=3: raise ValueError("grade range")
        im=cls(im).enhance(value)
    im.putalpha(alpha);im.save(target)

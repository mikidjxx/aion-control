from PIL import Image,ImageFilter
def shadow(source,target,opacity=.4,blur=8):
    im=Image.open(source).convert("RGBA")
    a=im.getchannel("A").filter(ImageFilter.GaussianBlur(blur)).point(lambda x:int(x*opacity))
    out=Image.new("RGBA",im.size,(0,0,0,0));out.putalpha(a);out.save(target)

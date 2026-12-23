import sys
from PIL import Image
o,*f=sys.argv[1:];ims=[Image.open(x).convert('RGB') for x in f];h=960
ims=[m.resize((m.width*h//m.height,h)) for m in ims]
W=sum(m.width for m in ims);c=Image.new('RGB',(W,h));x=0
for m in ims:c.paste(m,(x,0));x+=m.width
c.save(o,quality=88)

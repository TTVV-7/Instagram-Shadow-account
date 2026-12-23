# hook = solid then x-ray, a scan line sweeping down the road between them
import os,shutil,json
from PIL import Image,ImageDraw,ImageFilter
F='final/hook/clip-0';shutil.rmtree('final/hook',ignore_errors=True);os.makedirs(F);json.dump({"clips":[{"place":""}]},open('final/hook/montage.json','w'))
W,H=1080,1920
for f in range(205):
    t=f/30;x=f'final/{"xray" if f>=66 else "xrayA"}/clip-0/{f:04d}.jpg';s=f'final/solid/clip-0/{f:04d}.jpg'
    k=(t-1.35)/1.15
    if k<=0: shutil.copy(s,f'{F}/{f:04d}.jpg');continue
    if k>=1: shutil.copy(x,f'{F}/{f:04d}.jpg');continue
    y=int(H*(k*k*(3-2*k))*1.0)
    a,b=Image.open(s).convert('RGB'),Image.open(x).convert('RGB')
    m=Image.new('L',(W,H),0);ImageDraw.Draw(m).rectangle((0,0,W,y),fill=255)
    o=Image.composite(b,a,m).convert('RGBA')
    g=Image.new('RGBA',(W,H),(0,0,0,0));d=ImageDraw.Draw(g)
    for i in range(90,0,-3): d.rectangle((0,y-i,W,y+i//3),fill=(80,240,215,int(110*(1-i/90)**1.6)))
    d.rectangle((0,y-4,W,y+4),fill=(230,255,250,255))
    o.alpha_composite(g);o.convert('RGB').save(f'{F}/{f:04d}.jpg',quality=94)

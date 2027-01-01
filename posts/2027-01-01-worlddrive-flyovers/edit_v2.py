import sys, glob, math, subprocess, wave, os
import numpy as np, json
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
W_,H_,FPS=1080,1920,30
R=os.path.dirname(os.path.abspath(__file__))
IG='/home/user/Instagram-Shadow-account/tools'
def font(w,s): return ImageFont.truetype(f'/usr/share/fonts/opentype/inter/InterDisplay-{w}.otf',s)
EMO=ImageFont.truetype('/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf',109)
END=23.0
BEAT=0.5
clamp=lambda x:max(0.0,min(1.0,x))
ease=lambda x:(lambda x:x*x*(3-2*x))(clamp(x))
def back(x):
    x=clamp(x)-1; return 1+2.4*x**3+1.4*x**2
yy,xx=np.mgrid[0:H_,0:W_].astype(np.float32)
VIG=(1-0.34*np.clip((((xx-W_/2)/(W_*0.75))**2+((yy-H_/2)/(H_*0.62))**2)-0.35,0,1))[...,None]
del yy,xx
def grade(im):
    im=ImageEnhance.Color(im).enhance(1.18); im=ImageEnhance.Contrast(im).enhance(1.07)
    sm=im.resize((270,480),Image.BILINEAR)
    a=np.asarray(sm,np.float32); hi=np.clip(a-170,0,255)*2.2
    glow=Image.fromarray(np.clip(hi,0,255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(9)).resize((W_,H_),Image.BILINEAR)
    b=np.asarray(im,np.float32); g=np.asarray(glow,np.float32)*0.32
    b=255-(255-b)*(255-g)/255
    b=b*VIG*np.array([1.03,1.0,0.96],np.float32)
    return Image.fromarray(np.clip(b,0,255).astype(np.uint8))
def zoom(im,z,cy=0.5,dx=0):
    w,h=W_/z,H_/z; x=(W_-w)/2+dx; y=(H_-h)*cy
    x=max(0,min(W_-w,x))
    return im.resize((W_,H_),Image.BICUBIC,box=(x,y,x+w,y+h))
def blur_x(a,n):
    if n<2: return a
    c=np.cumsum(np.concatenate([np.repeat(a[:,:1],n//2+1,1),a,np.repeat(a[:,-1:],n//2,1)],1).astype(np.int32),axis=1)
    return ((c[:,n:]-c[:,:-n])//n)[:,:W_].astype(np.uint8)

# id, frames, start, end, source span, zoom, focus y, transition INTO it, speed ramp
SHOTS=[
 ('am','h/am',0.0,2.5,(0,.9),(1.04,1.04),0.5,None,0),
 ('fu','h/fu',2.5,3.5,(0,.8),(1.03,1.08),0.5,'spin',0),
 ('g1',None,3.5,4.5,(0,1),(1,1),0.5,'zoom',0),
 ('mv','h/mv',4.5,6.5,(0,1),(1.03,1.06),0.5,'zoom',0),
 ('bo','h/bo',6.5,8.5,(0,1),(1.03,1.06),0.5,'spin',0),
 ('g2',None,8.5,9.5,(0,1),(1,1),0.5,'zoom',0),
 ('lg','h/lg',9.5,11.0,(0,.6),(1.03,1.03),0.5,'zoom',0),
 ('dt','h/dt',11.0,12.5,(0,.85),(1.03,1.08),0.5,'slice',0),
 ('como','g/d3/clip-0',12.5,14.5,(0,1),(1.04,1.12),0.6,'flash',0.65),
 ('sh','g/h310/clip-0',14.5,16.5,(0,.7),(1.04,1.12),0.6,'whip',0.5),
 ('ex','g/s13/clip-0',16.5,17.5,(0,1),(1.04,1.22),0.42,'spin',0.5),
 ('grid',None,17.5,18.5,(0,1),(1,1),0.5,'flash',0),
 ('end','f/end',18.5,END,(0,1),(1.05,1.12),0.5,'slice',0),
]
PLACES={'am':'Amalfi · Italy','fu':'Furore · Amalfi Coast','lg':'Vancouver · Canada','dt':'Vancouver · Canada','como':'Lake Como · Italy','sh':'Shibuya · Tokyo','ex':'North Vancouver · Canada'}
# giant words that sit behind the hills: shot, from, to, lines
BEHIND=[('am',1.0,2.5,['SO WE','FLEW THERE']),('lg',9.55,11.0,['REAL','HILLS'])]
CAPS=[(-0.4,1.0,'YOU|*ASKED.',200),(2.55,3.5,'THE *AMALFI|*COAST.',118),(3.55,4.45,'NEXT STOP:|*ROMANIA',118),
 (8.55,9.45,'NEXT STOP:|*CANADA',118),(11.05,12.45,'REAL|*BUILDINGS.',160),(12.6,14.45,'WALLS YOU CAN|*WRECK.',118),(14.6,16.45,'ROADS LIKE|*MIRRORS.',130),
 (16.55,17.45,'AND|*SIGNS.',180),(18.55,20.55,'THIS IS|*WORLDDRIVE.APP',96),(20.65,END,'COMMENT WHAT YOU|WANT TO SEE IN THE|GAME *NEXT.',80)]
CHATS=[(0.25,2.4,'“take the pickup to the Amalfi coast”',None),(4.7,6.4,'“Mihai voda | Romania','🇷🇴'),(6.7,8.4,'“Bolintin deal | Romania','🇷🇴'),
 (9.65,10.95,'“can you add LiDAR terrain”',None),(11.1,12.4,'“Every real footprint”',None),(12.7,14.4,'“add walls like the ones from real life”',None),
 (14.7,16.4,'“turn the road into a mirror”',None),(16.6,17.45,'“Add signs.”',None)]
FRAMES={s[0]:sorted(glob.glob(f'{R}/{s[1]}/*.jpg')) for s in SHOTS if s[1]}
for k,v in FRAMES.items():
    if not v: sys.exit('no frames '+k)
PINS={k:json.load(open(f'{R}/h/{k}/pins.json')) for k in ('mv','bo')}

# ---- globe between countries, from the game's own Earth picture
TEX=np.asarray(Image.open('/home/user/Neptune-digital-twin/drive/public/earth/colour-2048.webp').convert('RGB'),np.float32)
TH,TW=TEX.shape[:2]
STARS=np.random.default_rng(2).uniform(0,1,(900,3))
AMALFI,ROMANIA,VAN=(40.63,14.60),(44.44,25.82),(49.28,-123.12)
def vec(lat,lon):
    a,o=math.radians(lat),math.radians(lon); return np.array([math.cos(a)*math.sin(o),math.sin(a),math.cos(a)*math.cos(o)])
def slerp(a,b,k):
    w=math.acos(max(-1,min(1,float(a@b)))); return (math.sin((1-k)*w)*a+math.sin(k*w)*b)/math.sin(w)
def globe(a,b,p,names):
    A,B=vec(*a),vec(*b); k=ease((p-0.05)/0.85); c=slerp(A,B,k)
    far=math.acos(max(-1,min(1,float(A@B))))
    zoomR=1-math.sin(math.pi*clamp(p))                       # 1 at both ends: close in
    Rr=560+(1500 if far<1 else 900)*zoomR**2 + (2600*max(0,(p-0.82)/0.18)**2)
    up=np.array([0,1,0.0]); ri=np.cross(up,c); ri/=np.linalg.norm(ri); u=np.cross(c,ri)
    S=2; w,h=W_//S,H_//S; cx,cy=W_/2,H_*0.52
    gx=(np.arange(w)*S-cx)/Rr; gy=-(np.arange(h)*S-cy)/Rr
    X,Y=np.meshgrid(gx.astype(np.float32),gy.astype(np.float32)); r2=X*X+Y*Y; inside=r2<1
    Z=np.sqrt(np.clip(1-r2,0,1))
    P=X[...,None]*ri.astype(np.float32)+Y[...,None]*u.astype(np.float32)+Z[...,None]*c.astype(np.float32)
    lat=np.arcsin(np.clip(P[...,1],-1,1)); lon=np.arctan2(P[...,0],P[...,2])
    col=TEX[((0.5-lat/math.pi)*(TH-1)).astype(int),((lon/(2*math.pi)+0.5)*(TW-1)).astype(int)]
    col=col*(0.35+0.85*Z)[...,None]
    col=col+np.array([90,150,255],np.float32)*((1-Z)**3)[...,None]
    bg=np.zeros((h,w,3),np.float32); bg[:]=(5,8,20)
    halo=np.exp(-np.clip(np.sqrt(r2)-1,0,9)*Rr/70)[...,None]; bg+=halo*np.array([50,110,230],np.float32)
    for sx,sy,sv in STARS:
        x,y=int(sx*(w-2)),int(sy*(h-2)); bg[y:y+1+int(sv>0.9),x:x+1+int(sv>0.9)]=255*sv
    out=np.where(inside[...,None],col,bg)
    im=Image.fromarray(np.clip(out,0,255).astype(np.uint8)).resize((W_,H_),Image.BICUBIC).convert('RGBA')
    def proj(v,lift=0.0):
        z=float(v@c); return (cx+Rr*(1+lift)*float(v@ri), cy-Rr*(1+lift)*float(v@u)), z>0
    lay=Image.new('RGBA',(W_,H_),(0,0,0,0)); d=ImageDraw.Draw(lay)
    pts=[]
    for i in range(0,61):
        t=i/60*k; q,vis=proj(slerp(A,B,t) if t>0 else A, 0.06*math.sin(math.pi*t/1.0)*min(1,far*3))
        if vis: pts.append(q)
    if len(pts)>1:
        d.line(pts,fill=(255,208,60,120),width=26,joint='curve'); d.line(pts,fill=(255,225,110,255),width=10,joint='curve')
        x,y=pts[-1]; d.ellipse((x-16,y-16,x+16,y+16),fill=(255,255,255,255))
    for v,n,show in ((A,names[0],p<(0.4 if far<1 else 0.55)),(B,names[1],p>0.45)):
        q,vis=proj(v)
        if vis and show:
            x,y=q; ring=18+30*((p*3)%1)
            d.ellipse((x-ring,y-ring,x+ring,y+ring),outline=(255,90,70,int(255*(1-(p*3)%1))),width=6)
            d.ellipse((x-15,y-15,x+15,y+15),fill=(255,90,70,255),outline=(255,255,255,255),width=4)
            f=font('Bold',44); tw=d.textlength(n,font=f)
            d.rounded_rectangle((x-tw/2-22,y+34,x+tw/2+22,y+100),30,fill=(255,255,255,240)); d.text((x-tw/2,y+40),n,font=f,fill=(18,20,30,255))
    im.alpha_composite(lay); return im.convert('RGB')

def warp(p,ramp): return p+ramp*math.sin(2*math.pi*p)/(2*math.pi)
def load(path): 
    im=Image.open(path); im=im.convert('RGB') if path.endswith('jpg') else im.convert('RGB')
    return im.resize((W_,H_),Image.LANCZOS) if im.size!=(W_,H_) else im
def view(i,t):
    sid,_,a,b,src,z,cy,_tr,ramp=SHOTS[i]; p=clamp((t-a)/(b-a))
    fs=FRAMES[sid]; idx=min(len(fs)-1,int((src[0]+(src[1]-src[0])*warp(p,ramp))*(len(fs)-1)+0.5))
    zz=z[0]+(z[1]-z[0])*ease(p)
    zz*=1+0.018*math.exp(-((t%BEAT))*14)     # a small kick on every beat
    return fs[idx],zz,cy
def tf(im,zz,cy):
    im=im.resize((W_,H_),Image.BICUBIC,box=(17,0,W_-17,H_-60)); return zoom(im,zz,cy)
def pincoords(sid,path,zz,cy,name):
    q=PINS[sid].get(os.path.basename(path)[:-4],{}).get(name)
    if not q: return None
    x,y=q[0]*W_,q[1]*H_
    x=(x-17)*W_/(W_-34); y=y*H_/(H_-60)
    w,h=W_/zz,H_/zz; bx=(W_-w)/2; by=(H_-h)*cy
    return (x-bx)*zz,(y-by)*zz
def behind(im,path,zz,cy,lines,age):
    m=np.asarray(Image.open(path[:-4]+'.matte.png').convert('RGB'),np.int16)
    sky=((m[...,0]>150)&(m[...,2]>150)&(m[...,1]<90))
    sky=tf(Image.fromarray((sky*255).astype(np.uint8)).convert('RGB'),zz,cy).convert('L')
    a=np.asarray(sky); cover=(a[:,140:940]>128).mean(1)
    below=np.where(cover<0.45)[0]; horizon=int(below[0]) if len(below) else H_//3
    probe=ImageDraw.Draw(im); size=260
    f=font('Black',size)
    widest=max(probe.textlength(l,font=f) for l in lines); size=int(size*min(1.25,1000/widest)); f=font('Black',size)
    lh=int(size*0.98)
    top=max(150,horizon-lh*len(lines)-int(lh*0.02))
    lay=Image.new('RGBA',(W_,H_),(0,0,0,0)); d=ImageDraw.Draw(lay)
    for n,l in enumerate(lines):
        k=back((age-n*0.18)/0.3)
        if age<n*0.18: continue
        x=(W_-d.textlength(l,font=f))/2
        d.text((x,top+n*lh+(1-k)*220),l,font=f,fill=(255,208,60,255) if n==len(lines)-1 else (255,255,255,255),stroke_width=3,stroke_fill=(20,30,60,120))
    occl=np.asarray(lay.getchannel('A'),np.float32)*(a.astype(np.float32)/255)
    # never let the hills swallow more than the foot of the words
    free=np.asarray(lay.getchannel('A'),np.float32); yy=np.arange(H_)[:,None]
    keep=np.where(yy<top+lh*(len(lines)-1)+lh*0.86,free,occl)
    lay.putalpha(Image.fromarray(np.clip(keep,0,255).astype(np.uint8)))
    im=im.convert('RGBA'); im.alpha_composite(lay); return im.convert('RGB')
def gridframe(t):
    p=t-17.5; tiles=['am','mv','bo','lg','como','sh']
    times={'am':1.6,'mv':5.6,'bo':7.8,'lg':10.5,'como':14.0,'sh':15.2}
    base=Image.new('RGB',(W_,H_),(10,12,22))
    for n,sid in enumerate(tiles):
        age=p-n*0.11
        if age<0: continue
        i=[s[0] for s in SHOTS].index(sid)
        path,zz,cy=view(i,times[sid]+p*0.3)
        k=back(age/0.22); tw,th=540,640
        tile=tf(load(path),zz,cy).resize((810,1440),Image.BILINEAR).crop((135,400,675,1040))
        sc=0.5+0.5*k; tile=tile.resize((max(1,int(tw*sc)),max(1,int(th*sc))))
        x=(n%2)*540+270-tile.width//2; y=(n//2)*640+320-tile.height//2
        base.paste(tile,(x,y))
        ImageDraw.Draw(base).rectangle((x,y,x+tile.width,y+tile.height),outline=(255,255,255),width=7)
    return base
def render(i,t):
    sid=SHOTS[i][0]
    if sid=='g1': return globe(AMALFI,ROMANIA,(t-3.5)/1.0,('ITALY','ROMANIA')),None
    if sid=='g2': return globe(ROMANIA,VAN,(t-8.5)/1.0,('ROMANIA','VANCOUVER')),None
    if sid=='grid': return gridframe(t),None
    path,zz,cy=view(i,t)
    im=tf(load(path),zz,cy)
    if sid=='end': im=ImageEnhance.Brightness(im.point([int(255*(v/255)**0.78) for v in range(256)]*3)).enhance(1.02)
    im=grade(im)
    for s,a,b,lines in BEHIND:
        if s==sid and a<=t<b: im=behind(im,path,zz,cy,lines,t-a)
    return im,(path,zz,cy)
def radial(im,amt,n=6):
    acc=np.asarray(im,np.float32)
    for s in range(1,n+1): acc+=np.asarray(zoom(im,1+amt*s/n),np.float32)
    return Image.fromarray((acc/(n+1)).astype(np.uint8))
def base_frame(t):
    i=max(k for k,s in enumerate(SHOTS) if s[2]<=t)
    im,meta=render(i,t)
    for k in range(1,len(SHOTS)):
        c,kind=SHOTS[k][2],SHOTS[k][7]; d=t-c
        span={'whip':0.17,'zoom':0.2,'spin':0.2,'flash':0.16,'slice':0.22}[kind]
        if abs(d)>=span: continue
        q=1-abs(d)/span
        if kind=='whip':
            shift=int((q**2)*W_*0.8)*(1 if d<0 else -1)
            im=Image.fromarray(blur_x(np.roll(np.asarray(im),-shift,1),int(q*q*260)))
        elif kind=='zoom': im=radial(zoom(im,1+q**3*0.9),q*q*0.35)
        elif kind=='spin':
            ang=(q**2)*38*(1 if d<0 else -1); big=zoom(im,1+q*q*0.5)
            acc=np.zeros((H_,W_,3),np.float32)
            for s in range(5): acc+=np.asarray(big.rotate(ang+s*q*q*5*(1 if d<0 else -1),Image.BILINEAR),np.float32)
            im=Image.fromarray((acc/5).astype(np.uint8))
        elif kind=='flash':
            a=np.asarray(im,np.float32); w=q**2*0.9; im=Image.fromarray((a*(1-w)+255*w).astype(np.uint8))
        elif kind=='slice':
            a=np.asarray(im); out=a.copy(); n=6; hh=H_//n
            for s in range(n):
                sh=int((q**2.2)*W_*(0.55+0.12*s))*(1 if s%2 else -1)
                out[s*hh:(s+1)*hh]=np.roll(a[s*hh:(s+1)*hh],sh,1)
                if q>0.5: out[s*hh:s*hh+int(10*q)]=(255,208,60)
            im=Image.fromarray(out)
    # after each cut: colours pull apart, the picture shakes, warm light sweeps past
    for k in range(1,len(SHOTS)):
        d=t-SHOTS[k][2]
        if 0<=d<0.28:
            e=(1-d/0.28)**2; a=np.asarray(im); off=int(16*e)
            if off:
                o=a.copy(); o[...,0]=np.roll(a[...,0],off,1); o[...,2]=np.roll(a[...,2],-off,1)
                o=np.roll(o,(int(14*e*math.sin(d*95)),int(10*e*math.cos(d*80))),(0,1)); im=Image.fromarray(o)
        if -0.25<d<0.35 and SHOTS[k][0] in ('fu','bo','dt','sh','end'):
            p=(d+0.25)/0.6; x=p*(W_+900)-450
            xs=np.arange(0,W_,8,np.float32); ys=np.arange(0,H_,8,np.float32)[:,None]
            g=np.exp(-((xs+ys*0.25-x-240)/230)**2)*math.sin(math.pi*p)*0.65
            leak=np.asarray(Image.fromarray((g*255).astype(np.uint8)).resize((W_,H_),Image.BILINEAR),np.float32)[...,None]/255
            a=np.asarray(im,np.float32); im=Image.fromarray((255-(255-a)*(1-leak*np.array([1.0,0.62,0.25],np.float32))).astype(np.uint8))
    return im,meta
def captions(layer,t):
    for a,b,s,size in CAPS:
        if not a<=t<b: continue
        lines=s.split('|'); f=font('Black',size); probe=ImageDraw.Draw(layer)
        widest=max(probe.textlength(l.replace('*',''),font=f) for l in lines)
        if widest>960: size=int(size*960/widest); f=font('Black',size)
        words=sum(len(l.split()) for l in lines); n=0; y=1500-int(size*1.1) if False else 290
        for l in lines:
            ws=l.split(); x=(W_-probe.textlength(l.replace('*',''),font=f))/2
            for w in ws:
                gold=w.startswith('*') or w.endswith('*'); w=w.replace('*','')
                age=t-a-n*min(0.12,(b-a)*0.45/words); n+=1
                ww=probe.textlength(w,font=f)
                if age>=0:
                    k=back(age/0.2)
                    box=Image.new('RGBA',(int(ww)+100,size+110),(0,0,0,0)); sh=Image.new('RGBA',box.size,(0,0,0,0))
                    ImageDraw.Draw(sh).text((50,48),w,font=f,fill=(0,0,0,220),stroke_width=8,stroke_fill=(0,0,0,220))
                    box.alpha_composite(sh.filter(ImageFilter.GaussianBlur(11)))
                    ImageDraw.Draw(box).text((50,38),w,font=f,fill=(255,208,60,255) if gold else (255,255,255,255),stroke_width=5,stroke_fill=(16,18,28,255))
                    sc=2.0-1.0*min(1,k)-0.0 if age<0.2 else 1.0
                    sc=1+(1-ease(age/0.16))*0.9
                    rot=(1-ease(age/0.16))*(8 if n%2 else -8)
                    box=box.resize((int(box.width*sc),int(box.height*sc)),Image.BICUBIC).rotate(rot,Image.BICUBIC,expand=True)
                    op=clamp(age/0.08)
                    if op<1: box.putalpha(box.getchannel('A').point(lambda v:int(v*op)))
                    px,py=int(x+ww/2-box.width/2),int(y+size/2+20-box.height/2)
                    layer.alpha_composite(box,(max(0,px),max(0,py)),(max(0,-px),max(0,-py)))
                x+=ww+probe.textlength(' ',font=f)
            y+=int(size*1.04)
def flag(e):
    c=Image.new('RGBA',(136,128),(0,0,0,0)); ImageDraw.Draw(c).text((0,0),e,font=EMO,embedded_color=True)
    return c.crop(c.getbbox()).resize((62,46),Image.LANCZOS)
def card_img(s,e):
    f=font('SemiBold',46); sm=font('Bold',30); d0=ImageDraw.Draw(Image.new('RGBA',(4,4)))
    lines=['']
    for w in s.split():
        c=(lines[-1]+' '+w).strip()
        if d0.textlength(c,font=f)>760 and lines[-1]: lines.append(w)
        else: lines[-1]=c
    bw=int(max(max(d0.textlength(l,font=f) for l in lines)+(90 if e else 0),420)+90); bh=110+60*len(lines)
    card=Image.new('RGBA',(bw+60,bh+60),(0,0,0,0)); sh=Image.new('RGBA',card.size,(0,0,0,0))
    ImageDraw.Draw(sh).rounded_rectangle((30,40,30+bw,40+bh),36,fill=(0,0,0,140)); card.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)))
    d=ImageDraw.Draw(card); d.rounded_rectangle((30,30,30+bw,30+bh),36,fill=(255,255,255,248))
    d.ellipse((64,58,106,100),fill=(255,168,40,255)); d.text((122,62),'A COMMENT ON OUR REEL',font=sm,fill=(110,116,130,255))
    for i,l in enumerate(lines): d.text((68,122+60*i),l,font=f,fill=(20,22,30,255))
    if e:
        lx=68+d.textlength(lines[-1],font=f)+12; ly=122+60*(len(lines)-1)+6
        card.alpha_composite(flag(e),(int(lx),int(ly))); d.text((lx+66,ly-6),'”',font=f,fill=(20,22,30,255))
    return card
def coeffs(dst,src):
    A=[]
    for (x,y),(u,v) in zip(dst,src):
        A.append([x,y,1,0,0,0,-u*x,-u*y]); A.append([0,0,0,x,y,1,-v*x,-v*y])
    return np.linalg.solve(np.array(A,float),np.array(src,float).reshape(8))
def chats(layer,t):
    for a,b,s,e in CHATS:
        if not a<=t<b: continue
        card=card_img(s,e); w,h=card.size
        k=back((t-a)/0.34); out=clamp((t-(b-0.13))/0.13)
        ang=math.radians((1-k)*85+out*-75+4*math.sin((t-a)*2.6)); yaw=math.radians(5*math.sin((t-a)*1.9))
        D=1700
        def pr(x,y):
            x-=w/2; y-=h/2
            y2,z=y*math.cos(ang),y*math.sin(ang)
            x2,z2=x*math.cos(yaw)+z*math.sin(yaw), -x*math.sin(yaw)+z*math.cos(yaw)
            m=D/(D+z2); return (x2*m+w/2+100,y2*m+h/2+100)
        src=[(0,0),(w,0),(w,h),(0,h)]
        q=card.transform((w+200,h+200),Image.PERSPECTIVE,coeffs([pr(*p) for p in src],src),Image.BICUBIC)
        if out>0: q.putalpha(q.getchannel('A').point(lambda v:int(v*(1-out))))
        layer.alpha_composite(q,((W_-q.width)//2,int(1280+(1-min(1,k))*200)))
def pins(layer,t,meta):
    d=ImageDraw.Draw(layer)
    for sid,name,a,label in (('mv','Mihai Vodă',5.0,'MIHAI VODĂ'),('bo','Bolintin-Deal',7.0,'BOLINTIN-DEAL')):
        i=max(k for k,s in enumerate(SHOTS) if s[2]<=t)
        if SHOTS[i][0]!=sid or t<a-0.3 or not meta: continue
        q=pincoords(sid,meta[0],meta[1],meta[2],name)
        if not q: continue
        x,y=q; g=ease((t-a+0.3)/0.3)
        ring=(t*1.6)%1
        d.ellipse((x-30-60*ring,y-14-28*ring,x+30+60*ring,y+14+28*ring),outline=(255,208,60,int(255*(1-ring))),width=7)
        d.ellipse((x-13,y-13,x+13,y+13),fill=(255,208,60,255),outline=(255,255,255,255),width=4)
        top=y-330*g
        d.line((x,y-14,x,top),fill=(255,255,255,235),width=6)
        if g>0.85:
            f=font('Black',84); tw=d.textlength(label,font=f); k=back((t-a)/0.3)
            bw=(tw+70)*min(1.04,max(0.2,k))
            d.rounded_rectangle((x-bw/2,top-128,x+bw/2,top),26,fill=(255,208,60,250))
            if k>0.8: d.text((x-tw/2,top-116),label,font=f,fill=(16,18,28,255))
def pills(layer,t):
    d=ImageDraw.Draw(layer)
    i=max(k for k,s in enumerate(SHOTS) if s[2]<=t); sid,a=SHOTS[i][0],SHOTS[i][2]
    if sid in PLACES and t-a>0.1:
        f=font('Bold',36); s=PLACES[sid]; w=d.textlength(s,font=f); x=int((W_-w)/2-(1-ease((t-a-0.1)/0.25))*60)
        d.rounded_rectangle((x-28,1662,x+w+28,1728),33,fill=(14,18,30,185)); d.text((x,1672),s,font=f,fill=(255,255,255,255))
    if t>=20.7:
        f=font('Bold',48); s='Free in your browser'; w=d.textlength(s,font=f); x=(W_-w)/2; g=1+0.04*math.exp(-(t%BEAT)*10)
        d.rounded_rectangle((x-40*g,1490-(g-1)*200,x+w+40*g,1584+(g-1)*200),46,fill=(255,208,60,245)); d.text((x,1508),s,font=f,fill=(18,20,30,255))
    f=font('Medium',24); s='Gameplay from worlddrive.app · © OpenStreetMap contributors and model makers'
    d.text(((W_-d.textlength(s,font=f))/2,1880),s,font=f,fill=(255,255,255,190),stroke_width=2,stroke_fill=(0,0,0,150))
def frame(n):
    t=n/FPS
    im,meta=base_frame(t); im=im.convert('RGBA')
    layer=Image.new('RGBA',(W_,H_),(0,0,0,0))
    pins(layer,t,meta); pills(layer,t); captions(layer,t); chats(layer,t)
    im.alpha_composite(layer)
    return im.convert('RGB')
def run(n): frame(n).save(f'{R}/out/{n:05d}.jpg',quality=93)
def audio():
    sys.path.insert(0,IG); from punchy_edit_fx import whoosh
    SR=44100
    def load(p):
        raw=subprocess.run(['ffmpeg','-v','error','-i',p,'-ac','1','-ar',str(SR),'-f','f32le','-'],capture_output=True,check=True).stdout
        return np.frombuffer(raw,np.float32).copy()
    vo=load(R+'/a/vo.mp3'); n=int(END*SR); voice=np.zeros(n,np.float32)
    for (a,b),at in zip([(0,0.70),(1.50,2.58),(3.55,4.88),(5.50,7.38),(7.83,9.13),(9.88,12.36),(12.82,14.23),(14.83,16.32),(17.17,18.15),(19.06,21.05),(21.79,23.875)],
                        [0.05,0.95,2.45,4.35,6.55,9.5,12.6,14.6,16.55,18.55,20.65]):
        s=vo[int(a*SR):int(b*SR)].copy(); k=int(.02*SR); s[:k]*=np.linspace(0,1,k); s[-k:]*=np.linspace(1,0,k)
        i=int(at*SR); s=s[:n-i]; voice[i:i+len(s)]+=s
    voice*=0.9/max(0.01,np.abs(voice).max())
    fx=np.zeros(n,np.float32); g=np.random.default_rng(3)
    for s in SHOTS[1:]:
        w=np.asarray(whoosh(SR,0.6,g),np.float32); w=w.mean(1) if w.ndim>1 else w
        w=w/max(1e-6,np.abs(w).max())*0.3
        i=int((s[2]-0.3)*SR); w=w[:n-i]; fx[i:i+len(w)]+=w
    def hit(at,amp):
        tt=np.arange(int(.9*SR))/SR; h=np.sin(2*np.pi*(68*tt-22*tt*tt))*np.exp(-tt*6)*amp
        h[:2000]+=g.standard_normal(2000)*np.linspace(amp*.5,0,2000)
        i=int(at*SR); h=h[:n-i]; fx[i:i+len(h)]+=h.astype(np.float32)
    def riser(to,amp):
        L=int(.8*SR); tt=np.arange(L)/SR; r=(np.sin(2*np.pi*(180*tt+420*tt*tt))*0.4+g.standard_normal(L)*0.25)*(tt/0.8)**2*amp
        i=int((to-.8)*SR); fx[i:i+L]+=r.astype(np.float32)[:n-i]
    for at,amp in [(0.0,.6),(2.5,.3),(4.5,.45),(9.5,.45),(12.5,.5),(14.5,.3),(17.5,.35),(18.5,.55)]: hit(at,amp)
    for to in (4.5,9.5,12.5,18.5): riser(to,.35)
    for i in range(6): hit(17.5+i*0.11,0.14)
    subprocess.run(['python3',IG+'/make_music.py',R+'/a/music.wav',str(END),'4177'],check=True)
    mu=load(R+'/a/music.wav')[:n]; mu=np.pad(mu,(0,n-len(mu)))
    env=np.convolve(np.abs(voice),np.ones(4410)/4410,'same'); duck=1-0.55*np.clip(env*12,0,1)
    mu=mu/max(1e-6,np.abs(mu).max())*0.34*duck
    mu[-int(.8*SR):]*=np.linspace(1,0,int(.8*SR))
    mix=np.tanh((voice+fx+mu)*1.05)
    with wave.open(R+'/a/mix.wav','wb') as o:
        o.setnchannels(1); o.setsampwidth(2); o.setframerate(SR); o.writeframes((mix*32000).astype(np.int16).tobytes())
if __name__=='__main__':
    os.makedirs(R+'/out',exist_ok=True)
    if len(sys.argv)>1 and sys.argv[1]=='stills':
        for t in sys.argv[2:]: frame(int(float(t)*FPS)).save(f'{R}/out/still_{t}.jpg',quality=90)
        sys.exit()
    from multiprocessing import Pool
    with Pool(4) as p: p.map(run,range(int(END*FPS)),chunksize=4)
    audio()
    subprocess.run(['ffmpeg','-v','error','-y','-framerate',str(FPS),'-i',R+'/out/%05d.jpg','-i',R+'/a/mix.wav','-c:v','libx264','-preset','slow','-crf','19','-pix_fmt','yuv420p','-af','loudnorm=I=-14:TP=-1.5','-ar','48000','-c:a','aac','-b:a','192k','-movflags','+faststart','-shortest',R+'/reel.mp4'],check=True)

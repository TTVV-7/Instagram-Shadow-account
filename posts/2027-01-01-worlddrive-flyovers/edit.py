import sys, glob, math, subprocess, wave, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
W_,H_,FPS=1080,1920,30
R=os.path.dirname(os.path.abspath(__file__))
IG='/home/user/Instagram-Shadow-account/tools'
def font(w,s): return ImageFont.truetype(f'/usr/share/fonts/opentype/inter/InterDisplay-{w}.otf',s)
EMO=ImageFont.truetype('/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf',109)
END=19.9
# id, frames dir, start, end, source from..to (fraction), zoom from..to, focus y, transition INTO this shot
SHOTS=[
 ('am','f/am',0.0,2.25,(0,1),(1.16,1.02),0.55,None),
 ('fu','f/fu',2.25,3.65,(0,1),(1.02,1.14),0.55,'whip'),
 ('mv','f/mv',3.65,5.85,(0,1),(1.18,1.03),0.5,'cloud'),
 ('bo','f/bo',5.85,7.35,(0,1),(1.03,1.16),0.55,'zoom'),
 ('lg','f/lg',7.35,8.75,(0,.8),(1.12,1.0),0.5,'cloud'),
 ('dt','f/dt',8.75,10.05,(0,1),(1.04,1.17),0.45,'whip'),
 ('como','g/d3/clip-0',10.05,11.95,(0,1),(1.0,1.1),0.6,'flash'),
 ('sh','g/h310/clip-0',11.95,13.85,(0,.66),(1.0,1.12),0.6,'zoom'),
 ('ex','g/s13/clip-0',13.85,15.25,(0,1),(1.0,1.2),0.42,'whip'),
 ('end','f/end',15.25,END,(0,1),(1.0,1.08),0.5,'cloud'),
]
# caption: from, to, words; *word = gold
CAPS=[(-0.4,0.95,'YOU *ASKED.'),(0.95,2.2,'SO WE *FLEW|THERE.'),(2.35,3.6,'THE *AMALFI|*COAST.'),
 (3.72,5.8,'*MIHAI *VODĂ,|ROMANIA.'),(5.9,7.3,'*BOLINTIN-|*DEAL.'),(7.4,8.72,'REAL *HILLS.'),(8.75,10.0,'REAL *BUILDINGS.'),
 (10.1,11.9,'WALLS YOU|CAN *WRECK.'),(12.02,13.8,'ROADS LIKE|*MIRRORS.'),(13.95,15.2,'AND *SIGNS.'),
 (15.4,17.35,'THIS IS|*WORLDDRIVE.APP'),(17.45,END,'COMMENT WHAT YOU|WANT TO SEE IN THE|GAME *NEXT.')]
# comments, word for word
CHATS=[(-0.2,2.2,'“take the pickup to the Amalfi coast”',None),(3.8,5.75,'“Mihai voda | Romania','🇷🇴'),
 (5.98,7.28,'“Bolintin deal | Romania','🇷🇴'),(7.5,8.7,'“can you add LiDAR terrain”',None),(8.85,9.98,'“Every real footprint”',None),
 (10.15,11.85,'“add walls like the ones from real life”',None),(12.1,13.75,'“turn the road into a mirror”',None),(13.92,15.18,'“Add signs.”',None)]
PLACES={'am':'Amalfi · Italy','fu':'Furore · Amalfi Coast','mv':'Mihai Vodă · Romania','bo':'Bolintin-Deal · Romania','lg':'Vancouver · Canada','dt':'Vancouver · Canada','como':'Lake Como · Italy','sh':'Shibuya · Tokyo','ex':'North Vancouver · Canada'}
FRAMES={s[0]:sorted(glob.glob(f'{R}/{s[1]}/*.jpg')) for s in SHOTS}
for k,v in FRAMES.items():
    if not v: sys.exit('no frames '+k)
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
def shot(i,t):
    sid,_,a,b,src,z,cy,_t=SHOTS[i]
    p=clamp((t-a)/(b-a)); fs=FRAMES[sid]
    f=fs[min(len(fs)-1,int((src[0]+(src[1]-src[0])*p)*(len(fs)-1)+0.5))]
    im=Image.open(f).convert('RGB')
    if sid=='end': im=ImageEnhance.Brightness(im.point([int(255*(v/255)**0.78) for v in range(256)]*3)).enhance(1.02)
    if im.size!=(W_,H_): im=im.resize((W_,H_),Image.LANCZOS)
    im=im.resize((W_,H_),Image.BICUBIC,box=(17,0,W_-17,H_-60))
    zz=z[0]+(z[1]-z[0])*ease(p)
    # a snap punch half way through the longer shots
    if b-a>1.8 and sid!='end' and p>0.58: zz*=1.07+0.015*(1-ease((p-0.58)*8))
    return zoom(im,zz,cy)
# clouds that sweep across the screen
rng=np.random.default_rng(7)
def cloud_sprite():
    m=Image.new('L',(1800,2300),0); d=ImageDraw.Draw(m)
    d.rectangle((520,0,1280,2300),fill=255)
    for _ in range(230):
        x=rng.choice([rng.normal(500,110),rng.normal(1300,110)]); y=rng.uniform(-50,2350); r=rng.uniform(60,190)
        d.ellipse((x-r,y-r,x+r,y+r),fill=int(rng.uniform(170,255)))
    return m.filter(ImageFilter.GaussianBlur(28))
CLOUD=cloud_sprite()
CC=Image.new('RGB',CLOUD.size,(244,247,252))
def blur_x(a,n):
    if n<2: return a
    c=np.cumsum(np.concatenate([np.repeat(a[:,:1],n//2+1,1),a,np.repeat(a[:,-1:],n//2,1)],1).astype(np.int32),axis=1)
    return ((c[:,n:]-c[:,:-n])//n)[:,:W_].astype(np.uint8)
def base(t):
    i=max(k for k,s in enumerate(SHOTS) if s[2]<=t)
    im=shot(i,t)
    # near a cut: d is seconds from it, negative before
    for k in range(1,len(SHOTS)):
        c,kind=SHOTS[k][2],SHOTS[k][7]
        d=t-c; span={'whip':0.17,'zoom':0.17,'cloud':0.24,'flash':0.16}[kind]
        if abs(d)>=span: continue
        q=1-abs(d)/span
        if kind=='whip':
            shift=int((q**2)*W_*0.8)*(1 if d<0 else -1)
            a=np.asarray(im); a=np.roll(a,-shift,1)
            im=Image.fromarray(blur_x(a,int(q*q*260)))
        elif kind=='zoom':
            acc=np.asarray(im,np.float32)
            for s in range(1,7): acc+=np.asarray(zoom(im,1+q*q*0.09*s),np.float32)
            im=Image.fromarray((acc/7).astype(np.uint8))
        elif kind=='flash':
            a=np.asarray(im,np.float32); w=q**2*0.9
            im=Image.fromarray((a*(1-w)+255*w).astype(np.uint8))
        elif kind=='cloud':
            p=(d+span)/(2*span); x=int(W_+200-p*(W_+200+1800+200))+200
            x=int(1180-(p)*(1180+1880))
            im=im.copy(); im.paste(CC,(x,-180),CLOUD)
    return im
def text_w(d,s,f): return d.textlength(s,font=f)
def captions(layer,t):
    for a,b,s in CAPS:
        if not a<=t<b: continue
        lines=s.split('|'); big=a<15.3
        size=118 if big else 80
        f=font('Black',size)
        probe=ImageDraw.Draw(layer)
        widest=max(text_w(probe,l.replace('*',''),f) for l in lines)
        if widest>960: size=int(size*960/widest); f=font('Black',size)
        words=sum(len(l.split()) for l in lines); n=0
        y=300
        for l in lines:
            ws=l.split(); x=(W_-text_w(probe,l.replace('*',''),f))/2
            for w in ws:
                gold=w.startswith('*') or w.endswith('*'); w=w.replace('*','')
                age=t-a-n*min(0.13,(b-a)*0.5/words)
                n+=1
                ww=text_w(probe,w,f)
                if age>=0:
                    k=back(age/0.22); op=clamp(age/0.08)
                    box=Image.new('RGBA',(int(ww)+80,size+90),(0,0,0,0))
                    sh=Image.new('RGBA',box.size,(0,0,0,0))
                    ImageDraw.Draw(sh).text((40,34),w,font=f,fill=(0,0,0,210),stroke_width=6,stroke_fill=(0,0,0,210))
                    box.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
                    ImageDraw.Draw(box).text((40,28),w,font=f,fill=(255,208,60,255) if gold else (255,255,255,255),stroke_width=4,stroke_fill=(18,20,30,255))
                    sc=0.6+0.4*k
                    box=box.resize((max(1,int(box.width*sc)),max(1,int(box.height*sc))),Image.BICUBIC)
                    if op<1: box.putalpha(box.getchannel('A').point(lambda v:int(v*op)))
                    layer.alpha_composite(box,(max(0,int(x+ww/2-box.width/2)),int(y+size/2+14-box.height/2+(1-k)*30)))
                x+=ww+text_w(probe,' ',f)
            y+=int(size*1.08)
def flag(e):
    c=Image.new('RGBA',(136,128),(0,0,0,0)); ImageDraw.Draw(c).text((0,0),e,font=EMO,embedded_color=True)
    return c.crop(c.getbbox()).resize((62,46),Image.LANCZOS)
def chats(layer,t):
    for a,b,s,e in CHATS:
        if not a<=t<b: continue
        f=font('SemiBold',46); sm=font('Bold',30); d0=ImageDraw.Draw(layer)
        words=s.split(); lines=['']
        for w in words:
            c=(lines[-1]+' '+w).strip()
            if text_w(d0,c,f)>760 and lines[-1]: lines.append(w)
            else: lines[-1]=c
        wmax=max(max(text_w(d0,l,f) for l in lines)+(90 if e else 0),420)
        bw=int(wmax+90); bh=110+60*len(lines)
        card=Image.new('RGBA',(bw+60,bh+60),(0,0,0,0))
        sh=Image.new('RGBA',card.size,(0,0,0,0)); ImageDraw.Draw(sh).rounded_rectangle((30,40,30+bw,40+bh),36,fill=(0,0,0,130))
        card.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)))
        d=ImageDraw.Draw(card)
        d.rounded_rectangle((30,30,30+bw,30+bh),36,fill=(255,255,255,246))
        d.ellipse((64,58,106,100),fill=(255,168,40,255))
        d.text((122,62),'A COMMENT ON OUR REEL',font=sm,fill=(110,116,130,255))
        for i,l in enumerate(lines): d.text((68,122+60*i),l,font=f,fill=(20,22,30,255))
        if e:
            lx=68+text_w(d,lines[-1],f)+12; ly=122+60*(len(lines)-1)+6
            card.alpha_composite(flag(e),(int(lx),int(ly))); d.text((lx+66,ly-6),'”',font=f,fill=(20,22,30,255))
        k=back((t-a)/0.28); out=clamp((t-(b-0.12))/0.12)
        y=int(1370+(1-k)*260+out*120)
        if out>0: card.putalpha(card.getchannel('A').point(lambda v:int(v*(1-out))))
        layer.alpha_composite(card,((W_-card.width)//2,y))
def pills(layer,t):
    d=ImageDraw.Draw(layer)
    i=max(k for k,s in enumerate(SHOTS) if s[2]<=t); sid,a=SHOTS[i][0],SHOTS[i][2]
    if sid in PLACES and t-a>0.1:
        f=font('Bold',36); s=PLACES[sid]; w=text_w(d,s,f); x=int((W_-w)/2 - (1-ease((t-a-0.1)/0.25))*60)
        d.rounded_rectangle((x-28,1662,x+w+28,1728),33,fill=(14,18,30,185)); d.text((x,1672),s,font=f,fill=(255,255,255,255))
    if t>=17.6:
        f=font('Bold',44); s='Free in your browser'; w=text_w(d,s,f); x=(W_-w)/2
        d.rounded_rectangle((x-36,1500,x+w+36,1584),42,fill=(255,208,60,240)); d.text((x,1514),s,font=f,fill=(18,20,30,255))
    f=font('Medium',24); s='Gameplay from worlddrive.app · © OpenStreetMap contributors and model makers'
    d.text(((W_-text_w(d,s,f))/2,1880),s,font=f,fill=(255,255,255,190),stroke_width=2,stroke_fill=(0,0,0,150))
def frame(n):
    t=n/FPS
    im=grade(base(t)).convert('RGBA')
    layer=Image.new('RGBA',(W_,H_),(0,0,0,0))
    pills(layer,t); captions(layer,t); chats(layer,t)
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
                        [0.08,0.95,2.30,3.70,5.90,7.40,10.12,12.02,13.98,15.40,17.45]):
        s=vo[int(a*SR):int(b*SR)].copy(); k=int(.02*SR); s[:k]*=np.linspace(0,1,k); s[-k:]*=np.linspace(1,0,k)
        i=int(at*SR); s=s[:n-i]; voice[i:i+len(s)]+=s
    voice*=0.9/max(0.01,np.abs(voice).max())
    fx=np.zeros(n,np.float32); g=np.random.default_rng(3)
    for s in SHOTS[1:]:
        w=np.asarray(whoosh(SR,0.6,g),np.float32); w=w.mean(1) if w.ndim>1 else w
        w=w/max(1e-6,np.abs(w).max())*(0.30 if s[7]=='cloud' else 0.22)
        i=int((s[2]-0.3)*SR); w=w[:n-i]; fx[i:i+len(w)]+=w
    def hit(at,amp):
        tt=np.arange(int(.9*SR))/SR; h=np.sin(2*np.pi*(68*tt-22*tt*tt))*np.exp(-tt*6)*amp
        i=int(at*SR); h=h[:n-i]; fx[i:i+len(h)]+=h.astype(np.float32)
    for at,amp in [(0.0,0.55),(3.65,0.25),(10.05,0.4),(15.25,0.45)]: hit(at,amp)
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

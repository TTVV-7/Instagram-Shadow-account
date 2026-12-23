import json
from PIL import Image
D='/home/user/ig-cx/tools/endcard/'
def crop(src,name,y,w=1080,x=0):
    h=round(w*9/16);Image.open(src).convert('RGB').crop((x,y,x+w,y+h)).resize((1280,720),Image.LANCZOS).save(D+name+'.jpg',quality=88)
crop('final/hook/clip-0/0120.jpg','build-pipes',560)
crop('final/dig/clip-0/0070.jpg','build-dig',420)
crop('final/rise/clip-0/0012.jpg','build-crew',560)
F='/tmp/claude-0/-home-user/acec6fc7-0f8a-54bc-bde9-14b17d2fb416/scratchpad/cap/final/'
c=lambda d,s,n,cap,**k:dict(dir=F+d,clip=0,start=s,seconds=n,caption=cap,place=k.pop('place',''),**k)
cuts=[c('hook',0,2.5,"WHAT'S UNDER THIS ROAD?",place='Surrey, B.C.'),c('hook',2.5,4.3,'ALL OF THIS.',place='Surrey, B.C.',join=True),
 c('net',0,.55,'WATER.',colour='#5cb3ff'),c('net',.55,.7,'SEWER.',colour='#5be36f',join=True),c('net',1.25,1.05,'STORM DRAINS.',colour='#3fe3cb',join=True),
 c('click',0,4.4,'CLICK ANY PIPE.'),
 c('dig',.2,2.5,'NOW DIG.',note='For planning, never to dig by.'),
 c('crew',0,3.35,'DROP IN A CREW.'),c('rise',0,1.6,'PLAN THE JOB.')]
subs=[[0,2.3,"You drive over this every day."],[2.36,3.28,"And this..."],[3.31,4.5,"is what's under it."],[4.6,6.75,"The city's real pipes."],
[6.84,7.33,"Water,"],[7.36,8.0,"sewer,"],[8.08,9.08,"storm drains."],
[9.16,9.7,"Click one,",880],[9.72,11.22,"it tells you how big it is,",880],[11.24,12.15,"what it's made of,",880],[12.2,13.48,"and the year it went in.",880],
[13.52,14.7,"Now dig!"],[14.76,15.95,"And there they are."],[16.04,17.15,"Drop in an excavator,"],[17.2,17.82,"a fence,"],[17.84,18.4,"a crew,"],[18.43,19.8,"and plan the whole job,"],[19.84,20.9,"right in your browser."]]
json.dump(dict(cuts=cuts,subs=subs,url='worlddrive.app/build',free_line='Free to try · in your browser',voiceover=F+'../vo.mp3',voice_delay=0,music_seed=1223,end_seconds=3.5,animated_end_card=True,whooshes=True,booms=[13.6,16.55],tagline='Plan a real job site.',end_cards=['build-dig','build-pipes','build-crew'],end_labels=['Dig a pit','Real pipes','Add a crew']),open('spec.json','w'),indent=1,ensure_ascii=False)

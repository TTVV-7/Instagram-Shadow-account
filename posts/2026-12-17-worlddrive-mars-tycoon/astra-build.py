import json
cuts=[]
def add(d,c,n,end,p,t,z=1):
 global pos
 cuts.append(dict(dir='raw-'+d,clip=c,start=round(n/30+.00001,5),seconds=round((end-pos)/30+.00001,5),place=p,caption=t,zoom=z))
 pos=end
pos=0
add('early',0,67,47,'Mars Tycoon','MINING TRUCK?',1.08)
add('smash2',0,104,110,'World Drive','DRIVE ANYWHERE',1.23)
add('grown',0,0,201,'Mars Tycoon','BUILD ON MARS')
add('early',3,18,270,'Colony view','CITY BUILDER',1.05)
add('early',4,45,319,'Construction','REGOLITH DIGGER',1.32)
add('smash2',0,48,382,'Quarry','SMASH ROCKS',1.29)
add('haul2',0,131,430,'Ore delivery','HAUL IT HOME',1.09)
add('early',2,15,481,'Jezero crater','ONE LANDER',1.19)
add('grown',0,92,538,'Mars Tycoon','WHOLE CITY')
add('grown',1,70,615,'World Drive','PLAY FREE')
a=[(0,'So I made a game'),(1.04,'where you can drive'),(1.84,'anywhere on Earth…'),(3.52,'and now you can build'),(4.64,'your own colony on Mars.'),(6.72,'Look at it from above,'),(7.92,'like a city builder.'),(9.16,'Drop in your buildings.'),(10.52,'Then go smash rocks'),(11.84,'for ore…'),(12.64,'and haul it home yourself.'),(14.24,'You start with one lander…'),(15.84,'and end up with a whole city.'),(17.68,'[laughs]'),(18.28,"It’s free,"),(19.12,'right in your browser.'),(20.4,'')]
cuts[4]["focus_y"]=.38
cuts[6]["focus_y"]=.54
json.dump(dict(cuts=cuts,subs=[[round(t+.1,2),round(b+.1,2),s] for (t,s),(b,_) in zip(a,a[1:])],voiceover='voiceover.mp3',voice_delay=.1,music_seed=7,whooshes=True,url_from=16.6,animated_end_card=True,end_seconds=3,tagline='Build your colony on Mars.',end_cards=['../../raw-early/clip-0/00087','../../raw-grown/clip-1/00121','../../raw-haul2/clip-0/00140'],end_labels=['Mine','Mars Tycoon','Haul']),open('astra-spec.json','w'),indent=2)

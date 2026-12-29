import json,subprocess
R="/home/user/work/"
def c(d,start,sec,cap,place): return {"dir":R+"f/"+d,"clip":0,"start":start,"seconds":sec,"caption":cap,"place":place}
L="Lake Como · Italy"; Z="Zaanse Schans · Netherlands"; V="Vancouver · New Year's Eve"
cuts=[c("como-f/d3",0.0,3.9,"YOU ASKED|FOR WALLS.",L), c("como-f/d1",0.2,2.7,"VERY|STURDY.",L),
 c("whistler-f/r1",0.5,4.2,"SKI RUNS.","Whistler · B.C."), c("zaan-f/drive",0.55,4.45,"WINDMILLS.",Z),
 c("nye-f/w1",0.0,2.6,"FIREWORKS.",V), c("nye-f/w2",0.0,2.0,"FIREWORKS.",V)]
cuts[5]["join"]=False
subs=[[0.15,1.75,"You asked for walls.",1640],[1.75,3.6,"So we added guard rails.",1640],[4.0,6.45,"I tested them. Very thoroughly.",1700],
 [6.75,8.75,"We added ski runs.",1640],[8.75,10.7,"This is not a ski.",1640],[10.95,13.1,"Windmills that turn.",1700],[13.1,15.2,"Nobody asked. They're lovely.",1700],
 [15.45,17.3,"And on New Year's Eve,",1400],[17.3,19.8,"fireworks go off over every city.",1400],[20.1,21.9,"This is worlddrive.app.",1500],[22.0,24.4,"Comment what you want next.",1500]]
chats=[{"from":0.0,"to":3.9,"who":"A COMMENT ON OUR REEL","text":"Can you also add walls like the ones from real life","y":690,"type_seconds":0.5}]
spec={"cuts":cuts,"chats":chats,"subs":subs,"voiceover":R+"voiceover.wav","voice_delay":0,"whooshes":True,"booms":[0.5,4.7,15.7,16.8,18.1],"music_seed":1228,"end_seconds":4.5,"animated_end_card":True,"tagline":"Comment what you want to see next.","url_from":19.9}
json.dump(spec,open(R+"spec.json","w"),indent=1)
T=[0.15,4.0,6.75,10.95,15.45,20.1,22.0]
cmd=["ffmpeg","-v","error","-y"]
for i in range(1,8): cmd+=["-i",R+f"vo/t{i}.wav"]
g="".join(f"[{k}:a]adelay={int(t*1000)}[a{k}];" for k,t in enumerate(T))+"".join(f"[a{k}]" for k in range(7))+"amix=inputs=7:duration=longest:normalize=0,loudnorm=I=-15:TP=-2[o]"
subprocess.run(cmd+["-filter_complex",g,"-map","[o]","-ar","44100",R+"voiceover.wav"],check=True)

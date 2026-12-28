import json,subprocess
R="/root/reel/"
def c(d,start,sec,cap,place,**k): return dict({"dir":R+"f/"+d,"clip":0,"start":start,"seconds":sec,"caption":cap,"place":place},**k)
T="Shibuya · Tokyo"; B="Bolintin-Deal · Romania"; V="Vancouver"; F="Tsawwassen · BC Ferries"
cuts=[c("shibuya/h220",0.0,2.4,"YOU ASKED.",T), c("shibuya/h30",0.7,2.3,"BEAMS IN|THE RAIN.",T), c("shibuya/h310",0.0,3.2,"VERY|MOODY.",T),
 c("bolintin/g1",0.2,2.3,"ROCKY|ROADS.",B), c("bolintin/g2",0.3,2.1,"ROCKIER.",B),
 c("jump/r4",0.0,2.2,"LIGHT|TRAILS.",V), c("heist",1.0,3.4,"RUDE|POLICE.","New: a getaway game"),
 c("ferry/a",0.1,3.0,"BC FERRIES.",F), c("ferry/b",0.0,2.0,"NOT LATE.",F)]
subs=[[0.1,1.6,"You asked for mirror roads.",1700],[2.45,4.55,"Headlights you can see in the rain.",1640],[4.85,6.2,"Very moody.",1640],[6.2,7.75,"I drove into a shop.",1640],
 [8.0,10.3,"Someone wanted rocky roads to be rocky.",1700],[10.3,12.2,"Sorry about your coffee.",1700],[12.35,14.35,"We added light trails when you jump.",1640],
 [14.55,16.0,"A getaway game,",1500],[16.0,17.85,"with very rude police.",1500],[18.0,19.7,"And the BC ferries.",1640],[19.7,21.2,"None of them are late.",1640],[21.2,22.8,"They're not moving.",1640],
 [22.95,24.9,"This is worlddrive.app.",1500],[24.9,27.1,"Comment what you want next.",1500]]
chats=[{"from":0.0,"to":2.4,"who":"A COMMENT ON OUR REEL","text":"turn the road into a mirror","y":1470,"type_seconds":0.4},
 {"from":7.9,"to":10.3,"who":"ANOTHER COMMENT","text":"make other roads that are Rocky rocky","y":1400,"type_seconds":0.4}]
spec={"cuts":cuts,"chats":chats,"subs":subs,"voiceover":R+"voiceover.wav","voice_delay":0,"whooshes":True,"booms":[6.2,14.4],"music_seed":1227,"end_seconds":4.5,"animated_end_card":True,"tagline":"Comment what you want to see next.","url_from":22.9}
json.dump(spec,open(R+"spec.json","w"),indent=1)
T0=[0.1,2.45,4.85,8.0,12.35,14.55,18.0,22.95]
cmd=["ffmpeg","-v","error","-y"]
for i in range(1,9): cmd+=["-i",R+f"vo/t{i}.wav"]
cmd+=["-i","/mnt/project-files/reels/gravel/gravel-crunch.wav"]
g="".join(f"[{k}:a]aresample=44100,aformat=channel_layouts=mono,adelay={int(t*1000)}|{int(t*1000)}[a{k}];" for k,t in enumerate(T0))
g+="[8:a]aresample=44100,aformat=channel_layouts=mono,volume=0.35,atrim=0:4.3,adelay=7900|7900[a8];"
g+="".join(f"[a{k}]" for k in range(9))+"amix=inputs=9:duration=longest:normalize=0,loudnorm=I=-15:TP=-2[o]"
subprocess.run(cmd+["-filter_complex",g,"-map","[o]","-ar","44100",R+"voiceover.wav"],check=True)

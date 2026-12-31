import json,subprocess
R="/home/user/work/"
def c(d,start,sec,cap,place): return {"dir":R+"f/"+d,"clip":0,"start":start,"seconds":sec,"caption":cap,"place":place}
M="Mihai Vodă · Romania"; P="Prague · Czechia"
cuts=[c("mv-f/a",0.35,4.2,"YOU ASKED FOR|MIHAI VODĂ.",M), c("mv-f/ch",0.0,2.4,"EVEN THE|CHURCH.",M),
 c("ex-f/s13",0.0,4.0,"EXIT SIGNS.","North Vancouver · Highway 1"), c("pr-f/w1",0.0,1.6,"WEIRS.",P),
 c("pr-f/b",0.2,4.2,"IT FLOATS.",P), c("is-f/s1",0.1,5.3,"TRAMS:|NOW DRY.","Galata Bridge · Istanbul")]
T=[0.1,3.45,4.75,6.6,10.7,13.2,16.5,21.8]
sub=[(0,3.4,"You asked for Mihai Vodă. So we built it.",1660),(3.45,4.2,"Lovely fences.",1660),(4.75,6.4,"Even the church.",1640),
 (6.65,8.8,"Highway exit signs, with real numbers.",1640),(8.8,10.55,"I missed mine.",1640),(10.7,12.2,"Weirs now have white water.",1640),
 (13.2,15.2,"Turns out my truck floats.",1180),(16.5,19.5,"Our Istanbul trams were driving through the sea.",1640),(19.6,21.6,"We've had a word.",1640),
 (21.8,23.9,"This is worlddrive.app.",1560),(23.9,26.8,"Comment what you want to see next.",1560)]
chats=[{"from":0.0,"to":2.6,"who":"A COMMENT ON OUR REEL","text":"Mihai voda | Romania","y":690,"type_seconds":0.4}]
spec={"cuts":cuts,"chats":chats,"subs":[list(s) for s in sub],"voiceover":R+"voiceover.wav","voice_delay":0,"whooshes":True,"booms":[2.0,8.3],"music_seed":1230,"end_seconds":5.2,"animated_end_card":True,"tagline":"Comment what you want to see next.","url_from":21.7}
json.dump(spec,open(R+"spec.json","w"),indent=1,ensure_ascii=False)
cmd=["ffmpeg","-v","error","-y"]
for i in range(1,9): cmd+=["-i",R+f"vo/t{i}.wav"]
tempo={4:1.09,7:1.0}
g="".join(f"[{k}:a]atempo={tempo.get(k+1,1.0)},adelay={int(t*1000)}:all=1[a{k}];" for k,t in enumerate(T))+"".join(f"[a{k}]" for k in range(8))+"amix=inputs=8:duration=longest:normalize=0,loudnorm=I=-15:TP=-2[o]"
subprocess.run(cmd+["-filter_complex",g,"-map","[o]","-ar","44100",R+"voiceover.wav"],check=True)

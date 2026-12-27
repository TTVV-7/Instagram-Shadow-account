import subprocess
T=[0.05,2.7,6.5,8.55,10.65,14.0,15.1,16.55,18.4,21.0,23.2]
cmd=["ffmpeg","-v","error","-y"]
for i in range(1,12): cmd+=["-i",f"/root/r/el/p/l{i}.mp3"]
g="".join(f"[{k}:a]adelay={int(t*1000)}|{int(t*1000)}[a{k}];" for k,t in enumerate(T))
g+="".join(f"[a{k}]" for k in range(11))+"amix=inputs=11:duration=longest:normalize=0,loudnorm=I=-15:TP=-2[o]"
subprocess.run(cmd+["-filter_complex",g,"-map","[o]","-ar","44100","/root/r/el/voiceover.mp3"],check=True)

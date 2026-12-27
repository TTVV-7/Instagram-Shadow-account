import subprocess
lines=[(1,0.05),(2,3.0),(11,3.7),(3,6.05),(4,8.9),(5,9.3),(6,11.5),(7,13.8),(8,16.1),(9,17.8),(10,19.35)]
cmd=["ffmpeg","-v","error","-y"]
for i,_ in lines: cmd+=["-i",f"/root/r/vo/l{i}.mp3"]
g="".join(f"[{k}:a]adelay={int(t*1000)}|{int(t*1000)}[a{k}];" for k,(i,t) in enumerate(lines))
g+="".join(f"[a{k}]" for k in range(len(lines)))+f"amix=inputs={len(lines)}:duration=longest:normalize=0,loudnorm=I=-15:TP=-2[o]"
subprocess.run(cmd+["-filter_complex",g,"-map","[o]","-ar","44100","/root/r/vo/voiceover.mp3"],check=True)

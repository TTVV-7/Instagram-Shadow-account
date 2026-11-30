#!/bin/bash
# assemble.sh <wd> <out.mp4>
set -e
W=$1; OUT=$2
# Shot A: frames 0-404 (13.5s). Shot B: 390 frames (13s), slow push-in during the final still part.
ffmpeg -y -v error -framerate 30 -i $W/shotA/f%04d.png -framerate 30 -i $W/shotB/f%04d.png -i $W/audio/vo.mp3 -ss 8 -i $W/audio/weightless-pulse.m4a -filter_complex "
[0:v]scale=1080:1920:flags=lanczos,setsar=1[a];
[1:v]scale=1080:1920:flags=lanczos,setsar=1,zoompan=z='if(gte(on,240),min(zoom+0.0012,1.18),1)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1080x1920:fps=30[b];
[a][b]concat=n=2:v=1:a=0,fade=t=in:st=0:d=0.3,subtitles=$W/caps.ass:fontsdir=/usr/share/fonts/opentype/inter,format=yuv420p[v];
[2:a]adelay=50|50,apad=pad_dur=2[vo];
[3:a]volume=0.16,afade=t=in:st=0:d=1,afade=t=out:st=24.5:d=2[mu];
[vo][mu]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-13:TP=-1.5:LRA=11,volume=1.6dB,alimiter=limit=0.84:level=disabled[aud]" \
 -map "[v]" -map "[aud]" -t 26.5 -c:v libx264 -preset slow -crf 18 -r 30 -c:a aac -b:a 192k -ar 48000 -movflags +faststart $OUT

#!/bin/bash
# assemble2.sh <shots dir with F_s1..F_s8> <audio dir> <captions.ass> <out.mp4>
set -e
D=$1; A=$2; CAPS=$3; OUT=$4
IN=""; F=""; i=0
for s in s1 s2 s3 s4 s5 s6 s7 s8; do IN="$IN -framerate 30 -i $D/F_$s/f%04d.png"; F="$F[$i:v]scale=1080:1920:flags=lanczos,setsar=1[v$i];"; i=$((i+1)); done
ffmpeg -y -v error $IN -i $A/vo.mp3 -ss 8 -i $A/weightless-pulse.m4a -filter_complex "$F
[v0][v1][v2][v3][v4][v5][v6][v7]concat=n=8:v=1:a=0,fade=t=in:st=0:d=0.2,subtitles=$CAPS:fontsdir=/usr/share/fonts/opentype/inter,format=yuv420p[v];
[8:a]adelay=50|50,apad=pad_dur=2[vo];
[9:a]volume=0.18,afade=t=in:st=0:d=0.5,afade=t=out:st=24.5:d=2[mu];
[vo][mu]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-13:TP=-1.5:LRA=11,volume=1.6dB,alimiter=limit=0.84:level=disabled[aud]" \
 -map "[v]" -map "[aud]" -t 26.5 -c:v libx264 -preset slow -crf 18 -r 30 -c:a aac -b:a 192k -ar 48000 -movflags +faststart $OUT

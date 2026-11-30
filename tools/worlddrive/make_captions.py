import sys
segs = [
 (0.05, 2.75, "This is the exact spot where Apollo 11 landed."),
 (3.13, 5.25, "July 20th, 1969."),
 (5.70, 8.71, "In the final minutes, Neil Armstrong took over by hand,"),
 (9.04, 12.99, "flew past a field of boulders, and landed with very little fuel to spare."),
 (13.56, 14.20, "See that flag?"),
 (14.63, 16.74, "The engine blast knocked it over when they left."),
 (17.12, 21.04, "And the mirror they set up is still used today to measure the distance to the Moon."),
 (21.46, 23.21, "You can drive here yourself,"),
 (23.48, 25.15, "free, at worlddrive.app"),
]
def ts(t):
    h=int(t//3600); m=int(t%3600//60); s=t%60
    return f"{h}:{m:02d}:{s:05.2f}"
out = ["[Script Info]","ScriptType: v4.00+","PlayResX: 1080","PlayResY: 1920","",
"[V4+ Styles]","Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
"Style: Cap,Inter Display Black,84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,0,0,1,7,3,8,80,80,560,1",
"Style: Hook,Inter Display Black,96,&H0030D0FF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,0,0,1,8,3,8,70,70,230,1",
"Style: Tag,Inter Display Black,46,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,2,0,1,5,2,8,70,70,150,1",
"Style: Cta,Inter Display Black,110,&H0030D0FF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,0,0,1,9,3,5,60,60,0,1",
"","[Events]","Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
for a,b,text in [s for s in segs if s[0] < 21.4]:
    words=text.split(); n=len(words)
    chunks=[]; i=0
    while i<n:
        size = 3 if n-i>4 else n-i
        chunks.append(words[i:i+size]); i+=size
    total=sum(len(" ".join(c)) for c in chunks); t=a
    for c in chunks:
        dur=(b-a)*len(" ".join(c))/total
        out.append(f"Dialogue: 0,{ts(t)},{ts(t+dur)},Cap,,0,0,0,,{' '.join(c).upper()}")
        t+=dur
out.append(f"Dialogue: 1,{ts(0)},{ts(3.1)},Tag,,0,0,0,,{{\\fad(200,200)}}ON THE MOON · IN WORLD DRIVE")
out.append(f"Dialogue: 1,{ts(0)},{ts(3.1)},Hook,,0,0,0,,{{\\fad(150,250)}}APOLLO 11'S\\NLANDING SITE")
out.append(f"Dialogue: 1,{ts(21.4)},{ts(27)},Cta,,0,0,0,,{{\\fad(300,0)}}DRIVE IT FREE\\N{{\\c&HFFFFFF&\\fs80}}worlddrive.app")
open(sys.argv[1],"w").write("\n".join(out)+"\n")

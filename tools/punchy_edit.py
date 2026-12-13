"""Cut a World Drive recording into a punchy 9:16 Reel: beat-timed hard cuts, a slow push-in on every
shot, big two-line captions (one word in gold), a jet whoosh on chosen cuts, then the end card.

Usage: python3 tools/punchy_edit.py <fonts-dir> <capture-dir> <spec.json> <out.mp4>
spec: { "cuts": [ { "clip": 0, "start": 0, "seconds": 2.5, "top": "Flying next to a", "big": "REAL airliner",
         "small": "EVA Air 629 · real flight track", "whoosh": true, "zoom": 1.06 } ],
        "music_seed": 3, "end_seconds": 2.5, "tagline": "..." }
Reuses cinematic_edit.py's look (Space Grotesk, gold accent, end card) and make_music.py's track.
"""
import json, os, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONTS, CAP, SPEC, OUT = sys.argv[1:5]
spec = json.load(open(SPEC))
W, H, FPS = 1080, 1920, 30
ACCENT, TEXT, BG = "#FFD23F", "#FFFFFF", (11, 13, 16)
SAFE_TOP = 260
SG = "SpaceGrotesk%5Bwght%5D.ttf"


def font(size, wght):
    f = ImageFont.truetype(os.path.join(FONTS, SG), size)
    f.set_variation_by_axes([wght])
    return f


TOP_F, BIG_F, SMALL_F = font(60, 600), font(104, 700), font(40, 500)


def shadowed(paint):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    paint(ImageDraw.Draw(sh), (0, 0, 0, 210))
    layer.alpha_composite(sh.filter(ImageFilter.GaussianBlur(12)))
    paint(ImageDraw.Draw(layer), None)
    return layer


def caption(cut):
    def paint(d, shadow):
        y = SAFE_TOP
        if cut.get("top"):
            d.text((W // 2, y), cut["top"], font=TOP_F, fill=shadow or TEXT, anchor="mt")
            y += 78
        if cut.get("big"):
            d.text((W // 2, y), cut["big"].upper(), font=BIG_F, fill=shadow or ACCENT, anchor="mt")
            y += 124
        if cut.get("small"):
            d.text((W // 2, y), cut["small"], font=SMALL_F, fill=shadow or (235, 235, 235), anchor="mt")
    return shadowed(paint)


def end_card(last):
    bg = last.filter(ImageFilter.GaussianBlur(28)).convert("RGBA")
    bg.alpha_composite(Image.new("RGBA", (W, H), (*BG, 185)))
    d = ImageDraw.Draw(bg)
    y = H // 2 - 260
    d.text((W // 2, y), "WORLD DRIVE", font=font(120, 700), fill=ACCENT, anchor="mm")
    y += 120
    d.text((W // 2, y), spec.get("tagline", "Drive anywhere on Earth."), font=font(52, 600), fill=TEXT, anchor="mm")
    y += 130
    pill_f = font(60, 700)
    label = "worlddrive.app"
    tw = d.textlength(label, font=pill_f)
    d.rounded_rectangle((W // 2 - tw / 2 - 48, y - 54, W // 2 + tw / 2 + 48, y + 54), 54, fill=ACCENT)
    d.text((W // 2, y), label, font=pill_f, fill=BG, anchor="mm")
    y += 110
    d.text((W // 2, y), "Free · in your browser", font=font(44, 500), fill=(225, 225, 225), anchor="mm")
    return bg.convert("RGB")


def zoomed(img, z):
    if z <= 1.0001:
        return img
    w, h = W / z, H / z
    x, y = (W - w) / 2, (H - h) / 2
    return img.resize((W, H), Image.LANCZOS, box=(x, y, x + w, y + h))


def whoosh(sr, seconds, rng):
    n = int(sr * seconds)
    noise = rng.standard_normal(n)
    # A swell of filtered noise: rising then falling, low-passed by a moving one-pole filter.
    t = np.linspace(0, 1, n)
    envl = np.sin(np.pi * t) ** 2
    cutoff = 0.02 + 0.25 * envl
    out = np.zeros(n)
    acc = 0.0
    for i in range(n):
        acc += cutoff[i] * (noise[i] - acc)
        out[i] = acc
    out *= envl
    return out / (np.abs(out).max() + 1e-9)


def main():
    silent = OUT.rsplit(".", 1)[0] + "-silent.mp4"
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart", silent], stdin=subprocess.PIPE)
    total, last, hits = 0, None, []
    for cut in spec["cuts"]:
        d = os.path.join(CAP, f"clip-{cut['clip']}")
        names = sorted(f for f in os.listdir(d) if f.endswith(".jpg"))
        start = int(cut.get("start", 0) * FPS)
        n = int(cut["seconds"] * FPS) if cut.get("seconds") else len(names) - start
        paths = [os.path.join(d, x) for x in names[start:start + n]]
        if cut.get("whoosh"):
            hits.append(total / FPS)
        label = caption(cut)
        z1 = cut.get("zoom", 1.05)
        for j, p in enumerate(paths):
            img = zoomed(Image.open(p).convert("RGB").resize((W, H), Image.LANCZOS), 1 + (z1 - 1) * j / max(1, len(paths) - 1))
            frame = img.convert("RGBA")
            # Captions pop in over 4 frames.
            a = min(1.0, (j + 1) / 4)
            frame.alpha_composite(label if a >= 1 else Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 0)), label, a))
            last = frame.convert("RGB")
            enc.stdin.write(last.tobytes())
            total += 1
    card = end_card(last)
    for i in range(int(spec.get("end_seconds", 2.5) * FPS)):
        enc.stdin.write(Image.blend(last, card, min(1.0, i / 8)).tobytes())
        total += 1
    enc.stdin.close()
    enc.wait()

    seconds = total / FPS
    here = os.path.dirname(os.path.abspath(__file__))
    wav = OUT.rsplit(".", 1)[0] + "-music.wav"
    subprocess.run([sys.executable, os.path.join(here, "make_music.py"), wav, f"{seconds + 0.5:.2f}", str(spec.get("music_seed", 1))], check=True, stdout=subprocess.DEVNULL)
    sr = 44100
    fx = np.zeros(int(sr * (seconds + 0.5)))
    rng = np.random.default_rng(5)
    for t0 in hits:
        w = whoosh(sr, 1.2, rng)
        s = max(0, int((t0 - 0.6) * sr))
        fx[s:s + len(w)] += w[:len(fx) - s]
    fxwav = OUT.rsplit(".", 1)[0] + "-fx.wav"
    with wave.open(fxwav, "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(sr)
        f.writeframes((np.clip(fx * 0.8, -1, 1) * 32767).astype(np.int16).tobytes())
    fade = f"afade=t=in:d=0.3,afade=t=out:st={seconds - 1.5:.2f}:d=1.5"
    voice = spec.get("voiceover")
    inputs = ["-i", silent, "-i", wav, "-i", fxwav] + (["-i", voice] if voice else [])
    if voice:
        ms = int(spec.get("voice_delay", 0.2) * 1000)
        graph = (f"[1:a]volume=0.22,{fade}[m];[2:a]volume=0.5[w];[3:a]adelay={ms}|{ms},loudnorm=I=-15:TP=-2[v];"
                 f"[m][w][v]amix=inputs=3:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]")
    else:
        graph = f"[1:a]volume=0.55,{fade}[m];[2:a]volume=0.9[w];[m][w]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]"
    subprocess.run(["ffmpeg", "-v", "error", "-y"] + inputs + ["-filter_complex", graph,
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-shortest", OUT], check=True)
    for f in (wav, fxwav, silent):
        os.remove(f)
    print(OUT, f"{seconds:.1f}s")


main()

"""Cut a cinematic World Drive recording (tools/capture_cinematic.js) into a calm 9:16 Reel.

Usage: python3 tools/cinematic_edit.py <fonts-dir> <capture-dir> <spec.json> <out.mp4>

spec.json:
  {
    "hook": "I made a game where you can drive anywhere on Earth.",   top line for the first seconds
    "hook_seconds": 3.0,
    "cuts": [{"clip": 0, "start": 0.5, "seconds": 4.0, "caption": "Golden Gate Bridge"}, ...],
                                    optional; default: every clip in order, whole
    "fade": 0.4,                    seconds of crossfade between cuts (0 = hard cut)
    "voiceover": "path/to/voice.mp3",   optional
    "music_seed": 7,
    "end_seconds": 2.5,
    "tagline": "Comment a place. I'll drive it."
  }

No punch-ins, no shouting captions: the place name small in gold at the top, one hook line under it to open, soft crossfades, then the end card with the URL.
"""
import json
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONTS, CAP, SPEC, OUT = sys.argv[1:5]
spec = json.load(open(SPEC))
info = json.load(open(os.path.join(CAP, "montage.json")))
W, H, FPS = 1080, 1920, 30
ACCENT, TEXT, BG = "#FFD23F", "#FFFFFF", (11, 13, 16)
SAFE_TOP = 250   # keep clear of the Reels UI
FADE = spec.get("fade", 0.4)
END_S = spec.get("end_seconds", 2.5)
HOOK_S = spec.get("hook_seconds", 3.0)
SG = "SpaceGrotesk%5Bwght%5D.ttf"


def font(size, wght):
    f = ImageFont.truetype(os.path.join(FONTS, SG), size)
    f.set_variation_by_axes([wght])
    return f


HOOK_F, PLACE_F = font(70, 700), font(46, 600)


def wrap(d, text, f, width):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= width or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    return lines + ([cur] if cur else [])


def shadowed(paint):
    """A transparent layer with paint(draw, fill_or_None) drawn over a soft shadow."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    paint(ImageDraw.Draw(sh), (0, 0, 0, 200))
    layer.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
    paint(ImageDraw.Draw(layer), None)
    return layer


def hook_layer(text):
    def paint(d, shadow):
        y = SAFE_TOP + 72
        for ln in wrap(d, text, HOOK_F, W - 160):
            d.text((W // 2, y), ln, font=HOOK_F, fill=shadow or TEXT, anchor="mt")
            y += 84
    return shadowed(paint)


def place_layer(text):
    def paint(d, shadow):
        if text:
            d.text((W // 2, SAFE_TOP), text.upper(), font=PLACE_F, fill=shadow or ACCENT, anchor="mt")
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


def frames_of(cut):
    clip = info["clips"][cut["clip"]]
    d = os.path.join(CAP, f"clip-{cut['clip']}")
    names = sorted(f for f in os.listdir(d) if f.endswith(".jpg"))
    start = int(cut.get("start", 0) * FPS)
    n = int(cut["seconds"] * FPS) if cut.get("seconds") else len(names) - start
    return clip, [os.path.join(d, x) for x in names[start:start + n]]


def load(path):
    return Image.open(path).convert("RGB").resize((W, H), Image.LANCZOS)


def main():
    silent = OUT.rsplit(".", 1)[0] + "-silent.mp4"
    enc = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart", silent],
        stdin=subprocess.PIPE)
    cuts = spec.get("cuts") or [{"clip": i, "caption": c.get("place", "")} for i, c in enumerate(info["clips"])]
    hook = hook_layer(spec["hook"]) if spec.get("hook") else None
    nf = int(FADE * FPS)
    shots = []
    for cut in cuts:
        clip, paths = frames_of(cut)
        shots.append((paths, place_layer(cut.get("caption", clip.get("place", "")))))

    total, last, tail = 0, None, []

    def emit(img, label):
        nonlocal total, last
        frame = img.convert("RGBA")
        frame.alpha_composite(label)
        if hook and total < HOOK_S * FPS:
            a = min(1.0, (HOOK_S * FPS - total) / 8)   # fade the hook out over its last 8 frames
            frame.alpha_composite(Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 0)), hook, a) if a < 1 else hook)
        last = frame.convert("RGB")
        enc.stdin.write(last.tobytes())
        total += 1

    for k, (paths, label) in enumerate(shots):
        body = paths[:len(paths) - nf] if k < len(shots) - 1 else paths
        for j, p in enumerate(body):
            img = load(p)
            if j < len(tail):   # crossfade from the previous shot's last frames
                img = Image.blend(load(tail[j]), img, (j + 1) / (len(tail) + 1))
            emit(img, label)
        tail = paths[len(paths) - nf:] if k < len(shots) - 1 and nf else []
    card = end_card(last)
    for i in range(int(END_S * FPS)):
        enc.stdin.write(Image.blend(last, card, min(1.0, i / 12)).tobytes())
        total += 1
    enc.stdin.close()
    enc.wait()

    seconds = total / FPS
    here = os.path.dirname(os.path.abspath(__file__))
    wav = OUT.rsplit(".", 1)[0] + "-music.wav"
    subprocess.run([sys.executable, os.path.join(here, "make_music.py"), wav, f"{seconds + 0.5:.2f}", str(spec.get("music_seed", 1))],
                   check=True, stdout=subprocess.DEVNULL)
    fade = f"afade=t=in:d=0.6,afade=t=out:st={seconds - 1.5:.2f}:d=1.5"
    voice = spec.get("voiceover")
    if voice:
        graph = (f"[1:a]volume=0.22,{fade}[m];[2:a]adelay=300|300,loudnorm=I=-16:TP=-2[v];"
                 f"[m][v]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]")
        cmd = ["ffmpeg", "-v", "error", "-y", "-i", silent, "-i", wav, "-i", voice, "-filter_complex", graph]
    else:
        cmd = ["ffmpeg", "-v", "error", "-y", "-i", silent, "-i", wav, "-filter_complex", f"[1:a]{fade},loudnorm=I=-14:TP=-1.5:LRA=11[a]"]
    subprocess.run(cmd + ["-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-shortest", OUT], check=True)
    os.remove(wav)
    os.remove(silent)
    print(OUT, f"{seconds:.1f}s")


main()

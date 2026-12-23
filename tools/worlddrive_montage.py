"""Cut a World Drive stunt montage (tools/capture_montage.js) into a fast 9:16 Reel with a voiceover.

Usage: python3 tools/worlddrive_montage.py <fonts-dir> <montage-dir> <spec.json> <out.mp4>

spec.json:
  {
    "captions": ["DRIVE ANYWHERE.", "TIMES SQUARE.", "MONACO.", "OOPS."],   one per clip, big and short
    "voiceover": "path/to/voice.mp3",        optional; mixed over the music
    "music_seed": 7,                          tools/make_music.py seed
    "trim_start": 0.3, "clip_seconds": 4.2,   seconds kept from each clip
    "end_seconds": 2.5,
    "tagline": "Drive the Moon."                end card line under WORLD DRIVE (optional)
  }
Hard cuts every few seconds, a quick punch-in at each cut, the place name small above the caption,
the game's own stunt call-outs and map credit (already in the frames), then a short end card.
"""
import json
import os
import subprocess
import sys

import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from end_card import end_card_frames  # noqa: E402
from punchy_edit_fx import whoosh  # noqa: E402

FONTS, MONT, SPEC, OUT = sys.argv[1:5]
spec = json.load(open(SPEC))
info = json.load(open(os.path.join(MONT, "montage.json")))
W, H, FPS = 1080, 1920, 30
ACCENT, TEXT, BG = "#FFD23F", "#FFFFFF", (11, 13, 16)
SAFE_TOP = 230
TRIM = spec.get("trim_start", 0.3)
CLIP_S = spec.get("clip_seconds", 4.2)
END_S = spec.get("end_seconds", 2.5)


def font(name, size, wght):
    f = ImageFont.truetype(os.path.join(FONTS, name), size)
    f.set_variation_by_axes([wght])
    return f


SG = "SpaceGrotesk%5Bwght%5D.ttf"
CAP_F = font(SG, 118, 700)
TAG_F = font(SG, 50, 700)
SUB_F = font(SG, 60, 700)
URL_F = font(SG, 44, 700)
NOTE_F = font(SG, 36, 600)


def subtitle_layer(text, y=1400):
    """The voiceover's words, big and readable for muted viewers (spec "subs": [[t0, t1, text]])."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=SUB_F) <= W - 160 or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    for k, ln in enumerate(lines):
        d.text((W // 2, y + k * 76), ln, font=SUB_F, fill=TEXT, anchor="mt", stroke_width=7, stroke_fill=(0, 0, 0, 255))
    return layer


def url_layer(y=1580):
    """A small worlddrive.app pill (spec "url_from": seconds) so the site is on screen before the end card."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    label = spec.get("url", "worlddrive.app")
    tw = d.textlength(label, font=URL_F)
    d.rounded_rectangle((W // 2 - tw / 2 - 30, y - 36, W // 2 + tw / 2 + 30, y + 36), 36, fill=ACCENT)
    d.text((W // 2, y), label, font=URL_F, fill=BG, anchor="mm")
    return layer


def caption_layer(caption, place, colour=None, note=""):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    # A "|" in the caption breaks the line there.
    words, lines, cur = caption.replace("|", " | ").split(), [], ""
    for w in words:
        if w == "|":
            lines.append(cur)
            cur = ""
            continue
        t = (cur + " " + w).strip()
        if d.textlength(t, font=CAP_F) <= W - 120 or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    y = SAFE_TOP + 20

    def paint(dd, shadow):
        yy = y
        if place:
            dd.text((W // 2, yy), place.upper(), font=TAG_F, fill=shadow or ACCENT, anchor="mt", stroke_width=5, stroke_fill=(0, 0, 0, 255))
            yy += 72
        for ln in lines:
            dd.text((W // 2, yy), ln, font=CAP_F, fill=shadow or colour or TEXT, anchor="mt", stroke_width=0)
            yy += 128
        if note:
            dd.text((W // 2, yy + 14), note, font=NOTE_F, fill=shadow or TEXT, anchor="mt", stroke_width=3, stroke_fill=(0, 0, 0, 255))

    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    paint(ImageDraw.Draw(sh), (0, 0, 0, 235))
    layer.alpha_composite(sh.filter(ImageFilter.GaussianBlur(12)))
    layer.alpha_composite(sh.filter(ImageFilter.GaussianBlur(4)))
    paint(d, None)
    return layer


def counter_layer(value, label):
    """A big stat in the caption's place (spec "counters": [{"from": s, "to": s, "count": 17000, "label": "VISITS"}])."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    def paint(d, fill, fill2):
        d.text((W // 2, SAFE_TOP), f"{value:,}+", font=font(SG, 250, 700), fill=fill, anchor="mt")
        d.text((W // 2, SAFE_TOP + 235), label, font=font(SG, 92, 700), fill=fill2, anchor="mt")
    paint(ImageDraw.Draw(layer), (0, 0, 0, 230), (0, 0, 0, 230))
    layer = layer.filter(ImageFilter.GaussianBlur(12))
    paint(ImageDraw.Draw(layer), ACCENT, TEXT)
    return layer


def end_card(last):
    bg = last.filter(ImageFilter.GaussianBlur(28)).convert("RGBA")
    bg.alpha_composite(Image.new("RGBA", (W, H), (*BG, 185)))
    d = ImageDraw.Draw(bg)
    y = H // 2 - 260
    d.text((W // 2, y), "WORLD DRIVE", font=font(SG, 128, 700), fill=ACCENT, anchor="mm")
    y += 120
    d.text((W // 2, y), spec.get("tagline", "Drive anywhere on Earth — or the Moon."), font=font(SG, 56, 600), fill=TEXT, anchor="mm")
    y += 130
    pill_f = font(SG, 60, 700)
    label = spec.get("url", "worlddrive.app")
    tw = d.textlength(label, font=pill_f)
    d.rounded_rectangle((W // 2 - tw / 2 - 48, y - 54, W // 2 + tw / 2 + 48, y + 54), 54, fill=ACCENT)
    d.text((W // 2, y), label, font=pill_f, fill=BG, anchor="mm")
    y += 110
    d.text((W // 2, y), "Free · in your browser", font=font(SG, 44, 500), fill=(225, 225, 225), anchor="mm")
    return bg.convert("RGB")


def punch(img, k):
    """Zoom in by factor k about the centre (the quick punch-in after a cut)."""
    if k <= 1.0001:
        return img
    cw, ch = W / k, H / k
    return img.resize((W, H), Image.BILINEAR, box=((W - cw) / 2, (H - ch) / 2, (W + cw) / 2, (H + ch) / 2))


def main():
    silent = OUT.rsplit(".", 1)[0] + "-silent.mp4"
    enc = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", silent],
        stdin=subprocess.PIPE)
    captions = spec.get("captions", [])
    # "cuts": [{"clip": 1, "start": 1.0, "seconds": 4.0, "caption": "..."}] picks the order and the
    # moment of each cut; without it every clip is used in order with trim_start/clip_seconds.
    cuts = spec.get("cuts") or [{"clip": i, "start": TRIM, "seconds": CLIP_S, "caption": captions[i] if i < len(captions) else ""}
                                for i in range(len(info["clips"]))]
    last, total, hits = None, 0, []
    subs_cache, url_pill = {}, url_layer()
    for cut in cuts:
        # "join": true carries straight on from the cut before (only the words change): no punch-in or whoosh.
        if not cut.get("join"):
            hits.append(total / FPS)
        i = cut["clip"]
        # "dir": take this cut from another recording, e.g. the week's Earth bank (~/earth-bank/<date>).
        mont = os.path.expanduser(cut.get("dir", MONT))
        clip = (json.load(open(os.path.join(mont, "montage.json"))) if mont != MONT else info)["clips"][i]
        d = os.path.join(mont, f"clip-{i}")
        names = sorted(f for f in os.listdir(d) if f.endswith(".jpg"))
        start = round(cut.get("start", TRIM) * FPS)
        names = names[start:start + round(cut.get("seconds", CLIP_S) * FPS)]
        cap = caption_layer(cut.get("caption", ""), cut.get("place", clip.get("place", "")), cut.get("colour"), cut.get("note", ""))
        for j, n in enumerate(names):
            img = Image.open(os.path.join(d, n)).convert("RGB")
            if cut.get("crop_top"):
                # Trim the top (buttons the recording didn't hide) and keep 9:16, bottom (map credit) kept.
                sw, sh = img.size
                ct = int(cut["crop_top"])
                cw = round((sh - ct) * sw / sh)
                strip = img.crop((0, sh - 34, sw, sh)).resize((W, round(34 * W / sw)), Image.LANCZOS)
                img = img.crop(((sw - cw) // 2, ct, (sw - cw) // 2 + cw, sh)).resize((W, H), Image.LANCZOS)
                # The whole map credit line, unzoomed, back along the bottom.
                img.paste(strip, (0, H - strip.height))
            else:
                img = img.resize((W, H), Image.LANCZOS)
            if cut.get("zoom"):
                # "zoom": k, "focus_y": 0..1 — a closer frame round that height (e.g. the sea, not the sky).
                k, fy = float(cut["zoom"]), float(cut.get("focus_y", 0.5))
                cw, ch = W / k, H / k
                top = min(max(0, fy * H - ch / 2), H - ch)
                credit = img.crop((0, H - 64, W, H))
                img = img.resize((W, H), Image.BILINEAR, box=((W - cw) / 2, top, (W + cw) / 2, top + ch))
                img.paste(credit, (0, H - 64))
            img = punch(img, 1 if cut.get("join") else 1 + 0.08 * max(0, 1 - j / 6))
            frame = img.convert("RGBA")
            frame.alpha_composite(cap)
            now = total / FPS
            for t0, t1, text, *at in spec.get("subs", []):  # a fourth number: how far down the screen (px)
                if t0 <= now < t1:
                    if text not in subs_cache:
                        subs_cache[text] = subtitle_layer(text, *at)
                    frame.alpha_composite(subs_cache[text])
            for c in spec.get("counters", []):
                if c["from"] <= now < c["to"]:
                    # Counts up fast over "over" seconds (0.8) and lands on the round number.
                    k = min(1.0, (now - c["from"] + 1 / FPS) / c.get("over", 0.8))
                    frame.alpha_composite(counter_layer(round(c["count"] * (1 - (1 - k) ** 3)), c["label"]))
            if spec.get("url_from") is not None and now >= spec["url_from"]:
                frame.alpha_composite(url_pill)
            last = frame.convert("RGB")
            enc.stdin.write(last.tobytes())
            total += 1
    if spec.get("animated_end_card"):
        # The World Drive end card (tools/end_card.py: logo, game screens, worlddrive.app pill).
        for frame in end_card_frames(last, spec, lambda size, wght: font(SG, size, wght), END_S):
            enc.stdin.write(frame.tobytes())
            total += 1
    else:
        card = end_card(last)
        for i in range(int(END_S * FPS)):
            enc.stdin.write(Image.blend(last, card, min(1.0, i / 6)).tobytes())
            total += 1
    enc.stdin.close()
    enc.wait()

    seconds = total / FPS
    here = os.path.dirname(os.path.abspath(__file__))
    wav = OUT.rsplit(".", 1)[0] + "-music.wav"
    subprocess.run([sys.executable, os.path.join(here, "make_music.py"), wav, f"{seconds + 0.5:.2f}", str(spec.get("music_seed", 1))],
                   check=True, stdout=subprocess.DEVNULL)
    fade = f"afade=t=out:st={seconds - 1.2:.2f}:d=1.2"
    voice = spec.get("voiceover")
    if voice and spec.get("whooshes"):
        # A whoosh into every cut and the end card (under the voice and music).
        sr = 44100
        fx = np.zeros(int(sr * (seconds + 0.5)))
        rng = np.random.default_rng(5)
        for t0 in hits[1:] + [total / FPS - END_S * FPS / FPS]:
            w = whoosh(sr, 0.9, rng)
            st = max(0, int((t0 - 0.45) * sr))
            fx[st:st + len(w)] += w[:len(fx) - st]
        # "booms": [t...] a low thump and debris hiss on a crash; "sirens": [[t0, t1]...] the police
        # siren as the game makes it (chase.js: a sawtooth swept 940 +- 340 Hz, softened).
        for t0 in spec.get("booms", []):
            t = np.arange(int(sr * 1.1)) / sr
            noise = np.convolve(rng.standard_normal(len(t)), np.ones(60) / 60, "same")
            b = np.sin(2 * np.pi * (38 * t + 14 * (1 - np.exp(-9 * t)))) * np.exp(-5 * t) + 3.2 * noise * np.exp(-4 * t)
            st = int(t0 * sr)
            fx[st:st + len(b)] += 1.1 * b[:max(0, len(fx) - st)]
        for t0, t1 in spec.get("sirens", []):
            t = np.arange(int(sr * (t1 - t0))) / sr
            freq = 940 + 340 * (2 * np.abs(2 * ((0.32 * t + 0.1) % 1) - 1) - 1)
            saw = 2 * ((np.cumsum(freq) / sr) % 1) - 1
            saw = np.convolve(saw, np.ones(18) / 18, "same") * np.minimum(1, np.minimum(t / 0.15, (t1 - t0 - t) / 0.25))
            st = int(t0 * sr)
            fx[st:st + len(saw)] += 0.28 * saw[:max(0, len(fx) - st)]
        fxwav = OUT.rsplit(".", 1)[0] + "-fx.wav"
        with wave.open(fxwav, "wb") as f:
            f.setnchannels(1); f.setsampwidth(2); f.setframerate(sr)
            f.writeframes((np.clip(fx * 0.8, -1, 1) * 32767).astype(np.int16).tobytes())
        graph = (f"[1:a]volume=0.24,{fade}[m];[3:a]volume=0.35[w];[2:a]adelay=250|250,loudnorm=I=-16:TP=-2[v];"
                 f"[m][w][v]amix=inputs=3:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]")
        if spec.get("voice_delay") is not None:
            graph = graph.replace("adelay=250|250", f"adelay={int(spec['voice_delay'] * 1000)}|{int(spec['voice_delay'] * 1000)}")
        cmd = ["ffmpeg", "-v", "error", "-y", "-i", silent, "-i", wav, "-i", voice, "-i", fxwav, "-filter_complex", graph]
    elif voice:
        # Voice up front, music low under it, then the whole mix to -14 LUFS.
        graph = (f"[1:a]volume=0.22,{fade}[m];[2:a]adelay=250|250,loudnorm=I=-16:TP=-2[v];"
                 f"[m][v]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]")
        cmd = ["ffmpeg", "-v", "error", "-y", "-i", silent, "-i", wav, "-i", voice, "-filter_complex", graph]
    else:
        cmd = ["ffmpeg", "-v", "error", "-y", "-i", silent, "-i", wav, "-filter_complex", f"[1:a]{fade},loudnorm=I=-14:TP=-1.5:LRA=11[a]"]
    subprocess.run(cmd + ["-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-shortest", OUT], check=True)
    os.remove(wav)
    if os.path.exists(OUT.rsplit('.', 1)[0] + '-fx.wav'):
        os.remove(OUT.rsplit('.', 1)[0] + '-fx.wav')
    os.remove(silent)
    print(OUT, f"{seconds:.1f}s")


main()

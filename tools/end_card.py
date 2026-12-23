"""World Drive end card for 9:16 Reels: the real logo, real game screens fanned out, the URL pill.

Animated (about 3.5 s): the last shot blurs and darkens, the logo pops in, three game screens
slide in as tilted cards with a slow push inside each, then the tagline, the gold worlddrive.app
pill (one soft pulse) and "Free · in your browser".

Used by punchy_edit.py and cinematic_edit.py:
    from end_card import end_card_frames
    for frame in end_card_frames(last_rgb_image, spec, font, seconds): encoder.write(frame.tobytes())

spec keys it reads: "tagline" (default "Drive anywhere on Earth."), "end_cards" (three names from
tools/endcard/, left, centre, right; default golden-gate, globe-menu, moon-city), "end_labels"
(chips under the cards; default "Real Earth", "Pick anywhere", "The Moon").
Everything important sits between y 230 and y 1545 so Instagram's caption and buttons don't cover it.
"""
import math, os
from PIL import Image, ImageDraw, ImageFilter

W, H, FPS = 1080, 1920, 30
ACCENT, TEXT, NAVY = (255, 210, 63), (255, 255, 255), (4, 8, 22)
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "endcard")

DEFAULT_CARDS = ["golden-gate", "globe-menu", "moon-city"]
DEFAULT_LABELS = ["Real Earth", "Pick anywhere", "The Moon"]


def ease_out(t):
    t = min(1.0, max(0.0, t))
    return 1 - (1 - t) ** 3


def back_out(t):
    t = min(1.0, max(0.0, t))
    c = 1.7
    return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2


def rounded(img, r):
    m = Image.new("L", img.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, img.size[0] - 1, img.size[1] - 1), r, fill=255)
    out = img.convert("RGBA")
    out.putalpha(m)
    return out


def cover(img, w, h, zoom=1.0):
    """Crop img to fill w x h, pushed in by zoom."""
    s = max(w / img.width, h / img.height) * zoom
    cw, ch = w / s, h / s
    x, y = (img.width - cw) / 2, (img.height - ch) / 2
    return img.resize((w, h), Image.LANCZOS, box=(x, y, x + cw, y + ch))


def card(img, w, h, zoom, label, chip_font, where="bl"):
    """A game screen as a card: white rim, rounded corners, label chip at the bottom-left."""
    rim = 8
    inner = cover(img, w - 2 * rim, h - 2 * rim, zoom)
    c = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(c).rounded_rectangle((0, 0, w - 1, h - 1), 30, fill=(255, 255, 255, 255))
    c.alpha_composite(rounded(inner, 24), (rim, rim))
    if label:
        d = ImageDraw.Draw(c)
        tw = d.textlength(label, font=chip_font)
        x0 = 26 if where[1] == "l" else w - 26 - tw - 40
        y1 = h - 26 if where[0] == "b" else 26 + 58
        d.rounded_rectangle((x0, y1 - 58, x0 + tw + 40, y1), 29, fill=(4, 8, 22, 225))
        d.text((x0 + 20, y1 - 29), label, font=chip_font, fill=ACCENT, anchor="lm")
    return c


def shadow_of(layer, blur=22, alpha=170):
    a = layer.getchannel("A").point(lambda v: v * alpha // 255)
    sh = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    sh.putalpha(a)
    pad = blur * 3
    big = Image.new("RGBA", (layer.width + 2 * pad, layer.height + 2 * pad), (0, 0, 0, 0))
    big.alpha_composite(sh, (pad, pad))
    return big.filter(ImageFilter.GaussianBlur(blur)), pad


def paste_center(base, layer, cx, cy, opacity=1.0, with_shadow=True):
    if opacity <= 0:
        return
    if opacity < 1:
        a = layer.getchannel("A").point(lambda v: int(v * opacity))
        layer = layer.copy()
        layer.putalpha(a)
    if with_shadow:
        sh, pad = shadow_of(layer)
        base.alpha_composite(sh, (int(cx - layer.width / 2 - pad), int(cy - layer.height / 2 - pad + 18)))
    base.alpha_composite(layer, (int(cx - layer.width / 2), int(cy - layer.height / 2)))


def end_card_frames(last, spec, font, seconds=3.5):
    """Yield RGB frames (W x H) of the animated end card, starting from the Reel's last frame."""
    names = spec.get("end_cards", DEFAULT_CARDS)
    labels = spec.get("end_labels", DEFAULT_LABELS)
    shots = [Image.open(os.path.join(HERE, n + ".jpg")).convert("RGB") for n in names]
    logo = Image.open(os.path.join(HERE, "logo.png")).convert("RGBA")
    chip_f, tag_f, pill_f, free_f = font(34, 700), font(54, 600), font(62, 700), font(42, 500)
    tagline = spec.get("tagline", "Drive anywhere on Earth.")

    last = last.convert("RGB").resize((W, H))
    blurred = last.filter(ImageFilter.GaussianBlur(30))
    # Navy wash: darker at top and bottom so the logo and pill read on any shot.
    wash = Image.new("RGBA", (W, H))
    wd = ImageDraw.Draw(wash)
    for y in range(H):
        v = abs(y / H - 0.5) * 2
        wd.line((0, y, W, y), fill=(*NAVY, int(175 + 60 * v)))

    n = int(seconds * FPS)
    for i in range(n):
        t = i / FPS
        # Background: crossfade sharp -> blurred+wash in 0.35 s, then a slow push.
        k = ease_out(t / 0.35)
        bg = Image.blend(last, blurred, k).convert("RGBA")
        w2 = wash.copy()
        w2.putalpha(wash.getchannel("A").point(lambda v: int(v * k)))
        bg.alpha_composite(w2)
        z = 1 + 0.04 * t / seconds
        if z > 1.0005:
            bg = cover(bg, W, H, z)
        f = bg

        # Logo: pop from 0.15 s.
        s = back_out((t - 0.15) / 0.45)
        if s > 0.01:
            lw = int(780 * s)
            lg = logo.resize((lw, int(logo.height * lw / logo.width)), Image.LANCZOS)
            paste_center(f, lg, W / 2, 380, opacity=min(1, (t - 0.15) / 0.2), with_shadow=False)

        # Cards: side cards fan in from the edges, centre card rises up over them.
        drift = 1.0 + 0.06 * t / seconds
        for side, (idx, start) in ((-1, (0, 0.35)), (1, (2, 0.45))):
            p = ease_out((t - start) / 0.55)
            if p <= 0:
                continue
            cd = card(shots[idx], 520, 340, drift, labels[idx] if idx < len(labels) else "", chip_f,
                      "tl" if side < 0 else "tr")
            rot = cd.rotate(-side * 7 * p, resample=Image.BICUBIC, expand=True)
            x = W / 2 + side * (255 + (1 - p) * 600)
            paste_center(f, rot, x, 800, opacity=p)
        p = ease_out((t - 0.6) / 0.55)
        cy = 1010
        if p > 0:
            cd = card(shots[1], 660, 420, drift, labels[1] if len(labels) > 1 else "", chip_f)
            sc = 0.85 + 0.15 * p
            cd = cd.resize((int(cd.width * sc), int(cd.height * sc)), Image.LANCZOS)
            paste_center(f, cd, W / 2, cy + (1 - p) * 160, opacity=p)

        # Text block: tagline, pill (one soft pulse), free line.
        txt = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(txt)
        a = ease_out((t - 1.0) / 0.4)
        if a > 0:
            ty = 1290 + (1 - a) * 30
            d.text((W / 2, ty), tagline, font=tag_f, fill=(*TEXT, int(255 * a)), anchor="mm")
        a = back_out((t - 1.15) / 0.45)
        if a > 0.01:
            pulse = 1 + 0.05 * math.sin(math.pi * min(1, max(0, (t - 2.0) / 0.5)))
            label = spec.get("url", "worlddrive.app")
            tw = d.textlength(label, font=pill_f)
            pw, ph = (tw + 110) * a * pulse, 112 * a * pulse
            py = 1410
            pill = Image.new("RGBA", (int(pw) + 2, int(ph) + 2), (0, 0, 0, 0))
            ImageDraw.Draw(pill).rounded_rectangle((0, 0, int(pw), int(ph)), int(ph / 2), fill=(*ACCENT, 255))
            paste_center(f, pill, W / 2, py)
            if a > 0.6:
                fs = font(max(10, int(62 * min(1, a) * pulse)), 700)
                ImageDraw.Draw(f).text((W / 2, py), label, font=fs, fill=NAVY, anchor="mm")
        a = ease_out((t - 1.45) / 0.4)
        if a > 0:
            d.text((W / 2, 1520), spec.get("free_line", "Free · in your browser"), font=free_f, fill=(225, 225, 225, int(255 * a)), anchor="mm")
        f.alpha_composite(txt)
        yield f.convert("RGB")

"""Render the night globe lit by World Drive's real drop-ins (the stats Reel's opening).

Usage: python3 -I tools/dropin_globe.py <cells.json> <earth-textures-dir> <outDir> [every-nth-frame]
cells.json: [[lat, lon, drop-ins, day index since the first day]...] from D1's dropins_daily (Earth).
Every place is moved to a 0.25 degree grid (about 25 km) and shaken inside it before it's drawn, so no
light says more than which town-sized area it's near. Writes <outDir>/clip-0/%05d.jpg and montage.json.
"""
import json, math, os, sys
import numpy as np
from PIL import Image
from concurrent.futures import ProcessPoolExecutor

CELLS, TEX, OUT = sys.argv[1:4]
STEP = int(sys.argv[4]) if len(sys.argv) > 4 else 1
W, H, FPS, SECONDS = 1080, 1920, 30, 12.6
rng = np.random.default_rng(4)
grid = {}
for lat, lon, n, d in json.load(open(CELLS)):
    k = (round(lat * 4), round(lon * 4))
    g = grid.setdefault(k, [0, 999]); g[0] += n; g[1] = min(g[1], d)
P = np.array([[a / 4, b / 4, n, d] for (a, b), (n, d) in grid.items()], float)
P[:, 0] += rng.uniform(-.11, .11, len(P)); P[:, 1] += rng.uniform(-.11, .11, len(P))
LAST = P[:, 3].max()
# When each light comes on (s): its first day's place in the first 2.6 s, a third of it at once.
ON = -1.0 + 3.6 * (P[:, 3] + rng.uniform(0, 1, len(P))) / (LAST + 1)
STARS = np.stack([rng.uniform(0, W, 700), rng.uniform(0, H, 700), rng.uniform(.15, .8, 700)], 1)
col = np.asarray(Image.open(os.path.join(TEX, 'colour.webp')).convert('RGB'), np.float32) / 255
TH, TW = col.shape[:2]
# Night: dark blue land and sea, no city lights of its own (every light is a drop-in).
lum = col.mean(2, keepdims=True)
blue = np.array([.10, .17, .34], np.float32)
sea = (col[..., 2:3] > col[..., 0:1] * 1.25).astype(np.float32)
base = (lum ** .8) * np.array([.42, .55, .85], np.float32) * (1 - sea * .62) + blue * .22

def ease(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)

# (t, lat, lon east unwrapped, radius px)
KEYS = [(0, 34, 40, 640), (3.9, 34, -18, 610), (11.0, 36, -62, 640), (12.3, 40.7, -74, 3400), (12.6, 40.7, -74, 3900)]
def view(t):
    for a, b in zip(KEYS, KEYS[1:]):
        if t <= b[0]:
            k = (t - a[0]) / (b[0] - a[0]); s = ease(k) if a[0] >= 11 else k
            return a[1] + (b[1] - a[1]) * s, a[2] + (b[2] - a[2]) * s, math.exp(math.log(a[3]) + (math.log(b[3]) - math.log(a[3])) * s)
    return KEYS[-1][1:]

def splat(size):
    r = int(size * 4) + 1; y, x = np.mgrid[-r:r + 1, -r:r + 1]; q = (x * x + y * y) / (size * size)
    return r, (np.exp(-q * 1.6) + .22 * np.exp(-q * .28)).astype(np.float32)

def frame(f):
    t = f / FPS; lat0, lon0, R = view(t); cx, cy = W / 2, 1010
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    X, Y = (x - cx) / R, (cy - y) / R
    r2 = X * X + Y * Y; inside = r2 < 1; Z = np.sqrt(np.clip(1 - r2, 0, 1))
    s0, c0 = math.sin(math.radians(lat0)), math.cos(math.radians(lat0))
    lat = np.arcsin(np.clip(Y * c0 + Z * s0, -1, 1)); lon = math.radians(lon0) + np.arctan2(X, Z * c0 - Y * s0)
    u = ((lon / (2 * math.pi) + .5) % 1) * TW; v = (.5 - lat / math.pi) * TH - .5
    u0 = np.floor(u).astype(int); fu = (u - u0)[..., None]; v0 = np.clip(np.floor(v).astype(int), 0, TH - 2); fv = np.clip(v - v0, 0, 1)[..., None]
    A = lambda i, j: base[i, j % TW]
    tex = (A(v0, u0) * (1 - fu) + A(v0, u0 + 1) * fu) * (1 - fv) + (A(v0 + 1, u0) * (1 - fu) + A(v0 + 1, u0 + 1) * fu) * fv
    img = np.zeros((H, W, 3), np.float32) + np.array([.018, .024, .045], np.float32)
    for sx, sy, b in STARS: img[int(sy), int(sx)] += b
    img = np.where(inside[..., None], tex * (.35 + .65 * Z[..., None]), img)
    r = np.sqrt(r2); rim = np.where(inside, np.exp(-(1 - r) * 16) * .55, np.exp(-(r - 1) * 13) * .6)
    img += rim[..., None] * np.array([.18, .45, 1.0], np.float32)
    la, lo = np.radians(P[:, 0]), np.radians(P[:, 1] - lon0)
    px = np.cos(la) * np.sin(lo); py = np.sin(la) * c0 - np.cos(la) * np.cos(lo) * s0; pz = np.sin(la) * s0 + np.cos(la) * np.cos(lo) * c0
    zoom = (R / 620) ** .55; glow = np.zeros((H, W), np.float32); hot = np.zeros((H, W), np.float32); cache = {}
    for i in np.nonzero((pz > .03) & (ON <= t))[0]:
        age = t - ON[i]; pop = 1 + 1.6 * math.exp(-age * 5)
        size = round(min(9, 2.0 + 1.1 * math.log(P[i, 2])) * zoom * pop * 2) / 2
        if size not in cache: cache[size] = splat(size)
        q, k = cache[size]; ix, iy = int(cx + px[i] * R), int(cy - py[i] * R)
        x0, x1, y0, y1 = max(0, ix - q), min(W, ix + q + 1), max(0, iy - q), min(H, iy + q + 1)
        if x0 >= x1 or y0 >= y1: continue
        w = min(1, .55 + .16 * math.log(P[i, 2]) + .8 * math.exp(-age * 5)) * min(1, pz[i] * 4)
        part = k[y0 - iy + q:y1 - iy + q, x0 - ix + q:x1 - ix + q] * w
        glow[y0:y1, x0:x1] += part; hot[y0:y1, x0:x1] += part ** 3
    img += glow[..., None] * np.array([1.0, .66, .16], np.float32) + hot[..., None] * np.array([.3, .4, .5], np.float32)
    img = 1 - np.exp(-1.35 * img)
    Image.fromarray((np.clip(img, 0, 1) ** .92 * 255).astype(np.uint8)).save(os.path.join(OUT, 'clip-0', f'{f // STEP:05d}.jpg'), quality=94, subsampling=0)

if __name__ == '__main__':
    os.makedirs(os.path.join(OUT, 'clip-0'), exist_ok=True)
    n = int(SECONDS * FPS)
    with ProcessPoolExecutor(3) as ex: list(ex.map(frame, range(0, n, STEP)))
    json.dump({'fps': FPS, 'size': [W, H], 'clips': [{'spot': 'globe', 'place': '', 'frames': n, 'credit': ''}]}, open(os.path.join(OUT, 'montage.json'), 'w'))
    print(len(P), 'lights,', n, 'frames')

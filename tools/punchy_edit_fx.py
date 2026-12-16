"""Sound effects shared by the Reel editors."""
import numpy as np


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

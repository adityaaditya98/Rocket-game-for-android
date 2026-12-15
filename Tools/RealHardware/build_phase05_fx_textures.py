"""Generates original procedural particle textures for the Phase 0.5 Desert effects slice.
Outputs RGBA PNGs (white RGB, authored alpha masks) to Assets/Game/Resources/Vfx/.
Run: python Tools/RealHardware/build_phase05_fx_textures.py
"""
import os
import numpy as np
from PIL import Image

ROOT = r"D:\Android development\rocket-game-for-android"
OUT = os.path.join(ROOT, "Assets", "Game", "Resources", "Vfx")


def smooth(t):
    return t * t * (3.0 - 2.0 * t)


def value_noise(size, cells, seed):
    rng = np.random.default_rng(seed)
    grid = rng.random((cells + 1, cells + 1))
    coords = np.linspace(0, cells, size, endpoint=False)
    y0 = np.floor(coords).astype(int)
    f = smooth(coords - y0)
    gy0 = grid[y0][:, y0]
    gy1 = grid[y0 + 1][:, y0]
    gx1 = grid[y0][:, y0 + 1]
    gx2 = grid[y0 + 1][:, y0 + 1]
    fx = f[None, :]
    fy = f[:, None]
    return (gy0 * (1 - fx) + gx1 * fx) * (1 - fy) + (gy1 * (1 - fx) + gx2 * fx) * fy


def fbm(size, seed, base=4, octaves=4):
    total = np.zeros((size, size))
    amp = 1.0
    norm = 0.0
    cells = base
    for k in range(octaves):
        total += value_noise(size, cells, seed + k * 17) * amp
        norm += amp
        amp *= 0.5
        cells *= 2
    return total / norm


def grid(size):
    c = np.linspace(-1.0, 1.0, size)
    x, y = np.meshgrid(c, c)
    r = np.sqrt(x * x + y * y)
    return x, y, r


def save_rgba(name, alpha, rgb=None):
    size = alpha.shape[0]
    alpha = np.clip(alpha, 0.0, 1.0)
    if rgb is None:
        rgb = np.ones((size, size, 3))
    else:
        rgb = np.clip(rgb, 0.0, 1.0)
    rgba = np.zeros((size, size, 4), dtype=np.uint8)
    rgba[..., :3] = (rgb * 255).astype(np.uint8)
    rgba[..., 3] = (alpha * 255).astype(np.uint8)
    path = os.path.join(OUT, name)
    Image.fromarray(rgba, mode="RGBA").save(path)
    print("WROTE", path, "alphaMax", round(float(alpha.max()), 3))


def main():
    os.makedirs(OUT, exist_ok=True)
    S = 256
    x, y, r = grid(S)
    n1 = fbm(S, 101, base=4, octaves=4)
    n2 = fbm(S, 202, base=6, octaves=4)
    n3 = fbm(S, 303, base=3, octaves=5)

    # 1) Desert exhaust: hot bright core fading into a soft turbulence-edged plume puff.
    core = np.exp(-(r * 1.65) ** 2)
    edge = np.clip((1.05 - r + (n1 - 0.5) * 0.55) * 2.0, 0.0, 1.0)
    alpha = np.clip(core * 1.1 + edge * 0.42 * (0.55 + 0.55 * n2), 0.0, 1.0) * np.clip(1.05 - r, 0.0, 1.0) ** 0.6
    save_rgba("DesertExhaust.png", alpha)

    # 2) Launch dust: dense billowing cloud with torn edges.
    alpha = np.clip((0.88 - r + (n1 - 0.5) * 0.85) * 2.3, 0.0, 1.0) * np.clip(1.1 - r, 0.0, 1.0) ** 0.7
    alpha *= 0.72 + 0.34 * n2
    save_rgba("DesertLaunchDust.png", alpha)

    # 3) Explosion fireball: sharper turbulent boundary with hot core holes.
    alpha = np.clip((0.80 - r + (n3 - 0.5) * 0.8) * 3.1, 0.0, 1.0) * np.clip(1.04 - r, 0.0, 1.0) ** 0.45
    alpha *= 0.78 + 0.3 * n2
    save_rgba("ExplosionFire.png", alpha)

    # 4) Explosion smoke: softer billows.
    alpha = np.clip((0.92 - r + (n2 - 0.5) * 0.72) * 2.0, 0.0, 1.0) * np.clip(1.12 - r, 0.0, 1.0) ** 0.8
    alpha *= 0.74 + 0.3 * n1
    save_rgba("ExplosionSmoke.png", alpha)

    # 5) Water splash: foamy crown with streaked spray.
    spokes = 0.5 + 0.5 * np.sin(np.arctan2(y, x) * 11.0 + n1 * 4.0)
    alpha = np.clip((0.82 - r + (n2 - 0.5) * 0.5) * 2.4, 0.0, 1.0) * np.clip(1.05 - r, 0.0, 1.0)
    alpha *= 0.58 + 0.5 * spokes * n1
    save_rgba("WaterSplash.png", alpha)

    # 6) Shockwave ring: thin bright ring.
    ring_r = np.sqrt(x * x + y * y)
    alpha = np.exp(-((ring_r - 0.76) / 0.075) ** 2) * (0.72 + 0.28 * n2)
    alpha *= np.clip((1.0 - ring_r) * 8.0, 0.0, 1.0)
    save_rgba("ShockwaveRing.png", alpha)

    # 7) Spark streak (64x64).
    S2 = 64
    x2, y2, r2 = grid(S2)
    streak = np.exp(-((y2) / 0.16) ** 2) * np.exp(-((x2 * 1.05) / 0.72) ** 4)
    alpha = np.clip(streak * 1.25, 0.0, 1.0)
    save_rgba("Spark.png", alpha)


if __name__ == "__main__":
    main()

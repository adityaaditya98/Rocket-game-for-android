"""Generates original procedural Phase 1 stage exhaust / vapor particle textures (all <= 512 px).
Outputs RGBA PNGs to Assets/Game/Resources/Vfx/:
  ArcticExhaust.png, ArcticLaunchVapor.png, VolcanicExhaust.png, MegapolisIonExhaust.png
Run: python Tools/RealHardware/build_phase1_fx_textures.py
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


def save_rgba(name, alpha, rgb):
    size = alpha.shape[0]
    alpha = np.clip(alpha, 0.0, 1.0)
    rgb = np.clip(rgb, 0.0, 1.0)
    rgba = np.zeros((size, size, 4), dtype=np.uint8)
    rgba[..., :3] = (rgb * 255).astype(np.uint8)
    rgba[..., 3] = (alpha * 255).astype(np.uint8)
    path = os.path.join(OUT, name)
    Image.fromarray(rgba, mode="RGBA").save(path)
    print("WROTE", path, "alphaMax", round(float(alpha.max()), 3), "size", size)


def solid_rgb(size, color):
    return np.ones((size, size, 3)) * np.array(color, dtype=float)[None, None, :]


def main():
    os.makedirs(OUT, exist_ok=True)
    S = 256
    x, y, r = grid(S)
    n1 = fbm(S, 1101, base=4, octaves=4)
    n2 = fbm(S, 1202, base=6, octaves=4)
    n3 = fbm(S, 1303, base=3, octaves=5)

    # 1) Arctic exhaust: bright cold core, icicle-like radial streaks and misty condensation halo.
    theta = np.arctan2(y, x)
    spokes = 0.5 + 0.5 * np.sin(theta * 9.0 + n1 * 5.0)
    core = np.exp(-(r * 2.1) ** 2)
    crystal_edge = np.clip((0.92 - r + (n2 - 0.5) * 0.42) * 2.7, 0.0, 1.0) * (0.52 + 0.48 * spokes)
    halo = np.clip((0.90 - r + (n1 - 0.5) * 0.55) * 1.7, 0.0, 1.0) * 0.34
    alpha = np.clip(core * 1.08 + crystal_edge * 0.50 + halo, 0.0, 1.0) * np.clip(1.02 - r, 0.0, 1.0) ** 0.55
    rgb = solid_rgb(S, (0.84, 0.96, 1.0))
    rgb[..., 0] *= 0.90 + 0.10 * np.clip(r * 1.2, 0, 1)
    save_rgba("ArcticExhaust.png", alpha, rgb)

    # 2) Arctic launch vapor: billowing frost condensation with torn crystalline edges.
    alpha = np.clip((0.86 - r + (n1 - 0.5) * 0.78) * 2.1, 0.0, 1.0) * np.clip(1.08 - r, 0.0, 1.0) ** 0.65
    alpha *= 0.72 + 0.34 * n2 + 0.10 * spokes
    rgb = solid_rgb(S, (0.93, 0.98, 1.0))
    save_rgba("ArcticLaunchVapor.png", np.clip(alpha, 0, 1), rgb)

    # 3) Volcanic exhaust: ember core (amber/orange) with dark soot-turbulent rim.
    core = np.exp(-(r * 1.75) ** 2)
    edge_mask = np.clip((1.02 - r + (n1 - 0.5) * 0.62) * 2.0, 0.0, 1.0)
    soot = np.clip((r - 0.34) * 1.5 + (n3 - 0.5) * 0.9, 0.0, 1.0)
    alpha = np.clip(core * 1.12 + edge_mask * 0.46 * (0.55 + 0.55 * n2), 0.0, 1.0) * np.clip(1.04 - r, 0.0, 1.0) ** 0.55
    hot = np.array([1.0, 0.74, 0.32])[None, None, :]
    ember = np.array([0.86, 0.30, 0.07])[None, None, :]
    soot_rgb = np.array([0.10, 0.075, 0.065])[None, None, :]
    heat = np.clip(core * 1.15 + n2 * 0.25, 0.0, 1.0)[..., None]
    rgb = hot * heat + ember * (1.0 - heat)
    soot_amt = (soot * 0.62)[..., None]
    rgb = rgb * (1.0 - soot_amt) + soot_rgb * soot_amt
    save_rgba("VolcanicExhaust.png", alpha, rgb)

    # 4) Megapolis ion exhaust: slender ion-blue core, sharp shock diamonds and electric halo.
    core = np.exp(-(y * 3.4) ** 2 - (x * 4.2) ** 2)
    diamond = np.exp(-(y * 2.0) ** 2) * (0.5 + 0.5 * np.cos(y * 26.0)) * np.exp(-(x * 5.0) ** 2)
    sheath = np.exp(-(x * 2.4) ** 2 - (y * 1.25) ** 2) * 0.46
    streak = np.clip((0.92 - r + (n2 - 0.5) * 0.32) * 2.4, 0.0, 1.0) * np.clip(1.6 - np.abs(x) * 5.0, 0.0, 1.0) * 0.16
    alpha = np.clip(core * 1.15 + diamond * 0.55 + sheath + streak, 0.0, 1.0) * np.clip(1.03 - r, 0.0, 1.0) ** 0.6
    white = np.array([0.88, 0.97, 1.0])[None, None, :]
    ion = np.array([0.18, 0.52, 1.0])[None, None, :]
    w = np.clip((core * 1.4 + diamond * 0.9), 0.0, 1.0)[..., None]
    rgb = white * w + ion * (1.0 - w)
    save_rgba("MegapolisIonExhaust.png", alpha, rgb)


if __name__ == "__main__":
    main()

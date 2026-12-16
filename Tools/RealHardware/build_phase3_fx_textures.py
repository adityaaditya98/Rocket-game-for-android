"""Generates original procedural Phase 3 hazard FX textures (256 px RGBA PNGs, <=512 budget, no third-party art).
Outputs to Assets/Game/Resources/Vfx/:
  IceCrack.png, IceDust.png, IceSpray.png, GeyserSteam.png, GeyserLava.png, GeyserEmber.png
Run: python Tools/RealHardware/build_phase3_fx_textures.py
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
    return x, y, np.sqrt(x * x + y * y), np.arctan2(y, x)


def save_rgba(name, alpha, rgb):
    size = alpha.shape[0]
    alpha = np.clip(alpha, 0.0, 1.0)
    rgb = np.clip(rgb, 0.0, 1.0)
    rgba = np.zeros((size, size, 4), dtype=np.uint8)
    rgba[..., :3] = (rgb * 255).astype(np.uint8)
    rgba[..., 3] = (alpha * 255).astype(np.uint8)
    path = os.path.join(OUT, name)
    Image.fromarray(rgba, mode="RGBA").save(path)
    print("WROTE", path, "bytes", os.path.getsize(path), "alphaMax", round(float(alpha.max()), 3))


def solid(size, color):
    return np.ones((size, size, 3)) * np.array(color, dtype=float)[None, None, :]


def main():
    os.makedirs(OUT, exist_ok=True)
    S = 256
    x, y, r, theta = grid(S)
    n1 = fbm(S, 3101, base=4, octaves=4)
    n2 = fbm(S, 3202, base=6, octaves=4)
    n3 = fbm(S, 3303, base=3, octaves=5)

    # 1) IceCrack: radial branching fracture cracks with icy halo
    cracks = np.zeros((S, S))
    rng = np.random.default_rng(31)
    for k in range(13):
        a = 2 * np.pi * k / 13 + rng.uniform(-0.14, 0.14)
        bend = rng.uniform(0.12, 0.26)
        # distance from ray with slight angular wobble
        wob = a + bend * np.sin(r * 5.5 + k) * 0.45
        d_theta = np.angle(np.exp(1j * (theta - wob)))
        dist = np.abs(d_theta) * np.maximum(r, 0.02)
        length = rng.uniform(0.55, 0.94)
        mask = (r < length) * (1.0 - np.clip((r - length + 0.22) / 0.22, 0, 1))
        line = np.exp(-(dist / 0.022) ** 2) * mask
        cracks = np.maximum(cracks, line * rng.uniform(0.72, 1.0))
        if k % 2 == 0:
            # branch split
            branch_a = a + rng.uniform(0.25, 0.5)
            d2 = np.angle(np.exp(1j * (theta - branch_a))) * np.maximum(r, 0.02)
            crack2 = np.exp(-(d2 / 0.022) ** 2) * (r > 0.35) * (r < length * 0.9)
            cracks = np.maximum(cracks, crack2 * 0.65)
    crack_core = np.exp(-(r * 3.0) ** 2)
    alpha = np.clip(cracks * 0.96 + crack_core * 0.85 + np.clip(0.5 - r, 0, 1) * n2 * 0.18, 0, 1) * np.clip(1.05 - r, 0, 1) ** 0.45
    rgb = solid(S, (0.80, 0.95, 1.0))
    rgb += np.clip(cracks, 0, 1)[..., None] * np.array([0.12, 0.05, 0.0])[None, None, :]
    save_rgba("IceCrack.png", alpha, rgb)

    # 2) IceDust: billowing frost cloud with torn crystalline edges
    alpha = np.clip((0.82 - r + (n1 - 0.5) * 0.95) * 2.2, 0, 1) * np.clip(1.08 - r, 0, 1) ** 0.6
    alpha *= 0.62 + 0.42 * n2 + 0.10 * np.sin(theta * 9 + n1 * 4)
    rgb = solid(S, (0.90, 0.97, 1.0))
    rgb[..., 2] *= 0.96 + 0.06 * n1
    save_rgba("IceDust.png", alpha, rgb)

    # 3) IceSpray: directional icy spray needles / shards (radial burst)
    needles = np.zeros((S, S))
    for k in range(44):
        a = rng.uniform(0, 2 * np.pi)
        r0 = rng.uniform(0.08, 0.5)
        r1 = r0 + rng.uniform(0.16, 0.42)
        width = rng.uniform(0.012, 0.035)
        d_theta = np.angle(np.exp(1j * (theta - a)))
        dist = np.abs(d_theta) * np.maximum(r, 0.02)
        seg = np.exp(-(dist / width) ** 2) * (r > r0) * (r < r1)
        taper = np.clip((r1 - r) / max(1e-3, (r1 - r0)), 0, 1) ** 0.7
        needles = np.maximum(needles, seg * taper * rng.uniform(0.55, 1.0))
    alpha = np.clip(needles * 0.95 + np.exp(-(r * 3.4) ** 2) * 0.58 + np.clip(0.65 - r, 0, 1) * n2 * 0.28, 0, 1) * np.clip(1.04 - r, 0, 1) ** 0.45
    rgb = solid(S, (0.84, 0.97, 1.0))
    save_rgba("IceSpray.png", alpha, rgb)

    # 4) GeyserSteam: ash/steam cloud with turbulent lobed edges
    lobes = 0.5 + 0.5 * np.cos(theta * 5 + n1 * 4.0)
    alpha = np.clip((0.88 - r + (n1 - 0.5) * 0.8 + (n3 - 0.5) * 0.35) * 2.1, 0, 1) * np.clip(1.06 - r, 0, 1) ** 0.5
    alpha *= 0.52 + 0.46 * n2 + 0.16 * lobes
    rgb = solid(S, (0.74, 0.71, 0.69))
    rgb[..., 0] += (n2 - 0.5) * 0.12
    save_rgba("GeyserSteam.png", alpha, rgb)

    # 5) GeyserLava: molten blob with white-hot core, orange body, dark crust rim
    core = np.exp(-(r * 2.0) ** 2)
    body = np.clip((0.78 - r + (n1 - 0.5) * 0.55) * 2.6, 0, 1)
    alpha = np.clip(body * 0.94 + core * 0.55, 0, 1) * np.clip(1.04 - r, 0, 1) ** 0.5
    hot = np.array([1.0, 0.86, 0.36])[None, None, :]
    mid = np.array([1.0, 0.36, 0.05])[None, None, :]
    crust = np.array([0.16, 0.06, 0.035])[None, None, :]
    w = np.clip(core * 1.25 + (n2 - 0.5) * 0.25, 0, 1)[..., None]
    rgb = hot * w + mid * (1.0 - w)
    rim = np.clip((r - 0.42) * 1.4 + (n3 - 0.5) * 0.4, 0, 1)[..., None]
    rgb = rgb * (1 - rim * 0.72) + crust * rim * 0.72
    save_rgba("GeyserLava.png", alpha, rgb)

    # 6) GeyserEmber: bright ember coal with halo
    core = np.exp(-(r * 4.2) ** 2)
    halo = np.exp(-(r * 1.9) ** 2) * 0.42
    alpha = np.clip(core * 1.2 + halo + np.clip(0.8 - r, 0, 1) * n2 * 0.24, 0, 1) * np.clip(1.03 - r, 0, 1) ** 0.6
    hot = np.array([1.0, 0.88, 0.46])[None, None, :]
    ember = np.array([1.0, 0.30, 0.04])[None, None, :]
    w = np.clip(core * 1.2, 0, 1)[..., None]
    rgb = hot * w + ember * (1.0 - w)
    save_rgba("GeyserEmber.png", alpha, rgb)


if __name__ == "__main__":
    main()

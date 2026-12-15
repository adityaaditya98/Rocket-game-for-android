"""Generate original, deterministic, tileable PBR / effect textures for Rocket Arcade.

Run from the game project root:
    python Tools/TextureUpgrade/generate_procedural_textures.py

Outputs go to Assets/Game/Resources/Surfaces/:
    RocketHull_BaseColor.jpg / _Normal.jpg / _Mask.png
    CityFacade_BaseColor.jpg / _Normal.jpg / _Mask.png / _Emission.jpg
    WaterNormal.png            (linear RGB normal map for ArcadeWater.shader)
    CloudNoise.png             (R = cloud body, G = detail, B = wisps)
    VfxSoftPuff.png            (RGBA soft particle puff)

All maps are periodic (FFT-filtered noise / wrapped patterns), 1024 px or 512 px.
Channel contract for URP/Lit masks: R = Metallic, G = Occlusion, B = 0, A = Smoothness.
"""
from __future__ import annotations

import pathlib

import numpy as np
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "Assets" / "Game" / "Resources" / "Surfaces"
OUT.mkdir(parents=True, exist_ok=True)


def norm01(a: np.ndarray) -> np.ndarray:
    lo, hi = float(a.min()), float(a.max())
    return (a - lo) / max(1e-9, hi - lo)


def fft_noise(n: int, seed: int, freq: float, power: float = 2.0) -> np.ndarray:
    """Periodic low-pass noise in [0, 1]; low freq = smoother, larger blobs."""
    rng = np.random.default_rng(seed)
    white = rng.standard_normal((n, n))
    spectrum = np.fft.fft2(white)
    fy = np.fft.fftfreq(n) * n
    fx = np.fft.fftfreq(n) * n
    r = np.sqrt(fx[None, :] ** 2 + fy[:, None] ** 2)
    filt = 1.0 / (1.0 + (r / max(freq, 0.01)) ** power)
    filt[0, 0] = 0.0
    return norm01(np.real(np.fft.ifft2(spectrum * filt)))


def smoothstep(e0: float, e1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def height_to_normal_gl(h: np.ndarray, strength: float) -> np.ndarray:
    """Periodic height [0,1] -> OpenGL (+Y up) tangent-space normal RGB in [0,1]."""
    dx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5
    drow = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5
    nx = -dx * strength
    ny = drow * strength
    nz = np.ones_like(h)
    length = np.sqrt(nx * nx + ny * ny + nz * nz)
    n = np.dstack([nx / length, ny / length, nz / length])
    return np.clip(n * 0.5 + 0.5, 0.0, 1.0)


def save_rgb(path: pathlib.Path, rgb: np.ndarray, quality: int = 94):
    arr = np.clip(rgb * 255.0 + 0.5, 0, 255).astype(np.uint8)
    img = Image.fromarray(arr, "RGB")
    if path.suffix.lower() in (".jpg", ".jpeg"):
        img.save(path, quality=quality, subsampling=0)
    else:
        img.save(path, optimize=True)
    print("wrote", path.relative_to(ROOT), img.size)


def save_rgba(path: pathlib.Path, rgba: np.ndarray):
    arr = np.clip(rgba * 255.0 + 0.5, 0, 255).astype(np.uint8)
    img = Image.fromarray(arr, "RGBA")
    img.save(path, optimize=True)
    print("wrote", path.relative_to(ROOT), img.size)


def make_rocket_hull(n: int = 1024):
    y, x = np.mgrid[0:n, 0:n] / float(n)
    fine = fft_noise(n, 101, 150.0, 2.2)
    mid = fft_noise(n, 102, 24.0, 2.0)
    large = fft_noise(n, 103, 7.0, 2.2)

    # Panel seams: 2 columns x 2 rows with a service hatch on the lower-right panel.
    def dist_periodic(a, target):
        d = np.abs(a - target)
        return np.minimum(d, 1.0 - d)

    vertical = dist_periodic(x, 0.5)
    horizontal = np.minimum(dist_periodic(y, 0.25), dist_periodic(y, 0.75))
    seam_v = 1.0 - smoothstep(0.0, 0.0045 + 0.002 * mid, vertical)
    seam_h = 1.0 - smoothstep(0.0, 0.0045 + 0.002 * mid, horizontal)
    seam = np.clip(np.maximum(seam_v, seam_h), 0.0, 1.0)
    # Secondary accent groove on the hatch panel.
    groove = (1.0 - smoothstep(0.0, 0.0035, dist_periodic(x, 0.78))) * smoothstep(0.55, 0.58, y) * (1.0 - smoothstep(0.93, 0.96, y))
    groove = np.maximum(groove, (1.0 - smoothstep(0.0, 0.0035, np.abs(y - 0.56))) * smoothstep(0.80, 0.82, x) * (1.0 - smoothstep(0.98, 1.0, x)))
    seam_soft = np.clip(seam + groove * 0.6, 0.0, 1.0)
    seam_glow = smoothstep(0.0, 0.035, np.minimum(vertical, horizontal) * 0.006)

    # Rivets along the seams (periodic spacing 1/12).
    rivet = np.zeros((n, n), dtype=np.float64)
    for ry in (0.25, 0.75):
        for k in range(1, 12):
            if k == 6:
                continue
            rx = k / 12.0
            dxp = (x - rx + 0.5) % 1.0 - 0.5
            dyp = (y - ry + 0.5) % 1.0 - 0.5
            d = np.sqrt((dxp * n / 1024.0) ** 2 + (dyp * n / 1024.0) ** 2) / 0.0055
            rivet = np.maximum(rivet, np.clip(1.0 - d * d, 0.0, 1.0) ** 0.6)
    for rx in (0.5,):
        for k in range(1, 18):
            ry = k / 18.0
            if abs(ry - 0.25) < 0.03 or abs(ry - 0.75) < 0.03:
                continue
            dxp = (x - rx + 0.5) % 1.0 - 0.5
            dyp = (y - ry + 0.5) % 1.0 - 0.5
            d = np.sqrt((dxp * n / 1024.0) ** 2 + (dyp * n / 1024.0) ** 2) / 0.0055
            rivet = np.maximum(rivet, np.clip(1.0 - d * d, 0.0, 1.0) ** 0.6)

    # Paint chips / scuffs (sparse, stronger near seams and edges).
    chip_noise = fft_noise(n, 106, 42.0, 1.7)
    chip_noise2 = fft_noise(n, 107, 85.0, 1.6)
    edge_wear = seam_soft * 0.55 + smoothstep(0.62, 0.95, large) * 0.3
    chips = smoothstep(0.70, 0.80, chip_noise * 0.7 + chip_noise2 * 0.3) * smoothstep(0.35, 0.75, edge_wear + 0.25)
    scuffs = smoothstep(0.72, 0.86, fft_noise(n, 108, 30.0, 1.6)) * 0.35
    grime = smoothstep(0.55, 0.9, large) * 0.08

    # Height (paint surface = 0.55)
    height = 0.55 + 0.018 * (fine - 0.5) + 0.010 * (mid - 0.5)
    height -= seam * 0.30 + groove * 0.18
    height += rivet * 0.14
    height -= chips * 0.04 + scuffs * 0.015

    # Neutral, near-white base colour so _BaseColor tinting chooses the final rocket colour.
    lum = 0.90 + (mid - 0.5) * 0.055 + (fine - 0.5) * 0.030 - grime * 0.25
    lum = lum - seam * 0.34 - groove * 0.18 - scuffs * 0.10 - chips * 0.03
    lum = lum + rivet * 0.06
    # Slightly warm/cool variation keeps it feeling painted rather than grey plastic.
    tint_var = (fft_noise(n, 109, 6.0, 2.0) - 0.5) * 0.025
    color = np.dstack([lum + tint_var, lum, lum - tint_var * 0.8])
    # Bare metal/primer shows through chips.
    chip_col = np.array([0.88, 0.86, 0.82])
    color = color * (1.0 - chips[..., None] * 0.65) + chip_col[None, None, :] * (chips[..., None] * 0.65)

    normal = height_to_normal_gl(np.clip(height, 0, 1), 7.5)

    metallic = np.clip(chips * 0.45 + seam * 0.02, 0.0, 0.7)
    ao = np.clip(1.0 - seam * 0.35 - groove * 0.2 - rivet * 0.05, 0.4, 1.0)
    smoothness = np.clip(0.44 + (large - 0.5) * 0.10 + (mid - 0.5) * 0.06 - chips * 0.16 - scuffs * 0.12 + rivet * 0.06, 0.14, 0.68)
    mask = np.dstack([metallic, ao, np.zeros_like(ao), smoothness])

    save_rgb(OUT / "RocketHull_BaseColor.jpg", color)
    save_rgb(OUT / "RocketHull_Normal.jpg", normal)
    save_rgba(OUT / "RocketHull_Mask.png", mask)


def make_city_facade(n: int = 1024, cols: int = 4, rows: int = 4):
    y, x = np.mgrid[0:n, 0:n] / float(n)
    cell_x, cell_y = 1.0 / cols, 1.0 / rows
    cx = (x % cell_x) * cols
    cy = (y % cell_y) * rows
    col_i = np.floor(x * cols).astype(int) % cols
    row_i = np.floor(y * rows).astype(int) % rows

    rng = np.random.default_rng(207)
    lit = rng.random((rows, cols)) < 0.30
    warm = rng.uniform(0.55, 1.0, (rows, cols))
    cyan_cell = rng.random((rows, cols)) < 0.03
    glass_tone = rng.uniform(-1.0, 1.0, (rows, cols))
    lit_map = np.where(lit, warm, 0.0)[row_i, col_i]
    cyan_map = cyan_cell[row_i, col_i].astype(np.float64)
    tone_map = glass_tone[row_i, col_i]

    fine = fft_noise(n, 203, 160.0, 2.0)
    mid = fft_noise(n, 204, 26.0, 2.0)

    # Window opening per floor cell: steel spandrel below, thin head frame above.
    margin_x, margin_top, margin_bottom = 0.085, 0.085, 0.175
    wx0, wx1 = margin_x, 1.0 - margin_x
    wy0, wy1 = margin_top, 1.0 - margin_bottom
    in_window = (cx > wx0) & (cx < wx1) & (cy > wy0) & (cy < wy1)
    edge_dist_x = np.minimum(cx - wx0, wx1 - cx)
    edge_dist_y = np.minimum(cy - wy0, wy1 - cy)
    edge_dist = np.minimum(edge_dist_x, edge_dist_y)
    edge_soft = smoothstep(0.0, 0.04, edge_dist)
    frame_mask = 1.0 - edge_soft * in_window.astype(np.float64)
    frame_mask = np.clip(frame_mask, 0.0, 1.0)

    mullion_v = (1.0 - smoothstep(0.0, 0.028, np.abs(cx - 0.5))) * in_window
    mullion_h = (1.0 - smoothstep(0.0, 0.035, np.abs(cy - (wy0 + 0.13)))) * in_window
    mullion = np.clip(np.maximum(mullion_v, mullion_h), 0.0, 1.0)
    solid_frame = np.clip(np.maximum(frame_mask, mullion), 0.0, 1.0)

    # Deep navy glass with subtle per-pane tone + diagonal sky reflection.
    grad = cy - wy0
    refl = np.exp(-((cx * 0.7 + cy * 0.45 - 0.52 - tone_map * 0.08) ** 2) / 0.012) * 0.2
    glass = np.zeros((n, n, 3))
    glass[..., 0] = 0.018 + 0.016 * grad + tone_map * 0.005
    glass[..., 1] = 0.048 + 0.040 * grad + tone_map * 0.008
    glass[..., 2] = 0.095 + 0.075 * grad + tone_map * 0.014
    glass += refl[..., None] * np.array([0.14, 0.22, 0.30])

    # Lit windows: warm interior light with a ceiling band and venetian-blind lines.
    blinds = 0.80 + 0.20 * smoothstep(0.35, 0.60, np.abs(((cy * 24.0) % 1.0) - 0.5))
    ceiling = np.exp(-((cy - (wy0 + 0.05)) ** 2) / 0.0040)
    warm_col = np.array([0.95, 0.56, 0.24])
    glow = lit_map * (0.40 + 0.28 * ceiling + 0.05 * grad) * blinds
    glass = glass * (1.0 - 0.5 * np.clip(lit_map, 0, 1)[..., None]) + warm_col[None, None, :] * (glow[..., None] * 0.8)
    cyan_col = np.array([0.20, 0.80, 0.90])
    cyan_glow = cyan_map * (0.24 + 0.22 * ceiling) * blinds
    glass = glass * (1.0 - 0.6 * cyan_map[..., None]) + cyan_col[None, None, :] * cyan_glow[..., None]

    # Dark anodized frame / spandrel with subtle panel joints and a top lip highlight.
    frame = np.zeros((n, n, 3))
    frame[:] = np.array([0.050, 0.072, 0.108])
    frame += ((mid - 0.5) * 0.028 + (fine - 0.5) * 0.016)[..., None]
    spandrel_line = 1.0 - smoothstep(0.0, 0.02, np.abs(cy - (wy1 + 0.055)))
    frame -= spandrel_line[..., None] * 0.018
    top_lip = np.exp(-((cy - (wy0 - 0.012)) ** 2) / 0.0008) * (cx > wx0) * (cx < wx1)
    frame += top_lip[..., None] * np.array([0.06, 0.08, 0.10])

    color = glass * (1.0 - solid_frame[..., None]) + frame * solid_frame[..., None]

    emission = np.zeros((n, n, 3))
    emission += warm_col[None, None, :] * (lit_map * (0.44 + 0.30 * ceiling) * blinds)[..., None]
    emission += cyan_col[None, None, :] * (cyan_map * (0.30 + 0.22 * ceiling) * blinds)[..., None]
    emission *= (1.0 - solid_frame)[..., None]
    color = np.clip(color, 0.0, 1.0)

    height = 0.35 + 0.42 * solid_frame + 0.05 * (mid - 0.5) + 0.015 * (fine - 0.5)
    normal = height_to_normal_gl(np.clip(height, 0, 1), 10.0)

    metallic = np.clip(0.12 + 0.55 * solid_frame, 0.0, 0.85)
    ao = np.clip(1.0 - 0.32 * frame_mask - 0.16 * mullion + 0.05 * (fine - 0.5), 0.45, 1.0)
    smoothness = np.clip(0.74 - 0.30 * solid_frame + (mid - 0.5) * 0.05, 0.25, 0.9)
    mask = np.dstack([metallic, ao, np.zeros_like(ao), smoothness])

    save_rgb(OUT / "CityFacade_BaseColor.jpg", color, quality=95)
    save_rgb(OUT / "CityFacade_Normal.jpg", normal, quality=95)
    save_rgba(OUT / "CityFacade_Mask.png", mask)
    save_rgb(OUT / "CityFacade_Emission.jpg", np.clip(emission, 0, 1), quality=95)


def make_water_normal(n: int = 512):
    y, x = np.mgrid[0:n, 0:n] / float(n)
    height = (
        0.48 * fft_noise(n, 301, 2.8, 2.4)
        + 0.27 * fft_noise(n, 302, 5.5, 2.2)
        + 0.11 * fft_noise(n, 303, 10.0, 2.0)
        + 0.03 * fft_noise(n, 304, 20.0, 1.8)
    )
    # A few crossing periodic swell trains for readable moving wave shapes.
    swells = (
        0.16 * np.sin(2 * np.pi * (2 * x + 1 * y) + 0.4)
        + 0.11 * np.sin(2 * np.pi * (-1 * x + 2 * y) + 1.9)
        + 0.07 * np.sin(2 * np.pi * (3 * x - 1 * y) + 3.1)
        + 0.04 * np.sin(2 * np.pi * (1 * x + 4 * y) + 5.0)
    )
    height = norm01(height + 0.5 * norm01(swells))
    normal = height_to_normal_gl(height, 20.0)
    # Flatten blue slightly to compensate for energy lost in xy; decode = rgb*2-1.
    save_rgb(OUT / "WaterNormal.png", normal)


def make_cloud_noise(n: int = 512):
    body = norm01(
        0.62 * fft_noise(n, 401, 2.6, 2.6)
        + 0.26 * fft_noise(n, 402, 5.5, 2.2)
        + 0.12 * fft_noise(n, 403, 11.0, 2.0)
    )
    detail = fft_noise(n, 404, 12.0, 2.0)
    wisps = norm01(fft_noise(n, 405, 4.0, 2.4) * 0.6 + fft_noise(n, 406, 9.0, 2.0) * 0.4)
    rgba = np.dstack([body, detail, wisps, np.ones_like(body)])
    arr = np.clip(rgba * 255 + 0.5, 0, 255).astype(np.uint8)
    img = Image.fromarray(arr, "RGBA")
    # Store RGB only (no alpha needed); importer treats CloudNoise as RGB.
    img.convert("RGB").save(OUT / "CloudNoise.png", optimize=True)
    print("wrote", (OUT / "CloudNoise.png").relative_to(ROOT), img.size)


def make_vfx_soft_puff(n: int = 256):
    yy, xx = np.mgrid[0:n, 0:n] / float(n - 1) * 2.0 - 1.0
    r = np.sqrt(xx * xx + yy * yy)
    noise = fft_noise(n, 501, 5.0, 2.0)
    noise2 = fft_noise(n, 502, 11.0, 1.8)
    radial = np.exp(-3.2 * r * r)
    radial *= 1.0 - smoothstep(0.70, 1.0, r)
    # Break the perfect circle into soft cloud-like lobes.
    alpha = radial * (0.62 + 0.38 * noise) * (0.82 + 0.18 * noise2)
    alpha = np.clip(alpha, 0.0, 1.0)
    rgba = np.dstack([np.ones_like(alpha), np.ones_like(alpha), np.ones_like(alpha), alpha])
    save_rgba(OUT / "VfxSoftPuff.png", rgba)


if __name__ == "__main__":
    make_rocket_hull()
    make_city_facade()
    make_water_normal()
    make_cloud_noise()
    make_vfx_soft_puff()
    print("Done.")

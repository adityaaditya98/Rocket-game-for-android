"""Generates original procedural Phase 3 ambience loops (22.05 kHz 16-bit mono WAV, no third-party samples).
Outputs:
  Assets/Game/Content/Hardware/Arctic/Audio/ambience_arctic_harbor.wav
  Assets/Game/Content/Hardware/Volcanic/Audio/ambience_volcanic_canyon.wav
  Assets/Game/Content/Hardware/Megapolis/Audio/ambience_megapolis_atoll.wav
Run: python Tools/RealHardware/build_phase3_audio.py
"""
import math
import os
import random
import struct
import wave

ROOT = r"D:\Android development\rocket-game-for-android"
RATE = 22050
OUT_DIRS = {
    "arctic": os.path.join(ROOT, "Assets", "Game", "Content", "Hardware", "Arctic", "Audio"),
    "volcanic": os.path.join(ROOT, "Assets", "Game", "Content", "Hardware", "Volcanic", "Audio"),
    "megapolis": os.path.join(ROOT, "Assets", "Game", "Content", "Hardware", "Megapolis", "Audio"),
}


def circular_noise(n, radius, seed):
    rnd = random.Random(seed)
    raw = [rnd.uniform(-1.0, 1.0) for _ in range(n)]
    if radius <= 0:
        return raw
    k = radius
    ext = raw[-k:] + raw + raw[:k]
    width = 2 * k + 1
    s = sum(ext[:width])
    out = [s / width]
    for i in range(1, n):
        s += ext[width - 1 + i] - ext[i - 1]
        out.append(s / width)
    rms = math.sqrt(sum(v * v for v in out) / n) or 1.0
    return [v / rms * 0.35 for v in out]


def circular_highpass(n, radius, seed):
    low = circular_noise(n, radius, seed)
    rnd = random.Random(seed + 999)
    raw = [rnd.uniform(-1.0, 1.0) for _ in range(n)]
    out = [raw[i] - low[i] * 1.8 for i in range(n)]
    rms = math.sqrt(sum(v * v for v in out) / n) or 1.0
    return [v / rms * 0.3 for v in out]


def write_wav(stage_key, name, samples, peak=0.72):
    out_dir = OUT_DIRS[stage_key]
    os.makedirs(out_dir, exist_ok=True)
    maxv = max(1e-9, max(abs(v) for v in samples))
    scale = peak / maxv
    path = os.path.join(out_dir, name)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        frames = bytearray()
        for v in samples:
            s = int(max(-1.0, min(1.0, v * scale)) * 32767)
            frames += struct.pack("<h", s)
        w.writeframes(bytes(frames))
    print("WROTE", path, "bytes", os.path.getsize(path), "samples", len(samples), "seconds", round(len(samples) / RATE, 2))


def synth_arctic():
    dur = 8.0
    n = int(RATE * dur)
    wind = circular_noise(n, 520, 311)
    gust = circular_noise(n, 120, 312)
    air = circular_highpass(n, 14, 313)
    surf = circular_noise(n, 180, 314)
    lowsea = circular_noise(n, 900, 315)
    out = []
    two_pi = 2 * math.pi
    # bounded events inside the loop away from the seam: pack-ice groans, cracks, distant horn
    events = [(0.9, 0.85, 128.0, 0.55), (1.6, 0.55, 172.0, 0.4), (3.05, 0.75, 96.0, 0.7),
              (4.65, 0.6, 150.0, 0.5), (6.1, 0.7, 110.0, 0.65)]
    for i in range(n):
        t = i / RATE
        sway = 0.55 + 0.25 * math.sin(two_pi * 1 * t / 8.0 - 0.8) + 0.14 * math.sin(two_pi * 3 * t / 8.0 + 0.5)
        wind_bed = wind[i] * 1.7 * sway + gust[i] * 1.15 * (0.42 + 0.34 * math.sin(two_pi * 2 * t / 8.0 + 1.2))
        airy = air[i] * 0.52 * (0.42 + 0.3 * math.sin(two_pi * 4 * t / 8.0))
        surf_bed = surf[i] * 1.35 * (0.34 + 0.3 * math.cos(two_pi * 2 * t / 8.0) ** 2)
        sub = lowsea[i] * 1.4 * (0.4 + 0.28 * math.sin(two_pi * 1 * t / 8.0 + 2.0))
        events_sig = 0.0
        for (at, amp, freq, bend) in events:
            d = t - at
            if 0.0 <= d < 0.65:
                env = math.exp(-7.0 * d) * min(1.0, d / 0.025)
                f = freq * (1.0 - bend * d * 0.9)
                events_sig += amp * env * (math.sin(two_pi * f * d) * 0.52 + math.sin(two_pi * f * 1.74 * d) * 0.24
                                           + math.sin(two_pi * f * 2.91 * d) * 0.10)
                events_sig += amp * 0.28 * env * wind[i] * 1.4
        # distant harbor foghorn at ~5.25 s for 1.6 s (bounded < 7.2 s)
        horn = 0.0
        t0 = 5.15
        hd = t - t0
        if 0.0 <= hd < 1.55:
            env = min(1.0, hd / 0.22) * min(1.0, (1.55 - hd) / 0.35)
            vibr = 1.0 + 0.006 * math.sin(two_pi * 4.2 * hd)
            horn = env * (math.sin(two_pi * 87.0 * hd * vibr) * 0.5 + math.sin(two_pi * 130.5 * hd * vibr) * 0.28
                          + math.sin(two_pi * 174.6 * hd * vibr) * 0.14) * 0.52
        out.append(wind_bed + gust[i] * 0.9 + airy + surf_bed + sub * 0.55 + events_sig + horn)
    return out


def synth_volcanic():
    dur = 8.0
    n = int(RATE * dur)
    rumble = circular_noise(n, 760, 411)
    deep = circular_noise(n, 1400, 412)
    steam = circular_highpass(n, 20, 413)
    ash = circular_noise(n, 90, 414)
    crackle = circular_highpass(n, 2, 415)
    rnd = random.Random(416)
    out = []
    two_pi = 2 * math.pi
    # steam vent bursts bounded away from the loop seam
    vents = [(0.85, 0.62, 0.75), (2.75, 0.5, 0.65), (4.65, 0.68, 0.85), (6.35, 0.45, 0.55)]
    bubbles = sorted([(rnd.uniform(0.3, 7.7), rnd.uniform(0.08, 0.26), rnd.uniform(55, 130)) for _ in range(26)])
    for i in range(n):
        t = i / RATE
        pulse = 0.62 + 0.24 * math.sin(two_pi * 1 * t / 8.0 - 0.5) + 0.12 * math.sin(two_pi * 3 * t / 8.0 + 0.8)
        # periodic low rumble harmonics (complete integer cycles in 8 s)
        low = (0.55 * math.sin(two_pi * 28.0 * t) + 0.42 * math.sin(two_pi * 42.0 * t + 0.6)
               + 0.28 * math.sin(two_pi * 56.0 * t + 1.3) + 0.16 * math.sin(two_pi * 84.0 * t + 0.2))
        rumble_sig = (rumble[i] * 1.75 + deep[i] * 1.5) * pulse + low * 0.72 * (0.72 + 0.2 * math.sin(two_pi * 2 * t / 8.0))
        steam_sig = 0.0
        for (at, amp, length) in vents:
            d = t - at
            if 0.0 <= d < length:
                env = min(1.0, d / 0.08) * min(1.0, (length - d) / 0.25) * math.exp(-1.8 * d)
                steam_sig += steam[i] * amp * env * 1.5
        bub = 0.0
        for (at, amp, freq) in bubbles:
            d = t - at
            if 0.0 <= d < 0.18:
                env = math.exp(-26 * d) * min(1.0, d / 0.008)
                bub += amp * env * math.sin(two_pi * freq * d * (1.0 + 1.8 * d))
        crack = (crackle[i] * 0.35 if (i // 1800) % 5 == 0 else 0.0) + ash[i] * 0.75 * (0.5 + 0.3 * math.sin(two_pi * 5 * t / 8.0))
        out.append(rumble_sig + steam_sig + bub * 1.4 + crack)
    return out


def synth_megapolis():
    dur = 8.0
    n = int(RATE * dur)
    hum = circular_noise(n, 500, 511)
    traffic = circular_noise(n, 220, 512)
    air = circular_noise(n, 35, 513)
    surf = circular_noise(n, 160, 514)
    out = []
    two_pi = 2 * math.pi
    # two gulls and a distant harbor siren, away from loop seam
    gull_events = [(1.35, 0.55), (1.85, 0.42), (4.95, 0.48)]
    for i in range(n):
        t = i / RATE
        # periodic city hum + distant traffic swell (integer cycles over 8 s)
        low = (0.42 * math.sin(two_pi * 50.0 * t) + 0.30 * math.sin(two_pi * 100.0 * t + 0.4)
               + 0.20 * math.sin(two_pi * 150.0 * t + 1.0) + 0.12 * math.sin(two_pi * 200.0 * t + 0.2))
        city = low * 0.52 * (0.78 + 0.16 * math.sin(two_pi * 1 * t / 8.0 + 0.3))
        hum_bed = hum[i] * 1.25 * (0.55 + 0.2 * math.sin(two_pi * 2 * t / 8.0 - 0.6))
        traffic_bed = traffic[i] * 1.2 * (0.45 + 0.3 * (0.5 + 0.5 * math.sin(two_pi * 1 * t / 8.0 + 1.8)))
        air_bed = air[i] * 0.44 * (0.52 + 0.2 * math.sin(two_pi * 3 * t / 8.0 + 0.4))
        sea_bed = surf[i] * 0.72 * (0.4 + 0.25 * math.cos(two_pi * 2 * t / 8.0) ** 2)
        # gulls: FM chirps with falling pitch & two quick calls
        gulls = 0.0
        for (at, amp) in gull_events:
            d = t - at
            if 0.0 <= d < 0.34:
                env = math.sin(math.pi * min(1.0, d / 0.34)) ** 0.7
                f = 1380.0 - 520.0 * (d / 0.34) + 140.0 * math.sin(two_pi * 22.0 * d)
                phase = two_pi * (1380.0 * d - 260.0 * d * d / 0.34) + 0.0
                gulls += amp * env * (math.sin(phase) * 0.55 + math.sin(phase * 2.01) * 0.16) * 0.62
        # distant siren around 2.5..4.1 s: alternating two tones with doppler-like glide
        siren = 0.0
        d = t - 2.45
        if 0.0 <= d < 1.65:
            env = min(1.0, d / 0.22) * min(1.0, (1.65 - d) / 0.4) * 0.26
            tone = 620.0 if (int(d * 2.6) % 2 == 0) else 780.0
            g = 600.0 + (tone - 600.0) * min(1.0, (d * 2.6) % 1.0 / 0.14)
            siren = env * (math.sin(two_pi * g * d) * 0.7 + math.sin(two_pi * g * 2.0 * d) * 0.12)
        out.append(city + hum_bed + traffic_bed + air_bed + sea_bed + gulls + siren)
    return out


if __name__ == "__main__":
    write_wav("arctic", "ambience_arctic_harbor.wav", synth_arctic(), 0.72)
    write_wav("volcanic", "ambience_volcanic_canyon.wav", synth_volcanic(), 0.72)
    write_wav("megapolis", "ambience_megapolis_atoll.wav", synth_megapolis(), 0.72)

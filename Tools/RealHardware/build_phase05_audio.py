"""Generates original procedural Phase 0.5 Desert audio clips (no third-party samples).
Outputs 22.05 kHz 16-bit mono WAVs to Assets/Game/Content/Hardware/Desert/Audio/.
Run: python Tools/RealHardware/build_phase05_audio.py
"""
import math
import os
import random
import struct
import wave

ROOT = r"D:\Android development\rocket-game-for-android"
OUT = os.path.join(ROOT, "Assets", "Game", "Content", "Hardware", "Desert", "Audio")
RATE = 22050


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
    # renormalise RMS
    rms = math.sqrt(sum(v * v for v in out) / n) or 1.0
    return [v / rms * 0.35 for v in out]


def noise_series(n, radius, seed):
    rnd = random.Random(seed)
    raw = [rnd.uniform(-1.0, 1.0) for _ in range(n)]
    if radius <= 0:
        return raw
    out = []
    acc = 0.0
    q = []
    for i in range(n):
        acc += raw[i]
        q.append(raw[i])
        if len(q) > radius:
            acc -= q.pop(0)
        out.append(acc / len(q))
    return out


def write_wav(name, samples, peak=0.85):
    os.makedirs(OUT, exist_ok=True)
    maxv = max(1e-9, max(abs(v) for v in samples))
    scale = peak / maxv
    path = os.path.join(OUT, name)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        frames = bytearray()
        for v in samples:
            s = int(max(-1.0, min(1.0, v * scale)) * 32767)
            frames += struct.pack("<h", s)
        w.writeframes(bytes(frames))
    print("WROTE", path, "samples", len(samples), "seconds", round(len(samples) / RATE, 2))


def synth_engine():
    dur = 1.6
    n = int(RATE * dur)
    low = circular_noise(n, 34, 11)
    mid = circular_noise(n, 11, 12)
    high = circular_noise(n, 2, 13)
    out = []
    two_pi = 2 * math.pi
    for i in range(n):
        t = i / RATE
        # All components complete integer cycles over the 1.6 s loop so the clip loops cleanly.
        rumble = (0.34 * math.sin(two_pi * 80 * t) + 0.24 * math.sin(two_pi * 120 * t + 0.4)
                  + 0.16 * math.sin(two_pi * 160 * t + 1.1) + 0.09 * math.sin(two_pi * 240 * t))
        flutter = 0.78 + 0.22 * math.sin(two_pi * 15 * t) + 0.08 * math.sin(two_pi * 27.5 * t + 0.7)
        combustion = low[i] * 1.5 * (0.75 + 0.25 * math.sin(two_pi * 10 * t)) + mid[i] * 0.95 + high[i] * 0.24
        out.append((rumble * 0.62 + combustion * 0.52) * flutter)
    return out


def synth_servo():
    dur = 1.6
    n = int(RATE * dur)
    raw = noise_series(n, 1, 21)
    hiss_src = noise_series(n, 3, 22)
    rnd = random.Random(23)
    out = []
    two_pi = 2 * math.pi
    phase = 0.0
    for i in range(n):
        t = i / RATE
        dt = 1.0 / RATE
        # latch/hydraulic servo whine ramps up then releases at 0.72 s
        if t < 0.72:
            f = 150.0 + 390.0 * (t / 0.72) ** 1.4
            phase += two_pi * f * dt
            env = min(1.0, t / 0.045) * (1.0 - 0.22 * (t / 0.72) ** 3)
            servo = (0.34 * math.sin(phase) + 0.16 * math.sin(2 * phase + 0.3) + 0.07 * math.sin(3 * phase)) * env
        else:
            servo = 0.0
        # electrical click at start
        click = (raw[i] * 0.5 + math.sin(two_pi * 1100 * t) * 0.5) * math.exp(-90 * t) * 0.7
        # hydraulic release hiss starting at 0.70 s
        th = t - 0.70
        hiss = 0.0
        if th > 0:
            hiss = (raw[i] * 0.35 + (raw[i] - hiss_src[i] * 2.2) * 0.30) * math.exp(-3.8 * th) * min(1.0, th / 0.015)
        # heavy latch clunk at 0.74 s and final lock clunk at 1.40 s
        def clunk(tc, amp, freq):
            d = t - tc
            if d < 0 or d > 0.4:
                return 0.0
            return (math.sin(two_pi * freq * d * (1.0 - 1.2 * d)) * 0.65 + raw[i] * 0.35) * math.exp(-16 * d) * amp
        clunks = clunk(0.74, 0.95, 92) + clunk(1.40, 0.72, 118)
        out.append(servo * 0.5 + click + hiss * 0.62 + clunks)
    return out


def synth_impact():
    dur = 2.2
    n = int(RATE * dur)
    raw = noise_series(n, 1, 31)
    low = noise_series(n, 14, 32)
    verylow = noise_series(n, 55, 33)
    rnd = random.Random(34)
    debris = [0.0] * n
    for _ in range(42):
        at = rnd.uniform(0.25, 1.65)
        idx = int(at * RATE)
        amp = rnd.uniform(0.1, 0.42) * math.exp(-1.4 * at)
        f = rnd.uniform(180, 900)
        length = min(n - idx, int(0.08 * RATE))
        for k in range(length):
            d = k / RATE
            debris[idx + k] += amp * (math.sin(2 * math.pi * f * d) * 0.6 + rnd.uniform(-1, 1) * 0.4) * math.exp(-40 * d)
    out = []
    two_pi = 2 * math.pi
    for i in range(n):
        t = i / RATE
        boom_phase = two_pi * (62.0 * t - 12.0 * t * t)
        boom = math.sin(boom_phase) * math.exp(-2.4 * t) * 0.95 + math.sin(two_pi * 38 * t) * math.exp(-1.6 * t) * 0.55
        crack = raw[i] * math.exp(-58 * t) * 0.95 + (raw[i] - low[i] * 2.0) * math.exp(-8.5 * t) * 0.45
        body = low[i] * 2.3 * math.exp(-3.1 * t) + verylow[i] * 2.5 * math.exp(-1.5 * t)
        out.append(math.tanh((boom + crack + body + debris[i]) * 1.35))
    return out


def synth_ambience():
    dur = 8.0
    n = int(RATE * dur)
    wind = circular_noise(n, 420, 41)
    gust = circular_noise(n, 90, 42)
    hiss = circular_noise(n, 10, 43)
    surf = circular_noise(n, 120, 44)
    out = []
    two_pi = 2 * math.pi
    rnd = random.Random(45)
    # sparse metallic creak events (bounded away from loop seam)
    events = [(1.9, 0.34, 320.0, 0.85), (4.6, 0.28, 410.0, 0.65), (6.55, 0.22, 280.0, 0.55)]
    for i in range(n):
        t = i / RATE
        swell = 0.55 + 0.28 * math.sin(two_pi * 1.0 / 8.0 * t - 1.2) + 0.17 * math.sin(two_pi * 3.0 / 8.0 * t + 0.4)
        wind_bed = wind[i] * 1.5 * swell
        gusty = gust[i] * 1.15 * (0.42 + 0.33 * math.sin(two_pi * 2.0 / 8.0 * t + 1.1))
        airy = hiss[i] * 0.55 * (0.4 + 0.3 * math.sin(two_pi * 5.0 / 8.0 * t))
        surf_bed = surf[i] * 1.45 * (0.32 + 0.30 * math.cos(two_pi * 2.0 / 8.0 * t) ** 2)
        creak = 0.0
        for (at, amp, freq, bend) in events:
            d = t - at
            if 0 <= d < 0.55:
                env = math.exp(-9.0 * d) * min(1.0, d / 0.02)
                f = freq * (1.0 - bend * d)
                creak += amp * env * (math.sin(two_pi * f * d) * 0.55 + math.sin(two_pi * f * 1.71 * d) * 0.25)
        out.append(wind_bed + gusty + airy + surf_bed + creak)
    return out


if __name__ == "__main__":
    write_wav("engine_rocket.wav", synth_engine(), 0.72)
    write_wav("launch_servo.wav", synth_servo(), 0.85)
    write_wav("impact_explosion.wav", synth_impact(), 0.92)
    write_wav("ambience_desert_outpost.wav", synth_ambience(), 0.55)

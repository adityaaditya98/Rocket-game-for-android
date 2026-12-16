"""Generates the original shared pickup chime (audio.ui_pickup) for all four stages.

22.05 kHz 16-bit mono WAV, deterministic pure-Python synthesis (no third-party samples). Bright rising
two-note chime with harmonic shimmer and clean exponential decay, peak-normalized without clipping.
Output: Assets/Game/Content/Hardware/Shared/Audio/ui_pickup.wav
Run: python Tools/RealHardware/build_phase4_audio.py
"""
import math
import os
import struct
import wave

ROOT = r"D:\Android development\rocket-game-for-android"
RATE = 22050
OUT_PATH = os.path.join(ROOT, "Assets", "Game", "Content", "Hardware", "Shared", "Audio", "ui_pickup.wav")
DURATION = 0.62
PEAK = 0.86


def synth_pickup():
    n = int(RATE * DURATION)
    out = []
    two_pi = 2 * math.pi
    # Two bright chime notes (D6 -> G6) plus a soft high D7 sparkle; each is an inharmonic bell-like partial stack.
    notes = [
        # (start, gain, fundamental, decay, partials [(ratio, amp, decay_mult)])
        (0.000, 1.00, 1174.66, 7.8, [(1.0, 1.00, 1.0), (2.004, 0.34, 1.35), (3.012, 0.16, 1.7), (4.18, 0.07, 2.1)]),
        (0.085, 0.95, 1567.98, 7.2, [(1.0, 1.00, 1.0), (2.002, 0.32, 1.4), (3.006, 0.15, 1.75), (4.12, 0.06, 2.2)]),
        (0.165, 0.42, 2349.32, 9.5, [(1.0, 1.0, 1.0), (2.01, 0.20, 1.5)]),
    ]
    for i in range(n):
        t = i / RATE
        s = 0.0
        for (start, gain, freq, decay, partials) in notes:
            d = t - start
            if d < 0.0:
                continue
            attack = min(1.0, d / 0.006)
            body = 0.0
            for (ratio, amp, dmult) in partials:
                body += amp * math.sin(two_pi * freq * ratio * d) * math.exp(-decay * dmult * d)
            s += gain * attack * body
        # Soft shimmering tail: two quiet high partials that give a metallic sparkle after the main notes.
        tail = t - 0.14
        if tail > 0.0:
            env = math.exp(-10.5 * tail) * min(1.0, tail / 0.02)
            angle = two_pi * (3136.0 * tail + 40.0 * math.sin(two_pi * 18.0 * tail))
            s += 0.09 * env * (math.sin(angle) + 0.35 * math.sin(angle * 1.503))
        # Gentle master fade so the final frame is click-free even with tail energy.
        fade = min(1.0, (DURATION - t) / 0.05)
        out.append(s * max(0.0, fade))
    # Remove any DC offset and normalize to PEAK (well below full scale, no clipping).
    mean = sum(out) / n
    out = [v - mean for v in out]
    maxv = max(1e-9, max(abs(v) for v in out))
    return [v * PEAK / maxv for v in out]


def write_wav(path, samples):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        frames = bytearray()
        for v in samples:
            s = int(max(-1.0, min(1.0, v)) * 32767)
            frames += struct.pack("<h", s)
        w.writeframes(bytes(frames))
    peak = max(abs(v) for v in samples) if samples else 0.0
    print("WROTE", path, "bytes", os.path.getsize(path), "samples", len(samples),
          "seconds", round(len(samples) / RATE, 3), "peak", round(peak, 4))


if __name__ == "__main__":
    write_wav(OUT_PATH, synth_pickup())

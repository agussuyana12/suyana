"""Synthesize a soft emotional piano + pad bed and simple SFX (numpy only).

Usage: python music.py <total_seconds> <timings.json> <shots.json> <out_music.wav> <out_sfx.wav>
shots.json: {"chapter_times": [...], "rain": [start, end]}
"""
import json
import sys
import wave

import numpy as np

SR = 48000
rng = np.random.default_rng(11)


def midi_hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def piano(freq, dur, vel=0.5):
    n = int(dur * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for k in range(1, 8):
        amp = vel / k ** 1.4
        dec = 1.2 + k * 0.9
        out += amp * np.sin(2 * np.pi * freq * k * (1 + 0.0004 * k * k) * t) * np.exp(-t * dec)
    att = np.minimum(1, t / 0.006)
    rel = np.minimum(1, (dur - t) / 0.25)
    return out * att * np.clip(rel, 0, 1)


def pad(freqs, dur, vol=0.05):
    n = int(dur * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for f in freqs:
        for det in (-0.12, 0.12):
            out += np.sin(2 * np.pi * (f + det) * t + rng.uniform(0, 6))
    env = np.minimum(1, t / 1.6) * np.minimum(1, (dur - t) / 1.6)
    return out * env * vol / len(freqs)


def lowpass(x, cutoff):
    a = np.exp(-2 * np.pi * cutoff / SR)
    y = np.empty_like(x)
    acc = 0.0
    # vectorised one-pole via cumulative trick is unstable; chunked loop is fine for ~4M samples
    for i in range(0, len(x), 4096):
        seg = x[i:i + 4096]
        out = np.empty_like(seg)
        for j, v in enumerate(seg):
            acc = (1 - a) * v + a * acc
            out[j] = acc
        y[i:i + 4096] = out
    return y


def reverb(x, secs=2.8, mix=0.35):
    n = int(secs * SR)
    t = np.arange(n) / SR
    ir = rng.standard_normal(n) * np.exp(-t * 3.2)
    ir[0] = 0
    ir /= np.sqrt((ir ** 2).sum())
    L = len(x) + n
    nfft = 1 << (L - 1).bit_length()
    wet = np.fft.irfft(np.fft.rfft(x, nfft) * np.fft.rfft(ir, nfft), nfft)[:len(x)]
    return (1 - mix) * x + mix * wet * 0.9


def add(buf, sig, t0):
    i = int(t0 * SR)
    if i >= len(buf):
        return
    sig = sig[:len(buf) - i]
    buf[i:i + len(sig)] += sig


def write(path, left, right):
    st = np.stack([left, right], 1)
    st = np.clip(st, -1, 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((st * 32767).astype(np.int16).tobytes())


def make_music(total, climax):
    N = int(total * SR)
    L = np.zeros(N); R = np.zeros(N)
    beat = 60 / 64
    bar = 4 * beat
    # Am - F - C - G  |  Am - F - C - E(sus)  (A minor, warm)
    prog = [(57, [57, 60, 64]), (53, [53, 57, 60]), (48, [55, 60, 64]), (55, [55, 59, 62]),
            (57, [57, 60, 64]), (53, [53, 57, 60]), (48, [55, 60, 64]), (52, [52, 56, 59])]
    melody = [76, 74, 72, 71, 72, 69, 67, 68]
    t, i = 0.0, 0
    while t < total:
        root, tri = prog[i % len(prog)]
        sec = 0 if t < 11 else (1 if t < climax else 2)
        # bass + pad
        add(L, piano(midi_hz(root - 12), bar, 0.30), t); add(R, piano(midi_hz(root - 12), bar, 0.26), t)
        p = pad([midi_hz(m) for m in tri], bar + 1.6, 0.05 if sec < 2 else 0.075)
        add(L, p, t); add(R, p, t)
        # arpeggio
        pattern = [tri[0], tri[1], tri[2], tri[1] + 12 if sec else tri[1], tri[2], tri[1], tri[0] + 12, tri[2]]
        step = beat / 2
        for k, m in enumerate(pattern):
            if sec == 0 and k % 2:
                continue
            v = 0.16 if sec == 0 else 0.19
            pan = 0.5 + 0.25 * np.sin(k)
            sig = piano(midi_hz(m), 2.2, v)
            add(L, sig * (1 - pan + 0.5), t + k * step); add(R, sig * (pan + 0.5), t + k * step)
        if sec >= 1 and i % 2 == 0:
            m = melody[(i // 2) % len(melody)]
            sig = piano(midi_hz(m), 3.0, 0.14 if sec == 1 else 0.2)
            add(L, sig, t + beat * 0.02); add(R, sig, t + beat * 0.02)
        t += bar
        i += 1
    L = reverb(L, mix=0.42); R = reverb(R, mix=0.42)
    tt = np.arange(N) / SR
    env = np.minimum(1, tt / 2.5) * np.clip((total - tt) / 3.0, 0, 1)
    L *= env; R *= env
    peak = max(np.abs(L).max(), np.abs(R).max())
    return L / peak * 0.8, R / peak * 0.8


def whoosh(dur=0.7):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = rng.standard_normal(n)
    # crude band movement: mix of differently smoothed noise
    k = np.convolve(x, np.ones(24) / 24, "same")
    env = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 2
    return k * env * 0.5


def rain_noise(dur):
    n = int(dur * SR)
    x = rng.standard_normal(n)
    x = x - np.convolve(x, np.ones(6) / 6, "same")    # crude high-pass hiss
    drops = (rng.random(n) < 0.0009) * rng.uniform(0.2, 1, n)
    drops = np.convolve(drops, np.exp(-np.arange(400) / 60), "same")
    t = np.arange(n) / SR
    env = np.minimum(1, t / 0.6) * np.minimum(1, (dur - t) / 0.6)
    return (x * 0.12 + drops * 0.25) * env


if __name__ == "__main__":
    total = float(sys.argv[1])
    shots = json.load(open(sys.argv[3]))
    L, R = make_music(total, shots.get("climax", total - 10))
    write(sys.argv[4], L, R)
    N = int(total * SR)
    sL = np.zeros(N); sR = np.zeros(N)
    for tc in shots["chapter_times"]:
        w = whoosh()
        add(sL, w, max(0, tc - 0.35)); add(sR, w, max(0, tc - 0.33))
    if shots.get("rain"):
        a, b = shots["rain"]
        r1, r2 = rain_noise(b - a), rain_noise(b - a)
        add(sL, r1, a); add(sR, r2, a)
    m = max(np.abs(sL).max(), np.abs(sR).max(), 1e-6)
    write(sys.argv[5], sL / m * 0.7, sR / m * 0.7)
    print("ok")

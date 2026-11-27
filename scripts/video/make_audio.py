"""Synthesizes the royalty-free audio for the Remotion edit (no downloaded samples).

    python3 scripts/video/make_audio.py   -> video/remotion/public/audio/*.wav (gitignored)

music.wav: seamless 8-bar lo-fi loop, 96 BPM, C major I-V-vi-IV (e-piano, sub bass, soft drums, sidechain duck).
SFX: whoosh, pop, click, chime, tickroll. 48 kHz stereo 16-bit.
"""
import wave
from pathlib import Path

import numpy as np

SR = 48000
OUT = Path(__file__).resolve().parents[2] / "video/remotion/public/audio"
rng = np.random.default_rng(7)


def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)


def onepole_lp(x, cutoff):
    """One-pole low-pass; cutoff may be a scalar or a per-sample array."""
    c = np.broadcast_to(np.asarray(cutoff, dtype=float), x.shape)
    a = np.exp(-2 * np.pi * c / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):
        acc = (1 - a[i]) * x[i] + a[i] * acc
        y[i] = acc
    return y


def lp_fast(x, cutoff):
    """Scalar-cutoff one-pole low-pass (vectorised via scipy if present)."""
    a = np.exp(-2 * np.pi * cutoff / SR)
    try:
        from scipy.signal import lfilter
        return lfilter([1 - a], [1, -a], x)
    except ImportError:
        return onepole_lp(x, cutoff)


def write(name, stereo):
    stereo = np.clip(stereo, -1, 1)
    data = (stereo * 32767).astype("<i2")
    OUT.mkdir(parents=True, exist_ok=True)
    with wave.open(str(OUT / name), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())


def epiano(freq, dur, vel=1.0):
    t = np.arange(int(dur * SR)) / SR
    env = np.minimum(1, t / 0.008) * np.exp(-t / 1.1)
    out = np.zeros((len(t), 2))
    for ch, cents in enumerate((-5, 5)):  # detuned pair = gentle chorus across L/R
        f = freq * 2 ** (cents / 1200)
        tone = np.sin(2 * np.pi * f * t) + 0.28 * np.sin(4 * np.pi * f * t) * np.exp(-t / 0.35) + 0.08 * np.sin(6 * np.pi * f * t) * np.exp(-t / 0.2)
        trem = 1 + 0.06 * np.sin(2 * np.pi * 4.5 * t + ch)
        out[:, ch] = tone * env * trem * vel
    return out


def add(buf, sig, start):
    i = int(start * SR)
    n = min(len(sig), len(buf) - i)
    if n > 0:
        buf[i:i + n] += sig[:n]


def music():
    bpm = 96
    beat = 60 / bpm
    bar = 4 * beat
    bars = 8
    loop = bars * bar
    total = loop + 3.0
    keys = np.zeros((int(total * SR), 2))
    bass = np.zeros_like(keys)
    drums = np.zeros_like(keys)
    chords = [  # voicings (midi): C add9, G/B add6, Am add9, F add9
        [60, 64, 67, 74], [59, 62, 67, 69], [57, 60, 64, 71], [53, 57, 60, 67],
    ]
    roots = [36, 43, 45, 41]
    for b in range(bars):
        t0 = b * bar
        ch = chords[b % 4]
        for k, n in enumerate(ch):
            add(keys, epiano(midi(n), bar * 0.95, 0.22), t0 + k * 0.012)
        for k, n in enumerate(ch[1:]):  # syncopated re-hit on the "and" of 2
            add(keys, epiano(midi(n), beat * 2, 0.12), t0 + 1.5 * beat + k * 0.01)
        if b >= 4:  # sparse pentatonic plucks on the second pass
            for s, n in [(0.5, 76), (1.5, 79), (2.5, 81), (3.25, 79)][: 2 + b % 3]:
                add(keys, epiano(midi(n), 0.7, 0.10), t0 + s * beat)
        for s in (0, 2):
            t = np.arange(int(beat * 1.8 * SR)) / SR
            f = midi(roots[b % 4])
            sig = np.sin(2 * np.pi * f * t) * np.minimum(1, t / 0.02) * np.exp(-t / 0.9) * 0.55
            add(bass, np.stack([sig, sig], 1), t0 + s * beat)
    # drums
    kick_t = np.arange(int(0.3 * SR)) / SR
    kick = np.sin(2 * np.pi * (45 * kick_t + (120 - 45) * 0.04 * (1 - np.exp(-kick_t / 0.04)))) * np.exp(-kick_t / 0.12)
    sn_t = np.arange(int(0.25 * SR)) / SR
    noise = rng.standard_normal(len(sn_t))
    snare = (np.diff(noise, prepend=0) * 0.5 + 0.4 * np.sin(2 * np.pi * 185 * sn_t)) * np.exp(-sn_t / 0.07)
    hat_t = np.arange(int(0.05 * SR)) / SR
    hat = np.diff(np.diff(rng.standard_normal(len(hat_t)), prepend=0), prepend=0) * np.exp(-hat_t / 0.012)
    kicks = []
    for b in range(bars):
        t0 = b * bar
        for s in (0, 2.5 if b % 2 else 2):
            add(drums, np.stack([kick, kick], 1) * 0.6, t0 + s * beat)
            kicks.append(t0 + s * beat)
        for s in (1, 3):
            add(drums, np.stack([snare * 0.9, snare], 1) * 0.16, t0 + s * beat)
        for e in range(8):
            sw = 0.04 * beat if e % 2 else 0  # slight swing
            pan = 0.7 if e % 2 else 1.0
            add(drums, np.stack([hat * pan, hat * (1.7 - pan)], 1) * 0.05, t0 + e * beat / 2 + sw)
    # sidechain-style duck on keys + bass
    duck = np.ones(len(keys))
    tt = np.arange(int(0.4 * SR)) / SR
    shape = 1 - 0.35 * np.exp(-tt / 0.11)
    for k in kicks:
        i = int(k * SR)
        n = min(len(shape), len(duck) - i)
        duck[i:i + n] = np.minimum(duck[i:i + n], shape[:n])
    keys_w = np.stack([lp_fast(keys[:, c], 5200) for c in range(2)], 1)
    mix = (keys_w + bass) * duck[:, None] + drums
    # wrap the tail into the head -> seamless loop
    n = int(loop * SR)
    out = mix[:n].copy()
    tail = mix[n:]
    out[: len(tail)] += tail
    rms = np.sqrt(np.mean(out ** 2))
    out *= 10 ** (-15 / 20) / rms  # about -15 dBFS RMS
    out = np.tanh(out * 1.2) / np.tanh(1.2) * 0.9
    write("music.wav", out)
    return loop


def whoosh():
    d = 0.7
    t = np.arange(int(d * SR)) / SR
    env = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 2
    cutoff = 300 + 3800 * np.sin(np.pi * t / d) ** 1.5
    x = onepole_lp(rng.standard_normal(len(t)), cutoff)
    x = x / np.max(np.abs(x)) * env
    pan = t / d
    write("whoosh.wav", np.stack([x * (1 - 0.6 * pan), x * (0.4 + 0.6 * pan)], 1) * 0.7)


def pop():
    t = np.arange(int(0.14 * SR)) / SR
    f = 280 + 650 * np.exp(-t / 0.025)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.045) * np.minimum(1, t / 0.002)
    write("pop.wav", np.stack([x, x], 1) * 0.7)


def click():
    t = np.arange(int(0.05 * SR)) / SR
    x = (np.sin(2 * np.pi * 2200 * t) * 0.6 + rng.standard_normal(len(t)) * 0.4) * np.exp(-t / 0.006)
    write("click.wav", np.stack([x, x], 1) * 0.6)


def bell(freq, d):
    t = np.arange(int(d * SR)) / SR
    x = sum(a * np.sin(2 * np.pi * freq * r * t) * np.exp(-t / dec) for r, a, dec in [(1, 1, 0.9), (2.0, 0.35, 0.5), (2.76, 0.25, 0.3), (5.4, 0.1, 0.12)])
    return x * np.minimum(1, t / 0.003)


def chime():
    d = 1.8
    out = np.zeros((int(d * SR), 2))
    a = bell(midi(84), 1.6)
    b = bell(midi(91), 1.6)
    add(out, np.stack([a, a * 0.8], 1), 0)
    add(out, np.stack([b * 0.8, b], 1), 0.11)
    write("chime.wav", out / np.max(np.abs(out)) * 0.6)


def tickroll():
    d = 1.6
    out = np.zeros((int(d * SR), 2))
    t = np.arange(int(0.025 * SR)) / SR
    tk = np.sin(2 * np.pi * 3200 * t) * np.exp(-t / 0.005)
    at, step = 0.0, 0.045
    while at < 1.45:
        add(out, np.stack([tk, tk], 1), at)
        at += step
        step *= 1.09  # decelerating like a counter settling
    write("tickroll.wav", out * 0.5)


if __name__ == "__main__":
    print("music loop seconds:", round(music(), 3))
    whoosh(); pop(); click(); chime(); tickroll()
    print("wrote", sorted(p.name for p in OUT.glob("*.wav")))

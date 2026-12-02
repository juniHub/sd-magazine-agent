"""Original, royalty-free holiday jingle for the monthly Reel, synthesized from scratch.
make_track(duration, pops, whooshes, path): pops = item reveal times, whooshes = slide change times."""
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

SR = 44100
BPM = 120
BEAT = 60 / BPM
E8 = BEAT / 2
rng = np.random.default_rng(7)


def hz(m): return 440 * 2 ** ((m - 69) / 12)


def env(n, a=0.005, d=0.6):
    t = np.arange(n) / SR
    return np.minimum(t / a, 1) * np.exp(-t / d)


def bell(f, dur, vel=1.0):
    n = int(dur * SR); t = np.arange(n) / SR
    mod = 2.0 * np.exp(-t / 0.25) * np.sin(2 * np.pi * f * 3.5 * t)  # FM glockenspiel
    return vel * env(n, 0.002, 0.45) * np.sin(2 * np.pi * f * t + mod)


def pluck(f, dur, vel=1.0):
    n = int(dur * SR); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(4 * np.pi * f * t) + 0.12 * np.sin(6 * np.pi * f * t)
    return vel * env(n, 0.004, 0.22) * s


def pad(fs, dur, vel=1.0):
    n = int(dur * SR); t = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * f * t + 0.3 * np.sin(2 * np.pi * 5 * t)) for f in fs) / len(fs)
    a = np.minimum(t / 0.25, 1) * np.minimum((dur - t) / 0.3, 1).clip(0)
    return vel * a * s


def noise_hit(dur, lo, hi, decay, vel=1.0):
    n = int(dur * SR)
    sos = butter(4, [lo, hi], btype="band", fs=SR, output="sos")
    return vel * sosfilt(sos, rng.standard_normal(n)) * env(n, 0.001, decay)


def kick(vel=1.0):
    n = int(0.25 * SR); t = np.arange(n) / SR
    f = 50 + 90 * np.exp(-t / 0.03)
    return vel * np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.001, 0.09)


def pop(vel=1.0):
    n = int(0.09 * SR); t = np.arange(n) / SR
    f = 700 + 900 * (t / t[-1])
    return vel * np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.001, 0.025)


def whoosh(vel=1.0):
    n = int(0.5 * SR); t = np.arange(n) / SR
    sos = butter(2, [800, 6000], btype="band", fs=SR, output="sos")
    shape = np.sin(np.pi * t / t[-1]) ** 2
    return vel * sosfilt(sos, rng.standard_normal(n)) * shape


CHORDS = {"C": [48, 52, 55, 60], "Am": [45, 52, 57, 60], "F": [41, 53, 57, 60], "G": [43, 50, 55, 59]}
PROG = ["C", "Am", "F", "G"]
# Original melody: (start in eighths within bar, length in eighths, midi)
PHRASE_A = [
    [(0, 2, 76), (2, 1, 79), (3, 1, 81), (4, 2, 79), (6, 2, 76)],
    [(0, 2, 84), (2, 1, 83), (3, 1, 81), (4, 4, 76)],
    [(0, 1, 77), (1, 1, 79), (2, 2, 81), (4, 2, 84), (6, 2, 81)],
    [(0, 1, 83), (1, 1, 81), (2, 2, 79), (4, 2, 74), (6, 2, 79)],
]
PHRASE_B = PHRASE_A[:3] + [[(0, 2, 79), (2, 2, 83), (4, 2, 86), (6, 2, 84)]]


def make_track(duration, pops=(), whooshes=(), path="music.wav"):
    n = int((duration + 1) * SR)
    L = np.zeros(n); R = np.zeros(n)

    def add(sig, t, pan=0.0, gain=1.0):
        i = int(t * SR); j = min(n, i + len(sig))
        if i >= n: return
        s = sig[: j - i] * gain
        L[i:j] += s * (1 - pan) / 2 * 2 ** 0.5 * 0.7071 * 2
        R[i:j] += s * (1 + pan) / 2 * 2 ** 0.5 * 0.7071 * 2

    bar = 4 * BEAT
    nbars = int(np.ceil(duration / bar))
    for b in range(nbars):
        t0 = b * bar
        ch = PROG[b % 4]
        notes = CHORDS[ch]
        intro, outro = b == 0, b >= nbars - 1
        add(pad([hz(m + 12) for m in notes[1:]], bar), t0, 0, 0.10)
        if intro:  # rising bell arpeggio
            for k, m in enumerate([72, 76, 79, 84, 88, 91, 96, 91]):
                add(bell(hz(m), 0.8), t0 + k * E8, -0.3 + 0.08 * k, 0.16)
        else:
            for beat in range(4):  # bouncy bass: root then fifth
                m = notes[0] if beat % 2 == 0 else notes[0] + 7
                add(pluck(hz(m - 12 if m > 47 else m), 0.45), t0 + beat * BEAT, 0, 0.24)
            for beat in (0, 2):
                add(kick(), t0 + beat * BEAT, 0, 0.34)
            for beat in (1, 3):
                add(noise_hit(0.2, 1200, 7000, 0.05), t0 + beat * BEAT, 0.1, 0.22)  # snap
            if not outro:
                phrase = (PHRASE_A if ((b - 1) // 4) % 2 == 0 else PHRASE_B)[(b - 1) % 4]
                for s, l, m in phrase:
                    add(bell(hz(m), l * E8 + 0.5), t0 + s * E8, 0.15, 0.30)
                    if b > 4:  # harmony a third below in later bars
                        add(bell(hz(m - 4 if m % 12 in (4, 9, 11) else m - 3), l * E8 + 0.4), t0 + s * E8, -0.25, 0.12)
        for e in range(8):  # sleigh bells on eighths, accented off-beats
            add(noise_hit(0.12, 6000, 14000, 0.04), t0 + e * E8 + 0.01 * rng.random(), 0.35, 0.10 if e % 2 else 0.05)
        if outro:  # final chord + sparkle
            for k, m in enumerate([72, 76, 79, 84]):
                add(bell(hz(m), 2.0), t0 + k * 0.06, -0.2 + 0.13 * k, 0.22)
            add(kick(), t0, 0, 0.45)
    for t in pops:
        add(pop(), t, 0, 0.22)
        add(bell(hz(96), 0.4), t, 0.2, 0.06)
    for t in whooshes:
        add(whoosh(), max(0, t - 0.15), 0, 0.10)

    mix = np.stack([L, R], 1)[: int(duration * SR)]
    fade = int(1.4 * SR)
    mix[-fade:] *= np.linspace(1, 0, fade)[:, None]
    mix[: int(0.02 * SR)] *= np.linspace(0, 1, int(0.02 * SR))[:, None]
    mix = np.tanh(mix * 0.8) / np.tanh(0.8)  # light glue
    mix *= 0.89 / np.abs(mix).max()
    wavfile.write(path, SR, (mix * 32767).astype(np.int16))
    return path

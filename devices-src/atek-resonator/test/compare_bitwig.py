#!/usr/bin/env python3
"""Compare a Bitwig render (WAV, 32-bit float or 24-bit) of Atek Resonator with the Python port.

    python compare_bitwig.py render.wav port.f32

The render goes through the track fader and starts on Bitwig's block grid, so the comparison
fits one gain and finds the lag (in samples) that matches best, then reports the error in dB
relative to the render, overall and per 0.5 s window, for both channels.
"""
import array
import math
import sys
import wave


def load_wav(path):
    data = open(path, "rb").read()
    chunks = {}
    i = 12
    while i + 8 <= len(data):
        size = int.from_bytes(data[i + 4:i + 8], "little")
        chunks.setdefault(data[i:i + 4], (i + 8, size))
        i += 8 + size + (size & 1)
    start, size = chunks[b"fmt "]
    fmt = int.from_bytes(data[start:start + 2], "little")
    ch = int.from_bytes(data[start + 2:start + 4], "little")
    bits = int.from_bytes(data[start + 14:start + 16], "little")
    if fmt == 0xFFFE:                         # WAVE_FORMAT_EXTENSIBLE: the subformat decides
        fmt = int.from_bytes(data[start + 24:start + 26], "little")
    if fmt == 3 and bits == 32:               # IEEE float: the wave module does not read it
        start, size = chunks[b"data"]
        a = array.array("f")
        a.frombytes(data[start:start + size])
        return list(a[0::ch]), list(a[1::ch])
    with wave.open(path, "rb") as w:
        n, ch, width = w.getnframes(), w.getnchannels(), w.getsampwidth()
        raw = w.readframes(n)
    if width == 4:
        a = array.array("f")
        a.frombytes(raw)
        if max(abs(x) for x in a[:20000]) > 100.0:   # integer PCM, not float
            a = array.array("i")
            a.frombytes(raw)
            a = [x / 2147483648.0 for x in a]
    elif width == 3:
        a = [int.from_bytes(raw[i:i + 3], "little", signed=True) / 8388608.0 for i in range(0, len(raw), 3)]
    else:
        a = array.array("h")
        a.frombytes(raw)
        a = [x / 32768.0 for x in a]
    return list(a[0::ch]), list(a[1::ch])


def load_f32(path):
    a = array.array("f")
    a.frombytes(open(path, "rb").read())
    return list(a[0::2]), list(a[1::2])


def main():
    bl, br = load_wav(sys.argv[1])
    pl, pr = load_f32(sys.argv[2])
    n = min(len(bl), len(pl)) - 600
    # lag: the render sample i matches the port sample i - lag
    best = None
    for lag in range(0, 500):
        e = sum((bl[i] - pl[i - lag]) ** 2 for i in range(lag + 500, n, 37))
        g = sum(bl[i] * pl[i - lag] for i in range(lag + 500, n, 37))
        p = sum(pl[i - lag] ** 2 for i in range(lag + 500, n, 37))
        resid = sum(bl[i] ** 2 for i in range(lag + 500, n, 37)) - (g * g / p if p else 0.0)
        if best is None or resid < best[1]:
            best = (lag, resid, g / p if p else 0.0)
    lag, _, gain = best

    def err(b, p, lo, hi):
        e = sum((b[i] - gain * p[i - lag]) ** 2 for i in range(lo, hi))
        s = sum(b[i] ** 2 for i in range(lo, hi))
        return 10 * math.log10(max(e, 1e-30) / s) if s > 0 else float("nan")

    wins = " ".join(f"{err(bl, pl, i, min(i + 24000, n)):6.1f}" for i in range(lag, n, 24000))
    print(f"lag {lag} gain {gain:.4f} ({20 * math.log10(abs(gain)) if gain else 0:.2f} dB)  "
          f"L {err(bl, pl, lag, n):6.1f} dB  R {err(br, pr, lag, n):6.1f} dB  windows L: {wins}")


if __name__ == "__main__" and "--spectral" not in sys.argv:
    main()


def spectral(render, port, gain, lag, fs=48000, win=4096):
    """Phase-independent check: log-magnitude spectra in 85 ms windows, error in dB (mean |difference|
    over bins within 60 dB of each window's peak)."""
    import numpy as np
    b = np.asarray(render) / gain
    p = np.asarray(port)
    out = []
    w = np.hanning(win)
    for start in range(lag, min(len(b), len(p) + lag) - win, fs // 4):
        B = 20 * np.log10(np.abs(np.fft.rfft(b[start:start + win] * w)) + 1e-9)
        P = 20 * np.log10(np.abs(np.fft.rfft(p[start - lag:start - lag + win] * w)) + 1e-9)
        mask = B > B.max() - 60
        if B.max() < -100:
            continue
        out.append(float(np.mean(np.abs(B[mask] - P[mask]))))
    return out


if __name__ == "__main__" and len(sys.argv) > 3 and sys.argv[3] == "--spectral":
    bl, br = load_wav(sys.argv[1])
    pl, pr = load_f32(sys.argv[2])
    gain = float(sys.argv[4]) if len(sys.argv) > 4 else 0.31623
    for name, b, p in (("L", bl, pl), ("R", br, pr)):
        s = spectral(b, p, gain, int(sys.argv[5]) if len(sys.argv) > 5 else 16)
        print(f"{name}: mean |spectrum difference| {sum(s) / len(s):5.2f} dB, worst window {max(s):5.2f} dB, "
              f"{len(s)} windows")

#!/usr/bin/env python3
"""Test signal for the IN tests, mono float32 at 48 kHz: noise hits with different colours, a few
plucked-like sine bursts, a sustained chord of saws and silence in between.
    python make_input.py out.f32 [seconds]"""
import array, math, random, sys
fs = 48000
seconds = float(sys.argv[2]) if len(sys.argv) > 2 else 3.0
rng = random.Random(7)
x = [0.0] * int(fs * seconds)
def add(t0, n, f):
    for i in range(n):
        j = int(t0 * fs) + i
        if j < len(x): x[j] += f(i / fs)
lp = 0.0
for k, t0 in enumerate((0.05, 0.4, 0.75, 1.0)):          # noise hits, brighter each time
    c = 0.05 + 0.25 * k
    def hit(t, c=c):
        global lp
        lp += c * (rng.uniform(-1, 1) - lp)
        return 0.6 * lp * math.exp(-t * 40.0)
    add(t0, 6000, hit)
for t0, f in ((1.4, 220.0), (1.7, 330.0)):                # decaying sines
    add(t0, 12000, lambda t, f=f: 0.4 * math.sin(2 * math.pi * f * t) * math.exp(-t * 6.0))
def chord(t):                                             # saw chord with an attack
    v = sum(2.0 * ((t * f) % 1.0) - 1.0 for f in (110.0, 164.8, 220.0)) / 3.0
    return 0.25 * v * min(1.0, t * 50.0) * (1.0 if t < 0.5 else math.exp(-(t - 0.5) * 8.0))
add(2.1, int(0.8 * fs), chord)
array.array("f", x).tofile(open(sys.argv[1], "wb"))

#!/usr/bin/env python3
"""Compare two float32 stereo renders (OUT, AUX): error energy relative to the reference, in dB,
over the whole file and in 0.5 s windows.   python compare.py ref.f32 port.f32 [lag]
lag: the second file is that many samples late (Atek Resonator FX: 24)."""
import array
import math
import sys


def load(path):
    a = array.array("f")
    a.frombytes(open(path, "rb").read())
    return list(a[0::2]), list(a[1::2])


def db(ref, test):
    err = sum((x - y) ** 2 for x, y in zip(ref, test))
    energy = sum(x * x for x in ref)
    if energy == 0.0:
        return float("nan")
    return 10.0 * math.log10(max(err, 1e-30) / energy)


def main():
    ro, ra = load(sys.argv[1])
    po, pa = load(sys.argv[2])
    lag = int(sys.argv[3]) if len(sys.argv) > 3 else 0
    po, pa = po[lag:], pa[lag:]
    n = min(len(ro), len(po))
    win = 24000
    wins = " ".join(f"{db(ro[i:i + win], po[i:i + win]):6.1f}" for i in range(0, n, win))
    rms = lambda x: math.sqrt(sum(v * v for v in x) / max(len(x), 1))
    print(f"out {db(ro[:n], po[:n]):6.1f} dB  aux {db(ra[:n], pa[:n]):6.1f} dB  "
          f"rms {rms(ro):.4f}/{rms(po):.4f}  windows: {wins}")


if __name__ == "__main__":
    main()

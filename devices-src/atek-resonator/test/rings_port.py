#!/usr/bin/env python3
"""Rings (Emilie Gillet, Mutable Instruments, MIT) ported to plain Python, line by line, as the
model for the Nitro version. It mirrors rings/dsp/part.cc and what it uses, in f64.

    python rings_port.py <out.f32> <model> <polyphony> <structure> <brightness> <damping>
                         <position> <seconds> <tonic> <t:note> ...      (same as rings_ref)
    RINGS_INPUT, RINGS_MODE and RINGS_TRANSPOSE as for rings_ref: audio into IN.

Pitch uses stmlib's table SemitonesToRatio, as the module and the Nitro do;
--pow uses 2^(x/12) instead; --seed N starts stmlib's Random at N instead of 0x21.
"""
from __future__ import annotations

import array
import math
import re
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
T = HERE.parents[2] / "terceros"
EXACT_PITCH = True
FS = 48000.0
BLOCK = 24
A3 = 440.0 / FS


def read_table(path: Path, name: str) -> list[float]:
    text = path.read_text()
    m = re.search(r"\b" + name + r"\[\]\s*=\s*\{(.*?)\};", text, re.S)
    return [float(v.rstrip("f")) for v in re.findall(r"[-+]?[0-9.]+(?:e[-+]?[0-9]+)?f?", m.group(1))]


RES = T / "eurorack/rings/resources.cc"
LUT_SINE = read_table(RES, "lut_sine")
LUT_4_DECADES = read_table(RES, "lut_4_decades")
LUT_SVF_SHIFT = read_table(RES, "lut_svf_shift")
LUT_STIFFNESS = read_table(RES, "lut_stiffness")
LUT_FM_QUANTIZER = read_table(RES, "lut_fm_frequency_quantizer")
UNITS = T / "stmlib/dsp/units.cc"
PITCH_HIGH = read_table(UNITS, "lut_pitch_ratio_high")
PITCH_LOW = read_table(UNITS, "lut_pitch_ratio_low")


def integral_fractional(x: float) -> tuple[int, float]:
    i = int(x)            # C cast: towards zero
    return i, x - i


def s2r(semitones: float) -> float:
    if not EXACT_PITCH:
        return 2.0 ** (semitones / 12.0)
    i, f = integral_fractional(f32(f32(semitones) + 128.0))
    return PITCH_HIGH[i] * PITCH_LOW[int(f * 256.0)]


def interpolate(table: list[float], index: float, size: float) -> float:
    i, f = integral_fractional(index * size)
    return table[i] + (table[i + 1] - table[i]) * f


def tan_dirty(f):
    return f * (math.pi + 0.3736 * math.pi ** 3 * f * f)


def tan_fast(f):
    f2 = f * f
    return f * (math.pi + f2 * (0.326 * math.pi ** 3 + 0.1823 * math.pi ** 5 * f2))


def tan_accurate(f):
    f2 = f * f
    a, b, c = 3.333314036e-01 * math.pi ** 3, 1.333923995e-01 * math.pi ** 5, 5.33740603e-02 * math.pi ** 7
    d, e = 2.900525e-03 * math.pi ** 9, 9.5168091e-03 * math.pi ** 11
    return f * (math.pi + f2 * (a + f2 * (b + f2 * (c + f2 * (d + f2 * e)))))


def f32(x: float) -> float:
    """Round to float32, where the C++ result depends on it (oscillator coefficients near 2)."""
    return struct.unpack("f", struct.pack("f", x))[0]


def soft_limit(x):
    return x * (27.0 + x * x) / (27.0 + 9.0 * x * x)


class Random:
    state = 0x21

    @classmethod
    def get_float(cls) -> float:
        cls.state = (cls.state * 1664525 + 1013904223) & 0xFFFFFFFF
        return cls.state / 4294967296.0


class Svf:
    def __init__(self):
        self.set_g(tan_dirty(0.01), 100.0)
        self.s1 = self.s2 = 0.0

    def set_g(self, g, q):
        self.g = g
        self.r = 1.0 / q
        self.h = 1.0 / (1.0 + self.r * g + g * g)

    def process(self, x):
        """Returns (lp, bp, hp)."""
        hp = (x - self.r * self.s1 - self.g * self.s1 - self.s2) * self.h
        bp = self.g * hp + self.s1
        self.s1 = self.g * hp + bp
        lp = self.g * bp + self.s2
        self.s2 = self.g * bp + lp
        return lp, bp, hp


class NaiveSvf:
    def __init__(self):
        self.lp = self.bp = 0.0
        self.set_f_q(0.01, 100.0)

    def set_f_q(self, f, q):
        self.f = 2.0 * math.pi * min(f, 0.158)
        self.damp = 1.0 / q

    def process_hp(self, x):
        notch = x - self.bp * self.damp
        self.lp += self.f * self.bp
        hp = notch - self.lp
        self.bp += self.f * hp
        return hp


class DCBlocker:
    def __init__(self, pole):
        self.x = self.y = 0.0
        self.pole = pole

    def process(self, x):
        old = self.x
        self.x = x
        self.y = self.y * self.pole + x - old
        return self.y


class CosOsc:
    def __init__(self, frequency=0.0):
        self.init(frequency)

    def init(self, frequency):
        sign = 16.0
        frequency -= 0.25
        if frequency < 0.0:
            frequency = -frequency
        elif frequency > 0.5:
            frequency -= 0.5
        else:
            sign = -16.0
        self.coef = f32(sign * f32(frequency) * f32(1.0 - 2.0 * f32(frequency)))
        self.y1 = f32(self.coef * 0.25)
        self.y0 = 0.5

    def value(self):
        return self.y1 + 0.5

    def next(self):
        t = self.y0
        self.y0 = f32(f32(self.coef * self.y0) - self.y1)   # float32, as in the module
        self.y1 = t
        return t + 0.5


class DelayLine:
    def __init__(self, size):
        self.n = size
        self.line = [0.0] * size
        self.wp = 0
        self.delay = 1

    def write(self, x):
        self.line[self.wp] = x
        self.wp = (self.wp - 1 + self.n) % self.n

    def read_int(self, d):
        return self.line[(self.wp + d) % self.n]

    def read(self, delay):
        i, f = integral_fractional(delay)
        a = self.line[(self.wp + i) % self.n]
        b = self.line[(self.wp + i + 1) % self.n]
        return a + (b - a) * f

    def read_hermite(self, delay):
        i, f = integral_fractional(delay)
        t = self.wp + i + self.n
        ln, n = self.line, self.n
        xm1, x0, x1, x2 = ln[(t - 1) % n], ln[t % n], ln[(t + 1) % n], ln[(t + 2) % n]
        c = (x1 - xm1) * 0.5
        v = x0 - x1
        w = c + v
        a = w + v + (x2 - x0) * 0.5
        b_neg = w + a
        return (((a * f) - b_neg) * f + c) * f + x0

    def allpass(self, x, delay, coefficient):
        read = self.line[(self.wp + delay) % self.n]
        write = x + coefficient * read
        self.write(write)
        return -write * coefficient + read


class Interp:
    """stmlib::ParameterInterpolator: holder is (object, attribute)."""

    def __init__(self, obj, attr, new_value, size):
        self.obj, self.attr = obj, attr
        self.value = getattr(obj, attr)
        self.inc = (new_value - self.value) / size

    def next(self):
        self.value += self.inc
        return self.value

    def done(self):
        setattr(self.obj, self.attr, self.value)


# ---------------------------------------------------------------- Resonator (modal)
class Resonator:
    def __init__(self):
        self.f = [Svf() for _ in range(64)]
        self.frequency = 220.0 / FS
        self.structure = 0.25
        self.brightness = 0.5
        self.damping = 0.3
        self.position = 0.999
        self.previous_position = 0.0
        self.resolution = 64

    def set_resolution(self, r):
        r -= r & 1
        self.resolution = min(r, 64)

    def compute_filters(self):
        stiffness = interpolate(LUT_STIFFNESS, self.structure, 256.0)
        harmonic = self.frequency
        stretch = 1.0
        q = 500.0 * interpolate(LUT_4_DECADES, self.damping, 256.0)
        att = 1.0 - self.structure
        att *= att
        att *= att
        att *= att
        brightness = self.brightness * (1.0 - 0.2 * att)
        q_loss = brightness * (2.0 - brightness) * 0.85 + 0.15
        q_loss_damping_rate = self.structure * (2.0 - self.structure) * 0.1
        num_modes = 0
        for i in range(min(64, self.resolution)):
            pf = harmonic * stretch
            if pf >= 0.49:
                pf = 0.49
            else:
                num_modes = i + 1
            self.f[i].set_g(tan_fast(pf), 1.0 + pf * q)
            stretch += stiffness
            stiffness *= 0.93 if stiffness < 0.0 else 0.98
            q_loss += q_loss_damping_rate * (1.0 - q_loss)
            harmonic += self.frequency
            q *= q_loss
        return num_modes

    def process(self, inp, out, aux, size):
        num_modes = self.compute_filters()
        pos = Interp(self, "previous_position", self.position, size)
        amp = CosOsc()
        for n in range(size):
            amp.init(pos.next())
            x = inp[n] * 0.125
            odd = even = 0.0
            i = 0
            while i < num_modes:
                odd += amp.next() * self.f[i].process(x)[1]
                i += 1
                even += amp.next() * self.f[i].process(x)[1]
                i += 1
            out[n] = odd
            aux[n] = even
        pos.done()


# ---------------------------------------------------------------- String
class DampingFilter:
    def __init__(self):
        self.x = self.x2 = 0.0
        self.brightness = self.brightness_inc = 0.0
        self.damping = self.damping_inc = 0.0

    def configure(self, damping, brightness, size):
        step = 1.0 / size
        self.damping_inc = (damping - self.damping) * step
        self.brightness_inc = (brightness - self.brightness) * step

    def process(self, x):
        h0 = (1.0 + self.brightness) * 0.5
        h1 = (1.0 - self.brightness) * 0.25
        y = self.damping * (h0 * self.x + h1 * (x + self.x2))
        self.x2 = self.x
        self.x = x
        self.brightness += self.brightness_inc
        self.damping += self.damping_inc
        return y


class String:
    def __init__(self, dispersion: bool):
        self.enable_dispersion = dispersion
        self.string = DelayLine(2048)
        self.stretch = DelayLine(1024)
        self.fir = DampingFilter()
        self.iir = Svf()
        self.frequency = 220.0 / FS
        self.dispersion = 0.25
        self.brightness = 0.5
        self.damping = 0.3
        self.position = 0.8
        self.delay = 1.0 / self.frequency
        self.clamped_position = 0.0
        self.previous_dispersion = 0.0
        self.dispersion_noise = 0.0
        self.curved_bridge = 0.0
        self.previous_damping_compensation = 0.0
        self.out_sample = [0.0, 0.0]
        self.aux_sample = [0.0, 0.0]
        self.src_phase = 0.0          # uninitialised in C++ (static storage: 0)
        self.dc = DCBlocker(1.0 - 20.0 / FS)

    def set_frequency(self, f, coefficient):
        self.frequency += coefficient * (f - self.frequency)

    def process(self, inp, out, aux, size):
        delay = 1.0 / self.frequency
        delay = min(max(delay, 4.0), 2048 - 4.0)
        src_ratio = delay * self.frequency
        if src_ratio >= 0.9999:
            self.src_phase = 1.0
            src_ratio = 1.0
        clamped_position = 0.5 - 0.98 * abs(self.position - 0.5)
        delay_mod = Interp(self, "delay", delay, size)
        position_mod = Interp(self, "clamped_position", clamped_position, size)
        dispersion_mod = Interp(self, "previous_dispersion", self.dispersion, size)

        lf_damping = self.damping * (2.0 - self.damping)
        rt60 = 0.07 * s2r(lf_damping * 96.0) * FS
        rt60_base_2_12 = max(-120.0 * delay / src_ratio / rt60, -127.0)
        damping_coefficient = s2r(rt60_base_2_12)
        brightness = self.brightness * self.brightness
        noise_filter = s2r((self.brightness - 1.0) * 48.0)
        damping_cutoff = min(24.0 + self.damping * self.damping * 48.0
                             + self.brightness * self.brightness * 24.0, 84.0)
        damping_f = min(self.frequency * s2r(damping_cutoff), 0.499)
        if self.damping >= 0.95:
            to_inf = 20.0 * (self.damping - 0.95)
            damping_coefficient += to_inf * (1.0 - damping_coefficient)
            brightness += to_inf * (1.0 - brightness)
            damping_f += to_inf * (0.4999 - damping_f)
            damping_cutoff += to_inf * (128.0 - damping_cutoff)
        self.fir.configure(damping_coefficient, brightness, size)
        self.iir.set_g(tan_accurate(damping_f), 0.5)
        comp_mod = Interp(self, "previous_damping_compensation",
                          1.0 - interpolate(LUT_SVF_SHIFT, damping_cutoff, 1.0), size)

        for n in range(size):
            self.src_phase += src_ratio
            if self.src_phase > 1.0:
                self.src_phase -= 1.0
                d = delay_mod.next()
                comb_delay = d * position_mod.next()
                d *= comp_mod.next()
                d -= 1.0
                if self.enable_dispersion:
                    noise = 2.0 * Random.get_float() - 1.0
                    noise *= 1.0 / (0.2 + noise_filter)
                    self.dispersion_noise += noise_filter * (noise - self.dispersion_noise)
                    dispersion = dispersion_mod.next()
                    stretch_point = 0.0 if dispersion <= 0.0 else dispersion * (2.0 - dispersion) * 0.475
                    noise_amount = 4.0 * (dispersion - 0.75) if dispersion > 0.75 else 0.0
                    bridge_curving = -dispersion if dispersion < 0.0 else 0.0
                    noise_amount = noise_amount * noise_amount * 0.025
                    ac_blocking_amount = bridge_curving
                    bridge_curving = bridge_curving * bridge_curving * 0.01
                    ap_gain = -0.618 * dispersion / (0.15 + abs(dispersion))
                    delay_fm = 1.0 + self.dispersion_noise * noise_amount - self.curved_bridge * bridge_curving
                    d *= delay_fm
                    ap_delay = d * stretch_point
                    main_delay = d - ap_delay
                    if ap_delay >= 4.0 and main_delay >= 4.0:
                        s = self.string.read_hermite(main_delay)
                        s = self.stretch.allpass(s, int(ap_delay), ap_gain)
                    else:
                        s = self.string.read_hermite(d)
                    s_ac = self.dc.process(s)
                    s += ac_blocking_amount * (s_ac - s)
                    value = abs(s) - 0.025
                    sign = 1.0 if s > 0.0 else -1.5
                    self.curved_bridge = (abs(value) + value) * sign
                else:
                    s = self.string.read_hermite(d)
                s += inp[n]
                s = self.fir.process(s)
                s = self.iir.process(s)[0]
                self.string.write(s)
                self.out_sample[1] = self.out_sample[0]
                self.aux_sample[1] = self.aux_sample[0]
                self.out_sample[0] = s
                self.aux_sample[0] = self.string.read(comb_delay)
            p = self.src_phase
            out[n] += self.out_sample[1] + (self.out_sample[0] - self.out_sample[1]) * p
            aux[n] += self.aux_sample[1] + (self.aux_sample[0] - self.aux_sample[1]) * p
        for m in (delay_mod, position_mod, dispersion_mod, comp_mod):
            m.done()


class Plucker:
    def __init__(self):
        self.svf = Svf()
        self.comb = DelayLine(256)
        self.remaining = 0
        self.period = 0.0
        self.gain = 0.0

    def trigger(self, frequency, cutoff, position):
        ratio = position * 0.9 + 0.05
        comb_period = 1.0 / frequency * ratio
        self.remaining = int(comb_period)
        while comb_period >= 255.0:
            comb_period *= 0.5
        self.period = comb_period
        self.gain = (1.0 - position) * 0.8
        self.svf.set_g(tan_dirty(min(cutoff, 0.499)), 1.0)

    def process(self, out, size):
        for i in range(size):
            x = 0.0
            if self.remaining:
                x = 2.0 * Random.get_float() - 1.0
                self.remaining -= 1
            out[i] = x + self.gain * self.comb.read(self.period)
            self.comb.write(out[i])
        for i in range(size):
            out[i] = self.svf.process(out[i])[0]


# ---------------------------------------------------------------- FM voice
class Follower:
    def __init__(self, low, low_mid, mid_high):
        self.lm = NaiveSvf()
        self.mh = NaiveSvf()
        self.lm.set_f_q(low_mid, 0.5)
        self.mh.set_f_q(mid_high, 0.5)
        self.attack = [low_mid, math.sqrt(low_mid * mid_high), math.sqrt(mid_high * 0.5)]
        self.decay = [math.sqrt(low_mid * low), low_mid, math.sqrt(mid_high * low_mid)]
        self.detector = [0.0, 0.0, 0.0]
        self.centroid = 0.0

    def process(self, x):
        b2 = self.mh.process_hp(x)
        b1 = self.lm.process_hp(self.mh.lp)
        bands = (self.lm.lp, b1, b2)
        weighted = total = frequency = 0.0
        for i in range(3):
            e = abs(bands[i]) - self.detector[i]
            self.detector[i] += (self.attack[i] if e > 0 else self.decay[i]) * e
            weighted += self.detector[i] * frequency
            total += self.detector[i]
            frequency += 0.5
        error = weighted / (total + 0.001) - self.centroid
        self.centroid += error * (0.05 if error > 0.0 else 0.001)
        return total, self.centroid


def sine_fm(phase: int, fm: float) -> float:
    phase = (phase + ((int((fm + 4.0) * 536870912.0) << 3) & 0xFFFFFFFF)) & 0xFFFFFFFF
    i = phase >> 20
    f = ((phase << 12) & 0xFFFFFFFF) / 4294967296.0
    return LUT_SINE[i] + (LUT_SINE[i + 1] - LUT_SINE[i]) * f


class FMVoice:
    def __init__(self):
        self.carrier_frequency = 220.0 / FS
        self.ratio = 0.5
        self.brightness = 0.5
        self.damping = 0.5
        self.feedback_amount = 0.0
        self.previous_carrier_frequency = self.carrier_frequency
        self.previous_modulator_frequency = self.carrier_frequency
        self.previous_brightness = self.brightness
        self.previous_feedback_amount = self.feedback_amount
        self.amplitude_envelope = 0.0
        self.brightness_envelope = 0.0
        self.carrier_phase = 0
        self.modulator_phase = 0
        self.gain = 0.0
        self.fm_amount = 0.0
        self.previous_sample = 0.0
        self.follower = Follower(8.0 / FS, 160.0 / FS, 1600.0 / FS)

    def trigger(self):
        self.amplitude_envelope = 1.0
        self.brightness_envelope = 1.0

    def process(self, inp, out, aux, size):
        envelope_amount = 1.0 if self.damping < 0.9 else (1.0 - self.damping) * 10.0
        amplitude_rt60 = 0.1 * s2r(self.damping * 96.0) * FS
        amplitude_decay = 1.0 - 0.001 ** (1.0 / amplitude_rt60)
        brightness_rt60 = 0.1 * s2r(self.damping * 84.0) * FS
        brightness_decay = 1.0 - 0.001 ** (1.0 / brightness_rt60)
        ratio = interpolate(LUT_FM_QUANTIZER, self.ratio, 128.0)
        modulator_frequency = min(self.carrier_frequency * s2r(ratio), 0.5)
        feedback = (self.feedback_amount - 0.5) * 2.0
        ci = Interp(self, "previous_carrier_frequency", self.carrier_frequency, size)
        mi = Interp(self, "previous_modulator_frequency", modulator_frequency, size)
        bi = Interp(self, "previous_brightness", self.brightness, size)
        fi = Interp(self, "previous_feedback_amount", feedback, size)
        for n in range(size):
            amp_env, bright_env = self.follower.process(inp[n])
            bright_env *= 2.0 * amp_env * (2.0 - amp_env)
            e = amp_env - self.amplitude_envelope
            self.amplitude_envelope += (0.05 if e > 0 else amplitude_decay) * e
            e = bright_env - self.brightness_envelope
            self.brightness_envelope += (0.01 if e > 0 else brightness_decay) * e
            bv = bi.next()
            bv *= bv
            fm_min = 0.0 if bv < 0.5 else bv * 2.0 - 1.0
            fm_max = 2.0 * bv if bv < 0.5 else 1.0
            fm_env = 0.5 + envelope_amount * (self.brightness_envelope - 0.5)
            fm_amount = (fm_min + fm_max * fm_env) * 2.0
            d = 0.005 + fm_max * 0.015
            self.fm_amount += max(-d, min(d, fm_amount - self.fm_amount))
            phase_feedback = 0.5 * feedback * feedback if feedback < 0.0 else 0.0
            self.modulator_phase = (self.modulator_phase + int(
                4294967296.0 * mi.next() * (1.0 + self.previous_sample * phase_feedback))) & 0xFFFFFFFF
            self.carrier_phase = (self.carrier_phase + int(4294967296.0 * ci.next())) & 0xFFFFFFFF
            fb = fi.next()
            modulator_fb = 0.25 * fb * fb if fb > 0.0 else 0.0
            modulator = sine_fm(self.modulator_phase, modulator_fb * self.previous_sample)
            carrier = sine_fm(self.carrier_phase, self.fm_amount * modulator)
            self.previous_sample += 0.1 * (carrier - self.previous_sample)
            gain = 1.0 + envelope_amount * (self.amplitude_envelope - 1.0)
            self.gain += (0.005 + 0.045 * self.fm_amount) * (gain - self.gain)
            out[n] = (carrier + 0.5 * modulator) * self.gain
            aux[n] = 0.5 * modulator * self.gain
        for m in (ci, mi, bi, fi):
            m.done()


# ---------------------------------------------------------------- note filter, reverb, limiter
class NoteFilter:
    def __init__(self, sr, fast, steady, recovery, avoidance):
        self.fast = 1.0 / (fast * sr)
        self.slow = 1.0 / (steady * sr)
        self.lag = 1.0 / (recovery * sr)
        self.delayed = DelayLine(16)
        self.delayed.delay = min(15, int(avoidance * sr))
        self.stable_note = self.note = 69.0
        self.coefficient = self.fast
        self.stable_coefficient = self.slow
        self.previous = [self.note] * 4

    def process(self, note, strum):
        if abs(note - self.note) > 0.4 or strum:
            self.stable_note = self.note = note
            self.coefficient = self.fast
            self.stable_coefficient = self.slow
            self.previous = [note] * 4
        else:
            self.previous = self.previous[1:] + [note]
            s = sorted(self.previous)
            median = 0.5 * (s[1] + s[2])
            self.note += self.coefficient * (median - self.note)
            self.stable_note += self.stable_coefficient * (self.note - self.stable_note)
            self.coefficient += self.lag * (self.slow - self.coefficient)
            self.stable_coefficient += self.lag * (self.lag - self.stable_coefficient)
            self.delayed.write(self.stable_note)
        return self.note

    def stable(self):
        return self.delayed.read_int(self.delayed.delay)


def clip16(x: int) -> int:
    return max(-32768, min(32767, x))


class Reverb:
    LENGTHS = [150, 214, 319, 527, 2182, 2690, 4501, 2525, 2197, 6312]

    def __init__(self):
        self.buffer = [0] * 32768
        self.wp = 0
        self.lfo = [CosOsc(0.5 / 48000.0 * 32.0), CosOsc(0.3 / 48000.0 * 32.0)]
        self.lp = 0.7
        self.diffusion = 0.625
        self.amount = self.input_gain = self.time = 0.0
        self.lp_1 = self.lp_2 = 0.0
        self.base = []
        b = 0
        for length in self.LENGTHS:
            self.base.append(b)
            b += length + 1

    def process(self, left, right, size):
        buf = self.buffer
        kap, klp, krt, amount, gain = self.diffusion, self.lp, self.time, self.amount, self.input_gain
        base, length = self.base, self.LENGTHS

        for n in range(size):
            self.wp = (self.wp - 1) % 32768
            wp = self.wp
            if (wp & 31) == 0:
                lfo = [self.lfo[0].next(), self.lfo[1].next()]
            else:
                lfo = [self.lfo[0].value(), self.lfo[1].value()]
            acc = 0.0
            prev = 0.0

            def read_tail(k, scale):
                nonlocal acc, prev
                prev = buf[(wp + base[k] + length[k] - 1) & 32767] / 32768.0
                acc += prev * scale

            def write(k, scale):
                nonlocal acc
                buf[(wp + base[k]) & 32767] = clip16(int(acc * 32768.0))
                acc *= scale

            def write_allpass(k, scale):
                nonlocal acc
                write(k, scale)
                acc += prev

            def interpolate_lfo(k, offset, li, amplitude, scale):
                nonlocal acc, prev
                offset += amplitude * lfo[li]
                i, f = integral_fractional(offset)
                a = buf[(wp + i + base[k]) & 32767] / 32768.0
                b = buf[(wp + i + base[k] + 1) & 32767] / 32768.0
                prev = a + (b - a) * f
                acc += prev * scale

            acc += (left[n] + right[n]) * gain
            read_tail(0, kap); write_allpass(0, -kap)
            read_tail(1, kap); write_allpass(1, -kap)
            read_tail(2, kap); write_allpass(2, -kap)
            read_tail(3, kap); write_allpass(3, -kap)
            apout = acc

            acc = apout
            interpolate_lfo(9, 6261.0, 1, 50.0, krt)
            self.lp_1 += klp * (acc - self.lp_1); acc = self.lp_1
            read_tail(4, -kap); write_allpass(4, kap)
            read_tail(5, kap); write_allpass(5, -kap)
            write(6, 2.0)
            wet = acc; acc = 0.0
            left[n] += (wet - left[n]) * amount

            acc = apout
            interpolate_lfo(6, 4460.0, 0, 40.0, krt)
            self.lp_2 += klp * (acc - self.lp_2); acc = self.lp_2
            read_tail(7, kap); write_allpass(7, -kap)
            read_tail(8, -kap); write_allpass(8, kap)
            write(9, 2.0)
            wet = acc; acc = 0.0
            right[n] += (wet - right[n]) * amount


class Limiter:
    def __init__(self):
        self.peak = 0.5

    def process(self, l, r, size, pre_gain):
        for n in range(size):
            lp, rp = l[n] * pre_gain, r[n] * pre_gain
            peak = max(abs(lp), abs(rp), abs(rp - lp))
            e = peak - self.peak
            self.peak += (0.05 if e > 0 else 0.00002) * e
            g = 1.0 if self.peak <= 1.0 else 1.0 / self.peak
            l[n] = soft_limit(lp * g * 0.8)
            r[n] = soft_limit(rp * g * 0.8)


# ---------------------------------------------------------------- onset detector (strummer.h, onset_detector.h)
class OnsetDetector:
    def __init__(self, low, low_mid, mid_high, decimated_sr, ioi_time):
        ioi_f = 1.0 / (ioi_time * decimated_sr)
        self.c_attack, self.c_decay, self.c_skew, self.c_level = ioi_f * 10.0, ioi_f * 0.05, 1.0 / 40.0, 0.0
        self.lm = NaiveSvf(); self.lm.set_f_q(low_mid, 0.5)
        self.mh = NaiveSvf(); self.mh.set_f_q(mid_high, 0.5)
        self.attack = [low_mid] * 3
        self.decay = [low * 0.25] * 3
        self.envelope = [0.0] * 3
        self.energy = [0.0] * 3
        self.z_coef = ioi_f * 0.05
        self.z_mean = self.z_var = 0.0
        self.inhibit_time = int(ioi_time * decimated_sr)
        self.inhibit_decay = 1.0 / (ioi_time * decimated_sr)
        self.inhibit_threshold = 0.0
        self.inhibit_counter = 0
        self.onset_df = 0.0

    @staticmethod
    def split(svf, x):
        """NaiveSvf::Split for one sample: (low, high)."""
        notch = x - svf.bp * svf.damp
        svf.lp += svf.f * svf.bp
        hp = notch - svf.lp
        svf.bp += svf.f * hp
        return svf.lp, hp

    def process(self, samples):
        n = len(samples)
        b0 = [0.0] * n
        for i, x in enumerate(samples):
            e = abs(x) - self.c_level
            self.c_level += (self.c_attack if e > 0 else self.c_decay) * e
            b0[i] = x / (self.c_skew + self.c_level)
        b1 = [0.0] * n
        b2 = [0.0] * n
        for i in range(n):
            b1[i], b2[i] = self.split(self.mh, b0[i])
        for i in range(n):
            b0[i], b1[i] = self.split(self.lm, b1[i])
        bands = (b0, b1, b2)
        onset_df = 0.0
        total = 0.0
        for k in range(3):
            s_ = bands[k]
            energy = 0.0
            env = self.envelope[k]
            inc = 4 >> k
            for j in range(0, n, inc):
                e = s_[j] * s_[j] - env
                env += (self.attack[k] if e > 0 else self.decay[k]) * e
                energy += env
            energy = math.sqrt(energy) * inc
            self.envelope[k] = env
            derivative = energy - self.energy[k]
            onset_df += derivative + abs(derivative)
            self.energy[k] = energy
            total += energy
        self.onset_df += 0.05 * (onset_df - self.onset_df)
        centered = self.onset_df - self.z_mean
        self.z_mean += self.z_coef * centered
        self.z_var += self.z_coef * (centered * centered - self.z_var)
        outlier = centered > math.sqrt(self.z_var) * 1.0 and centered > 0.01
        has_onset = outlier and total >= self.inhibit_threshold and not self.inhibit_counter
        if has_onset:
            self.inhibit_threshold = total * 1.5
            self.inhibit_counter = self.inhibit_time
        else:
            self.inhibit_threshold -= self.inhibit_decay * self.inhibit_threshold
            if self.inhibit_counter:
                self.inhibit_counter -= 1
        return has_onset


# ---------------------------------------------------------------- Part
BRYAN_CHORDS = [
    [[-12, -0.01, 0, 0.01, 0.02, 11.98, 11.99, 12], [-12, -5, 0, 6.99, 7, 11.99, 12, 19],
     [-12, -5, 0, 5, 7, 11.99, 12, 17], [-12, -5, 0, 3, 7, 3.01, 12, 19], [-12, -5, 0, 3, 7, 3.01, 10, 19],
     [-12, -5, 0, 3, 14, 3.01, 10, 19], [-12, -5, 0, 3, 7, 3.01, 10, 17], [-12, -5, 0, 2, 7, 9, 16, 19],
     [-12, -5, 0, 4, 7, 11, 14, 19], [-12, -5, 0, 4, 7, 11, 10.99, 19], [-12, -5, 0, 4, 7, 11.99, 12, 19]],
    [[-12, 0, 0.01, 12], [-12, 6.99, 7, 12], [-12, 5, 7, 12], [-12, 3, 11.99, 12], [-12, 3, 10, 12],
     [-12, 3, 10, 14], [-12, 3, 10, 17], [-12, 2, 9, 16], [-12, 4, 11, 14], [-12, 4, 7, 11], [-12, 4, 7, 12]],
    [[0, -12], [0, 2], [0, 3], [0, 4], [0, 5], [0, 7], [0, 9], [0, 10], [0, 11], [0, 12], [-12, 12]],
]
BRYAN_CHORDS.append(BRYAN_CHORDS[2])
MODEL_GAINS = [1.4, 1.0, 1.4, 0.7, 1.0, 1.4]
PING = [1, 0, 2, 1, 0, 2, 1, 0]
LFO_FREQUENCIES = [0.5, 0.4, 0.35, 0.23, 0.211, 0.2, 0.171, 0.0]


def squash(x):
    if x < 0.5:
        x *= 2.0
        x = x ** 16
        return x * 0.5
    x = 2.0 - 2.0 * x
    x = x ** 16
    return 1.0 - 0.5 * x


class Part:
    def __init__(self):
        self.active_voice = 0
        self.note = [0.0] * 4
        self.polyphony = 1
        self.model = 0
        self.dirty = True
        self.step_counter = 0
        self.excitation_filter = [Svf() for _ in range(4)]
        self.plucker = [Plucker() for _ in range(4)]
        self.dc_blocker = [DCBlocker(1.0 - 10.0 / FS) for _ in range(4)]
        self.resonator = [Resonator() for _ in range(4)]
        self.string = [String(False) for _ in range(8)]
        self.lfo = [CosOsc() for _ in range(8)]
        self.fm_voice = [FMVoice() for _ in range(4)]
        self.reverb = Reverb()
        self.limiter = Limiter()
        self.note_filter = NoteFilter(FS / BLOCK, 0.001, 0.010, 0.050, 0.004)
        self.resonator_input = [0.0] * BLOCK
        self.sympathetic_input = [0.0] * BLOCK
        self.noise_burst = [0.0] * BLOCK
        self.out_buffer = [0.0] * BLOCK
        self.aux_buffer = [0.0] * BLOCK

    def set_polyphony(self, p):
        old = self.polyphony
        self.polyphony = min(p, 4)
        for i in range(old, self.polyphony):
            self.note[i] = self.note[0] + i * 0.05
        self.dirty = True

    def set_model(self, m):
        if m != self.model:
            self.model = m
            self.dirty = True

    def configure(self):
        if not self.dirty:
            return
        if self.model == 0:
            resolution = 64 // self.polyphony - 4
            for i in range(self.polyphony):
                self.resonator[i] = Resonator()
                self.resonator[i].set_resolution(resolution)
        elif self.model in (1, 2, 4, 5):
            for i in range(8):
                self.string[i] = String(self.model in (2, 5))
                self.lfo[i].init(BLOCK / FS * LFO_FREQUENCIES[i])
            for i in range(self.polyphony):
                self.plucker[i] = Plucker()
        elif self.model == 3:
            for i in range(self.polyphony):
                self.fm_voice[i] = FMVoice()
        if self.active_voice >= self.polyphony:
            self.active_voice = 0
        self.dirty = False

    def sympathetic_notes(self, tonic, note, parameter, num_strings):
        notes = [tonic, note - 12.0, note - 7.01955, note, note + 7.01955, note + 12.0,
                 note + 19.01955, note + 24.0, note + 24.0]
        detunings = [0.013, 0.011, 0.007, 0.017]
        dest = [0.0] * num_strings
        if parameter >= 2.0:
            chord = BRYAN_CHORDS[self.polyphony - 1][int(parameter - 2.0)]
            for i in range(num_strings):
                dest[i] = chord[i] + note
            return dest
        num_detuned = (num_strings - 1) >> 1
        first_detuned = num_strings - num_detuned
        for i in range(first_detuned):
            n = 3.0
            if i != 0:
                n = parameter * 7.0
                parameter += (1.0 - parameter) * 0.2
            ni, nf = integral_fractional(n)
            nf = squash(nf)
            a, b = notes[ni], notes[ni + 1]
            dest[i] = a + (b - a) * nf
            if i + first_detuned < num_strings:
                dest[i + first_detuned] = dest[i] + detunings[i & 3]
        return dest

    def filter_input(self, voice, size):
        f = self.excitation_filter[voice]
        for i in range(size):
            self.resonator_input[i] = f.process(self.resonator_input[i])[0]

    def render_modal(self, voice, ps, patch, frequency, filter_cutoff, size):
        if ps["internal_exciter"] and voice == self.active_voice and ps["strum"]:
            self.resonator_input[0] += 0.25 * s2r(filter_cutoff * filter_cutoff * 24.0) / filter_cutoff
        self.filter_input(voice, size)
        r = self.resonator[voice]
        r.frequency = frequency
        r.structure = patch["structure"]
        r.brightness = patch["brightness"] ** 2
        r.position = patch["position"]
        r.damping = patch["damping"]
        r.process(self.resonator_input, self.out_buffer, self.aux_buffer, size)

    def render_fm(self, voice, ps, patch, frequency, filter_cutoff, size):
        v = self.fm_voice[voice]
        if ps["internal_exciter"] and voice == self.active_voice and ps["strum"]:
            v.trigger()
        v.carrier_frequency = frequency
        v.ratio = patch["structure"]
        v.brightness = patch["brightness"]
        v.feedback_amount = patch["position"]
        v.damping = patch["damping"]
        v.process(self.resonator_input, self.out_buffer, self.aux_buffer, size)

    def render_string(self, voice, ps, patch, frequency, filter_cutoff, size):
        num_strings = 1
        if self.model in (1, 4):
            num_strings = 2 * 4 // self.polyphony
            parameter = patch["structure"] if self.model == 1 else 2.0 + ps["chord"]
            freqs = self.sympathetic_notes(ps["tonic"] + ps["fm"], ps["tonic"] + self.note[voice] + ps["fm"],
                                           parameter, num_strings)
            freqs = [s2r(f - 69.0) * A3 for f in freqs]
        else:
            freqs = [frequency]
        if voice == self.active_voice:
            gain = 1.0 / math.sqrt(num_strings * 2.0)
            for i in range(size):
                self.resonator_input[i] *= gain
        self.filter_input(voice, size)
        if ps["internal_exciter"]:
            if voice == self.active_voice and ps["strum"]:
                self.plucker[voice].trigger(frequency, filter_cutoff * 8.0, patch["position"])
            self.plucker[voice].process(self.noise_burst, size)
            for i in range(size):
                self.resonator_input[i] += self.noise_burst[i]
        dc = self.dc_blocker[voice]
        for i in range(size):
            self.resonator_input[i] = dc.process(self.resonator_input[i])
        for i in range(size):
            self.out_buffer[i] = self.aux_buffer[i] = 0.0
        structure = patch["structure"]
        dispersion = ((structure - 0.24) * 4.166 if structure < 0.24
                      else ((structure - 0.26) * 1.35135 if structure > 0.26 else 0.0))
        for string in range(num_strings):
            i = voice + string * self.polyphony
            s = self.string[i]
            lfo_value = self.lfo[i].next()
            brightness = patch["brightness"]
            damping = patch["damping"]
            position = patch["position"]
            glide = 1.0
            string_index = string / num_strings
            inp = self.resonator_input
            if self.model == 5:
                damping *= (2.0 - damping)
            if string > 0 and ps["internal_exciter"]:
                brightness *= (2.0 - brightness)
                brightness *= (2.0 - brightness)
                damping = 0.7 + patch["damping"] * 0.27
                amount = (0.5 - abs(0.5 - patch["position"])) * 0.9
                position = patch["position"] + lfo_value * amount
                glide = s2r((brightness - 1.0) * 36.0)
                inp = self.sympathetic_input
            s.dispersion = dispersion
            s.set_frequency(freqs[string], glide)
            s.brightness = brightness
            s.position = position
            s.damping = damping + string_index * (0.95 - damping)
            s.process(inp, self.out_buffer, self.aux_buffer, size)
            if string == 0:
                gain = 0.2 / num_strings
                for k in range(size):
                    self.sympathetic_input[k] = gain * (self.out_buffer[k] - self.aux_buffer[k])

    def process(self, ps, patch, inp, out, aux, size):
        self.configure()
        self.note_filter.process(ps["note"], ps["strum"])
        if ps["strum"]:
            self.note[self.active_voice] = self.note_filter.stable()
            if self.polyphony > 1 and self.polyphony & 1:
                self.active_voice = PING[self.step_counter % 8]
                self.step_counter = (self.step_counter + 1) % 8
            else:
                self.active_voice = (self.active_voice + 1) % self.polyphony
        self.note[self.active_voice] = self.note_filter.note
        for i in range(size):
            out[i] = aux[i] = 0.0
        for voice in range(self.polyphony):
            cutoff = patch["brightness"] * (2.0 - patch["brightness"])
            note = self.note[voice] + ps["tonic"] + ps["fm"]
            frequency = s2r(note - 69.0) * A3
            rng = (frequency * s2r((cutoff - 0.5) * 96.0) if ps["internal_exciter"]
                   else 0.4 * s2r((cutoff - 1.0) * 108.0))
            filter_cutoff = min(rng if voice == self.active_voice else 10.0 / FS, 0.499)
            filter_q = 1.5 if ps["internal_exciter"] else 0.8
            self.excitation_filter[voice].set_g(tan_dirty(filter_cutoff), filter_q)
            if voice == self.active_voice:
                self.resonator_input[:size] = inp[:size]
            else:
                for i in range(size):
                    self.resonator_input[i] = 0.0
            if self.model == 0:
                self.render_modal(voice, ps, patch, frequency, filter_cutoff, size)
            elif self.model == 3:
                self.render_fm(voice, ps, patch, frequency, filter_cutoff, size)
            else:
                self.render_string(voice, ps, patch, frequency, filter_cutoff, size)
            if self.polyphony == 1:
                for i in range(size):
                    out[i] += self.out_buffer[i]
                    aux[i] += self.aux_buffer[i]
            else:
                dest = aux if voice & 1 else out
                for i in range(size):
                    dest[i] += self.out_buffer[i] - self.aux_buffer[i]
        if self.model == 5:
            pos = patch["position"]
            for i in range(size):
                l, r = out[i], aux[i]
                out[i] = l * pos + (1.0 - pos) * r
                aux[i] = r * pos + (1.0 - pos) * l
            rv = self.reverb
            rv.amount = 0.1 + patch["damping"] * 0.5
            rv.diffusion = 0.625
            rv.time = 0.35 + 0.63 * patch["damping"]
            rv.input_gain = 0.2
            rv.lp = 0.3 + patch["brightness"] * 0.6
            rv.process(out, aux, size)
            for i in range(size):
                aux[i] = -aux[i]
        self.limiter.process(out, aux, size, MODEL_GAINS[self.model])


def render(model, polyphony, structure, brightness, damping, position, seconds, tonic, events, seed=0x21,
           input_signal=None, onset_mode=False, transpose=0.0):
    """input_signal: audio into IN (no internal exciter), with the firmware's noise gate. onset_mode:
    V/OCT and STRUM unpatched (note 0, tonic 12 + transpose, strums on the input's onsets)."""
    Random.state = seed
    external = input_signal is not None
    onset = OnsetDetector(8.0 / FS, 160.0 / FS, 1600.0 / FS, FS / BLOCK, 0.01)
    in_level = 0.0
    pos = 0
    part = Part()
    part.set_polyphony(polyphony)
    part.set_model(model)
    patch = dict(structure=structure, brightness=brightness, damping=damping, position=position)
    # The block of each event as rings_ref computes it, in float32 (2.1 s falls in block 4199 there).
    ev = sorted((int(f32(f32(f32(t) * f32(FS)) / f32(BLOCK))), n) for t, n in events)
    inhibit = 0
    inhibit_timer = int(0.01 * FS / BLOCK)
    chord = 0
    note = 0.0
    k = 0
    data = []
    inp = [0.0] * BLOCK
    out = [0.0] * BLOCK
    aux = [0.0] * BLOCK
    for b in range(int(seconds * FS / BLOCK)):
        strum = False
        while k < len(ev) and ev[k][0] == b:
            note = ev[k][1]
            strum = True
            k += 1
        c = structure * 10.0
        hysteresis = -0.1 if c - chord > 0.0 else 0.1
        chord = max(0, min(10, int(c + hysteresis + 0.5)))
        if external:             # rings.cc: the noise gate
            for i in range(BLOCK):
                x = input_signal[pos] if pos < len(input_signal) else 0.0
                pos += 1
                e = x * x - in_level
                in_level += e * (0.1 if e > 0.0 else 0.0001)
                gain = (1.0 / 0.00003) * in_level if in_level <= 0.00003 else 1.0
                inp[i] = gain * x
        has_onset = onset.process(inp) if external else False
        timer = inhibit_timer
        p_tonic, p_note = tonic, note
        if onset_mode:           # Strummer with STRUM and V/OCT unpatched and something in IN
            strum = has_onset
            timer *= 4
            p_tonic, p_note = 12.0 + transpose, 0.0
        if inhibit:              # Strummer: inhibit after a strum
            inhibit -= 1
            strum = False
        elif strum:
            inhibit = timer
        ps = dict(internal_exciter=not external, strum=strum, tonic=p_tonic, note=p_note, fm=0.0, chord=chord)
        part.process(ps, patch, inp, out, aux, BLOCK)
        for i in range(BLOCK):
            data.append(out[i])
            data.append(aux[i])
    return data


def main(argv):
    global EXACT_PITCH
    seed = 0x21
    while argv and argv[0].startswith("--"):
        if argv[0] == "--pow":
            EXACT_PITCH = False
        elif argv[0] == "--seed":
            seed = int(argv[1])
            argv = argv[1:]
        argv = argv[1:]
    path = argv[0]
    model, poly = int(argv[1]), int(argv[2])
    structure, brightness, damping, position, seconds, tonic = map(float, argv[3:9])
    events = [tuple(map(float, e.split(":"))) for e in argv[9:]]
    import os
    signal = None
    if os.environ.get("RINGS_INPUT"):
        a = array.array("f"); a.frombytes(open(os.environ["RINGS_INPUT"], "rb").read()); signal = list(a)
    onset_mode = signal is not None and os.environ.get("RINGS_MODE") == "onset"
    transpose = float(os.environ.get("RINGS_TRANSPOSE", "0"))
    data = render(model, poly, structure, brightness, damping, position, seconds, tonic, events, seed,
                  signal, onset_mode, transpose)
    array.array("f", data).tofile(open(path, "wb"))


if __name__ == "__main__":
    main(sys.argv[1:])

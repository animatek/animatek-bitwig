"""Bitwig parameter definitions for the pitch controls shared by our oscillators."""


class OscillatorPitch:
    """Ratio, signed semitone/Hz offsets, and right-channel detune inversion."""

    SEMITONES = ("dec", "Pitch Offset", "SEMI", "semi", 0.0, "Pitch offset in semitones", -24.0, 24.0)
    RATIO = ("idx", "Ratio", "RATIO", "ratio", ("1:4", "1:2", "1:1", "2:1", "4:1"),
             "Oscillator ratio: two octaves down to two octaves up", 2)
    DETUNE = ("dec", "Detune", "DETUNE_HZ", "detune_hz", 0.0,
              "Oscillator frequency offset in Hertz", -100.0, 100.0)
    STEREO_DETUNE = ("bool", "Stereo Detune", "STEREO_DETUNE", "stereo_detune", False,
                     "Invert the Hertz detune on the right channel")

    # Serialized Bitwig decimal-value unit ID and the editor's text suffix.
    # Bitwig unit codes: 2 dB, 4 Hz, 10 relative semitones.
    UNITS = {"SEMI": (10, "st"), "DETUNE_HZ": (4, "Hz")}
    # (domain, engine_domain, value_origin) of the decimal value type, as Bitwig's own pitch
    # parameters: domain 6 stores a pitch (with domain 0 the value is shown as a ratio: 0 st = -inf);
    # engine_domain 6 hands semitones to the Nitro (with 0 it gets the frequency ratio: +12 st = 2.0);
    # origin 2 draws the arc from the centre. Checked in Bitwig 6.1.7 on 2026-12-02.
    DOMAINS = {"SEMI": (6, 6, 2)}

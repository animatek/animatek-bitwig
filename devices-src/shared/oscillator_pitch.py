"""Bitwig parameter definitions for the pitch controls shared by our oscillators."""


class OscillatorPitch:
    """Ratio, signed semitone/Hz offsets, and right-channel detune inversion."""

    SEMITONES = ("dec", "Pitch Offset", "SEMI", "semi", 0.0, "Pitch offset in semitones", -24.0, 24.0)
    # Pitch ratio as Bitwig's own (the Grid's Ratio module): two whole numbers dragged on their own,
    # numerator 0-99 and denominator 1-99. The pitch is scaled by numerator / denominator; 0:x sets
    # it to zero, leaving the Hertz detune alone in control.
    # Whole-number parameters with a number field each, as Bitwig's own (tested by hand in Bitwig 6.1.7:
    # drag, scroll and triple-click typing; the field takes no attribute_id, as polarity's).
    RATIO_NUM = ("int", "Ratio Numerator", "RATIO_NUM", "ratio_num", 1,
                 "Pitch ratio numerator: the pitch is scaled by numerator / denominator (0: only the Hz detune)",
                 0, 99)
    RATIO_DEN = ("int", "Ratio Denominator", "RATIO_DEN", "ratio_den", 1,
                 "Pitch ratio denominator: the pitch is scaled by numerator / denominator", 1, 99)
    # Never change a parameter's type under the same identifier: Bitwig crashes opening a project saved
    # with the old type ("Invalid preset type found", 2026-12-02).
    DETUNE = ("dec", "Detune", "DETUNE_HZ", "detune_hz", 0.0,
              "Oscillator frequency offset in Hertz", -100.0, 100.0)
    STEREO_DETUNE = ("bool", "Stereo Detune", "STEREO_DETUNE", "stereo_detune", False,
                     "Invert the Hertz detune on the right channel")

    # Serialized Bitwig decimal-value unit ID and the editor's text suffix.
    # Bitwig unit codes: 2 dB, 4 Hz, 10 relative semitones.
    UNITS = {"SEMI": (10, "st"), "DETUNE_HZ": (4, "Hz"), "FREQUENCY": (10, "st")}
    # (domain, engine_domain, value_origin) of the decimal value type, as Bitwig's own pitch
    # parameters: domain 6 stores a pitch (with domain 0 the value is shown as a ratio: 0 st = -inf);
    # engine_domain 6 hands semitones to the Nitro (with 0 it gets the frequency ratio: +12 st = 2.0);
    # origin 2 draws the arc from the centre. Checked in Bitwig 6.1.7 on 2026-12-02.
    DOMAINS = {"SEMI": (6, 6, 2), "FREQUENCY": (6, 6, 0)}

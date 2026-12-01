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
    UNITS = {"SEMI": (5, "st"), "DETUNE_HZ": (4, "Hz")}

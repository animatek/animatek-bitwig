# Changelog

Dates refer to updates to the catalogue in this repository. Version numbers belong to individual devices, modules and themes.

Add user-visible changes under **Unreleased** as they land. When publishing an update, move its entries to a dated section and include the affected product and version. Keep any pending entries under **Unreleased**.

## Unreleased

### Added

- **ATEK303 SEQ 0.1.0** (in development, not yet in `devices/`) — A Note FX that generates acid lines in time with the transport, with the pattern generator of the ATEK303 SEQ VCV module: Seed, Density, Accent, Slide, Range, Root, Scale, Octave, Rate, Steps (up to 64) and Gate. Clicking the acid face picks a random Seed (1-9999), as GENERATE does on the VCV module, and the Seed field shows it. Accents go out as velocity 127 (80 otherwise) and slides as overlapping notes, which ATEK303 plays as accent and slide.

## 2026-12-21

### Fixed

- **Atek Resonator 0.4.2 / Atek Resonator FX 0.1.1** — A very high pitch (a high note with a large Ratio and Pitch Offset) read past the end of the pitch table; the pitch now stops at the table's top instead.
- **Atek Resonator FX 0.1.1** — With Stereo Detune on, Mix no longer leaves the resonance on the right channel at 0 %. The dry signal is now aligned with the processed one (both 24 samples late), so intermediate Mix settings no longer comb-filter.
- **ATEK303 0.6.1** — Two notes arriving at the same moment with no note held now trigger the envelope, instead of sliding silently to the second note.
- **ATEK303 Accent Env 0.5.2** — The envelope drawing no longer misreads the attack with many voices playing (ten voices at 500 ms drew a 0 ms attack and shrank Decay and Accent). To update an instance in a saved Grid patch, insert a fresh copy.
- **Atek Macro Synth 0.11.1** — Turning Stereo Detune on while a sound rings now copies the state of every engine to the right channel. Before, the modal, Bass Drum, Snare, Hi-Hat, chiptune and six-operator FM engines went silent on the right, and swarm, wavetable and speech sounded wrong there.

## 2026-12-08

### Added

- **Grid: Module Search 0.1.0** (mod) — First release, as `grid-module-search-0.1.0.zip` (Bitwig 6.1.7, Linux x64). A key over The Grid opens a small module browser in the style of Bitwig's: a search field, the Grid's categories on the left with how many modules match, the modules on the right. It opens empty; type or pick a category. Up/Down choose, Enter or a double-click inserts the module in the cell under the mouse. Undo is Bitwig's own. Bound only on the Grid editor; Enter as its key needs the Shortcuts: Share a Key mod.

## 2026-12-02

### Added

- **Atek Resonator FX 0.1.0** — Added the Rings-based audio effect. Audio excites its six models, while input onsets or incoming notes trigger the resonator. Includes Frequency, dry/wet Mix and separate ODD and EVEN FX chains.
- **Atek Resonator 0.3.0** — First public build of the note-triggered Rings instrument, with six models, one to four voices, ODD and EVEN FX chains, stereo width and stereo detune.
- **Atek Macro Synth 0.10.0** — First public build, with all 24 Plaits engines, a panel icon for each engine, an internal decay envelope, a low-pass gate, an AUX crossfade and stereo detune.

### Changed

- **ATEK303 Accent Env 0.5.1** — Updated the catalogue build. Bitwig's display name is now **Atek 303 Accent Env** and the panel has icons beside the audio jacks. To update an instance in a saved Grid patch, insert a fresh copy.
- **ATEK303 0.6.0, Atek Macro Synth 0.11.0 and Atek Resonator 0.4.0** — Replaced the pitch-ratio menu with independently adjustable numerator and denominator fields. Older projects reopen with the ratio set to `1:1`.
- **Atek Resonator 0.4.1** — Rebuilt the instrument alongside Resonator FX using the shared DSP source.

### Fixed

- **ATEK303 0.6.0 and Atek Macro Synth 0.11.0** — Fixed Pitch Offset displaying `-Inf` at zero semitones.

## 2026-12-01

### Added

- **ATEK303 0.5.1** — First public build of the monophonic acid synth, with velocity accents, slide on overlapping notes, a sub-oscillator, noise and Note FX and FX chains. The catalogue build was refreshed from the verified sources later that day.
- **ATEK303 Accent Env 0.5.0** — First public build of the Grid module, with adjustable attack and decay, a Gate pre-cord, Accent CV, a stereo VCA and a separate accent sweep.
- **Panel Modulation Colors 0.1.0** — Added the experimental Patchbay mod as source.

### Changed

- **Animatek theme** — Switched the Hitech meter to steel blue with a darker background.

## 2026-11-27

### Added

- **Animatek theme 0.1.0** — First public version of the Patchbay theme, with slate greys, blue accents, amber modulation and a cyan transport display.

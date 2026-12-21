# Animatek for Bitwig

Instruments, audio effects, Grid modules and a theme for Bitwig Studio by Animatek. The downloads are previews built with **Bitwig Studio 6.1.7 on Linux (x86-64)**, and the devices also load in **6.1.10**; they load through Patchbay. [Animatek](https://animatek.net) · [Bitwig Studio](https://www.bitwig.com) · [Patchbay](https://github.com/shaboogen-dev/Patchbay) · [Changelog](CHANGELOG.md)

## Downloads

| Download | Version | Type | What it does |
|---|---|---|---|
| [ATEK303](devices/ATEK303.bwdevice) | 0.6.1 | Instrument | Monophonic acid bass synth with a modelled diode-ladder filter. Notes at MIDI velocity 100 or above trigger accents. Overlapping notes slide. |
| [ATEK303 SEQ](devices/ATEK303%20SEQ.bwdevice) | 0.1.0 | Note FX | Acid line generator synced to the transport, with the pattern generator of the ATEK303 SEQ VCV module. Seed and character controls shape a pattern of up to 64 steps; the acid face picks a random Seed. Accents go out as velocity 127 and slides as overlapping notes, so ATEK303 plays them as the 303 does. |
| [Atek Macro Synth](devices/Atek%20Macro%20Synth.bwdevice) | 0.11.1 | Instrument | All 24 Plaits engines, including wavetable, speech, percussion and six-operator FM with three DX7 patch banks. Each engine has a panel icon. Includes an internal decay envelope, low-pass gate, AUX crossfade and stereo detune. |
| [Atek Resonator](devices/Atek%20Resonator.bwdevice) | 0.4.2 | Instrument | Note-triggered resonator based on Rings. It has six models, one to four voices, separate ODD and EVEN FX chains and a width control. |
| [Atek Resonator FX](devices/Atek%20Resonator%20FX.bwdevice) | 0.1.1 | Audio effect | Uses incoming audio to excite the same six models as the instrument. Includes the ODD and EVEN FX chains, width and a dry/wet mix. |
| [ATEK303 Accent Env (AD303)](devices/ATEK303%20Accent%20Env.bwmodule) | 0.5.2 | Grid module | 303-style attack/decay envelope with a Gate pre-cord, Accent CV, a stereo VCA and a separate accent sweep output. The display shows normal notes in green and accented notes in white. |
| [Animatek](themes/animatek) | 0.1.0 | Theme | Slate greys, Animatek blue, amber modulation and automation, a cyan transport display and a steel-blue Hitech meter. |

## Install with Patchbay Launcher

1. Close Bitwig and the Patchbay window. In **Sources → Active** in [Patchbay Launcher](https://github.com/arius77R/patchbay-launcher), add `animatek/animatek-bitwig`. Choose **Devices** with folder `devices`, or **Themes** with folder `themes`. Add one entry for each if you want both.
2. In **Devices**, refresh the list, tick the downloads you want and click **Download ticked**. Devices and Grid modules require Patchbay's **Framework: Nitro Devices**.
3. For the theme, open **Themes**, install **Animatek** and click **Use this theme**. The launcher enables **Framework: Themes** when you select it.
4. Click **Start Patchbay**, then **Load** in Patchbay. Instruments and effects appear in Bitwig's device browser. Accent Env appears under **Envelope** in The Grid's module browser.

### Install by hand

- **Devices and Grid modules.** Download the files from the table using GitHub's raw download button. Register their folder in Patchbay under **Tools → Device Folders**, enable **Framework: Nitro Devices** and start Bitwig from Patchbay.
- **Theme.** Copy the [`themes/animatek`](themes/animatek) folder into the `components/` folder of your Patchbay installation. Select **Animatek** under **Framework: Themes** and start Bitwig from Patchbay.

### Update Accent Env in an existing project

The Grid stores a copy of the module in each project. To update an existing patch, note the module's settings and connections, remove it, then insert a fresh copy and restore them.

## Device controls

- **Pitch.** The instruments and Resonator FX share independently adjustable numerator and denominator fields for **Ratio**, **Pitch Offset** in semitones, **Detune** in Hz and **Stereo Detune**. With a zero numerator, only the Hz detune contributes to the pitch. Projects saved with the previous ratio selector open with **Ratio** set to `1:1`.
- **Resonator models.** Both versions offer modal resonator, sympathetic strings, inharmonic string, FM voice, chords (quantized sympathetic strings) and string with reverb. **Width** blends from the ODD/EVEN stereo split to mono.
- **Resonator FX strum.** Choose **Input** to trigger the resonator from audio onsets and set its pitch with **Frequency**. Choose **Notes** after an instrument to trigger the resonator and set its pitch from incoming notes. Use **Mix** to blend the effect with the input.

## Experimental mods

[Grid: Module Search](mods/grid-module-search) opens a search popup over The Grid: type, pick a module and it lands in the cell under the mouse. Download `grid-module-search-0.1.0.zip` from [Releases](https://github.com/animatek/animatek-bitwig/releases) and add it in Patchbay with **Mods → Add Mod…** (Bitwig 6.1.7, Linux). It needs **Framework: Actions and Menus** 0.8.0-dev.1 or later. To build from source, run `python3 mods/grid-module-search/build.py`.

[Panel Modulation Colors](mods/panel-modulation-colors) applies the color selected in the panel editor to a tagged modulation arrow. It is available as source. Its [build script](mods/panel-modulation-colors/build.sh) uses Bitwig Studio 6.1.7 and the Patchbay modkit.

## Build from source

Set up the Nitro toolchain described in [CLAUDE.md](CLAUDE.md) first. Run these commands from the repository root with the toolchain's Python.

| Device | Build command |
|---|---|
| ATEK303 | `python devices-src/atek303/build.py` |
| ATEK303 SEQ | `python devices-src/atek303-seq/build.py` |
| Atek Macro Synth | `python devices-src/atek-macro/build.py` |
| Atek Resonator | `python devices-src/atek-resonator/build.py` |
| Atek Resonator FX | `python devices-src/atek-resonator-fx/build.py` |
| ATEK303 Accent Env | `python devices-src/atek303-accent-env/build.py` |

The commands place test builds in `build/devices/`. For a `.bwdevice` build, pass `--no-install` to skip copying the result there. Its build output remains in the device's `build/linux-6.1.7/` folder. For Accent Env, use `--output` to choose another path or `--lab` to build a separate copy with its own UUID.

- **Device panels.** Run `tools/panel-editor.sh devices-src/<device-folder>` to edit the device's `layout.json`.
- **Nitro.** Run `tools/nitro-check.sh <file.nitro>` for Bitwig's semantic check without opening the app. The Resonator and Resonator FX share their DSP source and [Rings comparison tools](devices-src/atek-resonator/test).
- **Theme.** Edit [`themes/animatek/generar.py`](themes/animatek/generar.py) and run it with Python to regenerate `animatek.bte`. Use `themes/animatek/instalar.sh` to regenerate the file and install it into the active Patchbay setup.

Copy verified device builds into [`devices/`](devices) for distribution. Record user-visible changes under **Unreleased** in the [changelog](CHANGELOG.md).

## License

This project is released under the [MIT license](LICENSE). Atek Macro Synth ports Plaits and the Resonator devices port Rings, both by Emilie Gillet of Mutable Instruments. See the [Plaits license](devices-src/atek-macro/LICENSE-Plaits.txt) and the [Rings license](devices-src/atek-resonator/LICENSE-Rings.txt).

This is an independent project. Bitwig and Bitwig Studio are trademarks of Bitwig GmbH.

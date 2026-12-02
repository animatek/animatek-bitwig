# Animatek for Bitwig

Themes, devices and mods for [Bitwig Studio](https://www.bitwig.com) by [Animatek](https://animatek.net), made for [Patchbay](https://github.com/shaboogen-dev/Patchbay), the mod loader, and installable with [Patchbay Launcher](https://github.com/arius77R/patchbay-launcher).

> Unofficial. Not made by or affiliated with Bitwig GmbH, the authors of Patchbay or Patchbay Launcher. Bitwig and Bitwig Studio are trademarks of Bitwig GmbH.

## Themes

| Theme | What it looks like |
|---|---|
| [`animatek`](themes/animatek) | Slate greys, Animatek blue `#2C7FFF` as the accent, amber `#FD9A00` for modulation and automation, cyan `#22D3EE` on the transport display. The palette of animatek.net and of the Animatek VCV Rack modules. |

Themes need Patchbay's **Framework: Themes**. Tested on Bitwig Studio 6.1.7 (Linux).

### Install with Patchbay Launcher

In **Sources**, add this repository (`animatek/animatek-bitwig`) as a **Themes** source with the folder `themes`. The themes then appear under **Themes**: install one, choose **Use this theme** with Patchbay closed and start Bitwig from Patchbay.

### Install by hand

Copy the theme's folder (for example `themes/animatek`) into the `components/` folder of your Patchbay install, select it under **Framework: Themes** in Patchbay and start Bitwig from Patchbay.

## Devices

| Device | Type | What it does |
|---|---|---|
| [ATEK303](devices/ATEK303.bwdevice) | Instrument | Monophonic acid bass synth with velocity accents and slide on overlapping notes. |
| [ATEK303 Accent Env](devices/ATEK303%20Accent%20Env.bwmodule) (AD303) | Grid module | The ATEK303 filter envelope for The Grid: attack, decay and a 303 accent whose sweep adds on top of the envelope, as in Open303. Gate pre-cord like Bitwig's own envelopes, Accent CV input, a stereo VCA, a separate accent sweep output and a modulation arrow. The display draws a normal note in green and an accented one in white, with a dot that follows the note playing. |

| [Atek Macro Synth](devices/Atek%20Macro%20Synth.bwdevice) | Instrument | Macro oscillator after Mutable Instruments' Plaits, with all 24 of its engines: virtual analog (with and without filter), waveshaping, FM, phase distortion, six-operator FM (three banks of DX7 patches), wave terrain, string machine, chiptune, additive, grain, wavetable, chords, speech, swarm, noise, particle, string, modal, bass drum, snare and hi-hat. Internal decay envelope with attenuverters on pitch, timbre and morph, the low-pass gate, an AUX crossfade and stereo detune. Each engine has its own icon on the panel. |
| [Atek Resonator](devices/Atek%20Resonator.bwdevice) | Instrument | Resonator after Mutable Instruments' Rings, struck by its internal exciter on each note: modal resonator, sympathetic strings, inharmonic string, FM voice, chords (quantized sympathetic strings) and string with reverb, with 1 to 4 voices. Its two outputs, ODD and EVEN, each have their own effect chain, as the bands of Multiband FX; Width goes from Rings' left/right split to mono. The pitch row of Atek Macro Synth, with stereo detune as a second resonator for the right side. |
| [Atek Resonator FX](devices/Atek%20Resonator%20FX.bwdevice) | Audio effect | Atek Resonator as an effect, as Rings with its IN patched: the incoming audio excites the six models. With Strum on **Input** the onsets of the audio strum it and **Frequency** sets the pitch (an audio track); with Strum on **Notes** each note strums and sets the pitch (after an instrument). Dry/wet **Mix**, and the same voices, ODD and EVEN chains, width and pitch row as the instrument. |

ATEK303, Atek Macro Synth, Atek Resonator and Atek Resonator FX share a pitch row: **Ratio** as two numbers, numerator and denominator, each dragged on its own as in Bitwig's own devices (the pitch is scaled by their ratio; `0:x` leaves only the Hz detune), **Pitch Offset** in semitones, **Detune** in Hz and **Stereo Detune**. Projects saved with an earlier version open with the ratio back at 1:1.

All are previews built for Bitwig Studio 6.1.7 on Linux. They require Patchbay's **Framework: Nitro Devices**.

### Install with Patchbay Launcher

1. In **Sources → Active**, add `animatek/animatek-bitwig` as a **Devices** source with the folder `devices`. If you already added the repository for the theme, add a second entry for Devices.
2. With Bitwig closed, open **Devices**, refresh the list, tick **ATEK303**, **Atek Macro Synth**, **Atek Resonator**, **Atek Resonator FX** and/or **ATEK303 Accent Env**, and click **Download ticked**.
3. Start Bitwig 6.1.7 from Patchbay. Search for **ATEK303**, **Atek Macro Synth**, **Atek Resonator** or **Atek Resonator FX** in Bitwig's device browser; **ATEK303 Accent Env** is in The Grid's module browser, under Envelope.

### Install by hand

Download [ATEK303.bwdevice](https://raw.githubusercontent.com/animatek/animatek-bitwig/main/devices/ATEK303.bwdevice), [Atek Macro Synth.bwdevice](https://raw.githubusercontent.com/animatek/animatek-bitwig/main/devices/Atek%20Macro%20Synth.bwdevice), [Atek Resonator.bwdevice](https://raw.githubusercontent.com/animatek/animatek-bitwig/main/devices/Atek%20Resonator.bwdevice), [Atek Resonator FX.bwdevice](https://raw.githubusercontent.com/animatek/animatek-bitwig/main/devices/Atek%20Resonator%20FX.bwdevice) or [ATEK303 Accent Env.bwmodule](https://raw.githubusercontent.com/animatek/animatek-bitwig/main/devices/ATEK303%20Accent%20Env.bwmodule) into a folder listed in Patchbay's **Tools → Device Folders**. Start Bitwig from Patchbay.

### Updating a Grid module

The Grid copies a module into your project when you insert it. After updating ATEK303 Accent Env, delete it from your Grid patch and insert it again to get the new version.

## Mods

| Mod | State | What it does |
|---|---|---|
| [`panel-modulation-colors`](mods/panel-modulation-colors) | Source only, experimental | Applies the colour chosen in our panel editor to a tagged native modulation arrow. Not packaged yet; build it with its `build.sh` against Bitwig 6.1.7 and Patchbay's modkit. |

## For contributors

Each theme's `.bte` is generated: edit its `generar.py` and run `./instalar.sh`, which writes the `.bte` and copies the theme into the active Patchbay of Patchbay Launcher. Nothing from Bitwig (its jar, decompiled code or Patchbay's maps) goes into this repository.

To rebuild ATEK303, use the toolchain described in [CLAUDE.md](CLAUDE.md) and run `python devices-src/atek303/build.py --no-install`. The output is `devices-src/atek303/build/linux-6.1.7/ATEK303.bwdevice`. Copy the verified build into `devices/` when updating the Launcher catalogue.

To rebuild ATEK303 Accent Env, run `python devices-src/atek303-accent-env/build.py`; the output is `build/devices/ATEK303 Accent Env.bwmodule`. `--lab` builds a copy with its own UUID for trying new parts without touching existing projects. Its panel can be edited with `tools/panel-editor.sh devices-src/atek303-accent-env`.

To rebuild Atek Macro Synth, run `python devices-src/atek-macro/build.py`; the output is `build/devices/Atek Macro Synth.bwdevice`. Its lookup tables, DX7 patches and speech word banks are written into the Nitro source by `devices-src/atek-macro/gen_tables.py` from a local clone of [pichenettes/eurorack](https://github.com/pichenettes/eurorack). `tools/nitro-check.sh <file.nitro>` runs Bitwig's semantic check without opening Bitwig.

To rebuild Atek Resonator, run `python devices-src/atek-resonator/build.py`; the output is `build/devices/Atek Resonator.bwdevice`. It compiles two Nitro sources, the resonator and the mixer that sums the ODD and EVEN chains. `devices-src/atek-resonator/test/` holds how it was checked: `build_ref.sh` builds the real Rings code from a local clone of pichenettes/eurorack, `rings_port.py` is the same DSP in Python, and `nitro_run.cc` runs the device's own Nitro outside Bitwig once `tools/nitro2cpp.py` has translated it to C++. `tools/restart-bitwig.sh` quits Bitwig (Ctrl+Q) and starts it again through Patchbay, to load rebuilt devices.

To rebuild Atek Resonator FX, run `python devices-src/atek-resonator-fx/build.py`. It compiles the instrument's Nitro with `fx_device = true` and keeps the blocks marked `FX ONLY`, which the instrument's build leaves out. Its tests are the instrument's, with `RINGS_INPUT` (audio into IN), `RINGS_MODE` and `RINGS_TRANSPOSE`; `test/make_input.py` writes the test signal.

## License

[MIT](LICENSE)

Atek Macro Synth is a port of Plaits by Emilie Gillet (Mutable Instruments), used under the MIT license; see [devices-src/atek-macro/LICENSE-Plaits.txt](devices-src/atek-macro/LICENSE-Plaits.txt). It is not affiliated with or endorsed by Mutable Instruments. Its icons are our own drawings.

Atek Resonator and Atek Resonator FX are a port of Rings by Emilie Gillet (Mutable Instruments), used under the MIT license; see [devices-src/atek-resonator/LICENSE-Rings.txt](devices-src/atek-resonator/LICENSE-Rings.txt). It is not affiliated with or endorsed by Mutable Instruments.

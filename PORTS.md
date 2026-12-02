# Candidatos a portar a Bitwig (Mutable Instruments)

Lista de trabajo, 2026-12-01. Todo sale de https://github.com/pichenettes/eurorack (clon en
`terceros/eurorack`, fuera de Git). Licencia del codigo: **MIT** salvo donde se dice. Los graficos
de los paneles **no** se pueden usar (en VCV van "con permiso" de Emilie Gillet): iconos propios.
El nombre del modulo original tampoco va en el device; se cita a Emilie y la licencia MIT.

Metodo, el de Atek Macro Synth: port a Nitro, comparacion contra el C++ real compilado en local y
prueba en Bitwig por el Agent Bridge (render + espectro + CPU).

| Modulo | Que es | Forma en Bitwig | Dificultad | Notas |
|---|---|---|---|---|
| **Plaits** | Oscilador macro | Instrumento (**Atek Macro Synth**) | — | Hecho: los 24 motores (0.10.0, publicado el 02/12). |
| **Rings** | Resonador (modal, cuerda simpatica, FM) | Instrumento (**Atek Resonator**) y luego efecto | Media | Instrumento 0.4.0 publicado el 02/12 (`devices-src/atek-resonator`): 6 modelos, polifonia 1-4, excitador interno, cadenas Odd/Even, Width y la fila de tono de Macro Synth. Efecto **Atek Resonator FX** 0.1.0 hecho el 02/12 (`devices-src/atek-resonator-fx`, sin publicar): IN conectado, golpea el detector de ataques o las notas, Frequency y Mix. El modal y la cuerda de Plaits no servian tal cual (Rings tiene 64 modos y otra cuerda): port propio. Falta el easter egg (String Synth). |
| **Clouds** | Granular de textura (+ pitch shifter, looping delay, espectral) | Efecto de audio | Media-alta | Necesita un buffer de ~1-2 s: probar antes cuanto aguanta un array de Nitro (16 K ya va). |
| **Beads** | Sucesor de Clouds (granular + delay + reverb) | Efecto de audio | Alta | Mas codigo y calidad de buffer variable; despues de Clouds. |
| **Elements** | Voz modal completa (arco, soplido, golpe + resonador + reverb) | Instrumento | Media-alta | Reutiliza el resonador. |
| **Warps** | Meta-modulador (ring, vocoder, crossfold...) de dos senales | Efecto con sidechain | Media | Necesita la segunda entrada de audio (sidechain del device). |
| **Marbles** | Generador aleatorio de notas, ritmos y voltajes | Note FX (notas) + modulador | Media | Para sacar notas hay que probar si Nitro puede **emitir** NoteEvent: prueba en el Lab primero. |
| **Tides 2** | Generador de funciones / LFO / oscilador | Modulador (y oscilador) | Media | Formas propias que Bitwig no tiene. |
| **Stages** | Generador de segmentos (envolventes, LFO, secuencias) | Modulador | Media | |
| **Yarns** | Interfaz MIDI: arpegiador, secuenciador, Turing machine... | Note FX | Media | Tambien depende de poder emitir notas. Bitwig ya tiene arpegiador: valor en sus modos raros. |
| **Grids** | Generador de patrones de bateria (mapa) | Note FX | Media | **GPL** (firmware AVR) y tablas de patrones: device aparte con GPL. Muy util en directo. |
| **Braids** | Oscilador macro antiguo (40+ modelos) | Instrumento | Alta | Solapa con Plaits; tablas grandes. Baja prioridad. |
| **Peaks** | Percusiones, envolventes, LFO | Instrumento / modulador | Baja | Simple; poco valor frente a Plaits. |
| **Frames** | Keyframer | Modulador | Media | |
| **Streams** | Dinamica / VCA / LPG | Efecto | Baja-media | |
| **Branches** | Puerta de Bernoulli | Note FX | Baja | **GPL**; Bitwig ya tiene probabilidad por nota. |

## Ideas aparcadas

- **Wavetables propias en Atek Macro Synth** con el sistema de Bitwig: el documento tiene
  `engine_wavetable_manager`, `wavetable_reference`, `sample_resource_component` y los atomos
  `Buffer Reader` / `Buffer Writer`. Si un Nitro puede leer ese recurso, un modo de wavetable de
  usuario con el selector de archivos de Bitwig (Plaits 1.2 tambien carga ondas propias). Probar en
  el Lab: un campo mal puesto tumba Bitwig al arrancar. El motor wavetable de Plaits se porta tal cual
  (sus bancos y su interpolacion son su sonido).
- **Exportar los bancos de Plaits como `.wt` de Bitwig**, para Polymer y el Grid (datos MIT).

## Prioridad propuesta

1. Terminar Atek Macro Synth (motores restantes, iconos propios por motor, polifonia).
2. **Rings** (aprovecha lo hecho) y **Clouds** (el mas pedido; antes, la prueba del buffer).
3. **Marbles** y **Grids**, si la prueba de emitir notas desde Nitro sale bien.
4. **Warps**, **Elements**, **Tides 2**, **Stages**.

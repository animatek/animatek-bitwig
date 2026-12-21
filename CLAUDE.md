# Bitwig-Mods

Mods y devices propios para **Bitwig Studio** sobre **Patchbay** (BML), el cargador de mods
de shaboogen-dev: cambia el codigo de Bitwig en memoria al arrancar, sin tocar sus archivos.
Empezado el 2026-11-27. Todo es beta: Patchbay no ha llegado a la 1.0.

**Repo publico: `animatek/animatek-bitwig`** (MIT), para que Patchbay Launcher lo lea como
fuente sin login: los temas con la carpeta `themes`, los devices con `devices`. Todo lo que
se publica va en ingles (README, nombres de carpeta); este CLAUDE.md sigue en español.

## Changelogs

Apunta los cambios visibles para el usuario en `Unreleased` de [CHANGELOG.md](CHANGELOG.md).
Al publicar, mueve las entradas correspondientes a la fecha de publicación con el producto y la versión.

Al terminar algo relevante: `cambios apuntar "Bitwig-Mods" "<que cambio, verificacion, commit>" -a <agente>`.
Nunca editar `/mnt/SPEED/CODE/CHANGELOG.md` a mano.

## Version de Bitwig: Patchbay corre la 6.1.10 (desde el 2026-12-21)

Hasta el 2026-12-21 Patchbay solo tenia mapas hasta la 6.1.7, y se usaba una 6.1.7 aparte. La
release `maps` de shaboogen-dev/Patchbay (2026-12-07, mapper 2.0.0-dev.15) trae `linux-6.1.10`, cuyo
sha256 coincide con el `bitwig.jar` de `~/Bitwig-Studio-6.1.10`, la de diario de Javier.

- `~/.config/bml/bml.properties` — `bitwig.executable` apunta a
  `~/Bitwig-Studio-6.1.10/opt/bitwig-studio/bitwig-studio` (la de antes, en `bml.properties.6.1.7.bak`).
  El launcher tambien saca de ahi su Java (el de Bitwig).
- El mapa `linux-6.1.10-map1` esta en `maps/` de la instalacion de Patchbay. Trae tablas
  `windows-6.1.x__linux-6.1.10` y `linux-6.1.7__linux-6.1.10`: Patchbay traduce solo los mods hechos
  para Windows o para la 6.1.7. Comprobado offline (`loader/prepare-mod.sh`, 2026-12-21): los 13 mods
  activos dan `PREPARE_OK` en la 6.1.10.
- **Agent Bridge:** ya no hace falta `tools/agent_bridge_linux.py`; va la release de Windows de polarity
  (0.1.0-dev.74) tal cual. La version Linux 6.1.7 anterior esta en `build/agent-bridge-linux/installed-linux-6.1.7`.
- **La 6.1.7 se queda instalada** para las herramientas: `nitro-check.sh`, los `build.py` de los devices
  y los de los mods compilan contra su `bitwig.jar`. Los `.bwdevice` hechos asi cargan en la 6.1.10
  (polarity publica para la 6.1.10 los mismos de la 6.1.7) y los mods los traduce Patchbay.
- Con mods solo se arranca **desde Patchbay**. Arrancado normal, Bitwig va sin mods.
- Para volver a la 6.1.7: restaurar `bml.properties.6.1.7.bak`.

## Carpetas

| Carpeta | Que es | En Git |
| --- | --- | --- |
| `apps/` | `Patchbay-Launcher/` (0.9.20 desde el 2026-12-21; la 0.9.7 al lado, en `Patchbay-Launcher-0.9.7/`) y `BML-<ver>-linux/` (Patchbay a pelo). Bajados de sus releases. | no |
| `terceros/` | Clones de referencia: `Patchbay` (loader, modkit, guia en `docs/sdk/`), `Mods`, `patchbay-launcher`, `polarity/bitwig-mods` y `polarity/bitwig-devices`. | no |
| `mods/` | Nuestros mods (cuando los haya). | si |
| `themes/animatek/` | Tema **Animatek** (paleta de la web y de VCV). Se retoca en `generar.py` y `./instalar.sh` lo genera y lo copia a `components/animatek` de la Patchbay activa; luego reiniciar Bitwig desde Patchbay. | si |
| `devices/` | Nuestros `.bwdevice` / `.bwmodulator` / `.bwmodule`. | si |

## Arrancar

Desde el menú de aplicaciones: **Patchbay Launcher** (Multimedia), con `~/.local/share/applications/patchbay-launcher.desktop`.
Si `apps/` cambia de sitio, hay que actualizar esa entrada.

```bash
/mnt/SPEED/CODE/Bitwig-Mods/apps/Patchbay-Launcher/patchbay-launcher   # el launcher (log en ~/.local/share/PatchbayLauncher/logs)
sh /mnt/SPEED/CODE/Bitwig-Mods/apps/BML-0.36.0-dev.17-linux/bml-ui.sh   # Patchbay sin launcher
```

## Escribir mods

Guia: `terceros/Patchbay/docs/sdk/README.md`. Para compilar, las herramientas esperan un
workspace con `BML/`, `Mods/`, `bitwig/jars/<ver>/` y `maps/<build>/` (el zip
`BML-<ver>-workspace-maps.zip` de la release). Necesita JDK 25 con `--release 21` y Python 3.
Para que el launcher encuentre un mod publicado: `<mod-id>-<ver>.zip` en la release,
`<mod-id>/mod.json` en el repo y nombre con categoria (`terceros/patchbay-launcher/docs/PUBLISHING.md`).

## Devices nativos (Nitro)

Se hacen con el blueprint de polarity (`terceros/bitwig-devices-blueprint`): Nitro para el DSP,
SkSL para el panel y el compilador del propio `bitwig.jar` de la 6.1.7. Montado y probado el
2026-11-27 con su ejemplo (Blueprint Gain: preflight PASS y Bitwig lo registra).

- Herramientas: Python 3.12 en `.venv` del blueprint (con `uv`), Rust en `~/.cargo` (rustup, sin
  tocar el PATH: anteponer `$HOME/.cargo/bin`) y `tools/javac25` como `--javac`.
- `build-local-host-tools.py` lo bloqueo una vez el clasificador de Claude Code; Javier autorizo
  lanzarlo.
- Lo construido para probar va a `build/devices/` (fuera de Git), que es la carpeta registrada en
  Patchbay: `~/.config/bml/mods/custom-device-registrar/config.json`. Bitwig se reinicia desde
  Patchbay para que lo vea.
- **ATEK303** (`devices-src/atek303/`): instrumento de eventos (el `note_in` NoteEvent va directo
  al Nitro, como en la 6.1.7 hacen los instrumentos de polarity; nada de nucleos opacos). `build.py`
  compila y copia a `build/devices/`. **v0 probado en Bitwig el 2026-11-27**: le llegan notas y el
  volumen va. Sintaxis de eventos: `event_inport NoteEvent note_in { if (note_in.type == note_in.NOTE_ON) ... note_in.key }`.
- **Comprobar sin abrir Bitwig:** `tools/nitro-check.sh <fuente.nitro>` corre el analisis
  semantico de Bitwig (da OK o el error exacto, y sale con 1 si falla). Pasarlo siempre antes de probar en vivo.
- **Trampas de Nitro 6.1.7** (aprendidas a mano): no hay `tan`, `tanh`, `mix` ni `clamp`
  (compilan pero fallan); una constante que Nitro calcula solo (`log(2.0)`, `1.0 - exp(-3.0)`)
  sale `f32` y choca con `f64`: escribirla ya calculada; salida estereo con `out = s;` (no
  `<s, s>`); la velocidad de la nota es `note_in.v` (0-1); campos de `NoteEvent`: `type`,
  `channel`, `key`, `v`; constantes `NOTE_ON`, `NOTE_OFF`, `NOTE_CHOKE`. `f64` y arrays van bien.
  Mas trampas (ATEK Macro-Synth, 2026-12-01): `range` es palabra reservada; no hay literales de
  array (`{1.0, 2.0}`), las tablas se rellenan en `init` (miles de asignaciones compilan bien); un
  **array grande de structs** (`Grain[16]`, 16 campos) pasa el analisis pero en Bitwig da basura
  (ruido): estados de muchas instancias en arrays planos, un `f64[N]` por campo. Los arrays de
  structs se inicializan copiando una instancia limpia (los elementos no toman los valores por
  defecto del struct). Un instrumento que nunca ha recibido una nota duerme: para renderizar una
  prueba por el Agent Bridge hace falta un clip con nota. **Sin sobrecarga de funciones**: dos
  metodos con el mismo nombre pasan el analisis pero Bitwig no compila el device y se queda mudo
  (la exportacion offline se cuelga); `nitro-check.sh` ya lo detecta. Los errores de compilacion
  de Nitro salen en `~/.BitwigStudio/log/engine.log`, no en `BitwigStudio.log`.
- **Agent Bridge (Polarity) en Linux:** su release es solo de Windows; `python tools/agent_bridge_linux.py`
  lo recompilaba para la 6.1.7 de Linux; desde el 2026-12-21, con Patchbay en la 6.1.10, va la release de
  Windows tal cual (ver arriba). MCP de usuario `bitwig-agent-bridge`, endpoint en `~/.config/bml/mods/agent-bridge/endpoint.json`.
  Sirve para probar devices sin tocar Bitwig: parametros, pistas, clips, render offline y transporte.
  **No cerrar Bitwig con `kill`/SIGTERM para recargar devices:** lo toma como un cuelgue y al arrancar
  abre «Recuperar proyectos» y reabre cada proyecto en otra pestaña (2026-12-02: siete «New 1»).
  **Para reiniciar: `tools/restart-bitwig.sh`** (guardar antes los proyectos abiertos): sale con
  Ctrl+Q, relanza por Patchbay con el entorno del Bitwig que corre (o el de un fichero, si esta
  cerrado) y espera al bridge. Solo toca el Bitwig de `bml.properties` (lo elige por su ejecutable y su
  PID), aunque haya otro abierto a la vez. Probado el 2026-12-02: arranca
  limpio con un «New 1» y sin pestañas de recuperacion. Javier autorizo usarlo ese dia.
- **Panel y cadenas (probado en Bitwig, 2026-11-27):** secciones = `grid_panel_item` anidado con
  `border_style 1` y coordenadas relativas; `brightness 3` sale negro, `0` da fondo de device.
  Cadena anidada = `nested_device_chain_slot` (587) con entradas [audio, notas]; su salida 0 es
  audio y la **1 son las notas** (leer notas de la 0 **cuelga Bitwig**). Se ve en el panel con
  `component_display_panel_item` (1704). Campo numerico = `number_field_panel_item` (1713).
  `pie_color` de los mandos parece un arcoiris: 1 naranja, 2 amarillo, 4 azul, 5 morado (0 y 3
  por confirmar). Dibujos: SkSL en un componente 5512 alimentado por una salida `f32<4>` del Nitro;
  Bitwig declara `iResolution` (para compilar en local hay que anteponerlo).
- **Iconos:** `image_panel_item` (1719) busca el icono **solo por nombre de archivo**: `adsr.svg`
  o `adsr` se dibujan; `device/adsr.svg`, rutas y ruta absoluta no, y no da error (Lab 3).
  `document.py` quita la carpeta. El color (paleta) funciona; `svg_data` (SVG dentro del device)
  tambien se dibuja pero sin color. Opacidad y escala valen 1 por defecto. Iconos en botones: en prueba. Utiles:
  `device/adsr` (mini envolvente de Polymer), `device/keytrack`, `device/phase`, `device/power_on`.
- Primer objetivo: ATEK303 como instrumento nativo. La secuencia vive en el clip: velocidad >= 100
  es accent y notas solapadas son slide (asi lo decide Open303, `rosic_Open303.cpp:193-195`).
- **Probar el Nitro sin Bitwig:** `tools/nitro2cpp.py <fuente.nitro> <salida.h>` traduce el
  componente a C++ (miembros, metodos, `init`, `process`, notas y casts `(x).f64`) para correrlo con un
  driver como `devices-src/atek-resonator/test/nitro_run.cc`. Asi se compara el codigo del device con el
  port de Python en todas las combinaciones antes de reiniciar Bitwig (2026-12-02, Atek Resonator).
  Es una ayuda: el `f32` sale como `float` de C++.
- **Unidades de los parametros** (`unit#296`): 2 dB, 4 Hz, 10 semitonos relativos. Para un tono hay
  que poner tambien el dominio (comprobado en Bitwig el 2026-12-02): con `domain#294` 0 el valor se
  pinta como razon (0 st sale `-Inf st`); con domain 6 se pinta bien, y `engine_domain#295` decide que
  recibe el Nitro: 0 le da la razon de frecuencia (+12 st llega como 2.0), 6 le da semitonos.
  `shared/oscillator_pitch.py` (DOMAINS) usa (6, 6, 2), comprobado con renders (0, +-12 y +7 st
  dentro de 0,1 st); ATEK303 y Macro Synth lo heredan en su proximo build.
- **Parametros enteros** (Ratio num:den, 2026-12-02): `integer_atom` en `atek303/document.py`, campo
  por campo como el Step Sequencer de polarity, y `number_field` **sin** `attribute_id` (como polarity;
  Javier lo arrastro bien a mano). En el Nitro, `value_inport i32`. Ojo al probarlo: un arrastre
  sintetico con xdotool no lo mueve (en los campos decimales si), el triple clic + teclear si; el
  bridge no lista los parametros enteros (`device_parameters`) ni los puede fijar. Un `decimal_atom`
  se ve siempre con 2 decimales (`#297` no son los decimales).
- **Nunca cambiar el tipo de un parametro con el mismo identificador** (entero -> decimal): Bitwig se
  cae al abrir un proyecto guardado con el tipo anterior («Invalid preset type found» y fatal,
  2026-12-02). Un identificador que desaparece (el RATIO de desplegable) no da problemas: el proyecto
  abre y el parametro nuevo toma su valor por defecto.
- **El bridge recibe valores normalizados 0-1** en `device_parameter_set` (kind double), salvo que se
  pase `unit`; mirar `native_min`/`native_max` en `device_parameters`.
- **No anadir puertos a un Nitro que ya funciona si el device no los conecta** (2026-12-02): con
  entradas sin conectar Atek Resonator se quedo mudo, y conectandolas a otros parametros el motor de
  audio se cayo al exportar (y con el, Bitwig). Para compartir codigo entre instrumento y efecto, los
  bloques `// FX ONLY BEGIN` ... `// FX ONLY END` del Nitro los quita el `build.py` del instrumento, que
  queda con sus puertos de siempre.
- **Efecto de audio** (Atek Resonator FX): `device_type#391` 0, `suggest_for_audio_input`, y en los
  metadatos `device_type` «audio_to_audio» y `has_audio_input`, como el OTT de polarity. El audio entra
  por el proxy de entrada (`audio_inport in;` estereo en el Nitro). Tambien recibe notas en una pista de
  instrumento.
- **`project_new` no siempre conecta el motor de audio** a la pestana nueva (una exportacion espera para
  siempre): `project_select_tab` con `activate_engine`.
- **La captura de la ventana de Bitwig** (`import -window`) falla si otra ventana la tapa: Javier puede
  estar usando el ordenador; no subir Bitwig por encima.
- **Varias cadenas en paralelo** (como Multiband FX): cada `nested_device_chain_slot` recibe su audio
  en la entrada 0 y las notas en la 1, y un segundo `nitro_atom` suma sus salidas (asi lo hace
  Multiband FX-4 de polarity, `terceros/bitwig-devices/Bitwig-6.1.7`). Los puertos estereo se declaran
  `audio_inport odd;`. `build.py` de atek-resonator compila varios `.nitro` (lista en
  `sources.nitro`). Probado el 2026-12-02 con las cadenas Odd y Even de Atek Resonator.
- **ATEK303 SEQ** (`devices-src/atek303-seq/`, publicado el 2026-12-21): Note FX con el generador del
  SEQ de VCV (`UZZ-VCV-RACK/src/AcidPattern.hpp`, mismo autor). `test/run.sh` lo compara patron a patron
  con ese C++ (necesita el repo de VCV al lado). La carita escribe la Seed (decimal ajustable, unico tipo
  que un Nitro puede escribir) y la Seed se pinta entera con SkSL encima del campo. Los dibujos que
  funcionan estan escritos como `atek303/osc_display.sksl`, con `curveColor` en la primera linea.
- **Un device tambien se copia dentro del proyecto** (2026-12-21, ATEK303 SEQ): al abrir un proyecto
  guardado sale la copia vieja, no el `.bwdevice` recien construido. Para ver un cambio hay que
  **borrar el device y volver a meterlo** (o probar en un proyecto nuevo). Antes de dar por malo un
  cambio, confirmar que lo que se ve es la version nueva. El SEQ lleva `revision` en
  `bitwig-project.json` (sube en cada cambio) para `device_revision` y `revision_no`; si Bitwig
  avisa solo de la version nueva con eso, esta por ver.
- **Al probar en un proyecto de prueba, Javier puede estar tocandolo:** un cambio suyo (Voices a 4)
  parecio un fallo del device. Releer los parametros con `device_parameters` antes de cada render.
- **Atek Resonator** (`devices-src/atek-resonator/`): Rings como instrumento. `test/` tiene la
  referencia en C++ (`build_ref.sh`, compila el Rings real de `terceros/`), el port en Python
  (`rings_port.py`), las comparaciones (`compare.py`, `compare_bitwig.py`, que lee WAV float y mide
  tambien el espectro, para lo que depende de fases libres o del aleatorio) y `nitro_run.cc`.
  Con `RINGS_INPUT` (audio en IN), `RINGS_MODE` (notes/onset) y `RINGS_TRANSPOSE` las tres herramientas
  prueban el modo efecto; `make_input.py` hace la senal de prueba. **Atek Resonator FX**
  (`devices-src/atek-resonator-fx/`) compila el mismo Nitro con `fx_device = true` y el documento del
  instrumento con `fx=True`.

## Mods propios (Java, modkit)

`mods/<id>/build.py` (o `build.sh`) compila contra el compile jar de la 6.1.7, pasa `bml-modkit finish`,
genera el `mod.json` (hooks + `opens`) y lo instala en `installs/<BML>/mods/<id>` activandolo en
`~/.config/bml/enabled-mods.properties`. En Linux no hay `prepare-mod`: la prueba es arrancar Bitwig
(`PREPARE_OK` en `/tmp/bitwig-restart.log`). `MOD.log` sale en `~/.BitwigStudio/log/BitwigStudio.log`.

- **Reutilizar codigo de los mods de shaboogen** (escritos en nombres de 6.1.4 Windows): la tabla
  `maps/linux-6.1.7-map1/remap/windows-6.1.4__linux-6.1.7.tsv.gz` traduce clases (`C`), metodos (`M`)
  y campos (`F`). Ayudantes en `build/gridsearch-re/tr.py` y `trm.py` (fuera de Git).
- **Grid: Module Search** (`mods/grid-module-search/`, 2026-12-02, probado en Bitwig): lienzo del Grid
  = `MOm` (dentro del editor `KSR.ymo`); catalogo = `MOm.Heb` (`wV`) `.ymo().getValue()`, lista de `uU`
  (`tWW()` nombre, `beI()` categoria, `dvk()` archivo); insertar = `MOm.QDQ().beI(ruta, x, y, null)`
  (lo mismo que el menu Insert, con Undo); celda = `floor(grid.sCA((long) xLocal, fph.beI))`.
  Raton: `dqz.beI(dwe, x, y, ...)` es el puntero movido, en coordenadas de ventana; `widget.kKc()` es la
  posicion del widget en esa ventana (`MgQ()` x, `Anf()` y). `dwF.f_(DD)` NO es el hover (es el tooltip).
  Teclas: `dqz.beI(eqs)` (ENTRY, no consume); `eqv.jOe` Enter, `EQo` Arriba, `vYz` Abajo.
  Popup = `dvv` (modal, sin botones: `Bqd(false)`, `Ml2(false)`) + `eey` (campo) + `edI`/`eeo` (texto y
  cambios) + `BrowserView`, un `dwF` pintado a mano como el de Mix Map (`beI(ijY)` pinta, `Gef(eqx,DD,eqw,int)`
  da el gesto del clic; colores del tema con `jo_().Q1().beI("Grey 2")`). Un `dwF` propio mide 0x0 si no se
  sobrescriben `iK_()`, `mO_()` y `nm_()` (publicos) con su tamano, y hay que llamar a `K_()`. El popup suelto
  `dMh` (el de notification-history) se abria (`vTn()` true) pero no pintaba nada desde la tecla: usar `dvv`.
  Enter en el campo no pulsa OK (lo captura el gancho de teclas).
- **`build.py` con tubería (`| tail`) esconde un fallo de javac** y deja instalado el jar anterior: mirar el
  codigo de salida o la hora del `helper.jar` instalado antes de culpar al codigo.
- **Enter ya es de Bitwig** (OK, Confirmar texto...): «Reasignar» se lo quitaria. Para compartirlo,
  el mod «Shortcuts: Share a Key» del Launcher. En las pruebas quedo Alt+Enter en el keymap
  «My version» de Javier.

## Editor de paneles

`tools/panel-editor.sh [devices-src/<device>]` abre en el navegador (`http://127.0.0.1:4310`,
solo esta maquina) un editor visual del panel: arrastrar elementos y secciones sobre la rejilla
de Bitwig, flechas para mover de 1 en 1 (Shift: 5), tamano, estilo, color, anadir, duplicar,
borrar y deshacer. Edita el `layout.json` del device, del que `document.py` construye el panel;
"Guardar y construir" ademas corre `build.py`. Despues, reiniciar Bitwig desde Patchbay.
Los estilos y colores validos estan en `document.py` (POPUP_HEADER, KNOB_MAIN...).
Desde el 2026-12-21 lleva un **selector de devices** arriba: ofrece toda carpeta de `devices-src/` con
`layout.json` y `document.py` (el device del comando abre primero) y avisa si hay cambios sin guardar
al cambiar. El device va en la URL (`#atek-macro`), asi que recargar no lo pierde.

Para el modulo de The Grid, usa `tools/panel-editor.sh devices-src/atek303-accent-env`.
Su panel plano permite mover y ajustar knobs, conectores, grafica y flecha de modulacion.
El editor tambien cambia iconos, textos y colores. «Guardar y construir» genera
`build/devices/ATEK303 Accent Env.bwmodule` para el siguiente arranque desde Patchbay.

**Modulos del Grid (aprendido con la AD303, 2026-12-01; probado en Bitwig):**
- **Pre-cord** = `device_input_proxy_atom` (3300) con `device_source_ID#9794` = `GATE_IN`,
  `PITCH_IN`, `PHASE_IN` o `VELOCITY_IN` (los cuatro que hay en la 6.1.7), `channel_count` 6.
  Da esa señal de la voz sin cable. El interruptor, como en el AD de fabrica, es un
  `boolean_value_atom` llamado `GATE` (va tambien en `amount_control#10555`) con un
  `toggle_button_panel_item` con icono; el Nitro elige entre el pre-cord y el conector.
- **Un modulo del Grid se copia dentro del proyecto** al meterlo: tras reconstruir hay que
  subir `revision` en `bitwig-project.json`, **borrarlo del Grid y volver a meterlo**.
- **La grafica (5512) recibe la suma de las voces** que suenan. La AD303 manda un 1 por voz para
  dividir; polarity usa `last_voice_audio_atom` (2077) delante, sin probar aqui.
- `build.py --lab` hace una copia con otro UUID para probar piezas nuevas sin tocar proyectos.
- El shader se puede dibujar en local con el `skia` del `.venv` (`RuntimeEffect`, anteponiendo
  `uniform float3 iResolution;`) antes de abrir Bitwig.

## Piezas nuevas: primero en el Lab

Bitwig reabre al arrancar el ultimo proyecto (el «303» de Javier, con ATEK303 dentro). Un campo
mal formado en el documento no da un error amable: **Bitwig se cierra al arrancar** y no se
puede abrir (2026-11-27, `display_settings` del modulation_source_atom, que va «por pantalla»).
Por eso todo elemento con campos sin confirmar se prueba en el **Lab** (`build.py --lab`), que
solo se carga cuando se inserta a mano, y en ATEK303 se deja en `parked` dentro de layout.json
hasta que funcione. Si aun asi Bitwig no arranca: el error esta en `~/.BitwigStudio/log/BitwigStudio.log`
(buscar «Error loading device contents» y «fatal»).

## Reglas

- **Nunca** entra en Git nada de Bitwig: ni `bitwig.jar`, ni clases descompiladas, ni mapas.
- Patchbay no es de Bitwig GmbH; nada de lo que se publique puede parecer oficial.
- **Scripts ejecutables: marcarlos a mano en Git.** `/mnt/SPEED` es NTFS (`fuseblk`): todo aparece
  ejecutable y el repo lleva `core.fileMode=false`, asi que Git guarda los scripts como `100644` y en una
  copia limpia dan `Permission denied` (revision de Codex, #6). Al anadir un script con `#!`:
  `git update-index --chmod=+x <ruta>` antes del commit. Comprobar: `git ls-files -s | grep ^100755`.

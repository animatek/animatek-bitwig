# Bitwig-Mods

Mods y devices propios para **Bitwig Studio** sobre **Patchbay** (BML), el cargador de mods
de shaboogen-dev: cambia el codigo de Bitwig en memoria al arrancar, sin tocar sus archivos.
Empezado el 2026-11-27. Todo es beta: Patchbay no ha llegado a la 1.0.

**Repo publico: `animatek/animatek-bitwig`** (MIT), para que Patchbay Launcher lo lea como
fuente sin login: los temas con la carpeta `themes`, los devices con `devices`. Todo lo que
se publica va en ingles (README, nombres de carpeta); este CLAUDE.md sigue en español.

## Changelog

Los cambios visibles para el usuario, en `Unreleased` de [CHANGELOG.md](CHANGELOG.md); al publicar pasan a su fecha
con producto y version. Al terminar, una linea: `cambios apuntar "Bitwig-Mods" "<que cambio, verificacion, commit>" -a <agente>`.

## Version de Bitwig

- **Patchbay corre la 6.1.10** de `~/Bitwig-Studio-6.1.10`, la de diario de Javier (`bitwig.executable` en
  `~/.config/bml/bml.properties`; la config anterior, en `bml.properties.6.1.7.bak`). Traduce solo los mods hechos para la 6.1.7 o Windows.
- **La 6.1.7 se queda instalada para compilar:** `nitro-check.sh` y los `build.py` usan su `bitwig.jar`.
- Con mods solo se arranca **desde Patchbay**. El Agent Bridge es la release de Windows de polarity tal cual.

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

## Devices, modulos y mods

**Antes de tocar uno, leer `docs/NITRO-Y-MODS.md`** (sintaxis que falla en silencio, paneles, unidades, mods en
Java, editor de paneles). Lo que mas duele:

- Pasar siempre `tools/nitro-check.sh <fuente.nitro>` antes de probar en Bitwig. Los errores de Nitro salen en
  `~/.BitwigStudio/log/engine.log`.
- **Reiniciar con `tools/restart-bitwig.sh`**, con los proyectos guardados. Nunca `kill`: lo toma como cuelgue.
- Un device o modulo se copia dentro del proyecto: para ver un cambio, borrarlo y volver a meterlo.
- Nunca cambiar el tipo de un parametro con el mismo identificador, ni anadir puertos sin conectar: Bitwig se cae.
- Leer notas de la salida 0 de una cadena anidada cuelga Bitwig: es la 1.
- `build.py | tail` esconde un fallo de compilacion: mirar el codigo de salida.
- Paneles: `tools/panel-editor.sh devices-src/<device>` (navegador, `127.0.0.1:4310`).
- Probar sin tocar Bitwig a mano: MCP `bitwig-agent-bridge`; Javier puede estar usando el proyecto, releer los parametros.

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

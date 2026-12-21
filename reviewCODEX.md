# Revisión de código de Codex

Todos los hallazgos resueltos (2026-12-21). Marca cada casilla cuando la corrección esté verificada.

La revisión reconstruyó los cinco dispositivos en un directorio temporal y obtuvo binarios idénticos a los publicados. Las comprobaciones de los hallazgos se hicieron fuera de Bitwig.

## P1

- [x] **1. Evitar índices fuera de rango al calcular el tono de Atek Resonator**

  Con la nota MIDI 119, Ratio `99:1` y Pitch Offset `+24 st`, `s2r` intenta leer el índice 281 de `pitch_high`, que tiene 257 elementos. La revisión confirmó la lectura fuera de rango con el DSP traducido a C++. Resuelve los valores fuera del dominio de la tabla antes de indexarla.

  [Cálculo del tono en atek_resonator.nitro](devices-src/atek-resonator/atek_resonator.nitro#L7029-L7034)

## P2

- [x] **2. Aplicar Mix al canal EVEN con Stereo Detune**

  En Atek Resonator FX, al activar Stereo Detune con un desplazamiento en Hz distinto de cero, la asignación de `even` omite el factor `wet`. Con Mix al 0 % sigue oyéndose la resonancia por la derecha. La revisión lo confirmó con un impulso y las cadenas vacías. Aplica la ganancia de mezcla después de elegir la señal EVEN.

  [Mezcla EVEN en atek_resonator.nitro](devices-src/atek-resonator/atek_resonator.nitro#L8555-L8558)

- [x] **3. Alinear la señal seca con el bloque procesado de Atek Resonator FX**

  Con las cadenas vacías, la señal procesada sale 24 muestras después de la entrada y la seca, 48 muestras después. La revisión midió ambos retardos con un impulso al comparar Mix al 0 % y al 100 %. En posiciones intermedias, esa diferencia añade un desfase a la mezcla. Ajusta la ruta seca al retardo real de un bloque.

  [Retardo de la ruta seca en atek_resonator.nitro](devices-src/atek-resonator/atek_resonator.nitro#L8567-L8568)

- [x] **4. Conservar el ataque de ATEK303 al recibir notas simultáneas**

  Si llegan dos notas en la misma muestra cuando no hay ninguna pulsada, la segunda sustituye la orden de ataque por una de slide antes de que `process` la lea. El sintetizador cambia de nota sin disparar la envolvente ni inicializar el tono de partida. En la prueba del DSP, la envolvente de filtro se quedó en cero. Conserva el ataque pendiente aunque cambie la nota elegida.

  [Gestión de eventos de nota en atek303.nitro](devices-src/atek303/atek303.nitro#L68-L73)

- [x] **5. Copiar el estado del motor activo al habilitar Stereo Detune en ATEK Macro-Synth**

  Si se activa Stereo Detune durante la cola de Bass Drum con un Detune distinto de cero, `copy_voice()` omite `bds` y el estado de sus filtros. El canal derecho pasa de la señal mono a una voz que no recibió el disparo. En la prueba del DSP, el canal derecho quedó en silencio mientras la izquierda seguía sonando. Copia el estado del motor activo antes de conmutar.

  [Copia de voz en atek_macro.nitro](devices-src/atek-macro/atek_macro.nitro#L80782-L80787)

- [x] **6. Versionar como ejecutables los scripts invocados directamente**

  Los comandos del bloque del README devuelven `Permission denied` en una copia limpia de Git. Los scripts figuran con modo `100644` en Git aunque tengan permiso de ejecución en la copia de trabajo. La revisión lo confirmó extrayendo `HEAD`. Registra el modo ejecutable de los scripts e incluye `tools/javac25`, que otras herramientas invocan directamente.

  [Comandos del README](README.md#L56-L58) · [Herramientas de compilación](CLAUDE.md#L65-L66)

- [x] **7. Exponer los parámetros de Atek Resonator FX al editor de paneles**

  `tools/panel-editor.sh devices-src/atek-resonator-fx` falla con `AttributeError` antes de abrir el navegador. `load_panel()` requiere `document.PARAMETERS`, pero el documento del efecto solo expone la función de construcción. Exporta la misma lista de parámetros que se usa al construir el efecto, incluidos Strum, Frequency y Mix.

  [Documento de Atek Resonator FX](devices-src/atek-resonator-fx/document.py#L9-L15)

- [x] **8. Rechazar estilos de panel inválidos antes de construir**

  En el editor de ATEK303 se puede introducir `99` como estilo de un desplegable y pulsar «Guardar y construir». La revisión confirmó que el constructor genera un artefacto con ese valor, aunque Bitwig 6.1.7 no puede cargar un estilo fuera del enum. Valida los estilos antes de guardar o instalar el resultado. Reserva los campos sin confirmar para el Lab.

  [Construcción del desplegable](devices-src/atek303/document.py#L461-L462) · [Flujo de pruebas en el Lab](CLAUDE.md#L198-L205)

- [x] **9. Limitar el guardado del editor de paneles a su propio origen**

  `/api/save` acepta JSON sin verificar el origen ni exigir un token. Una petición desde un origen ajeno puede sobrescribir `layout.json` y solicitar una compilación si el navegador permite el acceso al servicio local. Verifica el origen y el host, o exige un token de sesión, antes de escribir.

  [Guardado en panel_editor.py](tools/panel_editor.py#L104-L110)

- [x] **10. Reiniciar solo la instancia de Bitwig iniciada por Patchbay**

  El script toma el entorno del primer proceso `BitwigStudio`, envía `Ctrl+Q` a la primera ventana con ese nombre y espera a que desaparezcan todos esos procesos. Con Bitwig 6.1.7 para Patchbay y 6.1.10 para uso diario, puede cerrar la instancia equivocada o agotar el tiempo de espera. Identifica una única instancia de Patchbay y usa su PID para seleccionar la ventana y esperar su salida.

  [Selección del proceso en restart-bitwig.sh](tools/restart-bitwig.sh#L19-L22) · [Versiones de Bitwig](CLAUDE.md#L19-L29)

- [x] **11. Devolver un código de error cuando falla la comprobación Nitro**

  `nitro-check.sh` imprime `ERROR` con una fuente inválida, pero devuelve código 0. La revisión lo confirmó con una fuente que no se podía analizar. El probe comunica el fallo por texto y la tubería termina con el estado de `grep`. Devuelve un código distinto de cero si aparece `ERROR` o falla el proceso Java.

  [Comprobación en nitro-check.sh](tools/nitro-check.sh#L15-L16) · [Uso documentado](CLAUDE.md#L76-L77)

## P3

- [x] **12. Permitir asignar parámetros enteros a los campos del panel**

  El inspector solo ofrece parámetros `dec` para un `field`, aunque los campos de Ratio son `int` y el constructor admite ese tipo. Al seleccionar un campo de Ratio, su parámetro actual no aparece en el selector. Si se borra, tampoco puede volver a asignarse. Incluye los enteros en los campos numéricos y mantén el selector de knobs limitado a los tipos que admite.

  [Selector en panel_editor.html](tools/panel_editor.html#L439-L441) · [Parámetros enteros en Bitwig](CLAUDE.md#L129-L134)

- [x] **13. Separar el recuento de voces del ataque en la gráfica AD303**

  En un Grid polifónico, la señal del panel suma el valor de cada voz. Con diez voces activas y Attack a 500 ms, cada una aporta `1.1`. El shader interpreta el total como once voces, dibuja un ataque de 0 ms y divide Decay y Accent por once. Usa una codificación que permita recuperar el recuento de voces sin confundirlo con la suma del ataque.

  [Decodificación en envelope.sksl](devices-src/atek303-accent-env/envelope.sksl#L57-L59) · [Suma de voces en la gráfica](CLAUDE.md#L192-L193)

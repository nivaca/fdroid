# Repositorio de F-Droid de py-words, Wiktionary Reader, Slowdown, py-tuner, py-metronome, quietcalc, py-record, py-tagger, py-scanner y soundsource 1.2: descripción

*[Read in English](DESCRIPTION.md)*

## Análisis

Este proyecto es un repositorio de F-Droid para las apps de Android de Nicolás Vaughan: py-words, un diccionario latino con morfología flexiva que funciona sin internet; Wiktionary Reader, para leer el Wiktionary en inglés; Slowdown, que toca música más lenta o más rápida sin cambiar su altura; py-tuner, un afinador preciso para guitarra, bajo, contrabajo y violín; py-metronome, un metrónomo con acentos, subdivisiones y tempo marcado a golpes; quietcalc, una calculadora que mantiene ocultas las apps elegidas mientras no se escriba su PIN; py-record, que graba música del micrófono sin efectos; py-tagger, que edita las etiquetas de los archivos de música sin tocar su sonido; py-scanner, que escanea documentos a PDF con su texto reconocido, y soundsource, que pasa las llamadas de WhatsApp a los audífonos Bluetooth con el micrófono del teléfono. Slowdown, py-tuner, py-tagger y soundsource entraron antes de su primera versión; py-metronome, quietcalc, py-record y py-scanner, con ella. Fue desarrollado en noviembre de 2026 y es software libre, bajo la Licencia Pública General de GNU, versión 3 o posterior.

Nació de una pregunta: dónde más, fuera de F-Droid, podían publicarse las apps. El repositorio principal de F-Droid compila cada app desde su código; le sirve a Wiktionary Reader, cuya compilación es reproducible, pero py-words lleva un Python de Chaquopy y el diccionario, unos 28 MB, y IzzyOnDroid suele detenerse en 30. Los requisitos fueron estos: ofrecer los mismos APK firmados de las versiones publicadas, para que el repositorio, esas versiones y Obtainium se actualicen unos a otros; comprobarlos antes de ofrecerlos; no depender de la revisión de nadie, y alojarse gratis.

## Diseño

Todo lo hace un programa, `tools/update.py`, sobre fdroidserver. Toma los APK de las carpetas `dist/` de las apps, que deben estar junto a la de este proyecto (una app que todavía no tiene ninguna versión, sin nada en `dist/` ni en `repo/`, se salta con un aviso), los comprueba, escribe los datos de cada app a partir de su receta de F-Droid y de su carpeta `fastlane/`, y deja que `fdroid update` haga y firme el índice. El sitio (una página `index.html`, que explica en inglés y en español cómo añadir el repositorio, con un botón para el teléfono, el código QR que hace fdroidserver y la dirección y la huella para añadirlo a mano, y la carpeta `repo/`) se publica en la rama `pages` de un repositorio de GitHub, que GitHub Pages sirve en `https://nicolasvaughan.org/fdroid/`.

Tres decisiones lo definen. La clave que firma el índice (`keystore.p12`) y sus contraseñas (`secrets.properties`) quedan fuera de git; `config.yml`, que sí está, las toma del entorno. El repositorio guarda solo las dos versiones más nuevas de cada app, porque un sitio de GitHub Pages no pasa de 1 GB. Y cada publicación reemplaza la anterior con una sola confirmación, para que los APK viejos no se acumulen en la historia.

## Implementación

Está escrito en Python (un archivo de 450 líneas) y usa fdroidserver 2.4.5, las build-tools del SDK de Android (`aapt2` para leer la versión de cada APK, `apksigner` para su certificado y para la firma del índice), gpg y gh. fdroidserver va en su propio entorno, `~/.local/share/fdroidserver-venv`, con Python 3.13.

### Las comprobaciones

Antes de ofrecer un APK, el programa comprueba su firma OpenPGP y la de `SHA256SUMS` (si el proyecto lo guarda, en `dist/` o en `build/release/`; si no, basta el de GitHub) en un GNUPGHOME temporal que solo tiene la clave pública que publica la app; que `SHA256SUMS` lo liste con su SHA-256; que la versión publicada en GitHub dé el mismo hash, y que el certificado de Android sea el de siempre. Si algo falla, se detiene.

### El índice

`index-v1.jar`, para clientes antiguos, va firmado con SHA-1 a propósito, y los JDK actuales no lo verifican. Por eso el programa verifica `entry.jar`, que es lo que leen los clientes actuales; compara el firmante de los dos archivos con la huella de la clave, y comprueba que `entry.json` dé el hash de `index-v2.json`.

### El icono

Une las dos apps: el gris de py-words y el azul de Wiktionary Reader, partidos en diagonal, con un libro abierto. fdroidserver lee `repo_icon` de dos maneras que no concuerdan (copia el archivo desde la carpeta del proyecto y lo busca luego con el mismo nombre en `repo/icons/`), así que el PNG va en la raíz, con un nombre sin ruta.

## Validación

No hay pruebas automáticas. El código de cliente de fdroidserver descargó el índice servido, con la huella, y lo aceptó; con una huella equivocada, lo rechazó. La publicación se probó dos veces contra un repositorio local que hacía las veces de Codeberg: la rama `pages` quedó con una sola confirmación, con el sitio y los APK, y el de py-words tenía el hash de la versión publicada. El recorte a dos versiones se probó con los APK de Wiktionary Reader 1.2 y 1.3: la 1.2 salió y el índice quedó con la 1.3 y la 1.4. El índice lista las dos apps con su nombre, sus textos en inglés y español, su icono y cuatro capturas cada una.

## Plataforma

El programa corre en Linux (se desarrolló en Fedora) con Python 3.14 o posterior, y necesita internet para leer las versiones de GitHub y para publicar. El repositorio sirve a cualquier teléfono con Android y un cliente de F-Droid (F-Droid, Droid-ify, Neo Store); las apps piden Android 10 o posterior, y py-words, además, un dispositivo de 64 bits.

## Ambiente

Fue desarrollado en Fedora Linux, con fdroidserver 2.4.5, el SDK de Android (build-tools 36.1) y OpenJDK. El sitio se publica en la rama `pages` del repositorio `nivaca/fdroid` de GitHub (hasta diciembre de 2026 estuvo en Codeberg, con otra dirección). Para ponerlo al día se corre `python3 tools/update.py` en la carpeta del proyecto; con `--serve` se prueba primero desde un teléfono de la misma red, y con `--publish` se publica. La configuración está en `config.yml`; la clave del índice, en `keystore.p12`, y sus contraseñas, en `secrets.properties`, dos archivos fuera de git de los que conviene guardar copia: sin ellos, una clave nueva tendría otra huella y cada teléfono tendría que volver a añadir el repositorio.

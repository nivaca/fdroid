# Un repositorio de F-Droid para py-words, Wiktionary Reader, Slowdown, py-tuner, py-metronome, quietcalc, py-record, py-tagger, py-scanner y soundsource

*[Read in English](README.md)*

Este es el repositorio de F-Droid de mis apps de Android:
[py-words](https://github.com/nivaca/py-words-android), un diccionario latino con
morfología flexiva que funciona sin internet, y
[Wiktionary Reader](https://github.com/nivaca/wk-android), para leer el Wiktionary en inglés,
[Slowdown](https://github.com/nivaca/slowdown-android), que toca música más lenta o más
rápida sin cambiar su altura, [py-tuner](https://github.com/nivaca/py-tuner-android), un
afinador preciso para guitarra, bajo, contrabajo y violín,
[py-metronome](https://github.com/nivaca/py-metronome-android), un metrónomo con acentos,
subdivisiones y tempo marcado a golpes, [quietcalc](https://github.com/nivaca/quietcalc-android),
una calculadora que mantiene ocultas las apps que se elijan mientras no se escriba su PIN,
[py-record](https://github.com/nivaca/py-record), que graba música del micrófono sin efectos,
[py-tagger](https://github.com/nivaca/py-tagger), que edita las etiquetas de los archivos de
música sin tocar su sonido, [py-scanner](https://github.com/nivaca/py-scanner), que escanea
documentos a PDF con su texto reconocido, y
[soundsource](https://github.com/nivaca/soundsource), que pasa las llamadas de WhatsApp a los
audífonos Bluetooth con el micrófono del teléfono.
Ofrece los mismos APK firmados de las versiones publicadas de cada app en GitHub,
así que el repositorio, esas versiones y Obtainium pueden actualizarse unos a
otros.

Soy Nicolás Vaughan (<nicolasvaughan@proton.me>) y lo hice en 2026.

## Añadirlo al teléfono

En F-Droid (o Droid-ify, Neo Store) se añade un repositorio con la dirección

    https://nicolasvaughan.org/fdroid/repo

y se comprueba que la huella de su clave sea

    E930B855E234BD2DE4F083D454DA0195549005D91A89309F9A3E5510D71E2E46

La página <https://nicolasvaughan.org/fdroid/> tiene un enlace que lo añade de un toque.

## Ponerlo al día

Todo lo hace `tools/update.py`, desde la carpeta de este proyecto, que debe estar junto a las
de las apps (`../py-words-android`, `../wiktionary`, `../slowdown`,
`../py-tuner-android`, `../py-metronome`, `../quietcalc`, `../py-record`, `../py-tagger`, `../py-scanner` y `../soundsource`). Una app que todavía no
tiene ninguna versión (nada en su `dist/`, nada en `repo/`) se salta, con un aviso:

```sh
python3 tools/update.py                # pone al día repo/ y site/, y los comprueba
python3 tools/update.py --serve        # lo mismo, y sirve el sitio aquí para probarlo
python3 tools/update.py --publish      # lo mismo, y lo publica en GitHub Pages
```

De cada app toma el APK más nuevo de `dist/` y lo comprueba como lo haría quien lo baja: su
firma OpenPGP y la de `SHA256SUMS` (si el proyecto aún lo guarda, en `dist/` o en
`build/release/`), con solo la clave pública que publica la app; que el APK
sea el publicado en la versión de GitHub, y que el certificado de Android sea el de
siempre. Luego escribe los datos de cada app (de su receta de F-Droid y de los textos, el
icono y las capturas de `fastlane/`), deja las dos versiones más nuevas de cada una y corre
`fdroid update`, que hace el índice y lo firma. Al final comprueba el índice como F-Droid:
la firma de `entry.jar` con la clave del repositorio y el hash de `index-v2.json`.

`--serve` sirve el sitio en este computador (puerto 8888), para que un teléfono de la misma
red añada `http://DIRECCIÓN:8888/repo` y lo pruebe antes de publicar nada. `--publish` sube
el sitio a la rama `pages` del repositorio de GitHub, como una sola confirmación que
reemplaza la anterior, para que los APK viejos no queden en la historia; antes pregunta,
salvo con `--yes`.

Necesita Python 3.14 o posterior, gpg, gh (para leer las versiones de GitHub), el SDK de
Android (las build-tools, por `aapt2` y `apksigner`) en `ANDROID_HOME` o en
`~/Android/Sdk`, y [fdroidserver](https://f-droid.org/docs/Setup_an_F-Droid_App_Repo/) en
`~/.local/share/fdroidserver-venv` (o en `FDROID`):

```sh
uv venv --python 3.13 ~/.local/share/fdroidserver-venv
VIRTUAL_ENV=~/.local/share/fdroidserver-venv uv pip install fdroidserver
```

## La clave del repositorio

`keystore.p12` tiene la clave que firma el índice, y `secrets.properties`, sus contraseñas;
ninguno de los dos está en git. Guarde una copia de ambos en un lugar seguro: sin esa clave,
una nueva tendría otra huella, y cada teléfono tendría que quitar el repositorio y añadirlo
de nuevo. `config.yml` toma las contraseñas del entorno (`{env: …}`), donde las pone
`tools/update.py`.

## Licencia

Los programas y los archivos de este proyecto son software libre, bajo la Licencia Pública
General de GNU, versión 3 o posterior (`GPL-3.0-or-later`); véase [LICENSE](LICENSE). Las
apps tienen la misma licencia.

# An F-Droid repository for py-words, Wiktionary Reader, Slowdown, py-tuner, py-metronome, quietcalc, py-record, py-tagger, py-scanner and soundsource

*[Leer en español](README.es.md)*

This is the F-Droid repository of my two Android apps,
[py-words](https://github.com/nivaca/py-words-android), a Latin dictionary with inflectional
morphology that works without the Internet, and
[Wiktionary Reader](https://github.com/nivaca/wk-android), for reading the English
Wiktionary, [Slowdown](https://github.com/nivaca/slowdown-android), which plays music
slower or faster without changing its pitch,
[py-tuner](https://github.com/nivaca/py-tuner-android), an accurate tuner for guitar, bass,
double bass and violin, [py-metronome](https://github.com/nivaca/py-metronome-android),
a metronome with accents, subdivisions and tap tempo,
[quietcalc](https://github.com/nivaca/quietcalc-android), a calculator that keeps chosen
apps hidden until its PIN is typed, [py-record](https://github.com/nivaca/py-record),
which records music from the microphone with no effects,
[py-tagger](https://github.com/nivaca/py-tagger), which edits the tags of music files without
touching their sound, [py-scanner](https://github.com/nivaca/py-scanner), which scans
documents into PDFs with their text recognised, and
[soundsource](https://github.com/nivaca/soundsource), which plays WhatsApp calls in Bluetooth
earbuds with the phone's own microphone. It offers the same signed APKs as the releases of each app on
GitHub, so the repository, the releases and Obtainium can update one another.

I am Nicolas Vaughan (<nicolasvaughan@proton.me>), and I made it in 2026.

## Adding it to the phone

In F-Droid (or Droid-ify, Neo Store), add a repository with the address

    https://nicolasvaughan.org/fdroid/repo

and check that the fingerprint of its key is

    E930B855E234BD2DE4F083D454DA0195549005D91A89309F9A3E5510D71E2E46

The page <https://nicolasvaughan.org/fdroid/> has a link that adds it in one touch.

## Updating it

`tools/update.py` does all the work, from the folder of this project, which must sit next to
the folders of the apps (`../py-words-android`, `../wiktionary`, `../slowdown`,
`../py-tuner-android`, `../py-metronome`, `../quietcalc`, `../py-record`, `../py-tagger`, `../py-scanner` and `../soundsource`). An app
that has no release yet (nothing in its `dist/`, nothing in `repo/`) is skipped, with a note:

```sh
python3 tools/update.py                # update repo/ and site/, and check them
python3 tools/update.py --serve        # the same, then serve the site here for a test
python3 tools/update.py --publish      # the same, then publish it on GitHub Pages
```

For each app it takes the newest APK in `dist/` and checks it as a user would: its OpenPGP
signature and that of `SHA256SUMS` (if the project still keeps it, in `dist/` or in
`build/release/`), with only the public key the app publishes; that the
APK is the one published in the release on GitHub; and that Android's certificate is the
usual one. Then it writes the data of each app (from its F-Droid recipe and its `fastlane/`
texts, icon and screenshots), keeps the two newest versions of each, and runs
`fdroid update`, which makes the index and signs it. Last, it checks the index as F-Droid
does: the signature of `entry.jar` with the key of the repository, and the hash of
`index-v2.json`.

`--serve` serves the site on this computer (port 8888), so that a phone on the same network
can add `http://ADDRESS:8888/repo` and try it before anything is published. `--publish`
pushes the site to the `pages` branch of the repository on GitHub, as one commit that
replaces the last, so that old APKs do not stay in the history; it asks first, unless
`--yes`.

It needs Python 3.14 or later, gpg, gh (to read the releases on GitHub), the Android SDK
(build-tools, for `aapt2` and `apksigner`) in `ANDROID_HOME` or `~/Android/Sdk`, and
[fdroidserver](https://f-droid.org/docs/Setup_an_F-Droid_App_Repo/) in
`~/.local/share/fdroidserver-venv` (or in `FDROID`):

```sh
uv venv --python 3.13 ~/.local/share/fdroidserver-venv
VIRTUAL_ENV=~/.local/share/fdroidserver-venv uv pip install fdroidserver
```

## The key of the repository

`keystore.p12` holds the key that signs the index, and `secrets.properties` its passwords;
neither is in git. Keep a copy of both somewhere safe: without that key, a new one would
have another fingerprint, and every phone would have to remove the repository and add it
again. `config.yml` takes the passwords from the environment (`{env: …}`), where
`tools/update.py` puts them.

## License

The scripts and the files of this project are free software, under the GNU General Public
License, version 3 or later (`GPL-3.0-or-later`); see [LICENSE](LICENSE). The apps have the
same license.

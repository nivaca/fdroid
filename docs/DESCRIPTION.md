How the F-Droid repository of my Android apps was made
======================================================

*[Leer en español](DESCRIPCIÓN_es.md)*

This project is an F-Droid repository for my Android apps: py-words (a Latin dictionary
with inflectional morphology, which runs without the Internet), Wiktionary Reader (for
reading the English Wiktionary), Slowdown (which plays music slower or faster without
changing its pitch), py-tuner (an accurate tuner for guitar, bass, double bass and
violin), py-metronome (a metronome with accents, subdivisions and tap tempo), quietcalc
(a calculator that keeps chosen apps hidden until its PIN is typed), py-record (which
records music from the microphone with no effects), py-tagger (which edits the tags of
music files without touching their sound), py-scanner (which scans documents into PDFs
with their text recognised) and soundsource (which plays WhatsApp calls in Bluetooth
earbuds with the phone's own microphone). Nicolas Vaughan made it in November 2026, after asking
where else, besides F-Droid itself, the apps could be published. Here I explain how it was
made, in thirteen stages.

The project is free software, under the GNU General Public License, version 3 or later. It
uses fdroidserver (GNU Affero General Public License, version 3 or later) to make and sign
the index, the Android build-tools (Apache License 2.0) for `aapt2` and `apksigner`, and gpg
(GNU GPL, version 3 or later) to check the signatures of the releases.

Nicolas Vaughan is Associate Professor of Literature at the School of Arts and Humanities
of the Universidad de los Andes, Bogotá, Colombia.

1. Why a repository of my own
-----------------------------

F-Droid's main repository builds each app from its source, and it suits Wiktionary Reader,
whose build is reproducible. py-words is harder: its APK carries a Python from Chaquopy and
the dictionary, about 28 MB, and IzzyOnDroid, the other F-Droid-style repository, usually
stops at 30 MB. A repository of my own has no limit of size, needs nobody's review, and
offers the APKs I already sign and publish, so that it, the releases and Obtainium can
update one another. Codeberg Pages hosts it for free; my quota there is 30 GiB, and a Pages
site can have up to about 512 MB, so the repository keeps the two newest versions of each
app.

2. The repository and its key
-----------------------------

`fdroid init` made the configuration and the key that signs the index, `keystore.p12`. It
wrote their passwords into `config.yml`; I moved them to `secrets.properties`, out of git,
and `config.yml` now takes them from the environment with fdroidserver's `{env: …}`, so
that it can be in git. This machine first had no Android SDK, and fdroidserver signs the
index with `apksigner`, which Fedora does not package, so the SDK's build-tools had to be
installed.

The icon of the repository joins the two apps: the dark grey of py-words and the blue of
Wiktionary Reader, split on the diagonal, with an open book. fdroidserver reads
`repo_icon` in two inconsistent ways (it copies the file from the project folder, then
looks for it under the same name in `repo/icons/`), so the PNG had to sit at the root with
a bare name; with a path, `fdroid update` failed.

3. tools/update.py
------------------

The script does each update in one command. For each app it takes the newest APK in the
`dist/` of its project and checks it as somebody who downloads it would: the OpenPGP
signatures of the APK and of `SHA256SUMS` (where the project still keeps one, in `dist/` or
`build/release/`; otherwise the one on GitHub is enough), in a temporary GNUPGHOME with only the
public key that the app publishes; that `SHA256SUMS` lists the APK with its hash; that the release on
GitHub gives the same hash, so the APK is the one published; and that Android's certificate
is the usual one. Then it writes the data of each app from its F-Droid recipe (without the
build part) and copies its texts, icon and screenshots from `fastlane/`.

`fdroid update` makes the index. Checking it brought a surprise: `index-v1.jar`, for old
clients, is signed with SHA-1 on purpose, and current JDKs refuse to verify it. So the
script verifies `entry.jar`, which is what current clients read, compares the signer of
both jars with the fingerprint of the key, and checks that `entry.json` gives the hash of
`index-v2.json`.

4. Trying it and publishing it
------------------------------

`--serve` serves the site on this computer, so that a phone on the same network can add the
repository and install from it before anything is published. Its page, <https://nicolasvaughan.org/fdroid/>, tells people how
to add the repository, in English and Spanish: a button that adds it on the phone, the QR
code that fdroidserver makes (with the fingerprint) for those reading on a computer, and
the address and fingerprint to add by hand. `--publish` pushes the site to
the `pages` branch on Codeberg, as one commit that replaces the last: otherwise each old APK
of py-words would stay in the history and count against the quota.

5. A third app
--------------

Slowdown, the Android version of py-slowdown, joined the repository in November 2026, before
its first release. `tools/update.py` lists it with its public key and the SHA-256 of its
Android certificate, as the other two. Since it had no APK yet, and the script stopped when
an app had none, a new rule came with it: an app with nothing in its `dist/` and nothing in
`repo/` has never been released, and is skipped with a note; once it has a version, a
missing APK is an error again. The name and the description of the repository, its page and
the READMEs name the three apps. The icon still joins the first two.

6. A fourth app
---------------

py-tuner for Android, the Android version of py-tuner, joined in November 2026, also before
its first release, in the same way: its public key (that of py-tuner) and the SHA-256 of its
Android certificate in `tools/update.py`, its name on the page, in the description of the
repository and in the READMEs. Its APK, with no native code, is the smallest of the four,
under 200 KB.

7. A fifth app
--------------

py-metronome for Android, the Android version of py-metronome, joined with its first
release, 1.0, in November 2026, in the same way as py-tuner: its public key (that of
py-metronome) and the SHA-256 of its Android certificate in `tools/update.py`, and its name
on the page, in the description of the repository and in the READMEs. Its project folder is
`../py-metronome`, not `../py-metronome-android`, and `tools/update.py` names it so. Its APK
is smaller still, some 130 KB.


8. A sixth app
--------------

quietcalc, a calculator that keeps a vault of hidden apps, joined with its first release,
1.0, in December 2026, in the same way: its public key and the SHA-256 of its Android
certificate in `tools/update.py`, and its name on the page, in the description of the
repository and in the READMEs. Its project folder was `../calculator-hide-apps`, from the time
before it had a name, until 1.6; then it became `../quietcalc`, as the app. It is the first app of the repository that needs Android
12, and a step from a computer (making it device owner with adb) before it does anything;
the page says so.

9. A seventh app
----------------

py-record, which records music from the phone's microphone in WAV or lossless FLAC with no
effects, joined with its first release, 1.0, in December 2026, in the same way as the
others: its public key and the SHA-256 of its Android certificate in `tools/update.py`, and
its name on the page, in the description of the repository and in the READMEs. Its release
script runs `tools/update.py --publish` at the end, as those of the other apps do.

10. An eighth app
-----------------

py-tagger, an editor of the tags of MP3, M4A, FLAC, Ogg Vorbis and Opus files, joined in
December 2026, before its first release, as Slowdown and py-tuner did: its public key and the
SHA-256 of its Android certificate in `tools/update.py`, and its name on the page, in the
description of the repository and in the READMEs. Until its first release there is nothing in
its `dist/`, and `tools/update.py` skips it with a note; its release script then runs
`tools/update.py --publish`, as those of the other apps do.

11. A ninth app
---------------

py-scanner, a scanner of documents that finds the page in the camera, straightens and cleans
it, recognises its text and makes a PDF, joined in December 2026 with its first release (1.0),
as py-metronome and py-record did: its public key and the SHA-256 of its Android certificate
in `tools/update.py`, and its name on the page, in the description of the repository and in
the READMEs. Its release script runs `tools/update.py --publish` at the end.

12. From Codeberg to GitHub
---------------------------

My projects are now on GitHub only, and this repository was the last one left on Codeberg. In
December 2026, on a day when Codeberg Pages did not answer, it moved too: the source to
`nivaca/fdroid` on GitHub, and the site to GitHub Pages, at
<https://nicolasvaughan.org/fdroid/>. The key of the index is the same, and so is its
fingerprint, but the address is new, and each phone has to add it once. A site there can have
up to 1 GB; the two newest versions of each app take less than a fifth of that.


13. A tenth app
---------------

soundsource, which plays WhatsApp calls in Bluetooth earbuds while the phone's own microphone
takes the voice, was added in December 2026, before its first release (0.2): its public key
and the SHA-256 of its Android certificate in `tools/update.py`, and its name wherever the
other nine are named. Until it has a release, `tools/update.py` skips it with a note.


Testing
-------

There are no automatic tests. I checked the repository in several ways. fdroidserver's own
client code downloaded the served index, with the fingerprint, and accepted it, and it
refused it with a wrong fingerprint. Publishing was tried twice against a local bare
repository standing in for Codeberg: the `pages` branch kept one commit, with the site and
the APKs, and the APK of py-words had the hash of the release. The trimming to two versions
was tried with the APKs of Wiktionary Reader 1.2 and 1.3 from its releases: 1.2 was removed,
and the index had 1.3 and 1.4. The index lists both apps with their names, texts in English
and Spanish, icons and four screenshots each.

The project has one Python script of 450 lines, the configuration (17 settings among the
comments of fdroidserver's template), the icon as SVG and PNG, and its READMEs and
documents.

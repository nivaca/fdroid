#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan <nicolasvaughan@proton.me>
"""Pone al día el repositorio de F-Droid de las apps de Nicolas Vaughan
(py-words, Wiktionary Reader, Slowdown, py-tuner, py-metronome, quietcalc,
py-record, py-tagger, py-scanner y soundsource)
con los APK
de sus versiones
publicadas, y
lo publica en GitHub Pages.

    python3 tools/update.py [--serve [PUERTO]] [--publish] [--yes]

Sin opciones, en orden:

1. para cada app toma el APK más nuevo de dist/ en su proyecto (las
   carpetas hermanas ../py-words-android, ../wiktionary, ../slowdown y
   ../py-tuner-android, ../py-metronome, ../quietcalc,
   ../py-record, ../py-tagger, ../py-scanner y
   ../soundsource);
   una app que aún no tiene ninguna versión (nada en dist/ ni en repo/)
   se salta, con un aviso;
2. comprueba sus firmas como lo haría quien lo descargue: la firma OpenPGP
   del APK y, si el proyecto aún lo guarda (en dist/ o en build/release/),
   la de SHA256SUMS, en un GNUPGHOME temporal que solo tiene la
   clave pública que publica el proyecto; que SHA256SUMS liste el APK con
   su SHA-256; que el SHA256SUMS de esa versión en GitHub diga lo mismo
   (el APK es el publicado), y que el certificado con que Android firma el
   APK sea el de siempre.  Si algo no se comprueba, se detiene;
3. copia el APK a repo/ como APPID_VERSIONCODE.apk y deja solo los dos más
   nuevos de cada app (un sitio de GitHub Pages no pasa de 1 GB);
4. escribe metadata/APPID.yml con los datos de la receta de F-Droid del
   proyecto (fdroid/APPID.yml, sin lo de la compilación) y copia sus
   textos, iconos y capturas de fastlane/metadata/android/;
5. corre `fdroid update`, que hace el índice y lo firma con keystore.p12
   (las contraseñas están en secrets.properties, fuera de git), y comprueba
   que el índice tenga cada app en su versión y que su firma valga.

Con --serve, al final sirve el sitio en este computador (por omisión en
el puerto 8888), para probarlo con un teléfono de la misma red antes de
publicarlo.  Con --publish sube el sitio (index.html y repo/) a la rama
pages de GitHub, como una sola confirmación que reemplaza la anterior,
para que la historia no acumule los APK viejos; pregunta antes, salvo con
--yes.  Publicar es aparte y explícito: primero se prueba.

Hace falta fdroidserver en ~/.local/share/fdroidserver-venv (o en
$FDROID), y el SDK de Android en $ANDROID_HOME o en ~/Android/Sdk.
"""

import argparse
import functools
import glob
import hashlib
import html
import http.server
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile

if sys.version_info < (3, 14):
    sys.exit('tools/update.py needs Python 3.14 or later')

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJECTS = os.path.dirname(ROOT)
REPO = os.path.join(ROOT, 'repo')
METADATA = os.path.join(ROOT, 'metadata')
SITE = os.path.join(ROOT, 'site')
SECRETS = os.path.join(ROOT, 'secrets.properties')
KEYSTORE = os.path.join(ROOT, 'keystore.p12')
KEEP = 2                        # versiones de cada app en el repositorio
REMOTE = 'origin'
PAGES = 'pages'
URL = 'https://nicolasvaughan.org/fdroid/repo'

# Cada app: su proyecto, el nombre de sus APK, la clave pública que publica,
# su repositorio de GitHub y el SHA-256 del certificado de su firma de
# Android (el de todas sus versiones: si cambia, algo anda mal).
APPS = [
    dict(id='io.github.nivaca.pywords', project='py-words-android',
         apk='py-words-android-*.apk', key='GPG-KEY-py-words-android.asc',
         github='nivaca/py-words-android',
         cert='34699ffead332bf21051d0304463c719bc739215e799724ff4d4accaf6829476'),
    dict(id='io.github.nivaca.wk', project='wiktionary',
         apk='wiktionary-reader-*.apk', key='GPG-KEY-wiktionary-reader.asc',
         github='nivaca/wk-android',
         cert='4f4bd72456f162f72aeec33a29d7a8487b8622eb81490dc54629ac3588661c51'),
    dict(id='io.github.nivaca.slowdown', project='slowdown',
         apk='slowdown-*.apk', key='GPG-KEY-slowdown.asc',
         github='nivaca/slowdown-android',
         cert='59f28011299559e2bc46ed38931327db41bad0b8c75a948689193c704e4e25c1'),
    dict(id='io.github.nivaca.pytuner', project='py-tuner-android',
         apk='py-tuner-android-*.apk', key='GPG-KEY-py-tuner-android.asc',
         github='nivaca/py-tuner-android',
         cert='b47f1f0ba9b3ce683542e176a417b2819d94270f39c71f2f2c5938e713144120'),
    dict(id='io.github.nivaca.pymetronome', project='py-metronome',
         apk='py-metronome-android-*.apk', key='GPG-KEY-py-metronome-android.asc',
         github='nivaca/py-metronome-android',
         cert='9e81a007acfa401e009a6e220327aab17e0e9ba3a3718b7d2e17939d852a5cd7'),
    dict(id='io.github.nivaca.quietcalc', project='quietcalc',
         apk='quietcalc-*.apk', key='GPG-KEY-quietcalc.asc',
         github='nivaca/quietcalc-android',
         cert='776deb7c39fd1592a8c857c03e5a286dc8a3295f9022164f5a6d0669321936f7'),
    dict(id='io.github.nivaca.pyrecord', project='py-record',
         apk='py-record-*.apk', key='GPG-KEY-py-record.asc',
         github='nivaca/py-record',
         cert='8353c5958eba9224c4fb9658bc0e5a646336edd3fc2036156f68b726da3f428e'),
    dict(id='io.github.nivaca.pytagger', project='py-tagger',
         apk='py-tagger-*.apk', key='GPG-KEY-py-tagger.asc',
         github='nivaca/py-tagger',
         cert='daf3c45e8849902e80e7fb5b0257391e8d1d7fd6ff0b7a2e4a0bec1bb8f75f9d'),
    dict(id='io.github.nivaca.pyscanner', project='py-scanner',
         apk='py-scanner-*.apk', key='GPG-KEY-py-scanner.asc',
         github='nivaca/py-scanner',
         cert='58cb9fd8d6a9b846278db3eab2bdd79c445e3e0d9657c907da498074fbc82b48'),
    dict(id='io.github.nivaca.soundsource', project='soundsource',
         apk='soundsource-*.apk', key='GPG-KEY-soundsource.asc',
         github='nivaca/soundsource',
         cert='cd0968e55ac68d164f61c5e26605e42d1ef9984fd1f7102cca6a318c978a0c2f'),
]

# Lo que se copia de la receta de F-Droid: los datos de la app, no los de
# su compilación (este repositorio no compila nada).
METADATA_KEYS = ['Categories', 'License', 'AuthorName', 'AuthorEmail',
                 'WebSite', 'SourceCode', 'IssueTracker', 'Translation',
                 'Changelog', 'Donate', 'Liberapay', 'AntiFeatures']


def fail(message: str):
    sys.exit(f'tools/update.py: {message}')


def run(*args, capture=False, env=None, cwd=ROOT) -> str:
    """Runs ARGS; stops with its output if it fails."""
    p = subprocess.run(args, cwd=cwd, env=env, text=True,
                       capture_output=capture)
    if p.returncode != 0:
        detail = (p.stderr or p.stdout or '').strip() if capture else ''
        fail(f'{args[0]} failed' + (f':\n{detail}' if detail else ''))
    return p.stdout if capture else ''


def sdk() -> str:
    path = os.environ.get('ANDROID_HOME') or os.path.expanduser('~/Android/Sdk')
    if not os.path.isdir(path):
        fail(f'no Android SDK at {path} (set ANDROID_HOME)')
    return path


def build_tool(name: str) -> str:
    """El programa NAME de las build-tools más nuevas del SDK."""
    tools = sorted(glob.glob(os.path.join(sdk(), 'build-tools', '*', name)),
                   key=lambda p: [int(x) for x in re.findall(r'\d+', p.split(os.sep)[-2])])
    if not tools:
        fail(f'no {name} in the build-tools of {sdk()}')
    return tools[-1]


def fdroid() -> str:
    path = os.environ.get('FDROID') or os.path.expanduser(
        '~/.local/share/fdroidserver-venv/bin/fdroid')
    if not os.access(path, os.X_OK):
        fail(f'no fdroid at {path} (install fdroidserver, or set FDROID)')
    return path


def secrets() -> dict:
    """Las contraseñas de keystore.p12, de secrets.properties."""
    if not os.path.isfile(SECRETS) or not os.path.isfile(KEYSTORE):
        fail('secrets.properties and keystore.p12 are needed to sign the index')
    out = {}
    with open(SECRETS, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#'):
                k, _, v = line.partition('=')
                out[k.strip()] = v.strip()
    return out


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def gpg_verify(public_key: str, pairs: list[tuple[str, str]]) -> None:
    """Checks each (signature, file) with only PUBLIC_KEY, in a temporary
    GNUPGHOME, as somebody who downloads them would."""
    with tempfile.TemporaryDirectory() as home:
        os.chmod(home, 0o700)
        env = dict(os.environ, GNUPGHOME=home)
        run('gpg', '--batch', '--quiet', '--import', public_key,
            capture=True, env=env)
        for sig, path in pairs:
            p = subprocess.run(['gpg', '--batch', '--status-fd', '1',
                                '--verify', sig, path],
                               env=env, text=True, capture_output=True)
            if p.returncode != 0 or '[GNUPG:] GOODSIG' not in p.stdout:
                fail(f'the signature {os.path.basename(sig)} does not verify')


def apk_version(apk: str) -> tuple[str, int, str]:
    """(applicationId, versionCode, versionName) of APK."""
    out = run(build_tool('aapt2'), 'dump', 'badging', apk, capture=True)
    m = re.search(r"package: name='([^']+)' versionCode='(\d+)' "
                  r"versionName='([^']*)'", out)
    if not m:
        fail(f'cannot read the version of {apk}')
    return m.group(1), int(m.group(2)), m.group(3)


def apk_cert(apk: str) -> str:
    """El SHA-256 del certificado con que Android firma APK."""
    out = run(build_tool('apksigner'), 'verify', '--print-certs', apk,
              capture=True)
    m = re.search(r'Signer #1 certificate SHA-256 digest: ([0-9a-f]{64})', out)
    if not m:
        fail(f'{apk} is not signed')
    return m.group(1)


def published_sum(github: str, version: str, name: str) -> str | None:
    """The SHA-256 that the release vVERSION on GitHub gives for NAME."""
    p = subprocess.run(['gh', 'release', 'download', f'v{version}', '--repo',
                        github, '--pattern', 'SHA256SUMS', '--output', '-'],
                       text=True, capture_output=True)
    if p.returncode != 0:
        return None
    for line in p.stdout.splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[1].lstrip('*') == name:
            return parts[0]
    return None


# ---- 1 a 3: los APK -------------------------------------------------------- #

def take_apk(app: dict) -> tuple[int, str]:
    """Checks the newest APK of APP and copies it to repo/; returns its
    versionCode and versionName."""
    project = os.path.join(PROJECTS, app['project'])
    dist = os.path.join(project, 'dist')
    apks = glob.glob(os.path.join(dist, app['apk']))
    if len(apks) != 1:
        fail(f'expected one {app["apk"]} in {dist}, found {len(apks)}')
    apk = apks[0]
    name = os.path.basename(apk)
    key = os.path.join(project, app['key'])
    for path in (apk + '.asc', key):
        if not os.path.isfile(path):
            fail(f'{path} is missing')
    # SHA256SUMS ya no se guarda siempre en dist/: puede estar en
    # build/release/, o no estar (GitHub tiene el suyo, que se mira abajo)
    sums = next((s for s in (os.path.join(dist, 'SHA256SUMS'),
                             os.path.join(project, 'build', 'release', 'SHA256SUMS'))
                 if os.path.isfile(s)), None)
    pairs = [(apk + '.asc', apk)]
    if sums is not None:
        if not os.path.isfile(sums + '.asc'):
            fail(f'{sums}.asc is missing')
        pairs.append((sums + '.asc', sums))
    gpg_verify(key, pairs)

    digest = sha256(apk)
    if sums is not None:
        with open(sums, encoding='utf-8') as f:
            listed = dict(reversed(line.split()) for line in f if line.strip())
        if listed.get(name) != digest:
            fail(f'SHA256SUMS does not list {name} with its SHA-256')
    appid, code, version = apk_version(apk)
    if appid != app['id']:
        fail(f'{name} is {appid}, not {app["id"]}')
    # El APK debe ser el mismo que el de la versión publicada.
    if published_sum(app['github'], version, name) != digest:
        fail(f'{name} is not the APK published as v{version} on GitHub')
    if apk_cert(apk) != app['cert']:
        fail(f'{name} is signed with another Android certificate')

    os.makedirs(REPO, exist_ok=True)
    target = os.path.join(REPO, f'{appid}_{code}.apk')
    if not os.path.isfile(target) or sha256(target) != digest:
        shutil.copyfile(apk, target)
    print(f'{appid} {version} ({code}): {name}, signatures good')

    # Solo las KEEP versiones más nuevas de cada app.
    old = sorted(glob.glob(os.path.join(REPO, f'{appid}_*.apk')),
                 key=lambda p: int(re.search(r'_(\d+)\.apk$', p).group(1)))
    for path in old[:-KEEP]:
        os.remove(path)
        print(f'  removed {os.path.basename(path)}')
    return code, version


def released(app: dict) -> bool:
    """Whether APP has a version to offer: an APK in its dist/, or one
    already in repo/.  A new app has neither until its first release, and
    is skipped; once it has one, a missing APK is an error again."""
    dist = os.path.join(PROJECTS, app['project'], 'dist')
    return bool(glob.glob(os.path.join(dist, app['apk']))
                or glob.glob(os.path.join(REPO, f'{app["id"]}_*.apk')))


def versions_in_repo(appid: str) -> list[tuple[int, str]]:
    """(versionCode, versionName) of each APK of APPID in repo/, oldest
    first."""
    out = []
    for path in glob.glob(os.path.join(REPO, f'{appid}_*.apk')):
        _, code, name = apk_version(path)
        out.append((code, name))
    return sorted(out)


# ---- 4: los datos de cada app ---------------------------------------------- #

def write_metadata(app: dict, code: int, version: str) -> None:
    project = os.path.join(PROJECTS, app['project'])
    recipe = os.path.join(project, 'fdroid', app['id'] + '.yml')
    if not os.path.isfile(recipe):
        fail(f'{recipe} is missing')
    # La receta es YAML de bloques simples (claves de primer nivel); se
    # copian tal cual las que interesan, con sus líneas de continuación.
    blocks, current = {}, None
    with open(recipe, encoding='utf-8') as f:
        for line in f:
            m = re.match(r'^([A-Za-z]+):', line)
            if m:
                current = m.group(1)
                blocks[current] = [line]
            elif current and (line.startswith((' ', '-')) or not line.strip()):
                blocks[current].append(line)
    os.makedirs(METADATA, exist_ok=True)
    with open(os.path.join(METADATA, app['id'] + '.yml'), 'w',
              encoding='utf-8') as out:
        out.write(f'# Made by tools/update.py from {app["project"]}/fdroid/'
                  f'{app["id"]}.yml; do not edit.\n')
        for key in METADATA_KEYS:
            if key in blocks:
                out.write(''.join(blocks[key]).rstrip('\n') + '\n')
        # Without the current version, fdroid update looks for the notes of
        # changelogs/None.txt; and the index (v2) gives the notes only to
        # versions listed under Builds.  So each version in repo/ is listed,
        # with its tag (nothing is built here), and F-Droid shows "What's new".
        out.write('Builds:\n')
        for b_code, b_name in versions_in_repo(app['id']):
            out.write(f"  - versionName: '{b_name}'\n"
                      f"    versionCode: {b_code}\n"
                      f"    commit: v{b_name}\n")
        out.write(f"CurrentVersion: '{version}'\nCurrentVersionCode: {code}\n")
    # Los textos, el icono y las capturas, como los lee fdroid update.
    fastlane = os.path.join(project, 'fastlane', 'metadata', 'android')
    target = os.path.join(METADATA, app['id'])
    if os.path.isdir(target):
        shutil.rmtree(target)
    if os.path.isdir(fastlane):
        shutil.copytree(fastlane, target)


# ---- 5: el índice ---------------------------------------------------------- #

# fdroid update copia de nuevo cada icon.png y lo enlaza como
# icon_SHA256.png, el nombre que pone en el índice; pero si ese enlace ya
# existe (de la vez anterior), no lo rehace, y luego lo borra por no ser ya
# el mismo archivo que la copia nueva: el índice nombra un icono que no
# está, y F-Droid no muestra ninguno.  Así que se quitan antes, y fdroid
# los hace de nuevo.
HASHED = re.compile(r'(icon|featureGraphic|promoGraphic|tvBanner)'
                    r'_[A-Za-z0-9_-]{43}=\.(png|jpe?g)')


def remove_hashed_graphics() -> None:
    for path in glob.glob(os.path.join(REPO, '*', '*', '*')):
        if HASHED.fullmatch(os.path.basename(path)):
            os.unlink(path)


def index_files(node) -> list[str]:
    """Every file that index-v2.json names (icons, graphics, screenshots,
    APKs), as /path in repo/."""
    if isinstance(node, dict):
        if isinstance(node.get('name'), str) and 'sha256' in node:
            return [node['name']]
        return [f for v in node.values() for f in index_files(v)]
    if isinstance(node, list):
        return [f for v in node for f in index_files(v)]
    return []


def update_index(expected: dict) -> str:
    """Runs fdroid update and checks the index; returns the fingerprint of
    the repository key."""
    env = dict(os.environ, ANDROID_HOME=sdk(), **secrets())
    remove_hashed_graphics()
    run(fdroid(), 'update', '--pretty', '--delete-unknown', env=env)
    with open(os.path.join(REPO, 'index-v2.json'), encoding='utf-8') as f:
        index = json.load(f)
    missing = sorted(set(m for m in index_files(index)
                         if not os.path.isfile(os.path.join(REPO, m.lstrip('/')))))
    if missing:
        fail('the index names files that are not in repo/: ' + ', '.join(missing))
    for appid, code in expected.items():
        versions = index.get('packages', {}).get(appid, {}).get('versions', {})
        codes = {v['manifest']['versionCode'] for v in versions.values()}
        if code not in codes:
            fail(f'the index does not have {appid} {code}')
    # The index as a client checks it: entry.jar (signed with current
    # algorithms) must verify, and both jars must carry the repository's key.
    # index-v1.jar, for old clients, is signed with SHA-1 on purpose, which
    # current JDKs no longer verify, so only its signer is compared.
    finger = fingerprint(env)
    out = run('jarsigner', '-verify', os.path.join(REPO, 'entry.jar'),
              capture=True)
    if 'jar verified' not in out:
        fail('entry.jar does not verify')
    for jar in ('entry.jar', 'index-v1.jar'):
        out = run('keytool', '-printcert', '-jarfile', os.path.join(REPO, jar),
                  capture=True)
        m = re.search(r'SHA256:\s*([0-9A-F:]{95})', out)
        if not m or m.group(1).replace(':', '') != finger:
            fail(f'{jar} is not signed with the key of the repository')
    # entry.json (dentro de entry.jar) da el SHA-256 de index-v2.json.
    with open(os.path.join(REPO, 'entry.json'), encoding='utf-8') as f:
        entry = json.load(f)
    if entry['index']['sha256'] != sha256(os.path.join(REPO, 'index-v2.json')):
        fail('entry.json does not match index-v2.json')
    return finger


def fingerprint(env: dict) -> str:
    """El SHA-256 del certificado de keystore.p12, como lo muestra F-Droid."""
    der = subprocess.run(['keytool', '-exportcert', '-keystore', KEYSTORE,
                          '-storetype', 'PKCS12', '-alias', 'nivaca-repo',
                          '-storepass:env', 'FDROID_KEYSTORE_PASS'],
                         env=env, capture_output=True)
    if der.returncode != 0:
        fail('keytool cannot read keystore.p12')
    return hashlib.sha256(der.stdout).hexdigest().upper()


# ---- el sitio -------------------------------------------------------------- #

PAGE = '''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{name}</title>
<link rel="icon" href="repo/icons/repo-icon.png">
<style>
  :root {{ --text: #222; --bg: #fafaf7; --muted: #666; --link: #1f4e79; --box: #eeece6; }}
  @media (prefers-color-scheme: dark) {{
    :root {{ --text: #ddd; --bg: #1e1e1e; --muted: #aaa; --link: #8cb4ff; --box: #2a2a2a; }}
  }}
  body {{ font: 17px/1.5 system-ui, sans-serif; max-width: 42em; margin: 2em auto;
         padding: 0 16px; color: var(--text); background: var(--bg); }}
  a {{ color: var(--link); }}
  h1 {{ display: flex; align-items: center; gap: .5em; font-size: 1.6em; }}
  h1 img {{ width: 2em; height: 2em; }}
  code {{ word-break: break-all; background: var(--box); padding: .1em .3em; border-radius: 4px; }}
  .add {{ display: inline-block; margin: .5em 0; padding: .5em 1em; border-radius: 6px;
          background: var(--link); color: var(--bg); text-decoration: none; font-weight: 600; }}
  .qr {{ float: right; margin: 0 0 1em 1em; width: 160px; height: 160px; background: #fff; padding: 6px; }}
  .lang {{ color: var(--muted); }}
  hr {{ border: 0; border-top: 1px solid var(--box); margin: 2em 0; clear: both; }}
  @media (max-width: 600px) {{ .qr {{ display: none; }} }}   /* (on the phone, the button) */
</style>
</head>
<body>
<h1><img src="repo/icons/repo-icon.png" alt="">{name}</h1>
<p>{description}</p>

<img class="qr" src="repo/index.png" alt="QR code of the repository, with its fingerprint">
<h2>Adding the repository</h2>
<p>On the phone, with <a href="https://f-droid.org">F-Droid</a> (or Droid-ify, Neo Store)
installed, touch this button:</p>
<p><a class="add" href="{add}">Add to F-Droid</a></p>
<p>Or, on a computer, scan the code with the phone. Or add it by hand: in F-Droid, open
<em>Settings</em> → <em>Repositories</em>, touch <em>+</em>, and give the address</p>
<p><code>{url}</code></p>
<p>F-Droid then shows the fingerprint of the repository's key; check that it is</p>
<p><code>{fingerprint}</code></p>
<p>The apps then appear in F-Droid, and each new version arrives as an update. The APKs are
the same signed ones as in the releases of each app on GitHub, so an app
installed from there, or with Obtainium, is updated from here too, and the other way round.</p>

<h2>The apps</h2>
<ul>
<li><a href="https://github.com/nivaca/py-words-android">py-words</a>: a Latin dictionary
with inflectional morphology (Latin–English–Latin and Latin–Spanish–Latin), which works
without the Internet. Android 10 or newer, on a 64-bit ARM device.</li>
<li><a href="https://github.com/nivaca/wk-android">Wiktionary Reader</a>: the English
Wiktionary, adapted to the phone. Android 10 or newer. Not an official app of Wiktionary
or the Wikimedia Foundation.</li>
<li><a href="https://github.com/nivaca/slowdown-android">Slowdown</a>: plays music slower
or faster without changing its pitch, for learning it by ear; the Android version of
py-slowdown. Android 12 or newer, on a 64-bit ARM device.</li>
<li><a href="https://github.com/nivaca/py-tuner-android">py-tuner</a>: an accurate tuner for
guitar, bass, double bass and violin, with a real strobe; the Android version of py-tuner.
Android 10 or newer.</li>
<li><a href="https://github.com/nivaca/py-metronome-android">py-metronome</a>: a metronome
with accents, subdivisions, tap tempo and an animated pendulum; the Android version of
py-metronome. Android 10 or newer.</li>
<li><a href="https://github.com/nivaca/quietcalc-android">quietcalc</a>: a working
calculator that keeps chosen apps hidden in their place, with their data, until its PIN is
typed. Android 12 or newer; it must be made device owner once, with adb (see its README).</li>
<li><a href="https://github.com/nivaca/py-record">py-record</a>: records music from the
phone's microphone, or from one plugged in, in WAV or lossless FLAC, with no effects, no
automatic gain and no compression. Android 10 or newer.</li>
<li><a href="https://github.com/nivaca/py-tagger">py-tagger</a>: edits the tags of MP3, M4A,
FLAC, Ogg Vorbis and Opus files, one or many at once, covers too, and checks after each save
that the sound was not touched. Android 10 or newer.</li>
<li><a href="https://github.com/nivaca/py-scanner">py-scanner</a>: scans documents with the
camera: finds the page, straightens and cleans it, recognises its text in English, Spanish or
any of 124 other languages, and makes a PDF; it uses the Internet only to download those
languages. Android 10 or newer.</li>
<li><a href="https://github.com/nivaca/soundsource">soundsource</a>: plays WhatsApp calls in
Bluetooth earbuds while the phone's own microphone takes the voice. Android 16 or newer; it
needs Shizuku, and was tried on a Pixel 7a only.</li>
</ul>

<hr>
<div lang="es">
<h2>Añadir el repositorio <span class="lang">(en español)</span></h2>
<p>En el teléfono, con F-Droid (o Droid-ify, Neo Store) instalado, toque el botón
<a href="{add}">Add to F-Droid</a>; en un computador, escanee el código con el teléfono. O
añádalo a mano: en F-Droid, abra <em>Ajustes</em> → <em>Repositorios</em>, toque <em>+</em> y
dé la dirección <code>{url}</code>; luego compruebe que la huella de la clave sea
<code>{fingerprint}</code>. Las apps aparecen entonces en F-Droid, y cada versión nueva
llega como actualización. Los APK son los mismos firmados de las versiones publicadas de
cada app en GitHub, así que una app instalada desde allí, o con Obtainium, se
actualiza también desde aquí, y al revés.</p>
</div>

<hr>
<p class="lang">By Nicolas Vaughan (<a href="mailto:nicolasvaughan@proton.me">nicolasvaughan@proton.me</a>).
The apps and this repository are free software, under the GNU General Public License,
version 3 or later; the source of the repository is
<a href="https://github.com/nivaca/fdroid">nivaca/fdroid</a> on GitHub.</p>
</body>
</html>
'''


def make_site(finger: str) -> None:
    if os.path.isdir(SITE):
        shutil.rmtree(SITE)
    shutil.copytree(REPO, os.path.join(SITE, 'repo'))
    desc = ('The Android apps of Nicolas Vaughan: py-words, a Latin dictionary '
            'with inflectional morphology that works without the Internet; '
            'Wiktionary Reader, for reading the English Wiktionary; '
            'Slowdown, which plays music slower or faster without changing its '
            'pitch; py-tuner, an accurate tuner for guitar, bass, double '
            'bass and violin; py-metronome, a metronome with accents, '
            'subdivisions and tap tempo; quietcalc, a calculator that '
            'keeps chosen apps hidden until its PIN is typed; py-record, '
            'which records music from the microphone with no effects; '
            'py-tagger, which edits the tags of music files without touching '
            'their sound; py-scanner, which scans documents into PDFs '
            'with their text recognised; and soundsource, which plays '
            'WhatsApp calls in Bluetooth earbuds with the phone\'s own '
            'microphone.')
    add = URL.replace('https://', 'fdroidrepos://') + f'?fingerprint={finger}'
    with open(os.path.join(SITE, 'index.html'), 'w', encoding='utf-8') as f:
        f.write(PAGE.format(name='py-words, Wiktionary Reader, Slowdown, py-tuner, py-metronome, quietcalc, py-record, py-tagger, py-scanner and soundsource',
                            description=html.escape(desc), add=html.escape(add),
                            url=URL, fingerprint=finger))


def serve(port: int, finger: str) -> None:
    """Sirve el sitio aquí, para probarlo desde un teléfono de la red."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('192.0.2.1', 9))         # (no envía nada: elige la interfaz)
        ip = s.getsockname()[0]
    except OSError:
        ip = '127.0.0.1'
    finally:
        s.close()
    print(f'\nServing the site at http://{ip}:{port}/ (Ctrl-C stops it).')
    print(f'In F-Droid, add the repository http://{ip}:{port}/repo')
    print(f'with the fingerprint {finger}')
    handler = functools.partial(http.server.SimpleHTTPRequestHandler,
                                directory=SITE)
    with http.server.ThreadingHTTPServer(('0.0.0.0', port), handler) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print()


def publish(yes: bool) -> None:
    """Pushes site/ to the pages branch as one commit that replaces the
    last, so old APKs do not pile up in the history."""
    remote = run('git', 'remote', 'get-url', REMOTE, capture=True).strip()
    if not yes:
        answer = input(f'Replace the branch {PAGES} of {remote} with site/? [y/N] ')
        if answer.strip().lower() not in ('y', 'yes'):
            fail('nothing published')
    with tempfile.TemporaryDirectory() as tmp:
        git = ['git', '-C', tmp]
        run('git', 'init', '-q', '-b', PAGES, tmp)
        shutil.copytree(SITE, tmp, dirs_exist_ok=True)
        # Sin Jekyll: GitHub Pages sirve los archivos tal cual
        open(os.path.join(tmp, '.nojekyll'), 'w').close()
        run(*git, 'add', '-A')
        run(*git, 'commit', '-q', '-m', 'The F-Droid repository')
        run(*git, 'push', '-q', '--force', remote, f'{PAGES}:{PAGES}')
    print(f'Published to the branch {PAGES} of {remote}')


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog='tools/update.py',
        description='Update the F-Droid repository with the newest signed APKs '
                    'of each app, and check them.')
    parser.add_argument('--serve', nargs='?', type=int, const=8888,
                        metavar='PORT', help='then serve the site here, for a '
                        'phone on the same network (default port 8888)')
    parser.add_argument('--publish', action='store_true',
                        help='then push the site to the pages branch on GitHub')
    parser.add_argument('--yes', action='store_true',
                        help='do not ask before publishing')
    args = parser.parse_args(argv)
    if args.serve and args.publish:
        parser.error('--serve and --publish go in separate runs')

    expected = {}
    for app in APPS:
        if not released(app):
            print(f'{app["id"]}: no version yet (no {app["apk"]} in '
                  f'{app["project"]}/dist/, none in repo/): skipped')
            continue
        code, version = take_apk(app)
        expected[app['id']] = code
        write_metadata(app, code, version)
    finger = update_index(expected)
    make_site(finger)
    print(f'\nThe repository is ready in repo/ and site/.\n'
          f'Address: {URL}\nFingerprint: {finger}')
    if args.serve:
        serve(args.serve, finger)
    elif args.publish:
        publish(args.yes)


if __name__ == '__main__':
    main()

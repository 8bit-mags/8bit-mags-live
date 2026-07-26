#!/usr/bin/env python3
"""Build the web assets for a magazine issue from its manifest.

Usage:
  python tools/build.py compute-069        # build one issue
  python tools/build.py --all              # build every manifest

For each issue this:
  1. renders the magazine PDF to per-page JPEGs (web/mags/<id>/) via poppler's
     pdftoppm — downloaded automatically into tools/.cache on first use
  2. extracts each program listed in the manifest from its source disk image
     (read-only) into web/programs/

Source disks and PDFs are never modified.
"""
import io
import json
import os
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(__file__))
import d64

ROOT = Path(__file__).resolve().parent.parent
CACHE = Path(__file__).resolve().parent / '.cache'
POPPLER_API = 'https://api.github.com/repos/oschwartz10612/poppler-windows/releases/latest'


def poppler_path(tool):
    """Locate a poppler binary (pdftoppm, pdftotext, …), downloading
    poppler-windows into tools/.cache on first use."""
    exe = tool + '.exe' if os.name == 'nt' else tool
    # Prefer the cached, known-good copy: stray poppler binaries on PATH
    # (e.g. the ancient one bundled with Git for Windows) can be broken.
    for p in CACHE.glob('**/' + exe):
        return str(p)
    from shutil import which
    found = which(exe)
    if found:
        return found
    if os.name != 'nt':
        raise SystemExit(f'{tool} not found — install poppler-utils')
    print('downloading poppler-windows into tools/.cache …')
    CACHE.mkdir(exist_ok=True)
    with urllib.request.urlopen(POPPLER_API) as r:
        release = json.load(r)
    url = release['assets'][0]['browser_download_url']
    with urllib.request.urlopen(url) as r:
        blob = r.read()
    zipfile.ZipFile(io.BytesIO(blob)).extractall(CACHE)
    for p in CACHE.glob('**/' + exe):
        return str(p)
    raise SystemExit('poppler download failed')


def pdftoppm_path():
    return poppler_path('pdftoppm')


def build_pages(manifest):
    # Manifest runtime paths (pages.base, program) are relative to web/ so the
    # site works from any URL prefix (e.g. GitHub Pages project sites).
    pages = manifest['pages']
    out_dir = ROOT / 'web' / Path(pages['base']).parent
    prefix = Path(pages['base']).name
    out_dir.mkdir(parents=True, exist_ok=True)
    existing = list(out_dir.glob(prefix + '*' + pages['ext']))
    if len(existing) >= pages['count']:
        print(f"  pages: {len(existing)} already rendered")
        return
    pdf = ROOT / manifest['pdf'].lstrip('/')
    print(f"  rendering {pdf.name} -> {out_dir} …")
    subprocess.run([pdftoppm_path(), '-jpeg', '-jpegopt', 'quality=82', '-r', '150',
                    str(pdf), str(out_dir / prefix.rstrip('-'))], check=True)
    rendered = list(out_dir.glob('*' + pages['ext']))
    print(f"  pages: rendered {len(rendered)}")


CORE_BINARY = {'vice_x64': 'x64', 'vice_x64sc': 'x64sc', 'vice_xvic': 'xvic',
               'vice_xpet': 'xpet', 'vice_xplus4': 'xplus4', 'vice_x128': 'x128'}


def check_on_disk(prog, disk_path, name):
    data = (ROOT / disk_path.lstrip('/')).read_bytes()
    entries = d64.read_dir(data)
    match = next((e for e in entries if e['name'].lower() == name.lower()), None)
    if not match:
        raise SystemExit(f"  {prog['id']}: '{name}' not found on {disk_path}")
    return data, match


def build_programs(manifest):
    for prog in manifest['programs']:
        if 'run' in prog:
            # Runs from the (unmodified) disk image, mounted in the emulator's
            # in-memory FS. An M3U playlist with vice-libretro's direct-PRG
            # syntax ("disk.d64:program name") selects which program on the
            # disk to autostart — stock core behaviour, no modifications.
            # Both files ship in one zip; EmulatorJS extracts everything into
            # the emulator FS and launches the M3U.
            disk_url, name = prog['run']['disk'], prog['run']['file']
            check_on_disk(prog, disk_url, name)
            disk_name = Path(disk_url).name
            out = ROOT / 'web' / 'programs' / (prog['id'] + '.zip')
            out.parent.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
                z.writestr(prog['id'] + '.m3u', f'{disk_name}:{name}\n')
                z.write(ROOT / disk_url.lstrip('/'), disk_name)
            print(f"  program: {name!r} runs from {disk_name} -> {out.relative_to(ROOT)}")
        else:
            out = ROOT / 'web' / prog['program']
            out.parent.mkdir(parents=True, exist_ok=True)
            data, match = check_on_disk(prog, prog['source']['disk'], prog['source']['file'])
            out.write_bytes(d64.extract(data, match))
            print(f"  program: {prog['source']['file']!r} -> {out.relative_to(ROOT)}")


def build(manifest_path):
    manifest = json.loads(manifest_path.read_text())
    print(f"building {manifest['id']} — {manifest['title']}")
    build_pages(manifest)
    build_programs(manifest)


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    manifests = ROOT / 'web' / 'manifests'
    if sys.argv[1] == '--all':
        for m in sorted(manifests.glob('*.json')):
            build(m)
    else:
        build(manifests / (sys.argv[1] + '.json'))


if __name__ == '__main__':
    main()

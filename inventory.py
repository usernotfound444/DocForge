"""Fail closed on new license families and verify the actual frozen payload."""
import hashlib, importlib.metadata as md, json, os, re, subprocess
from pathlib import Path
from PyInstaller.archive.readers import CArchiveReader

base = Path('src-tauri/engine')
archive = CArchiveReader(str(base/'forge/forge.exe'))
modules = list(archive.toc)
for entry in archive.toc:
    if entry.endswith('.pyz'):
        modules.extend(archive.open_embedded_archive(entry).toc)
if 'PIL.Image' not in modules or any('imagingmath' in n.lower() or 'imagemath' in n.lower()
        for n in modules + [str(p) for p in base.rglob('*')]):
    raise RuntimeError('Frozen Pillow module check failed')
target = os.getenv('CARGO_BUILD_TARGET','x86_64-pc-windows-msvc')
cargo = json.loads(subprocess.check_output(['cargo','metadata','--locked','--format-version=1',
    '--manifest-path','src-tauri/Cargo.toml','--filter-platform',target]))
items = []
def record(group, name, version, license):
    if not license:
        raise ValueError(name)
    if group != 'wheel':
        for term in re.findall(r'[\w.-]+',license):
            if term not in 'Apache-2.0 BSD-3-Clause ISC MIT MPL-2.0 Unicode-3.0 Unlicense Zlib AND OR 0BSD CC0-1.0 MIT-0'.split():
                raise ValueError((name,license))
    items.append(dict(group=group,name=name,version=version,license=license))

with (base/'NOTICES.txt').open('a',encoding='utf8') as out:
    for path in sorted(Path('licenses').glob('*.txt'))+[Path('node_modules/pdfjs-dist/cmaps/LICENSE')]:
        out.write('\n\n'+path.name+'\n'+path.read_text('utf8'))
    for p in cargo['packages']:
        if p['source']:
            record('cargo',p['name'],p['version'],p['license'])
            if 'MPL' in p['license']:
                out.write('\nUnmodified MPL source https://crates.io/api/v1/crates/{name}/{version}/download\n'.format(**p))
for path,p in json.loads(Path('package-lock.json').read_bytes())['packages'].items():
    if path and not p.get('dev') and '@napi-rs/canvas' not in path:
        record('npm',path.split('node_modules/')[-1],p['version'],p.get('license'))
for name in 'fonttools pikepdf pypdfium2 Pillow tesserocr python-docx python-pptx xlsxwriter lxml reportlab charset-normalizer packaging typing-extensions pyinstaller'.split():
    d=md.distribution(name)
    license=d.metadata.get('License-Expression') or d.metadata.get('License','')
    if not license.startswith(('MIT','BSD','PSF-2.0','Apache-2.0','MPL-2.0','GPLv2-or-later with a special exception')):
        raise ValueError(name)
    record('wheel',name,d.version,license.splitlines()[0])
files={p.relative_to(base).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
       for p in sorted(base.rglob('*')) if p.is_file() and p!=base/'DEPENDENCIES.json'}
# Verify native binaries against their distribution's RECORD or the build interpreter.
import base64,sys,ssl
notices=(base/'NOTICES.txt').read_text('utf8')
origins={}
for item in items:
    if item['group']!='wheel': continue
    name=item['name']
    if f"======== {name} {item['version']} " not in notices:
        raise RuntimeError('Missing wheel license: '+name)
    for entry in md.distribution(name).files:
        if entry.suffix.lower() not in ('.dll','.pyd') or not entry.hash: continue
        if entry.hash.mode!='sha256': raise RuntimeError('Unexpected RECORD digest')
        digest=base64.urlsafe_b64decode(entry.hash.value+'==').hex()
        origins[digest]=name+' '+item['version']+' / '+entry.as_posix()
runtime=Path(sys.base_prefix)
for folder in (runtime,runtime/'DLLs'):
    for path in folder.iterdir():
        if path.suffix.lower() in ('.dll','.pyd'):
            origins[hashlib.sha256(path.read_bytes()).hexdigest()]='CPython '+sys.version.split()[0]+' / '+path.name
native={}
for name,digest in files.items():
    if name.lower().endswith(('.dll','.pyd')):
        if digest not in origins:
            raise RuntimeError('Unrecognized native binary: '+name)
        native[name]=origins[digest]
print('Verified native file origins:',len(native))

(base/'DEPENDENCIES.json').write_text(json.dumps(dict(target=target,python=sys.version.split()[0],openssl=ssl.OPENSSL_VERSION,packages=items,native=native,sha256=files),indent=2),'utf8')
print('Verified frozen exclusions, inventoried',len(items),'package entries and',len(files),'files')

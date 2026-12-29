"""Verify OCR data, collect license notices and remove redistributables."""
from pathlib import Path
import sys,hashlib,urllib.request,importlib.metadata as md,json,tomllib,os
root=Path('src-tauri/engine')
data=root/'tessdata'
data.mkdir(parents=True,exist_ok=True)
for lang,digest in {
    'eng':'7D4322BD2A7749724879683FC3912CB542F19906C83BCC1A52132556427170B2',
    'ori':'36F3135E61D501A3ACFAD41F5FE60B8E791274FFF4C5375C969FDCCA980CDBAC',
    'hin':'4C73FFC59D497C186B19D1E90F5D721D678EA6B2E277B719BEE4E2AF12271825',
    'osd':'9CF5D576FCC47564F11265841E5CA839001E7E6F38FF7F7AACF46D15A96B00FF'
}.items():
    dest=data/(lang+'.traineddata')
    if not dest.exists():urllib.request.urlretrieve('https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/'+dest.name,dest)
    if hashlib.sha256(dest.read_bytes()).hexdigest().upper()!=digest:raise RuntimeError('Model hash mismatch '+lang)
if '--models' in sys.argv:sys.exit()
import shutil
shutil.copyfile('addons.py',root/'addons.py')
internal=root/'forge/_internal'
assert (internal/'python311.dll').exists()
for f in internal.rglob('*'):
    if f.is_file() and (f.name.lower().startswith(('api-ms-win-','vcruntime140','msvcp140-','ucrtbase.dll')) or f.parent.name=='fonts' and 'reportlab' in f.parts): f.unlink()
with (root/'NOTICES.txt').open('w',encoding='utf8') as out:
    def note(f,title):
        if f.is_file() and f.suffix.lower() not in ['.docx','.rtf','.pyc']:
            out.write('\n\n======== '+title+' / '+f.name+' ========\n'+f.read_text('utf8',errors='replace'))
    note(Path('THIRD_PARTY.md'),'DocForge')
    note(Path(sys.base_prefix)/'LICENSE.txt','CPython')
    note(Path('licenses/tessdata.txt'),'tessdata_fast')
    for name in 'fonttools pikepdf pypdfium2 Pillow tesserocr python-docx python-pptx xlsxwriter lxml reportlab charset-normalizer packaging typing-extensions pyinstaller'.split():
        d=md.distribution(name)
        for f in d.files:
            if '.dist-info' in str(f) and any(w in str(f).lower() for w in ['license','copying']) and not any('/'+v+'/' in str(f) for v in ['vc','vc14_runtime','ucrt','vcomp14']):
                note(Path(d.locate_file(f)),name+' '+d.version+' '+str(f))
    for path,meta in json.loads(Path('package-lock.json').read_text('utf8'))['packages'].items():
        if not path or meta.get('dev'):continue
        out.write('\n'+path+' '+meta['version']+' '+str(meta.get('license'))+'\n')
        for f in Path(path).glob('LICENSE*'):note(f,path)
    cache=Path(os.environ.get('CARGO_HOME',str(Path.home()/'.cargo')))/'registry/src'
    for pkg in tomllib.loads(Path('src-tauri/Cargo.lock').read_text('utf8'))['package']:
        name=pkg['name']+'-'+pkg['version']
        for folder in cache.glob('*/'+name):
            manifest=tomllib.loads((folder/'Cargo.toml').read_text('utf8'))
            out.write('\n'+name+' '+str(manifest['package'].get('license',''))+'\n')
            for f in folder.iterdir():
                if f.name.lower().startswith(('license','licence','copyright','notice')):note(f,name)



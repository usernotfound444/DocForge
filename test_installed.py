"""Run after benchmark.py with an installed Windows build."""
from pathlib import Path
from PIL import Image
import sys,subprocess,json,os,tempfile,time
import pypdfium2 as pdfium
from pypdf import PdfReader
from io import BytesIO

exe=Path(os.environ['LOCALAPPDATA'])/'DocForge/engine/forge/forge.exe'
sample=Path('.local/Annual review.pdf').resolve()

def call(op,paths=None,**kw):
    j=dict(op=op,paths=[str(x) for x in paths or [sample]],folder=str(root),format='PNG',quality=78,dpi=144,width=144)
    r=subprocess.run([str(exe)],input=json.dumps(j|kw).encode(),capture_output=True,check=True)
    report=json.loads(r.stdout)
    if 'error' in report:raise ValueError(report['error'])
    return [Path(s) for s in report['paths']]

def test():
    # Kill only our own disposable worker during staging. No output may be published.
    import hashlib
    before=hashlib.sha256(sample.read_bytes()).digest()
    scratch=root/'interrupted'
    scratch.mkdir()
    job=dict(op='OCR',paths=[str(sample)],folder=str(scratch),dpi=300,lang='eng')
    with subprocess.Popen([str(exe)],stdin=subprocess.PIPE,stdout=subprocess.PIPE) as proc:
        proc.stdin.write(json.dumps(job).encode())
        proc.stdin.close()
        try:
            limit=time.monotonic()+30
            while not list(scratch.glob('.docforge-*.tmp')):
                assert proc.poll() is None and time.monotonic()<limit
                time.sleep(.01)
        finally:
            if proc.poll() is None:
                proc.kill()
            proc.wait()
    assert not list(scratch.glob('*.pdf')) and before==hashlib.sha256(sample.read_bytes()).digest()
    recovered=call('OCR',folder=str(scratch),lang='eng')[0]
    assert 'Annual' in PdfReader(recovered).pages[0].extract_text()
    print('Interrupted staging, original integrity and retry OK')

    from test_advanced import fixture
    full=root/'full.pdf'
    fixture(full)
    subset=call('Compress',[full],mode='Subset fonts')[0]
    assert subset.stat().st_size < full.stat().st_size
    print('Font subsetting and verification OK')
    src=Image.open('.local/scan.png').convert('RGB')
    sources=[]
    for fmt in ['PNG','JPEG','BMP','TIFF','WEBP']:
        image=root/('Source.'+fmt)
        src.save(image,fmt)
        sources.append(image)
        if fmt!='BMP':
            out=call('Image format',[image],format=fmt)[0]
            with Image.open(out) as check: assert max(check.size)==144 and check.format==fmt
    result=call('Images to PDF',sources)[0]
    assert len(PdfReader(result).pages)==5
    print('Image matrix and multi-image PDF OK')
    for fmt in ['PNG','JPEG','TIFF','WEBP']:
        out=call('Page images',format=fmt,range='1')[0]
        with Image.open(out) as check:assert check.format==fmt and check.size==(1200,1540)
    print('PDF to image matrix OK')
    def pixels(path):
        with pdfium.PdfDocument(path) as doc:
            return [doc[i].render(scale=1).to_pil().tobytes() for i in range(len(doc))]
    optimized=call('Compress',mode='Lossless')[0]
    assert pixels(optimized)==pixels(sample)
    print('Lossless raster equality OK')
    out=call('Compare',[sample,optimized])[0].read_text('utf8')
    assert out.count('None')==3 and '+++' not in out
    print('Compare report OK')
    out=call('Create field',text='Name',fieldType='Text',style=dict(x=.1,y=.8,w=.2,h=.04))[0]
    values={'Name':'/Example'}
    out=call('Fill',[out],text=json.dumps(values))[0]
    assert json.loads(call('Export fields',[out])[0].read_text('utf8'))==values
    print('JSON round trip OK')
    out=call('Edit',marks=[dict(page=1,kind='Ink',points=[[0,0],[.2,.4],[1,1]],x=.1,y=.1,w=.3,h=.12)])[0]
    assert pixels(out)[0]!=pixels(sample)[0]
    print('Ink rendering OK')
    for language in ['hin','ori']:
        out=call('OCR',[sources[0]],lang=language)[0]
        assert len(PdfReader(out).pages)==1
        print(language,'model load and export OK, accuracy not assessed')
    out=call('Split',step=1)
    assert len(out)==3
    doc=call('Merge',out)[0]
    assert pixels(doc)==pixels(sample)
    print('Split merge pixel equality OK')
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as name:
    root=Path(name)
    test()



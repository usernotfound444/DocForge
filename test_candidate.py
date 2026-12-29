from pathlib import Path
import json, tempfile, os, hashlib, subprocess
from pypdf import PdfReader


exe=Path(os.environ['LOCALAPPDATA'])/'DocForge/engine/forge/forge.exe'
sample=Path('.local/Annual review.pdf').resolve()
before=hashlib.sha256(sample.read_bytes()).hexdigest()
with tempfile.TemporaryDirectory() as temp:
    root=Path(temp)
    def call(op,files=None,fail='',**extra):
        job=dict(paths=list(map(str,files or [sample])),op=op,folder=temp,dpi=144,quality=80)
        result=subprocess.run([exe],input=json.dumps(job|extra).encode(),capture_output=True,timeout=45,check=True)
        out=json.loads(result.stdout)
        if fail:
            assert fail in out.get('error',''),out
            return
        assert 'error' not in out,out
        return out
    masks=[dict(page=1,kind='Redact',x=0,y=.10,w=1,h=.16)]
    call('Redact',fail='Source changed',digest='a'*64,marks=masks)
    call('Redact',fail='Open the source',marks=masks)
    call('Compress',mode='Subset fonts',fail='No eligible')
    call('Rotate',angle=90,name='bad:name',fail='Unsafe output')
    call('OCR',corners='0,0 100,100 100,0 0,100',fail='convex')
    assert not list(root.iterdir())
    proof=call('Compress',mode='Lossless',preview=2)
    assert proof['index']==2 and proof['count']==3 and not list(root.iterdir())
    copy=Path(call('Redact',digest=before,marks=masks)['paths'][0])
    pdf=PdfReader(copy)
    assert len(pdf.pages)==3 and all(len(p.images)==1 and not p.extract_text() and '/Annots' not in p for p in pdf.pages)
    assert pdf.pages[0].images[0].image.crop((0,155,1200,400)).getbbox() is None
    assert not subprocess.check_output(['pdftotext',copy,'-']).strip()
    changed=Path(call('Replace text',text='Annual',replacement='Yearly',partial=True)['paths'][0])
    assert 'Yearly review' in PdfReader(changed).pages[0].extract_text()
    comp=call('Compare',[sample,changed])
    assert 'Extracted text changed' in comp['notes']
    fixed=call('OCR',[Path('.local/scan.png').resolve()],corners='0,0 100,0 100,100 0,100')
    assert 'Annual' in fixed['notes']
    assert hashlib.sha256(sample.read_bytes()).hexdigest()==before
    print('Installed stale source, malformed corners, invalid name, subset refusal, preview cleanup, independent masking, edit, comparison, OCR and source integrity passed')

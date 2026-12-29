"""Create local synthetic documents and measure actual installed-worker wall times."""
import sys,subprocess,json,time,hashlib
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from pypdf import PdfReader
import pypdfium2 as pdfium
import psutil
from concurrent.futures import ThreadPoolExecutor

root=Path('.local').resolve()
root.mkdir(exist_ok=True)
sample=root/'Annual review.pdf'

def fixture():
    c=Canvas(str(sample),pagesize=(600,770),pageCompression=0)
    c.setAuthor("DocForge sample")
    for i in range(3):
        def text(x,y,value,pt=14,color='#242344',font='Helvetica'):
            c.setFont(font,pt)
            c.setFillColor(HexColor(color))
            c.drawString(x,y,value)
        text(48,710,'NORTHWIND    /    RESEARCH',13,'#6050c0','Helvetica-Bold')
        text(478,710,'20'+str(25+i)+'     /     0'+str(i+1),11)
        c.setStrokeColor(HexColor('#e2e2ef'))
        c.line(48,688,552,688)
        text(48,610,['Annual review','Field notes','Looking ahead'][i],48,'#292249','Helvetica-Bold')
        text(48,575,'How shared workspaces support local teams',19,'#656381')
        c.setFillColor(HexColor('#efedff'))
        c.roundRect(48,290,504,242,15,fill=1,stroke=0)
        text(68,495,'Workspace visits by month',17,'#302663','Helvetica-Bold')
        for k,v in enumerate([45,74,52,89,68,101,112,83,120,125,108,140]):
            c.setFillColor(HexColor('#6c5ade' if k!=11 else '#18ae99'))
            c.roundRect(71+39*k,342,24,v-i*7,4,fill=1,stroke=0)
            text(78+39*k,318,'JFMAMJJASOND'[k],10)
        text(48,235,'Findings',21,'#302663','Helvetica-Bold')
        text(48,200,'Participation grew in the second half of the year. Teams used the')
        text(48,178,'shared rooms for workshops, weekly meetings and quiet study.')
        text(48,156,'The next survey will focus on accessibility and travel time.')
        text(48,52,'SYNTHETIC EXAMPLE    /    DOCFORGE',10,'#75728a')
        c.showPage()
    c.save()

def main(exe):
    fixture()
    original=hashlib.sha256(sample.read_bytes()).digest()
    t=time.perf_counter()
    with pdfium.PdfDocument(sample) as doc:
        pic=doc[0].render(scale=2).to_pil().copy()
    print('PDFium open + first page 144 DPI ms',round((time.perf_counter()-t)*1000,2))
    png=root/'scan.png'
    pic.save(png)
    def job(op,**kw):
        params=dict(op=op,paths=[str(sample)],mode='Lossless',dpi=144,quality=80,angle=90)
        params.update(kw)
        start=time.perf_counter()
        child=subprocess.Popen([exe],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        data,err=child.communicate(json.dumps(params).encode(),timeout=75)
        if not data:raise RuntimeError(err)
        r=json.loads(data)
        if 'error' in r:raise RuntimeError(r['error'])
        print(op,'elapsed',round(time.perf_counter()-start,3),'worker',r['seconds'],'bytes',r['before'],r['after'],r['notes'][:40].encode('ascii','replace'),flush=True)
        return Path(r['paths'][0])
    compressed=job('Compress')
    assert 'Annual review' in PdfReader(compressed).pages[0].extract_text()
    ocr=job('OCR',paths=[str(png)])
    assert 'Annual' in PdfReader(ocr).pages[0].extract_text()
    job('Word')
    job('Excel')
    job('PowerPoint')
    job('Create field',fieldType='Checkbox',text='Agree',style=dict(x=.1,y=.6,w=.1,h=.1))
    job('Redact',digest=original.hex(),marks=[dict(kind='Redact',x=0,y=.1,w=1,h=.16,page=1)])
    with ThreadPoolExecutor(2) as pool:
        outputs=list(pool.map(job,['Rotate','Rotate']))
    assert len(set(outputs))==2 and all(PdfReader(f).pages[0].rotation==90 for f in outputs)
    assert hashlib.sha256(sample.read_bytes()).digest()==original
    for p in psutil.process_iter(['name']):
        if p.info['name'].lower()=='docforge.exe':
            print('App tree working set bytes',sum(item.memory_info().rss for item in [p]+p.children(recursive=True) if item.is_running()))

if __name__=='__main__':
    if len(sys.argv)>1:main(sys.argv[1])
    else:fixture()

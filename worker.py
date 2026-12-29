"""One request per process. Paths come from the desktop file picker."""
import sys, json, re, os, io, time, uuid, difflib, math, datetime, hashlib
from pathlib import Path
import pikepdf as q
import pdfops, advanced
from office import TextOnly,office
import pypdfium2 as pdfium
from PIL import Image, ImageOps, ImageDraw, ImageFilter, ImageChops, ImageSequence
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import ImageReader
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

ROOT=Path(sys.executable).parent.parent if getattr(sys,'frozen',False) else Path(__file__).parent/'src-tauri/engine'
Image.MAX_IMAGE_PIXELS=32_000_000
def require(ok,message):
    if not ok: raise ValueError(message)

def selection(spec,n):
    if not spec.strip(): return list(range(n))
    result=[]
    for token in spec.split(','):
        require(re.fullmatch(r'\s*\d+\s*(-\s*\d+)?\s*',token),'Use page ranges like 1-4, 7')
        a,*end=map(int,token.split('-'))
        b=end[0] if end else a
        require(1<=a<=b<=n and len(result)+b-a<10000,'Invalid or oversized page range')
        result.extend(range(a-1,b))
    return result

def source(path,password=''):
    pdf=q.open(path,password=password,attempt_recovery=False)
    require(not pdf.is_encrypted or pdf.owner_password_matched,'Owner password required for encrypted exports')
    require(0<len(pdf.pages)<=10000,'Expected 1–10,000 pages')
    return pdf

def render(doc,i,dpi):
    page=doc[i]
    w,h=page.get_size()
    require(0<w*h*(dpi/72)**2<=32000000 and max(w,h)*dpi/72<32000,'Page too large. Reduce DPI.')
    bitmap=page.render(scale=dpi/72)
    im=bitmap.to_pil().convert('RGB')
    bitmap.close()
    page.close()
    return im,(w,h)

def savepdf(pdf,path,enc=False):
    pdf.remove_unreferenced_resources()
    pdf.save(path,compress_streams=True,recompress_flate=True,object_stream_mode=q.ObjectStreamMode.generate,encryption=enc)

def pixels(im,rect):
    x,y,w,h=[float(rect[k]) for k in ('x','y','w','h')]
    require(w>0 and h>0 and x>=0 and y>=0 and x+w<=1.00001 and y+h<=1.00001,'Rectangle outside page')
    return (int(x*im.width),int(y*im.height),min(im.width,math.ceil((x+w)*im.width)),min(im.height,math.ceil((y+h)*im.height)))

def redaction(doc,marks,path,dpi,sanitize=False):
    require((marks or sanitize) and all(m['kind']=='Redact' and 1<=m['page']<=len(doc) for m in marks),'Select redaction regions first')
    new=q.Pdf.new()
    hashes=[]
    for i in range(len(doc)):
        im,(w,h)=render(doc,i,dpi)
        for m in marks:
            if m['page']==i+1: ImageDraw.Draw(im).rectangle(pixels(im,m),fill='black')
        raw=im.tobytes()
        hashes.append(hashlib.sha256(raw).digest())
        page=new.add_blank_page(page_size=(w,h))
        obj=new.make_stream(raw,Type=q.Name.XObject,Subtype=q.Name.Image,Width=im.width,Height=im.height,ColorSpace=q.Name.DeviceRGB,BitsPerComponent=8)
        page.Resources=q.Dictionary(XObject=q.Dictionary(Im=obj))
        page.Contents=new.make_stream(f'q {w:.6f} 0 0 {h:.6f} 0 0 cm /Im Do Q'.encode())
    savepdf(new,path)
    with q.open(path) as check,pdfium.PdfDocument(path) as independent:
        require(not check.attachments and '/Info' not in check.trailer and '/Prev' not in check.trailer and set(check.Root.keys())=={'/Pages','/Type'} and len(check.pages)==len(doc),'Unsafe catalog')
        for i,page in enumerate(check.pages):
            require('/Annots' not in page and len(page.get_images())==1 and not independent[i].get_textpage().count_chars(),'Unexpected content')
            raw=page.Resources.XObject.Im.read_bytes()
            require(hashlib.sha256(raw).digest()==hashes[i],'Pixel verification failed')

def font(text=''):
    if any(0x900<=ord(c)<0xc00 for c in text):
        if 'Indic' not in pdfmetrics.getRegisteredFontNames():
            folder=Path(os.environ['WINDIR'])/'Fonts'
            face=next((folder/f for f in ['Nirmala.ttf','Nirmala.ttc'] if (folder/f).is_file()),None)
            require(face,'Enable Nirmala UI in Windows Fonts to embed Indic OCR text')
            pdfmetrics.registerFont(TTFont('Indic',str(face),subfontIndex=0))
        return 'Indic'
    if 'Local' not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont('Local',str(Path(os.environ['WINDIR'])/'Fonts/arial.ttf')))
    return 'Local'

def scan(im,j):
    import tesserocr as t
    lang=j.get('lang','eng')
    require(re.fullmatch('[a-z_+]+',lang),'Invalid language')
    folder=str(ROOT/'tessdata')
    if j.get('corners','').strip(): im=advanced.rectify(im,j['corners'])
    if j.get('deskew'):
        import statistics
        def score(angle):
            a=preview.rotate(angle,fillcolor=255)
            rows=list(ImageOps.invert(a).resize((1,a.height),Image.Resampling.BOX).get_flattened_data())
            return statistics.pvariance(rows)
        preview=im.convert('L')
        preview.thumbnail((850,850))
        best=max(range(-10,11),key=lambda x:score(x/2))/2
        if best and score(best)>1.06*score(0): im=im.rotate(best,resample=Image.Resampling.BICUBIC,fillcolor='white',expand=True)
    if j.get('trim'):
        box=im.convert('L').point(lambda v:255 if v<190 else 0).getbbox()
        if box: im=im.crop((max(0,box[0]-12),max(0,box[1]-12),min(im.width,box[2]+12),min(im.height,box[3]+12)))
    if j.get('auto'):
        with t.PyTessBaseAPI(path=folder,lang='osd',psm=t.PSM.OSD_ONLY) as osd:
            osd.SetImage(im)
            info=osd.DetectOrientationScript()
            if info and info['orient_conf']>=5: im=im.rotate(info['orient_deg'],expand=True)
    work=ImageOps.autocontrast(im.convert('L')) if j.get('enhance') else im
    if j.get('noise'): work=work.filter(ImageFilter.MedianFilter(3))
    if j.get('threshold'): work=work.point(lambda x:255 if x>150 else 0)
    with t.PyTessBaseAPI(path=folder,lang=lang,psm=t.PSM.AUTO) as api:
        api.SetImage(work)
        text=api.GetUTF8Text()
        conf=api.MeanTextConf()
        words=[]
        it=api.GetIterator()
        if it:
            for item in t.iterate_level(it,t.RIL.WORD):
                try:
                    word=item.GetUTF8Text(t.RIL.WORD)
                    if word: words.append((word,item.BoundingBox(t.RIL.WORD)))
                except RuntimeError: continue
        return im,text,conf,words

def raster(out,frames,j,notes):
    c=Canvas(str(out),pageCompression=1)
    for im,(w,h) in frames:
        words=[]
        if j['op']=='OCR':
            im,text,conf,words=scan(im,j)
            notes.append(f'Confidence {conf}%\n{text}')
            if (w>h)!=(im.width>im.height): w,h=h,w
            if j.get('trim') or j.get('deskew') or j.get('corners','').strip(): h=w*im.height/im.width
        c.setPageSize((w,h))
        data=im
        if j['op']=='Compress':
            data=io.BytesIO()
            im.save(data,format='JPEG',quality=j['quality'],optimize=True)
            data.seek(0)
        c.drawImage(ImageReader(data),0,0,w,h)
        for word,(l,t,r,b) in words:
            height=max(1,(b-t)*h/im.height)
            obj=c.beginText(l*w/im.width,h-b*h/im.height)
            obj.setFont(font(word),height)
            obj.setTextRenderMode(3)
            obj.setHorizScale(max(1,100*(r-l)*w/im.width/max(.01,pdfmetrics.stringWidth(word,font(word),height))))
            obj.textOut(word+' ')
            c.drawText(obj)
        c.showPage()
    c.save()

def overlays(pdf,marks,design=None):
    for m in marks:
        page=pdf.pages[m['page']-1]
        if page.rotation: page.flatten_rotation()
        l,b,r,t=map(float,page.cropbox)
        W,H=r-l,t-b
        require(0<=m['x']<1 and 0<=m['y']<1 and m['w']>0 and m['h']>0 and m['x']+m['w']<=1.000001 and m['y']+m['h']<=1.000001,'Invalid object bounds')
        require(0<=m.get('alpha',1)<=1 and 1<=m.get('size',16)<=512,'Check opacity or font size')
        x,y,w,h=m['x']*W,(1-m['y']-m['h'])*H,m['w']*W,m['h']*H
        kind=m['kind']
        text=m.get('text','')
        if kind=='Note':
            if '/Annots' not in page: page.Annots=q.Array()
            page.Annots.append(pdf.make_indirect(q.Dictionary(Type=q.Name.Annot,Subtype=q.Name.Text,Rect=[l+x,b+y,l+x+w,b+y+h],Contents=text,T='DocForge',NM='DocForge-'+uuid.uuid4().hex)))
            continue
        buf=io.BytesIO()
        c=Canvas(buf,pagesize=(W,H))
        color=HexColor(m.get('color','#4338ca'))
        c.setFillColor(color)
        c.setStrokeColor(color)
        c.setFillAlpha(m.get('alpha',1))
        c.setStrokeAlpha(m.get('alpha',1))
        c.setLineWidth(2)
        c.translate(x+w/2,y+h/2)
        c.rotate(m.get('angle',0))
        c.translate(-w/2,-h/2)
        if kind=='Image':
            with Image.open(m['image']) as picture:
                c.drawImage(ImageReader(picture.copy()),0,0,w,h,mask='auto')
        elif kind=='Fill color': c.rect(0,0,w,h,stroke=0,fill=1)
        elif kind=='Box': c.rect(0,0,w,h)
        elif kind=='Highlight': c.rect(0,0,w,h,stroke=0,fill=1)
        elif kind=='Ink':
            p=c.beginPath()
            for k,(a,b) in enumerate(m['points']):
                (p.moveTo if not k else p.lineTo)(a*w,(1-b)*h)
            c.drawPath(p)
        elif kind in ['Line','Underline','Strike','Arrow']:
            level=h/2 if kind=='Strike' else 0
            c.line(0,level,w,level)
            if kind=='Arrow':
                c.line(w,0,w-9,5)
                c.line(w,0,w-9,-5)
        else:
            name=m.get('font','Helvetica')
            size=m.get('size',16)
            c.setFont(name,size)
            align=m.get('align','Left')
            {'Left':c.drawString,'Center':c.drawCentredString,'Right':c.drawRightString}[align]({'Left':0,'Center':w/2,'Right':w}[align],h-size,text)
        c.showPage()
        c.save()
        with q.open(io.BytesIO(buf.getvalue())) as layer:
            place=page.add_underlay if design=='Background' else page.add_overlay
            tag=place(layer.pages[0],q.Rectangle(l,b,r,t))
            if design: page.Resources.XObject[tag].DocForgeDesign=q.String(design)

def fields(pdf,values):
    require('/AcroForm' in pdf.Root and '/XFA' not in pdf.Root.AcroForm,'Requires standard AcroForm')
    found=set()
    for f in pdf.Root.AcroForm.Fields:
        name=str(f.get('/T',''))
        if name not in values: continue
        v=str(values[name])
        pdfops.validate_field(f,v)
        if f.FT==q.Name.Btn:
            buttons=f.get('/Kids',[f])
            require(any('/'+v in b.AP.N for b in buttons),'Use a valid button state')
            for b in buttons: b.AS=q.Name('/'+v) if '/'+v in b.AP.N else q.Name.Off
            f.V=q.Name('/'+v)
        elif f.FT in [q.Name.Tx,q.Name.Ch]:
            if f.FT==q.Name.Ch: require(v in map(str,f.Opt),'Unknown choice')
            f.V=q.String(v)
        else: raise ValueError('Unsupported field')
        found.add(name)
    require(found==set(values) and found,'Unknown field name')
    pdf.Root.AcroForm.NeedAppearances=True
    pdf.generate_appearance_streams()

def edit_strings(pdf,ids,old,new,partial=False):
    require(old and all(32<=ord(c)<=126 for c in old+new),'Use printable ASCII text')
    count=0
    for i in set(ids):
        page=pdf.pages[i]
        ops=[]
        supported=False
        stack=[]
        for op in q.parse_content_stream(page):
            name=str(op.operator)
            if name=='q':
                stack.append(supported)
            elif name=='Q':
                supported=stack.pop() if stack else False
            elif name=='gs':
                state=page.Resources.ExtGState[op.operands[0]]
                if '/Font' in state: supported=False
            elif name=='Tf':
                f=page.Resources.Font[op.operands[0]]
                standard=re.fullmatch(r'/(?:Helvetica|Courier)(?:-Bold|-Oblique|-BoldOblique)?|/Times-(?:Roman|Bold|Italic|BoldItalic)',str(f.get('/BaseFont','')))
                supported=bool(standard and str(f.Subtype)=='/Type1' and '/ToUnicode' not in f and str(f.get('/Encoding','')) in ('/WinAnsiEncoding','/StandardEncoding',''))
                if (str(f.Subtype)=='/TrueType' and f.get('/Encoding')==q.Name.WinAnsiEncoding
                        and '/ToUnicode' not in f and '/FontDescriptor' in f
                        and not int(f.FontDescriptor.get('/Flags',0))&4):
                    first=int(f.get('/FirstChar',256))
                    widths=f.get('/Widths',[])
                    supported=all(0<=ord(c)-first<len(widths) and widths[ord(c)-first]>0 for c in new)
            if supported:
                replacement=pdfops.edit_run(op,old.encode(),new.encode(),partial)
                count+=int(op is not replacement)
                op=replacement
            ops.append(op)
        page.Contents=pdf.make_stream(q.unparse_content_stream(ops))
    require(count,'No matching supported text run found')
    return count


def frames(paths):
    for path in paths:
        with Image.open(path) as im:
            for frame in ImageSequence.Iterator(im):
                a=ImageOps.exif_transpose(frame).convert('RGBA')
                rgb=Image.new('RGB',a.size,'white')
                rgb.paste(a,mask=a.getchannel('A'))
                yield rgb,(rgb.width*.48,rgb.height*.48)

def preview(j):
    """Process a private, temporary output and return one bounded page for review."""
    import base64,tempfile
    allowed={'Edit','Replace text','Replace image','Merge','Split','Extract','Delete',
             'Duplicate','Reverse','Rotate','Blank','Insert','Replace pages','Remove blanks',
             'Crop','Resize','Two up','Booklet','Compress','Watermark','Background',
             'Remove design','Redact','Sanitize','Visual report','Flatten','Fill','Create field',
             'Edit field','Images to PDF','Text to PDF','HTML to PDF','OCR'}
    require(j['op'] in allowed,'Preview unavailable')
    index=int(j['preview'])
    with tempfile.TemporaryDirectory(prefix='DocForge-preview-') as directory:
        report=run(j|dict(folder=directory,name='Preview',preview=0))
        paths=report['paths']
        total=0
        data=None
        for path in paths:
            with pdfium.PdfDocument(path) as doc:
                if total<index<=total+len(doc):
                    page=doc[index-total-1]
                    dpi=min(144,1000*72/max(page.get_size()))
                    page.close()
                    image,_=render(doc,index-total-1,dpi)
                    buffer=io.BytesIO()
                    image.save(buffer,'PNG')
                    data=base64.b64encode(buffer.getvalue()).decode('ascii')
                total+=len(doc)
        require(data is not None,'Preview page out of range')
        return dict(image=data,count=total,index=index,before=report['before'],after=report['after'])

def run(j):
    if j.get('preview'):return preview(j)
    start=time.monotonic()
    require(os.name=='nt','Windows required for non-replacing rename')
    paths=list(map(Path,j['paths']))
    op=j['op']
    first=Path(j['folder'])/'Scan.png' if op=='Scan page' else paths[0]
    pw=j.get('password','')
    notes=[]
    outputs=[]
    directory=Path(j.get('folder') or first.parent)
    require(re.match(r'^[A-Za-z]:[\\/]',str(directory)) and ':' not in str(directory)[2:],'Select a local drive folder')
    target=directory.resolve()
    for protected in ('WINDIR','ProgramFiles','ProgramFiles(x86)','ProgramData'):
        if os.environ.get(protected):
            require(not target.is_relative_to(Path(os.environ[protected]).resolve()),'Choose an unprotected export folder')
    require(not target.is_relative_to(ROOT.resolve()),'Cannot write into engine folder')
    require(str(target)[1:3]==':\\' and target.is_dir() and not target.is_relative_to(Path(os.environ['WINDIR']).resolve()),'Choose a writable export folder')
    name=j.get('name') or '{file} - {tool}'
    name=name.replace('{file}',first.stem).replace('{tool}',op)
    require(re.fullmatch(r'[^<>:"/\\|?*\x00-\x1f]{1,190}',name) and not Path(name).is_reserved(),'Unsafe output name')
    if op=='Redact': name+=' REDACTED'
    def emit(ext,write,label='',password=''):
        require(re.fullmatch('[a-z0-9]+',ext),'Invalid extension')
        tmp=target/('.docforge-'+uuid.uuid4().hex+'.tmp')
        with tmp.open('xb'): pass
        try:
            write(tmp)
            require(tmp.stat().st_size>0,'Empty output')
            if ext=='pdf':
                with q.open(tmp,password=password,attempt_recovery=False) as check:
                    require(len(check.pages)>0 and not check.check_pdf_syntax(),'PDF validation failed')
            elif ext in ('png','jpeg','webp','tiff'):
                with Image.open(tmp) as image:
                    require(image.format==ext.upper(),'Image format mismatch')
                    image.verify()
            elif ext in ('docx','xlsx','pptx'):
                import zipfile
                with zipfile.ZipFile(tmp) as z:
                    require('[Content_Types].xml' in z.namelist() and z.testzip() is None,'Office output validation failed')
            with tmp.open('r+b') as handle: os.fsync(handle.fileno())
            for k in range(10000):
                dest=target/(name+label+(f' ({k})' if k else '')+'.'+ext)
                try:
                    os.rename(tmp,dest) # Windows refuses existing files
                    outputs.append(str(dest))
                    return
                except FileExistsError: continue
            raise ValueError('Too many duplicates')
        finally: tmp.unlink(missing_ok=True)
    dpi=int(j.get('dpi',144))
    require(36<=dpi<=600,'DPI must be 36–600')
    if op in ['Edit','Watermark','Background','Replace image']:
        for mark in j.get('marks',[])+[j.get('style',{})]:
            if mark.get('image'):
                path=Path(mark['image'])
                require(str(path)[1:3]==':\\' and path.suffix.lower() in ['.png','.jpg','.jpeg'] and path.is_file(),'Choose a local JPEG or PNG')
                with Image.open(path) as check: check.verify()
    if op in ['Sign with certificate','Validate signatures','Scan page']:
        import subprocess
        runner=Path(os.environ['LOCALAPPDATA'])/'DocForgeExtras/Scripts/python.exe'
        require(runner.is_file(),'Optional engine missing. See ENGINE_SETUP.md for DocForgeExtras.')
        signing=op=='Sign with certificate'
        if signing:
            cert=Path(j['cert'])
            require(str(cert)[1:3]==':\\' and cert.suffix.lower() in ['.pfx','.p12'] and cert.is_file(),'Choose a local PKCS#12 file')
            require(j['secret'] and re.fullmatch('[A-Za-z][A-Za-z0-9_-]{0,62}',j['text'] or 'DocForgeSignature'),'Use a protected certificate and a simple field name')
        def extra(tmp):
            data=dict(op=op,path=str(first),output=str(tmp),field=j.get('text',''),cert=j['cert'] if signing else '',secret=j['secret'] if signing else '')
            r=subprocess.run([str(runner),'-I',str(ROOT/'addons.py')],input=json.dumps(data).encode(),capture_output=True,creationflags=0x08000000,timeout=300)
            require(r.returncode==0 and r.stdout,'Add-on failed. Check the optional engine installation.')
            report=json.loads(r.stdout)
            require('error' not in report,report.get('error'))
            notes.append(report['notes'])
        if op=='Scan page':
            require(j.get('folder'),'Choose an export folder')
            emit('png',extra)
        else:
            with source(first,pw) as inp: require(not inp.is_encrypted,'Encrypted signature operation unsupported')
            if signing: emit('pdf',extra)
            else: extra('')
    elif op=='Office to PDF':
        emit('pdf',lambda path:office(first,path))
    elif op=='Copy with name':
        import shutil
        require(first.suffix.lower() in ['.pdf','.png','.jpg','.jpeg','.bmp','.tiff','.tif','.webp','.txt'],'Document extension required')
        emit(first.suffix.lower()[1:],lambda path:shutil.copyfile(first,path),password=pw)
    elif op=='Images to PDF' or (op=='OCR' and first.suffix.lower()!='.pdf'):
        emit('pdf',lambda path:raster(path,frames(paths),j,notes))
    elif op=='Image format':
        im=next(frames(paths))[0]
        width=j.get('width',0)
        if width: im.thumbnail((width,width))
        fmt=j['format']
        require(fmt in ('PNG','JPEG','TIFF','WEBP'),'Unsupported format')
        emit(fmt.lower(),lambda path:im.save(path,format=fmt,quality=j['quality']))
    elif op in ['Text to PDF','HTML to PDF']:
        import textwrap
        def write(path):
            c=Canvas(str(path),pagesize=(612,792))
            y=750
            content=first.read_text('utf-8-sig')
            if op=='HTML to PDF':
                parser=TextOnly()
                parser.feed(content)
                content=''.join(parser.parts)
            for line in content.splitlines():
                for s in textwrap.wrap(line,70) or ['']:
                    c.setFont(font(s),10)
                    c.drawString(40,y,s)
                    y-=14
                    if y<40: c.showPage(); y=750
            c.save()
        emit('pdf',write)
    elif op=='Save text': emit('txt',lambda path:path.write_text(j['text'],'utf8'))
    else:
        with source(first,pw) as pdf:
            pages=pdf.pages
            n=len(pages)
            ids=selection(j.get('range',''),n)
            def output(doc=pdf,label='',enc=False):
                emit('pdf',lambda path:savepdf(doc,path,enc),label,enc.user if enc else '')
            if op=='Compress' and j.get('mode') in ['Lossless','Images only']:
                notes.append(f'{advanced.share_resources(pdf)} duplicate content, font or graphics resources consolidated.')
                notes.append(pdfops.optimize(pdf,dpi,j.get('quality',75),j['mode']=='Images only'))
                output()
            elif op=='Compress' and j.get('mode')=='Subset fonts':
                notes.append(advanced.subset_fonts(pdf))
                def checked_subset(tmp):
                    savepdf(pdf,tmp)
                    with pdfium.PdfDocument(first,password=pw) as old, pdfium.PdfDocument(tmp) as new:
                        require(len(old)==len(new),'Page count changed')
                        for i in range(len(old)):
                            def fingerprint(document):
                                image,box=render(document,i,144)
                                text=document[i].get_textpage().get_text_bounded()
                                return box,hashlib.sha256(image.tobytes()).digest(),text
                            require(fingerprint(old)==fingerprint(new),f'Font verification failed on page {i+1}')
                emit('pdf',checked_subset)
            elif op=='Export fields':
                data={str(f.T):(str(f.get('/V','')).removeprefix('/') if f.get('/FT')==q.Name.Btn else str(f.get('/V',''))) for f in pdf.Root.AcroForm.Fields if f.get('/FT')!=q.Name.Sig and '/T' in f}
                emit('json',lambda path:path.write_text(json.dumps(data,ensure_ascii=False,indent=2),'utf8'))
            elif op=='Inspect':
                info={'metadata':{str(k):str(v)[:500] for k,v in pdf.docinfo.items()},'attachments':list(pdf.attachments.keys()),'fields':{},'signatures':[],'active entries':sorted(set(str(k) for obj in pdf.objects if isinstance(obj,q.Dictionary) for k in obj.keys() if k in ['/JS','/JavaScript','/AA','/OpenAction','/OCProperties','/EmbeddedFiles','/XFA']))}
                for f in pdf.Root.get('/AcroForm',{}).get('/Fields',[]):
                    key=str(f.get('/T',''))
                    if f.get('/FT')==q.Name.Sig: info['signatures'].append([key,'Present' if '/V' in f else 'Empty'])
                    else: info['fields'][key]=(str(f.get('/V','')).removeprefix('/') if f.get('/FT')==q.Name.Btn else str(f.get('/V','')))
                info['first selected page images']=list(pages[ids[0]].get_images().keys())
                notes.append(json.dumps(info,ensure_ascii=False,indent=2))
            elif op=='Attachment':
                emit('bin',lambda path:path.write_bytes(pdf.attachments[j['text']].get_file().read_bytes()))
            elif op=='Extract images':
                for i in ids:
                    for k,obj in enumerate(pages[i].get_images().values()):
                        emit('png',lambda path:q.PdfImage(obj).as_pil_image().save(path,'PNG'),f' {i+1}-{k+1}')
                require(outputs,'No direct page images found')
            elif op in ['OCR','Redact','Sanitize','Visual report','Page images','Word','Excel','PowerPoint','Extract text','Compare','Remove blanks'] or (op=='Compress' and j.get('mode')!='Lossless'):
                data=first
                if op=='Redact' and j.get('digest'):
                    data=first.read_bytes()
                    require(hashlib.sha256(data).hexdigest()==j['digest'],'Source changed since preview. Reopen it and review all masks.')
                with pdfium.PdfDocument(data,password=pw) as doc:
                    def pictures():
                        for i in ids: yield render(doc,i,dpi)
                    def read(d,i): return d[i].get_textpage().get_text_bounded()
                    if op=='Sanitize': emit('pdf',lambda path:redaction(doc,[],path,dpi,True))
                    elif op=='Redact': emit('pdf',lambda path:redaction(doc,j['marks'],path,dpi))
                    elif op=='Visual report':
                        require(len(paths)==2,'Open exactly two PDFs')
                        with source(paths[1],pw),pdfium.PdfDocument(paths[1],password=pw) as other:
                            def comparison():
                                for i in range(max(n,len(other))):
                                    a=render(doc,i,96)[0] if i<n else Image.new('RGB',(1,1))
                                    b=render(other,i,96)[0] if i<len(other) else Image.new('RGB',(1,1))
                                    im=pdfops.diff_image(a,b)
                                    yield im,(im.width*.75,im.height*.75)
                            emit('pdf',lambda path:raster(path,comparison(),j,notes))
                    elif op in ['Compress','OCR']: emit('pdf',lambda path:raster(path,pictures(),j,notes))
                    elif op=='Remove blanks':
                        for i in reversed(sorted(set(ids))):
                            if render(doc,i,72)[0].convert('L').getextrema()[0]>=253: del pages[i]
                        output()
                    elif op=='Page images':
                        fmt=j['format']
                        require(fmt in ['PNG','TIFF','JPEG','WEBP'],'Unsupported format')
                        for i,(im,_) in zip(ids,pictures()): emit(fmt.lower(),lambda path:im.save(path,format=fmt,quality=j['quality']),f' {i+1}')
                    elif op=='PowerPoint':
                        from pptx import Presentation
                        slides=Presentation()
                        for im,_ in pictures():
                            slide=slides.slides.add_slide(slides.slide_layouts[6])
                            buf=io.BytesIO()
                            im.save(buf,'PNG')
                            scale=min(slides.slide_width/im.width,slides.slide_height/im.height)
                            w,h=int(im.width*scale),int(im.height*scale)
                            slide.shapes.add_picture(buf,(slides.slide_width-w)//2,(slides.slide_height-h)//2,w,h)
                        emit('pptx',slides.save)
                    elif op=='Compare':
                        with source(paths[1],pw),pdfium.PdfDocument(paths[1],password=pw) as other:
                            for i in range(max(n,len(other))):
                                if i>=min(n,len(other)): notes.append(f'Page {i+1} added' if i>=n else f'Page {i+1} removed');continue
                                a,b=render(doc,i,96)[0],render(other,i,96)[0]
                                box=ImageChops.difference(a,b).getbbox() if a.size==b.size else 'dimensions'
                                left,right=read(doc,i),read(other,i)
                                category=advanced.change_type(left,right,box)
                                notes.append(f'Page {i+1} · {category} · visual difference bounds at 96 DPI: {box}\n'+'\n'.join(difflib.unified_diff(left.splitlines(),right.splitlines(),lineterm='')))
                            emit('txt',lambda path:path.write_text('\n'.join(notes),'utf8'))
                    else:
                        texts=[read(doc,i) for i in ids]
                        if op=='Word':
                            from docx import Document
                            word=Document()
                            for k,s in enumerate(texts):
                                if k: word.add_page_break()
                                word.add_paragraph(s)
                            emit('docx',word.save)
                        elif op=='Excel':
                            from xlsxwriter import Workbook
                            buf=io.BytesIO()
                            book=Workbook(buf)
                            for i,s in zip(ids,texts):
                                sheet=book.add_worksheet()
                                for row,line in enumerate(s.splitlines(),1):
                                    for col,value in enumerate(re.split(r'\s{2,}|\t',line),1):
                                        sheet.write_string(row-1,col-1,value)
                            book.close()
                            emit('xlsx',lambda path:path.write_bytes(buf.getvalue()))
                        else: emit('txt',lambda path:path.write_text('\n\f\n'.join(texts),'utf8'))
            elif op=='Split':
                step=int(j['step'])
                require(step>0,'Set pages per file')
                for k in range(0,len(ids),step):
                    part=q.Pdf.new()
                    part.pages.extend([pages[i] for i in ids[k:k+step]])
                    output(part,f' {1+k//step}')
            elif op in ['Booklet','Two up','Resize']:
                out=q.Pdf.new()
                order=ids[:]
                if op=='Booklet':
                    order+=[None]*((-len(order))%4)
                    order=[x for k in range(0,len(order)//2,2) for x in [order[-1-k],order[k],order[k+1],order[-2-k]]]
                cols=1 if op=='Resize' else 2
                w,h=j['width'],j['height']
                for k,i in enumerate(order):
                    if k%cols==0: sheet=out.add_blank_page(page_size=(w*cols,h))
                    if i is not None: sheet.add_overlay(pages[i],q.Rectangle(w*(k%cols),0,w*(k%cols+1),h))
                output(out)
            else:
                enc=False
                if op in ['Merge','Insert','Replace pages']:
                    require(len(paths)>1,'Add another PDF')
                    at=n if op=='Merge' else ids[0]
                    if op=='Replace pages':
                        for i in sorted(set(ids),reverse=True): del pages[i]
                        at=min(ids)
                    for path in paths[1:]:
                        with source(path,pw) as extra:
                            for page in extra.pages: pages.insert(at,page);at+=1
                elif op in ['Extract','Reverse','Delete','Duplicate']:
                    selected_ids=set(ids)
                    order={'Extract':ids,'Reverse':list(reversed(range(n))),'Delete':[i for i in range(n) if i not in selected_ids],'Duplicate':[i for i in range(n) for _ in range(1+int(i in selected_ids))]}[op]
                    require(order,'Cannot delete all pages')
                    selected=[pages[i] for i in order]
                    del pages[:]
                    pages.extend(selected)
                elif op=='Blank':
                    page=pdf.add_blank_page()
                    pages.insert(ids[0],page)
                    del pages[-1]
                elif op=='Rotate':
                    for i in ids: pages[i].rotate(int(j['angle']),relative=True)
                elif op=='Crop':
                    for i in ids:
                        l,b,r,t=map(float,pages[i].cropbox)
                        m=j['margin']
                        require(0<=2*m<min(r-l,t-b),'Invalid margin')
                        pages[i].CropBox=q.Array([l+m,b+m,r-m,t-m])
                elif op=='Edit': overlays(pdf,j['marks'])
                elif op=='Replace text':
                    count=edit_strings(pdf,ids,j['text'],j['replacement'],j.get('partial',False))
                    notes.append(f'{count} text operators updated. Check spacing and overflow.')
                elif op in ['Watermark','Background']:
                    overlays(pdf,[dict(j['style'],page=i+1,text=j['text'].replace('{page}',str(i+1)).replace('{pages}',str(n)).replace('{date}',datetime.date.today().isoformat())) for i in ids],op)
                elif op=='Remove design': pdfops.remove_design(pdf,ids)
                elif op=='Edit field': pdfops.edit_field(pdf,j['text'],j['replacement'],j['change'])
                elif op=='Replace image':
                    page=pages[ids[0]]
                    images=page.get_images()
                    require(j['text'] in images,'Enter a direct XObject resource name, for example /Im1')
                    obj=images[j['text']]
                    require(obj.get('/Subtype')==q.Name.Image,'Not an image')
                    im=next(frames([j['style']['image']]))[0]
                    new=pdf.make_stream(im.tobytes(),Type=q.Name.XObject,Subtype=q.Name.Image,Width=im.width,Height=im.height,BitsPerComponent=8,ColorSpace=q.Name.DeviceRGB)
                    res=q.Dictionary(page.Resources)
                    res.XObject=q.Dictionary(res.XObject)
                    require(j['text'] in res.XObject,'Nested images unsupported')
                    res.XObject[j['text']]=new
                    page.Resources=res
                elif op=='Clear notes':
                    for page in pages:
                        if '/Annots' in page: page.Annots=q.Array([a for a in page.Annots if not str(a.get('/NM','')).startswith('DocForge-')])
                elif op=='Create field':
                    kind=j['fieldType']
                    namefield=j['text']
                    require(re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,62}',namefield),'Use a unique simple field name starting with a letter')
                    if '/AcroForm' not in pdf.Root: pdf.Root.AcroForm=pdf.make_indirect(q.Dictionary(Fields=q.Array()))
                    acro=pdf.Root.AcroForm
                    require('/XFA' not in acro and not any(f.get('/T')==namefield for f in acro.Fields),'XFA or duplicate field')
                    page=pages[ids[0]]
                    require(not page.rotation and list(page.mediabox)[:2]==[0,0],'Requires unrotated zero origin')
                    w,h=map(float,page.mediabox[2:])
                    m=j['style']
                    l,b,r,t=m['x']*w,(1-m['y']-m['h'])*h,(m['x']+m['w'])*w,(1-m['y'])*h
                    require(0<=l<r<=w and 0<=b<t<=h,'Check field position')
                    buf=io.BytesIO()
                    c=Canvas(buf,pagesize=(w,h))
                    form=c.acroForm
                    args=dict(name=namefield,x=l,y=b)
                    if kind=='Checkbox':form.checkbox(**args,size=min(r-l,t-b))
                    elif kind=='Radio':
                        choices=j['replacement'].split('|')
                        require(2<=len(choices)<=20 and len(set(choices))==len(choices) and
                                all(re.fullmatch('[A-Za-z0-9_-]{1,40}',x) and x!='Off' for x in choices),
                                'Enter 2 to 20 unique simple states separated by |')
                        gap=(r-l)/len(choices)
                        size=min(gap*.8,t-b)
                        require(size>=5,'Increase the field width or height')
                        for index,value in enumerate(choices):
                            form.radio(name=namefield,x=l+gap*index,y=b,size=size,
                                       value=value,selected=index==0)
                    elif kind=='Dropdown':
                        choices=j['replacement'].split('|')
                        require(len(choices)>1,'Separate two or more choices with |')
                        form.choice(**args,width=r-l,height=t-b,options=choices,value=choices[0])
                    else:form.textfield(**args,width=r-l,height=t-b)
                    c.showPage()
                    c.save()
                    with q.open(io.BytesIO(buf.getvalue())) as layer:
                        template=layer.Root.AcroForm
                        temp=template.Fields[0]
                        if '/P' in temp: del temp.P
                        for widget in temp.get('/Kids',[]):
                            if '/P' in widget: del widget.P
                        field=pdf.copy_foreign(temp)
                        if kind=='Date': field.DocForgeDate=True; field.MaxLen=10
                        if kind=='Signature':
                            field.FT=q.Name.Sig
                            for k in ['/V','/DV','/MaxLen']:
                                if k in field: del field[k]
                        if '/Kids' not in field: field.P=page.obj
                        if '/DR' in template and '/DR' not in acro: acro.DR=pdf.copy_foreign(layer.make_indirect(template.DR))
                        if '/DA' not in acro: acro.DA=q.String('/Helv 12 Tf 0 g')
                        acro.Fields.append(field)
                        if '/Annots' not in page: page.Annots=q.Array()
                        for widget in field.get('/Kids',[field]):
                            widget.P=page.obj
                            page.Annots.append(widget)
                elif op=='Fill': fields(pdf,json.loads(j['text']))
                elif op=='Flatten':
                    require('/XFA' not in pdf.Root.get('/AcroForm',{}),'XFA unsupported')
                    pdf.generate_appearance_streams()
                    pdf.flatten_annotations()
                elif op=='Protect':
                    owner,user=j['owner'],j['user']
                    require(owner and user and owner!=user and max(len(v.encode()) for v in (owner,user))<=127,'Enter different open and owner passwords up to 127 bytes')
                    enc=q.Encryption(owner=owner,user=user,R=6,allow=q.Permissions(extract=j['copy'],print_lowres=j['print'],print_highres=j['print'],modify_other=False,modify_annotation=False,modify_form=False))
                elif op=='Unlock': require(pdf.is_encrypted,'Already unlocked')
                elif op=='Strip metadata':
                    if '/Info' in pdf.trailer: del pdf.trailer.Info
                    if '/Metadata' in pdf.Root: del pdf.Root.Metadata
                elif op!='Compress': raise ValueError('Unknown tool')
                output(enc=enc)
    return dict(paths=outputs,notes='\n'.join(notes)[:500000],before=sum(p.stat().st_size for p in paths),after=sum(Path(p).stat().st_size for p in outputs),seconds=round(time.monotonic()-start,3))

def memory_limit():
    """Apply a 2 GiB process commit limit before opening any documents."""
    import ctypes as c
    kernel=c.WinDLL("kernel32",use_last_error=True)
    kernel.CreateJobObjectW.restype=c.c_void_p
    job=c.c_void_p(kernel.CreateJobObjectW(None,None))
    # JOBOBJECT_EXTENDED_LIMIT_INFORMATION, Windows x64
    limits=c.create_string_buffer(144)
    c.c_uint32.from_buffer(limits,16).value=0x100
    c.c_uint64.from_buffer(limits,112).value=2*1024**3
    if not job or not kernel.SetInformationJobObject(job,9,limits,144) or not kernel.AssignProcessToJobObject(job,c.c_void_p(-1)):
        raise c.WinError(c.get_last_error())

if __name__=='__main__':

    try:
        memory_limit()
        request=json.loads(sys.stdin.buffer.read(16000000))
        if request.get('op')=='Redact':
            require(re.fullmatch('[0-9a-f]{64}',request.get('digest','')),'Open the source and wait for it to finish loading before redacting')
        result=run(request)
    except Exception as e: result={'error':str(e)[:500] or type(e).__name__}
    print(json.dumps(result),flush=True)



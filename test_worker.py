import unittest,tempfile,secrets,shutil,subprocess
from worker import *
from pypdf import PdfReader
from reportlab.lib.pagesizes import letter
class Checks(unittest.TestCase):
    def test_radio(self):
        args=dict(fieldType='Radio',text='Team',style=dict(x=.1,y=.5,w=.3,h=.05))
        with self.assertRaises(ValueError):
            self.file('Create field',replacement='A|A',**args)
        created=self.file('Create field',replacement='East|West',**args)
        result=self.file('Fill',[created],text='{"Team":"West"}')
        reader=PdfReader(result)
        self.assertEqual(reader.get_fields()['Team']['/V'],'/West')
        self.assertEqual([a.get_object()['/AS'] for a in reader.pages[0]['/Annots']],['/Off','/West'])
        with self.assertRaises(ValueError):
            self.file('Fill',[created],text='{"Team":"Other"}')
    def test_preview(self):
        import base64
        files=set(self.root.iterdir())
        result=run(dict(paths=[self.path],op='Split',step=2,preview=3))
        self.assertEqual(result['count'],4)
        self.assertTrue(base64.b64decode(result['image']).startswith(b'\x89PNG'))
        self.assertEqual(files,set(self.root.iterdir()))
    def test_stale_mask(self):
        with self.assertRaisesRegex(Exception,'Source changed'):
            self.do('Redact',marks=[self.mark],digest='0'*64)

    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.path=self.root/'résumé 文.pdf'
        c=Canvas(str(self.path),pagesize=letter)
        c.setAuthor('Classified')
        for i in range(4):
            c.setFont('Helvetica',24)
            c.drawString(60,720,'PRIVATE CODE')
            c.drawString(60,600,f'Document number {i}')
            c.showPage()
        c.save()
        self.pic=self.root/'view.png'
        with pdfium.PdfDocument(self.path) as doc: render(doc,0,144)[0].save(self.pic)
        self.mark=dict(kind='Redact',page=1,x=.05,y=.04,w=.6,h=.08)
    def do(self,op,paths=None,**kw):
        j=dict(paths=paths or [self.path],op=op,mode='Balanced',dpi=144,quality=75,format='PNG',width=400,height=600,angle=90,margin=20,step=2)
        r=run(j|kw)
        print(op,r['seconds'],r['before'],r['after'],flush=True)
        return r
    def file(self,*a,**kw):return Path(self.do(*a,**kw)['paths'][0])
    def test_org(self):
        for op,count in [('Merge',8),('Insert',8),('Replace pages',6),('Reverse',4),('Extract',2),('Delete',2),('Duplicate',6),('Rotate',4),('Crop',4),('Resize',2),('Booklet',2),('Two up',1),('Blank',5),('Remove blanks',4)]:
            with self.subTest(op=op):
                doc=PdfReader(self.file(op,[self.path]*2,range='1-2'))
                self.assertEqual(len(doc.pages),count)
                if op=='Rotate': self.assertEqual(doc.pages[0].rotation,90)
        self.assertEqual(len(self.do('Split')['paths']),2)
    def test_redact(self):
        path=self.file('Redact',marks=[self.mark|dict(page=i+1) for i in range(4)])
        self.assertNotIn(b'PRIVATE',path.read_bytes())
        doc=PdfReader(path)
        self.assertFalse(doc.metadata)
        for p in doc.pages:
            self.assertFalse(p.extract_text())
            self.assertEqual(p.images[0].image.getpixel((150,135)),(0,0,0))
        if shutil.which('pdftotext'): self.assertNotIn(b'PRIVATE',subprocess.check_output(['pdftotext',str(path),'-']))
    def test_protect(self):
        a,b=secrets.token_hex(),secrets.token_hex()
        encrypted=self.file('Protect',owner=a,user=b,copy=False,print=False)
        with self.assertRaises(ValueError):self.file('Unlock',[encrypted],password=b)
        self.assertFalse(PdfReader(self.file('Unlock',[encrypted],password=a)).is_encrypted)
    def test_conversion(self):
        for op in ['Page images','Word','Excel','PowerPoint','Extract text','Compare','Compress']:
            with self.subTest(op=op): self.assertTrue(self.file(op,[self.path]*2).exists())
        self.assertIn('PRIVATE',PdfReader(self.file('Compress',mode='Lossless')).pages[0].extract_text())
        self.file('Image format',[self.pic])
        self.file('Extract images',[self.file('Images to PDF',[self.pic])])
        self.file('Text to PDF',[self.file('Extract text')])
    def test_ocr(self):
        out=self.do('OCR',[self.pic])
        self.assertIn('PRIVATE',out['notes'])
        self.assertIn('PRIVATE',PdfReader(out['paths'][0]).pages[0].extract_text())
    def test_edit(self):
        path=self.file('Replace text',text='PRIVATE CODE',replacement='Updated')
        self.assertIn('Updated',PdfReader(path).pages[0].extract_text())
        self.assertNotIn('PRIVATE',PdfReader(path).pages[0].extract_text())
        edited=self.file('Edit',marks=[self.mark|dict(kind=k,text='Signed',image=str(self.pic)) for k in ['Text','Note','Image']])
        p=PdfReader(edited).pages[0]
        self.assertTrue(p.images and p.annotations and 'Signed' in p.extract_text())
        self.assertFalse(PdfReader(self.file('Clear notes',[edited])).pages[0].annotations)
        self.assertFalse(PdfReader(self.file('Strip metadata')).metadata)
        self.file('Watermark',style=self.mark|dict(kind='Text'),text='{page}')
    def test_form(self):
        c=Canvas(str(self.path))
        c.acroForm.textfield(name='Town',x=50,y=200)
        c.showPage()
        c.save()
        filled=self.file('Fill',text=json.dumps({'Town':'City'}))
        self.assertEqual(PdfReader(filled).get_fields()['Town']['/V'],'City')
        self.assertFalse(PdfReader(self.file('Flatten',[filled])).get_fields())
    def test_create_fields(self):
        for kind in ['Text','Checkbox','Dropdown','Signature']:
            with self.subTest(kind=kind):
                path=self.file('Create field',fieldType=kind,text='Address',style=self.mark,replacement='A|B')
                self.assertIn('Address',PdfReader(path).get_fields())
                self.assertIn('Address',self.do('Inspect',[path])['notes'])
    def test_replace_image(self):
        path=self.file('Images to PDF',[self.pic])
        name=json.loads(self.do('Inspect',[path])['notes'])['first selected page images'][0]
        out=self.file('Replace image',[path],text=name,style=dict(image=self.pic))
        self.assertTrue(PdfReader(out).pages[0].images)
    def test_scan_options(self):
        self.assertIn('PRIVATE',self.do('OCR',[self.pic],auto=True,trim=True,deskew=True,noise=True,enhance=True)['notes'])
    def test_indic_embedding(self):
        if not any((Path(os.environ['WINDIR'])/'Fonts'/f).is_file() for f in ['Nirmala.ttf','Nirmala.ttc']):
            self.skipTest('Nirmala UI unavailable')
        text='\u0915 \u0b15'
        src=self.root/'indic.txt'
        src.write_text(text,'utf8')
        self.assertIn(text,PdfReader(self.file('Text to PDF',[src])).pages[0].extract_text())
    def test_html(self):
        path=self.root/'example.html'
        path.write_text('<h1>Example header</h1><script>invisible</script><p>Example body</p>')
        text=PdfReader(self.file('HTML to PDF',[path])).pages[0].extract_text()
        self.assertIn('Example body',text)
        self.assertNotIn('invisible',text)
    def test_failed_staging(self):
        before=self.path.read_bytes()
        with self.assertRaises(ValueError):self.file('Redact',marks=[self.mark|dict(x=3)])
        self.assertEqual(self.path.read_bytes(),before)
        self.assertFalse(list(self.root.glob('.docforge-*.tmp')))
    def test_sanitize(self):
        with q.open(self.path,allow_overwriting_input=True) as pdf:
            pdf.attachments['example.txt']=b'Private attachment'
            pdf.Root.OpenAction=q.Dictionary(S=q.Name.GoTo,D=[pdf.pages[0].obj,q.Name.Fit])
            pdf.save(self.path)
        clean=self.file('Sanitize')
        with q.open(clean) as p:
            self.assertFalse(p.attachments or '/OpenAction' in p.Root or '/Info' in p.trailer)
            self.assertEqual(len(p.pages),4)
            self.assertEqual(len(p.pages[0].get_images()),1)
    def test_layers(self):
        styled=self.file('Background',style=self.mark|dict(kind='Fill color',color='#FF0000'),text='')
        marked=self.file('Watermark',[styled],text='Sample',style=self.mark|dict(kind='Text'))
        self.assertIn('Sample',PdfReader(marked).pages[0].extract_text())
        restored=self.file('Remove design',[marked])
        with pdfium.PdfDocument(restored) as new,pdfium.PdfDocument(self.path) as old,pdfium.PdfDocument(styled) as background:
            raw=lambda doc:render(doc,0,90)[0].tobytes()
            self.assertEqual(raw(new),raw(old))
            self.assertNotEqual(raw(background),raw(old))
    def test_rotated_overlay(self):
        rotated=self.file('Rotate')
        edited=self.file('Edit',[rotated],marks=[self.mark|dict(kind='Text',text='Overlay')])
        self.assertIn('Overlay',PdfReader(edited).pages[0].extract_text())
        with pdfium.PdfDocument(edited) as new,pdfium.PdfDocument(rotated) as old:
            self.assertEqual(new[0].get_size(),old[0].get_size())
    def test_field_constraints(self):
        d=self.file('Create field',fieldType='Date',text='Date',style=self.mark)
        with self.assertRaises(ValueError): self.file('Fill',[d],text=json.dumps({'Date':'2026-02-30'}))
        v=self.file('Fill',[d],text=json.dumps({'Date':'2026-12-27'}))
        r=self.file('Edit field',[v],text='Date',change='Rename',replacement='DueDate')
        self.assertIn('DueDate',PdfReader(r).get_fields())
        frozen=self.file('Edit field',[r],text='DueDate',change='Read only',replacement='')
        with self.assertRaises(ValueError): self.file('Fill',[frozen],text=json.dumps({'DueDate':'2026-01-01'}))
    def test_image_optimization(self):
        c=Canvas(str(self.path),pagesize=letter)
        c.drawImage(str(self.pic),0,0,500,650)
        c.drawString(36,700,'Preserved text')
        c.showPage()
        c.save()
        out=self.file('Compress',mode='Images only',dpi=72)
        self.assertIn('Preserved text',PdfReader(out).pages[0].extract_text())
        self.assertLess(max(PdfReader(out).pages[0].images[0].image.size),1584)
    def test_dedup(self):
        from pdfops import optimize
        pdf=q.Pdf.new()
        for _ in range(2):
            page=pdf.add_blank_page()
            obj=pdf.make_stream(b'123',Type=q.Name.XObject,Subtype=q.Name.Image,Width=1,Height=1,BitsPerComponent=8,ColorSpace=q.Name.DeviceRGB)
            page.Resources=q.Dictionary(XObject=q.Dictionary(A=obj))
        optimize(pdf,144,75,False)
        self.assertEqual(pdf.pages[0].Resources.XObject.A.objgen,pdf.pages[1].Resources.XObject.A.objgen)
    def test_differences(self):
        changed=self.file('Replace text',text='PRIVATE CODE',replacement='Revised')
        out=self.file('Visual report',[self.path,changed])
        self.assertEqual(len(PdfReader(out).pages),4)
        with pdfium.PdfDocument(out) as doc:
            image=render(doc,0,96)[0]
            self.assertTrue(any(r>180 and g<80 for r,g,b in image.crop((0,0,500,180)).get_flattened_data()))
    def test_partial_and_kerning(self):
        with q.open(self.path,allow_overwriting_input=True) as pdf:
            pdf.pages[0].Contents=pdf.make_stream(b'BT /F1 12 Tf 12 120 Td [(Exam) -90 (ple test)] TJ ET')
            pdf.save(self.path)
        with self.assertRaises(ValueError):
            self.file('Replace text',text='Example',replacement='wrong',partial=True)
        out=self.file('Replace text',text='test',replacement='updated',partial=True)
        with q.open(out) as pdf:
            self.assertIn(b'-90',pdf.pages[0].Contents.read_bytes())
        self.assertIn('updated',PdfReader(out).pages[0].extract_text())

    def test_positioned_text(self):
        with q.open(self.path,allow_overwriting_input=True) as pdf:
            pdf.pages[0].Contents=pdf.make_stream(b'BT /F1 12 Tf 12 120 Td [(Exam)(ple)] TJ ET')
            pdf.save(self.path)
        out=self.file('Replace text',text='Example',replacement='Replaced')
        self.assertIn('Replaced',PdfReader(out).pages[0].extract_text())
    def test_protected_directory(self):
        for path in [os.environ['WINDIR'],os.environ['ProgramFiles'],'//example.invalid/path']:
            with self.assertRaises(ValueError):self.file('Rotate',folder=path)
    def test_limits(self):
        for spec in ['0','2-1','4-5','1,','1-1000000000']:
            with self.assertRaises(ValueError):selection(spec,4)
        self.assertNotEqual(self.file('Rotate'),self.file('Rotate'))
        self.path.write_bytes(b'%PDF-1.3 broken')
        with self.assertRaises(q.PdfError): self.file('Rotate')
    def test_large(self):
        pdf=q.Pdf.new()
        for _ in range(1000): pdf.add_blank_page()
        pdf.save(self.path)
        self.assertEqual(len(PdfReader(self.file('Extract',range='999-1000')).pages),2)
if __name__=='__main__':unittest.main()


import unittest,tempfile,secrets,shutil,subprocess
from worker import *
from pypdf import PdfReader
from reportlab.lib.pagesizes import letter
class Checks(unittest.TestCase):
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

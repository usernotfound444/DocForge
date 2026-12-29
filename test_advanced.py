"""Generated fonts and pages only. No machine font or private PDF required."""
from pathlib import Path
from tempfile import TemporaryDirectory
from io import BytesIO
import unittest
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
import pikepdf as q
from PIL import Image,ImageDraw
import advanced
from worker import run


def fixture(path,rights=0):
    names=['.notdef','A']+['extra'+str(i) for i in range(400)]
    fb=FontBuilder(1000,isTTF=True)
    fb.setupGlyphOrder(names)
    fb.setupCharacterMap({65:'A',**{0x400+i:g for i,g in enumerate(names[2:])}})
    shapes={}
    for i,name in enumerate(names):
        pen=TTGlyphPen(None)
        pen.moveTo((0,0))
        pen.lineTo((250,700-i))
        pen.lineTo((500,0))
        pen.closePath()
        shapes[name]=pen.glyph()
    fb.setupGlyf(shapes)
    fb.setupHorizontalMetrics({g:(600,0) for g in names})
    fb.setupHorizontalHeader(ascent=800,descent=-200)
    fb.setupNameTable(dict(familyName='ForgeTest',styleName='Regular',psName='ForgeTest'))
    fb.setupOS2(sTypoAscender=800,sTypoDescender=-200,usWinAscent=800,usWinDescent=200,fsType=rights)
    fb.setupPost()
    buf=BytesIO()
    fb.save(buf)
    raw=buf.getvalue()
    with q.Pdf.new() as pdf:
        desc=pdf.make_indirect(q.Dictionary(Type=q.Name.FontDescriptor,FontName=q.Name.ForgeTest,
            Flags=32,Ascent=800,Descent=-200,CapHeight=700,StemV=80,FontBBox=[0,-200,600,800],
            ItalicAngle=0,FontFile2=pdf.make_stream(raw,Length1=len(raw))))
        font=pdf.make_indirect(q.Dictionary(Type=q.Name.Font,Subtype=q.Name.TrueType,
            BaseFont=q.Name.ForgeTest,Encoding=q.Name.WinAnsiEncoding,FontDescriptor=desc,
            Widths=[600],FirstChar=65,LastChar=65))
        for i in range(2):
            page=pdf.add_blank_page(page_size=(120,120))
            page.Resources=q.Dictionary(Font=q.Dictionary(F=font))
            page.Contents=pdf.make_stream(b'BT /F 36 Tf 20 20 Td (AAA) Tj ET')
        pdf.save(path)


class Advanced(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/'sample.pdf'
    def subset(self):
        return Path(run(dict(op='Compress',mode='Subset fonts',paths=[self.path]))['paths'][0])
    def test_subset(self):
        fixture(self.path)
        out=self.subset()
        self.assertLess(out.stat().st_size,self.path.stat().st_size)
        with q.open(out) as pdf:
            stream=pdf.pages[0].Resources.Font.F.FontDescriptor.FontFile2
            with TTFont(BytesIO(stream.read_bytes())) as font:
                self.assertIn(65,font.getBestCmap())
                self.assertNotIn(1024,font.getBestCmap())
    def test_restricted(self):
        for rights in (2,4,256,512):
            fixture(self.path,rights)
            with self.assertRaisesRegex(ValueError,'No eligible'):
                self.subset()
            self.assertEqual(list(self.path.parent.iterdir()),[self.path])
    def test_resources(self):
        fixture(self.path)
        with q.open(self.path) as pdf:
            for p in pdf.pages:
                p.Resources.ExtGState=q.Dictionary(G=pdf.make_indirect(q.Dictionary(Type=q.Name.ExtGState,OP=True)))
            self.assertEqual(advanced.share_resources(pdf),2)
            self.assertEqual(pdf.pages[0].Contents.objgen,pdf.pages[1].Contents.objgen)
    def test_corners(self):
        im=Image.new('RGB',(200,200),'black')
        ImageDraw.Draw(im).polygon([(30,20),(170,20),(190,180),(10,180)],fill='white')
        corrected=advanced.rectify(im,'15,10 85,10 95,90 5,90')
        self.assertEqual(corrected.size,(180,161))
        self.assertEqual(corrected.crop((3,3,177,158)).convert('L').getextrema(),(255,255))
        for spec in ('0 0','0 0 100 100 0 100 100 0','0,0 0,0 0,0 0,0','nan 0 100 0 100 100 0 100'):
            with self.assertRaises(ValueError):advanced.rectify(im,spec)
    def test_changes(self):
        self.assertIn('Spacing',advanced.change_type('one two','one\ntwo',True))
        self.assertIn('Rendering',advanced.change_type('x','x',True))
        self.assertIn('without',advanced.change_type('a','b',None))

if __name__=='__main__': unittest.main()

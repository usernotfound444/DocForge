"""Conservative PDF resource optimization, scan rectification and change reports."""
from hashlib import sha256
from io import BytesIO
from math import dist, isfinite
import re
from PIL import Image
import pikepdf as q


def share_resources(pdf):
    """Share byte-identical streams and leaf dictionaries without following references."""
    seen = {}
    count = 0
    def intern(key, obj):
        nonlocal count
        if not obj.is_indirect:
            return obj
        match = seen.setdefault(key, obj)
        count += int(obj.objgen != match.objgen)
        return match

    for page in pdf.pages:
        content = page.obj.get('/Contents')
        if isinstance(content, q.Stream) and set(content.keys()) <= {'/Length','/Filter'}:
            if content.get('/Filter') in (None, q.Name.FlateDecode):
                key = ('content',str(content.get('/Filter')),sha256(content.read_raw_bytes()).digest())
                page.Contents = intern(key,content)
        resources = q.Dictionary(page.Resources)
        for category in ('/Font','/ExtGState'):
            if category not in resources:
                continue
            entries = q.Dictionary(resources[category])
            for name,obj in list(entries.items()):
                if not isinstance(obj,q.Dictionary):
                    continue
                if category=='/Font' and obj.get('/Subtype')!=q.Name.Type1:
                    continue
                if all(isinstance(v,(q.Name,int,bool)) for v in obj.values()):
                    entries[name] = intern((category,obj.unparse(resolved=True)),obj)
            resources[category]=entries
        page.Resources=resources
    return count


def subset_fonts(pdf):
    """Keep the complete WinAnsi repertoire, including unused codes for future edits."""
    from fontTools.ttLib import TTFont
    from fontTools import subset
    from reportlab.pdfbase._fontdata import WinAnsiEncoding
    from fontTools.agl import toUnicode
    if any(k in pdf.Root for k in ('/AcroForm','/Perms')):
        raise ValueError('Font subsetting requires a static PDF without forms or signatures')
    names=set(filter(None,WinAnsiEncoding))
    codes={ord(c) for name in names for c in toUnicode(name)}
    changed=saved=0
    cache={}
    for page in pdf.pages:
        fonts=page.Resources.get('/Font',{})
        for font in fonts.values():
            if (font.get('/Subtype')!=q.Name.TrueType or font.get('/Encoding')!=q.Name.WinAnsiEncoding
                    or re.match('/[A-Z]{6}\\+',str(font.get('/BaseFont','')))):
                continue
            desc=font.get('/FontDescriptor')
            if desc is None or '/FontFile2' not in desc or int(desc.get('/Flags',0))&4:
                continue
            stream=desc.FontFile2
            if set(stream.keys())-{'/Length','/Length1','/Filter'} or stream.get('/Filter') not in (None,q.Name.FlateDecode):
                continue
            if not 0<int(stream.get('/Length1',0))<=16*1024**2:
                continue
            raw=stream.read_bytes()
            if len(raw)!=stream.Length1:
                continue
            key=sha256(raw).digest()
            if key not in cache:
                with TTFont(BytesIO(raw),recalcTimestamp=False) as tt:
                    if ('OS/2' not in tt or tt['OS/2'].fsType not in (0,8)
                            or 'glyf' not in tt or 'fvar' in tt or 'DSIG' in tt and tt['DSIG'].usNumSigs):
                        continue
                    opts=subset.Options()
                    opts.glyph_names=True
                    opts.notdef_outline=True
                    opts.name_IDs=['*']
                    opts.name_languages=['*']
                    tool=subset.Subsetter(options=opts)
                    tool.populate(unicodes=codes,glyphs=names.intersection(tt.getGlyphOrder()))
                    tool.subset(tt)
                    buf=BytesIO()
                    tt.save(buf)
                    data=buf.getvalue()
                if len(data)>=len(raw):
                    continue
                new=pdf.make_stream(data,Length1=len(data))
                prefix=''.join(chr(65+n%26) for n in sha256(data).digest()[:6])
                cache[key]=(new,prefix)
                saved+=len(raw)-len(data)
            replacement,prefix=cache[key]
            descriptor=q.Dictionary(desc)
            descriptor.FontFile2=replacement
            descriptor.FontName=q.Name('/'+prefix+'+'+str(font.BaseFont)[1:])
            font.FontDescriptor=pdf.make_indirect(descriptor)
            font.BaseFont=descriptor.FontName
            changed+=1
    if not changed:
        raise ValueError('No eligible full, editable WinAnsi TrueType fonts. Try Lossless instead.')
    return f'{changed} font resources subset. {saved:,} uncompressed font bytes removed.'


def rectify(image, spec):
    """Map normalized corners in clockwise order to a rectangle via a homography."""
    try:
        values=[float(v)/100 for v in re.split(r'[,\s]+',spec.strip())]
    except ValueError:
        values=[]
    if len(values)!=8 or not all(isfinite(v) and 0<=v<=1 for v in values):
        raise ValueError('Enter four x,y pairs in percent, clockwise from top left')
    pts=[(x*image.width,y*image.height) for x,y in zip(values[::2],values[1::2])]
    a,b,c,d=pts
    for p,r,s in zip(pts,pts[1:]+[a],pts[2:]+[a,b]):
        if (r[0]-p[0])*(s[1]-p[1])-(r[1]-p[1])*(s[0]-p[0])<=1:
            raise ValueError('Use a convex page boundary in clockwise order')
    w=round(max(dist(a,b),dist(c,d)))
    h=round(max(dist(a,d),dist(b,c)))
    if min(w,h)<16 or w*h>32_000_000:
        raise ValueError('Page boundary too small or too large')
    dx,dy=b[0]-c[0],b[1]-c[1]
    ex,ey=d[0]-c[0],d[1]-c[1]
    sx,sy=a[0]-b[0]+c[0]-d[0],a[1]-b[1]+c[1]-d[1]
    det=dx*ey-ex*dy
    g,k=(sx*ey-ex*sy)/det,(dx*sy-sx*dy)/det
    coeff=tuple(v for i in (0,1) for v in
                (((1+g)*b[i]-a[i])/w,((1+k)*d[i]-a[i])/h,a[i]))+(g/w,k/h)
    return image.transform((w,h),Image.Transform.PERSPECTIVE,coeff,Image.Resampling.BICUBIC,fillcolor='white')


def change_type(before,after,box):
    if before==after:
        return 'Rendering changed with matching text' if box else 'No detected text or pixel changes'
    if before.split()==after.split():
        return 'Spacing or line breaks changed'
    return 'Extracted text changed' if box else 'Text changed without a visible difference'

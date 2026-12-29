"""Conservative operations on page resources with no object-stream guessing."""
from io import BytesIO
from hashlib import sha256
from datetime import date
import re
import pikepdf as q
from PIL import Image, ImageChops

# Only rewrite self-contained 8-bit gray/RGB bitmaps. ICC, Decode arrays,
# transparency masks, external references and tagged images are left intact.
PLAIN = {'/Type','/Subtype','/Width','/Height','/BitsPerComponent',
         '/ColorSpace','/Length','/Filter','/DecodeParms','/Interpolate'}
def optimize(pdf, dpi, quality, lossy):
    if not 1 <= quality <= 100:
        raise ValueError('JPEG quality must be between 1 and 100')
    seen = {}
    duplicates = changed = 0
    for page in pdf.pages:
        if '/XObject' not in page.Resources:
            continue
        # Detach inherited dictionaries before modifying shared entries.
        resources = q.Dictionary(page.Resources)
        objects = q.Dictionary(resources.XObject)
        box = page.mediabox
        unit = float(page.obj.get('/UserUnit', 1))
        extent = int(max(float(box[2])-float(box[0]),float(box[3])-float(box[1]))*unit*dpi/72)
        for key,obj in list(objects.items()):
            if (obj.get('/Subtype') != q.Name.Image or set(obj.keys()) - PLAIN
                    or obj.get('/BitsPerComponent') != 8
                    or str(obj.get('/ColorSpace')) not in ('/DeviceRGB','/DeviceGray')
                    or obj.Width*obj.Height > 32000000 or min(obj.Width,obj.Height)<1):
                continue
            # Normalize only when the stored original is larger.
            raw = obj.read_raw_bytes()
            if lossy and extent>0 and min(obj.Width,obj.Height)>=48:
                im = q.PdfImage(obj).as_pil_image().copy()
                if im.mode in ('RGB','L'):
                    im.thumbnail((extent,extent),Image.Resampling.LANCZOS)
                    buf = BytesIO()
                    im.save(buf,'JPEG',quality=quality,optimize=True)
                    if len(buf.getvalue()) < len(raw):
                        raw = buf.getvalue()
                        new = pdf.make_stream(raw,Type=q.Name.XObject,Subtype=q.Name.Image,
                            Filter=q.Name.DCTDecode,Width=im.width,Height=im.height,
                            BitsPerComponent=8,ColorSpace=obj.ColorSpace)
                        if '/Interpolate' in obj:
                            new.Interpolate=obj.Interpolate
                        objects[key]=obj=new
                        changed+=1
            if '/DecodeParms' in obj or isinstance(obj.get('/Filter'),q.Array):
                continue
            attrs=tuple((k,str(obj.get(k))) for k in sorted(PLAIN-{'/Length'}))
            fingerprint=(attrs,sha256(raw).digest())
            previous=seen.setdefault(fingerprint,obj)
            if previous.objgen != obj.objgen:
                objects[key]=previous
                duplicates+=1
        resources.XObject=objects
        page.Resources=resources
    return f'{changed} image replacements, {duplicates} duplicate image references consolidated.'

def remove_design(pdf,ids):
    removed=0
    for i in set(ids):
        page=pdf.pages[i]
        targets={name for name,obj in page.Resources.get('/XObject',{}).items()
                 if obj.get('/Subtype')==q.Name.Form and str(obj.get('/DocForgeDesign','')) in ('Watermark','Background')}
        if not targets:
            continue
        ops=[]
        for op in q.parse_content_stream(page):
            if str(op.operator)=='Do' and str(op.operands[0]) in targets:
                removed+=1
            else:
                ops.append(op)
        page.Contents=pdf.make_stream(q.unparse_content_stream(ops))
    if not removed:
        raise ValueError('No identifiable DocForge 1.1 design layers on selected pages')

def edit_field(pdf,old,new,action):
    form=pdf.Root.get('/AcroForm')
    if form is None or '/XFA' in form:
        raise ValueError('Requires a standard AcroForm')
    matches=[f for f in form.Fields if str(f.get('/T',''))==old]
    if len(matches)!=1 or matches[0].get('/FT')==q.Name.Sig:
        raise ValueError('Choose one non-signature field')
    field=matches[0]
    if action=='Rename':
        if not re.fullmatch('[a-zA-Z][a-zA-Z0-9_-]{0,62}',new) or any(str(f.get('/T',''))==new for f in form.Fields):
            raise ValueError('Use a unique simple field name')
        field.T=q.String(new)
    else:
        bit={'Require':2,'Optional':2,'Read only':1,'Editable':1}[action]
        flags=int(field.get('/Ff',0))
        field.Ff=flags|bit if action in ['Require','Read only'] else flags&~bit

def validate_field(field,value):
    if int(field.get('/Ff',0)) & 1:
        raise ValueError('Cannot fill a read-only field')
    if field.get('/DocForgeDate') and value:
        if date.fromisoformat(value).isoformat()!=value:
            raise ValueError('Use YYYY-MM-DD')
    if field.get('/MaxLen') and len(value)>int(field.MaxLen):
        raise ValueError('Value exceeds field length')

def diff_image(left,right):
    # Red pixels indicate a difference. Keep a muted view of the first page for context.
    w,h=max(left.width,right.width),max(left.height,right.height)
    if w*h>32000000:
        raise ValueError('Comparison bitmap too large')
    def padded(im):
        result=Image.new('RGB',(w,h),'#e5e7ef')
        result.paste(im)
        return result
    a,b=padded(left),padded(right)
    channels=ImageChops.difference(a,b).split()
    mask=ImageChops.lighter(ImageChops.lighter(*channels[:2]),channels[2]).point(lambda n:255 if n else 0)
    base=Image.blend(a.convert('L').convert('RGB'), Image.new('RGB',a.size,'white'),.55)
    base.paste('#df1747',(0,0,w,h),mask)
    return base

def edit_run(op,old,new,partial=False):
    """Never remove numeric TJ adjustments or join strings across positioning changes."""
    name=str(op.operator)
    if name not in ('Tj','TJ',"'",'"'):
        return op
    operands=list(op.operands)
    if name=='TJ':
        values=list(operands[0])
        if all(isinstance(x,q.String) for x in values):
            values=[q.String(b''.join(map(bytes,values)))]
    else:
        values=[operands[-1]]
    changed=False
    for index,value in enumerate(values):
        if not isinstance(value,q.String): continue
        raw=bytes(value)
        if raw==old or (partial and old in raw):
            values[index]=q.String(raw.replace(old,new))
            changed=True
    if not changed: return op
    operands[-1]=q.Array(values) if name=='TJ' else values[0]
    return q.ContentStreamInstruction(operands,op.operator)


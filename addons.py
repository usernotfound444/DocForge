"""Optional isolated extension runner for WIA and pyHanko, launched by user action."""
import json
import sys
from pathlib import Path

def scan(path):
    import win32com.client as com
    devices=com.Dispatch('WIA.DeviceManager').DeviceInfos
    if not any(device.Type==1 for device in devices):
        raise RuntimeError('No WIA scanner detected. Install its driver and reconnect.')
    dialog=com.Dispatch('WIA.CommonDialog')
    image=dialog.ShowAcquireImage(1,0,0,'{B96B3CAF-0728-11D3-9D7B-0000F81EF32E}',True,True,False)
    if image is None:raise RuntimeError('Scan cancelled')
    converter=com.Dispatch('WIA.ImageProcess')
    converter.Filters.Add(converter.FilterInfos('Convert').FilterID)
    converter.Filters(1).Properties('FormatID').Value='{B96B3CAF-0728-11D3-9D7B-0000F81EF32E}'
    data=bytes(converter.Apply(image).FileData.BinaryData)
    if not data.startswith(b'\x89PNG'):raise ValueError('Scanner returned a different format')
    Path(path).write_bytes(data)

def signatures(request):
    from pyhanko.pdf_utils.reader import PdfFileReader
    from pyhanko.sign.validation import validate_pdf_signature
    from pyhanko_certvalidator import ValidationContext
    from pyhanko.pdf_utils.incremental_writer import IncrementalPdfFileWriter
    from pyhanko.sign import signers
    path=request['path']
    signing=request['op']=='Sign with certificate'
    if signing:
        signer=signers.SimpleSigner.load_pkcs12(request['cert'],passphrase=request['secret'].encode('utf8'))
        if signer is None:raise ValueError('Unable to load signing key')
        with open(path,'rb') as src,open(request['output'],'wb') as out:
            writer=IncrementalPdfFileWriter(src)
            if writer.prev.embedded_signatures:raise ValueError('Signing previously signed files is disabled')
            meta=signers.PdfSignatureMetadata(field_name=request['field'] or 'DocForgeSignature',md_algorithm='sha256')
            signers.sign_pdf(writer,signature_meta=meta,signer=signer,output=out)
        path=request['output']
    results=[]
    with open(path,'rb') as f:
        reader=PdfFileReader(f)
        for sig in reader.embedded_signatures:
            status=validate_pdf_signature(sig,signer_validation_context=ValidationContext(allow_fetching=False))
            if signing and not (status.intact and status.valid):raise ValueError('Signature integrity check failed')
            results.append(f'{sig.field_name}\nDigest intact: {status.intact}\nSignature mathematics valid: {status.valid}\nLocal trust path: {status.trusted}\nCoverage: {status.coverage.name}\nOffline check only. No live revocation check.')
    if signing and not results:raise ValueError('No signature produced')
    return '\n\n'.join(results) or 'No embedded signatures found.'

if __name__=='__main__':
    try:
        request=json.load(sys.stdin.buffer)
        if request['op']=='Scan page':
            scan(request['output'])
            result='One page acquired. Open its PNG in OCR Scanner.'
        else: result=signatures(request)
        print(json.dumps({'notes':result}))
    except ImportError:print(json.dumps({'error':'Missing optional packages. See ENGINE_SETUP.md.'}))
    except Exception as e:print(json.dumps({'error':str(e)[:240] or type(e).__name__}))


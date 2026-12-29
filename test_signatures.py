"""Optional offline test. Generates a disposable, untrusted key for synthetic content only."""
from datetime import datetime,timedelta,timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import secrets,sys,subprocess,json
from cryptography import x509
from cryptography.hazmat.primitives import hashes,serialization
from cryptography.hazmat.primitives.serialization.pkcs12 import serialize_key_and_certificates
from cryptography.hazmat.primitives.asymmetric import rsa

def test():
    with TemporaryDirectory() as td:
        key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
        now=datetime.now(timezone.utc)
        cn=x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME,'UNTRUSTED AUTOMATED TEST')])
        cert=(x509.CertificateBuilder().issuer_name(cn).subject_name(cn)
              .public_key(key.public_key()).serial_number(x509.random_serial_number())
              .not_valid_before(now-timedelta(minutes=1)).not_valid_after(now+timedelta(minutes=10))
              .add_extension(x509.BasicConstraints(ca=False,path_length=None),critical=True)
              .add_extension(x509.KeyUsage(True,True,False,False,False,False,False,None,None),critical=True)
              .sign(key,hashes.SHA256()))
        secret=secrets.token_hex(24)
        bundle=Path(td)/'temporary.p12'
        bundle.write_bytes(serialize_key_and_certificates(None,key,cert,None,serialization.BestAvailableEncryption(secret.encode())))
        output=Path(td)/'temporary.pdf'
        def call(data):
            p=subprocess.run([sys.executable,'-I','addons.py'],input=json.dumps(data).encode(),capture_output=True,check=True)
            r=json.loads(p.stdout)
            if 'error' in r:raise RuntimeError(r['error'])
            print(r['notes'])
            return r['notes']
        call(dict(op='Sign with certificate',secret=secret,cert=str(bundle),path='.local/Annual review.pdf',output=str(output),field='TestOnly'))
        report=call(dict(op='Validate signatures',path=str(output)))
        assert 'Digest intact: True' in report and 'mathematics valid: True' in report and 'Local trust path: False' in report

if __name__=='__main__':test()

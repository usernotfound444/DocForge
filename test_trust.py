"""Exercise offline PDF trust and content integrity with an isolated test CA."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import secrets
from asn1crypto.x509 import Certificate
from cryptography import x509
from cryptography.hazmat.primitives import hashes,serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization.pkcs12 import serialize_key_and_certificates
from pyhanko_certvalidator import ValidationContext
from addons import signatures


def issue(label,key,issuer=None,issuer_key=None):
    now=datetime.now(timezone.utc)
    name=x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME,label)])
    ca=issuer is None
    return (x509.CertificateBuilder().subject_name(name)
            .issuer_name(name if ca else issuer.subject)
            .public_key(key.public_key()).serial_number(x509.random_serial_number())
            .not_valid_before(now-timedelta(minutes=1)).not_valid_after(now+timedelta(minutes=30))
            .add_extension(x509.BasicConstraints(ca=ca,path_length=None),critical=True)
            .add_extension(x509.KeyUsage(True,not ca,False,False,False,ca,ca,None,None),critical=True)
            .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()),critical=False)
            .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key((issuer_key or key).public_key()),critical=False)
            .sign(issuer_key or key,hashes.SHA256()))


def test():
    with TemporaryDirectory() as temp:
        root_key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
        root=issue('Disposable DocForge test root',root_key)
        key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
        leaf=issue('Disposable signer',key,root,root_key)
        bundle=Path(temp)/'test.p12'
        password=secrets.token_hex(20)
        bundle.write_bytes(serialize_key_and_certificates(None,key,leaf,[root],serialization.BestAvailableEncryption(password.encode())))
        dest=Path(temp)/'signed.pdf'
        untrusted=signatures(dict(op='Sign with certificate',path='.local/Annual review.pdf',output=dest,
                                  secret=password,cert=str(bundle),field='Synthetic'))
        assert 'Local trust path: False' in untrusted
        anchor=Certificate.load(root.public_bytes(serialization.Encoding.DER))
        def context(**kw):
            assert kw['allow_fetching'] is False
            return ValidationContext(trust_roots=[anchor],**kw)
        with patch('pyhanko_certvalidator.ValidationContext',context):
            def check():
                return signatures(dict(op='Validate signatures',path=dest))
            report=check()
            assert all(line in report for line in ('Local trust path: True','Coverage: ENTIRE_FILE',
                'Digest intact: True','Signature mathematics valid: True')),report
            raw=dest.read_bytes()
            assert b'Annual review' in raw
            dest.write_bytes(raw.replace(b'Annual review',b'Annual sample',1))
            assert 'Digest intact: False' in check()
        print('Passed untrusted chain, isolated trusted chain, full coverage and edited content checks')


if __name__=='__main__':
    test()

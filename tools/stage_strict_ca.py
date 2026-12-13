"""Offline, same-key repair for a PiDoors RSA CA missing Key Usage only."""

import argparse
import datetime
import ipaddress
from pathlib import Path
import ssl
import subprocess
import tempfile

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa


def certificate(path):
    certs = x509.load_pem_x509_certificates(Path(path).read_bytes())
    if len(certs) != 1:
        raise ValueError(f'Expected exactly one certificate in {path}')
    return certs[0]


def repair(old, key):
    if old.subject != old.issuer or old.subject != x509.Name([
            x509.NameAttribute(x509.NameOID.COMMON_NAME, 'PiDoors CA')]):
        raise ValueError('Expected the self-issued PiDoors CA')
    old.verify_directly_issued_by(old)
    now = datetime.datetime.now(datetime.timezone.utc)
    if not old.not_valid_before_utc <= now < old.not_valid_after_utc:
        raise ValueError('CA outside its validity period')
    if (not isinstance(key, rsa.RSAPrivateKey) or key.key_size < 2048
            or key.public_key() != old.public_key()):
        raise ValueError('Expected the matching PiDoors RSA key (at least 2048 bits)')
    allowed = (x509.BasicConstraints, x509.SubjectKeyIdentifier, x509.AuthorityKeyIdentifier)
    if any(not isinstance(ext.value, allowed) for ext in old.extensions):
        raise ValueError('CA already has Key Usage or has extra constraints. Review manually.')
    bc = old.extensions.get_extension_for_class(x509.BasicConstraints)
    ski = old.extensions.get_extension_for_class(x509.SubjectKeyIdentifier)
    if not bc.critical or not bc.value.ca or ski.critical:
        raise ValueError('Unexpected legacy CA profile')
    if ski.value != x509.SubjectKeyIdentifier.from_public_key(key.public_key()):
        raise ValueError('Unexpected CA key identifier')
    usage = x509.KeyUsage(digital_signature=False, content_commitment=False,
                          key_encipherment=False, data_encipherment=False,
                          key_agreement=False, key_cert_sign=True, crl_sign=True,
                          encipher_only=False, decipher_only=False)
    return (x509.CertificateBuilder()
            .subject_name(old.subject).issuer_name(old.subject)
            .public_key(key.public_key()).serial_number(x509.random_serial_number())
            .not_valid_before(old.not_valid_before_utc).not_valid_after(old.not_valid_after_utc)
            .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
            .add_extension(usage, critical=True)
            .add_extension(ski.value, critical=False)
            .add_extension(x509.AuthorityKeyIdentifier.from_issuer_subject_key_identifier(ski.value),
                           critical=False)
            .sign(key, hashes.SHA256()))


def verify_leaf(ca, path, identity):
    leaf = certificate(path)
    names = leaf.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
    try:
        addr = ipaddress.ip_address(identity)
    except ValueError:
        flag = '-verify_hostname'
        matches = identity.lower() in [n.lower() for n in names.get_values_for_type(x509.DNSName)]
    else:
        flag = '-verify_ip'
        matches = addr in names.get_values_for_type(x509.IPAddress)
    if not matches:
        raise ValueError(f'{path}: missing SAN for {identity}')
    subprocess.run(['openssl', 'verify', '-x509_strict', '-check_ss_sig', '-trusted', ca,
                    '-purpose', 'sslserver', flag, identity, path], check=True)


def stage(ca, key, db, web, listeners, output):
    old = certificate(ca)
    private_key = serialization.load_pem_private_key(key.read_bytes(), password=None)
    candidate = repair(old, private_key)
    data = candidate.public_bytes(serialization.Encoding.PEM)
    # No trust-store writes. A failure at any point leaves the original files intact.
    with tempfile.TemporaryDirectory() as work:
        trial = Path(work) / 'ca.pem'
        trial.write_bytes(data)
        ssl.create_default_context(cafile=str(trial))
        for path, identity in [db, web, *listeners]:
            verify_leaf(trial, path, identity)
    with output.open('xb') as dest:
        dest.write(data)
    for name, cert in [('Original', old), ('Candidate', candidate)]:
        print(name, 'SHA256', cert.fingerprint(hashes.SHA256()).hex(':'))
    print('Validated public certificate staged. No installed files replaced.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('ca', 'key', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    for name in ('db', 'web'):
        parser.add_argument('--' + name, nargs=2, metavar=('CERT', 'IDENTITY'), required=True)
    parser.add_argument('--listener', action='append', nargs=2, default=[],
                        metavar=('CERT', 'IDENTITY'))
    args = parser.parse_args()
    stage(args.ca, args.key, args.db, args.web, args.listener, args.output)

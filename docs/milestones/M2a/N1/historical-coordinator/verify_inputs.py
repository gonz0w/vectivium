"""Public-data verification helpers; imported only during an authorized preparation."""
import base64
import hashlib
from pathlib import Path
import re


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def signed_message(data, public, out, label, openssl, command):
    parts = data.split(b'\n', 2)
    assert len(parts) == 3 and parts[0].startswith(b'untrusted comment: ')
    signature = base64.b64decode(parts[1], validate=True)
    key = base64.b64decode(Path(public).read_bytes().splitlines()[1], validate=True)
    assert len(signature) == 74 and len(key) == 42
    assert key[:2] == signature[:2] == b'Ed' and key[2:10] == signature[2:10]
    out = Path(out); out.mkdir(exist_ok=True)
    pub = out / (label + '.der'); sig = out / (label + '.sig'); msg = out / (label + '.message')
    pub.write_bytes(bytes.fromhex('302a300506032b6570032100') + key[10:])
    sig.write_bytes(signature[10:]); msg.write_bytes(parts[2])
    argv = [str(openssl), 'pkeyutl', '-verify', '-pubin', '-keyform', 'DER',
            '-inkey', str(pub), '-rawin', '-in', str(msg), '-sigfile', str(sig)]
    assert command(label + '-signature', argv) == 0
    sig.write_bytes(bytes([signature[10] ^ 1]) + signature[11:])
    assert command(label + '-tamper', argv, expected='nonzero') != 0
    return parts[2]


def checksum_manifest(data):
    pairs = re.findall(rb'^SHA256 \(([^)]+)\) = ([a-f0-9]{64})$', data, re.M)
    result = {k.decode(): v.decode() for k, v in pairs}
    assert len(result) == len(pairs) and pairs
    return result


def package(path, public, out, openssl, command):
    raw = Path(path).read_bytes()
    assert raw[:4] == b'\x1f\x8b\x08\x10'
    end = raw.index(b'\0', 10)
    message = signed_message(raw[10:end], public, out, Path(path).stem, openssl, command)
    attributes, sums = message.split(b'\n\n', 1)
    values = dict(line.decode().split('=', 1) for line in attributes.splitlines())
    assert set(values) == {'date', 'key', 'algorithm', 'blocksize'}
    assert values['key'] == 'openbsd-79-pkg.sec' and values['algorithm'] == 'SHA512/256'
    assert int(values['blocksize']) == 65536
    payload = raw[end + 1:]
    hashes = [hashlib.new('sha512_256', payload[i:i + 65536]).hexdigest()
              for i in range(0, len(payload), 65536)]
    assert hashes == sums.decode().splitlines()
    altered = bytes([payload[0] ^ 1]) + payload[1:65536]
    assert hashlib.new('sha512_256', altered).hexdigest() != hashes[0]

"""Task-local read-only checks: OpenSSL Ed25519 plus documented signify framing.

No downloaded program is run, no private key exists here, no trust store changes.
This is a static cross-check, not a replacement for native signify/pkg_add gates.
"""
import base64
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tarfile

root = Path('research')
out = root / 'signature-inspection'
out.mkdir(exist_ok=True)

def verify_comment(comment, pubpath, label):
    parts = comment.split(b'\n', 2)
    assert len(parts) == 3 and parts[0].startswith(b'untrusted comment: ')
    signature = base64.b64decode(parts[1], validate=True)
    public = base64.b64decode(pubpath.read_bytes().splitlines()[1], validate=True)
    assert len(signature) == 74 and len(public) == 42
    assert public[:2] == signature[:2] == b'Ed' and public[2:10] == signature[2:10]
    # RFC 8410 Ed25519 SubjectPublicKeyInfo wrapping of the existing public bytes.
    keypath = out / f'{label}.public.der'
    keypath.write_bytes(bytes.fromhex('302a300506032b6570032100') + public[10:])
    sigpath = out / f'{label}.signature'
    sigpath.write_bytes(signature[10:])
    message = out / f'{label}.signed-message'
    message.write_bytes(parts[2])
    command = ['/opt/homebrew/bin/openssl', 'pkeyutl', '-verify', '-pubin',
               '-keyform', 'DER', '-inkey', str(keypath), '-rawin',
               '-in', str(message), '-sigfile', str(sigpath)]
    result = subprocess.run(command, text=True, capture_output=True, timeout=10)
    assert result.returncode == 0, (label, result.stderr, result.stdout)
    # Verify the primitive refuses a modified signature; do not modify any input archive.
    bad = out / f'{label}.tampered-signature'
    bad.write_bytes(bytes([signature[10] ^ 1]) + signature[11:])
    negative = subprocess.run(command[:-1] + [str(bad)], text=True, capture_output=True, timeout=10)
    assert negative.returncode != 0
    return parts[2], {'signature_valid_with_referenced_public_key': True,
                      'signature_tamper_rejected': True,
                      'public_key_record_sha256': hashlib.sha256(public).hexdigest(),
                      'signed_message_sha256': hashlib.sha256(parts[2]).hexdigest(),
                      'openssl_exit_code': result.returncode}

metadata = json.loads((root / 'feasibility-static-evidence.json').read_text())
receipts = []
for package in metadata['package_closure']:
    label = package['name']
    archivepath = root / f'{label}-amd64.tgz'
    data = archivepath.read_bytes()
    assert hashlib.sha256(data).hexdigest() == package['sha256']
    assert data[:3] == b'\x1f\x8b\x08' and data[3] == 16
    end = data.index(b'\0', 10)
    signed, receipt = verify_comment(data[10:end], root / 'openbsd-79-pkg-reference.pub', label)
    attrs, sums = signed.split(b'\n\n', 1)
    values = dict(line.decode().split('=', 1) for line in attrs.splitlines())
    assert set(values) == {'date', 'key', 'algorithm', 'blocksize'}
    assert values['algorithm'] == 'SHA512/256' and values['key'] == 'openbsd-79-pkg.sec'
    blocksize = int(values['blocksize'])
    assert blocksize == 65536
    expected = sums.decode().splitlines()
    payload = data[end + 1:]
    actual = [hashlib.new('sha512_256', payload[i:i + blocksize]).hexdigest()
              for i in range(0, len(payload), blocksize)]
    assert actual == expected
    changed = bytes([payload[0] ^ 1]) + payload[1:blocksize]
    assert hashlib.new('sha512_256', changed).hexdigest() != expected[0]
    # Verify packing-list SHA256 entries against archive regular files without extraction.
    with tarfile.open(archivepath) as archive:
        members = {member.name: member for member in archive if member.isfile()}
        assert len(members) == len([m for m in archive.getmembers() if m.isfile()])
        packing = archive.extractfile('+CONTENTS').read().decode().splitlines()
        checked = set()
        current = None
        for line in packing:
            if line.startswith('@sha '):
                assert current is not None
                digest = hashlib.sha256(archive.extractfile(members[current]).read()).digest()
                assert base64.b64encode(digest).decode() == line.split(' ', 1)[1], (label, current)
                checked.add(current)
                continue
            possible = line.split(' ', 1)[-1] if line.startswith('@') else line
            for name in [possible, possible.lstrip('/')]:
                if name in members:
                    current = name
                    break
        assert checked == set(members) - {'+CONTENTS'}, (label, set(members)-checked)
    receipt.update(package=label, archive_sha256=package['sha256'], signed_date=values['date'],
                   all_compressed_blocks_match=True, compressed_block_count=len(actual),
                   block_tamper_rejected=True, packing_list_file_hashes_match=True,
                   verified_regular_payload_files=len(checked))
    receipts.append(receipt)

base_message, base_receipt = verify_comment((root / '7.9-amd64-SHA256.sig').read_bytes(),
                                         root / 'openbsd-79-base-reference.pub', 'base-checksums')
assert base_message == (root / '7.9-amd64-SHA256').read_bytes()
base_receipt['downloaded_plain_manifest_identical'] = True
base_receipt['image_downloaded_or_verified'] = False
base_receipt['image_hashes'] = {name: digest for name, digest in
                              re.findall(r'^SHA256 \(([^)]+)\) = (\S+)$', base_message.decode(), re.M)
                              if name in ['install79.iso', 'install79.img', 'base79.tgz', 'bsd.rd']}
receipt = {'checked_at': datetime.now(timezone.utc).isoformat(),
           'method': 'Existing OpenSSL Ed25519 verification; Python stdlib framing/block/file hashes per official signify format',
           'openssl_version': subprocess.check_output(['/opt/homebrew/bin/openssl', 'version'], text=True).strip(),
           'package_signatures': receipts, 'base_signed_checksums': base_receipt,
           'reference_key_trust': 'Downloaded official public release-key text, package key matched previously read release page; no system trust store modification or independently preexisting offline trust anchor.',
           'no_package_execution_or_install': True,
           'limits': ['Native signify -Vz/pkg_add verification against independently trusted guest release keys still required.',
                      'No base image or errata payload downloaded/verified; signed SHA256 list only.',
                      'Signatures bind received bytes/key, not freshness, vulnerability status, base ABI availability or runtime behavior.']}
(root / 'static-signature-verification-receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
print(json.dumps({'packages_verified': len(receipts), 'all_signature_and_block_and_file_hash_checks_passed': True,
                  'base_checksum_signature_valid': True, 'base_image_hashes': base_receipt['image_hashes'],
                  'limits': receipt['limits']}, indent=2))

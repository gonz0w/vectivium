"""Pure parsing/receipt policy for future bounded per-subtree lsof observations."""
import base64
import hashlib

RAW_CAP = 262144


def exact_lines(raw):
    if raw and (not raw.endswith(b'\n') or any(byte != 10 and not 32 <= byte <= 126 for byte in raw)):
        raise ValueError('Nonliteral or unterminated evidence field')
    return raw[:-1].split(b'\n') if raw else []


def raw_record(result, argv):
    stdout, stderr = result.stdout, result.stderr
    return {'argv': argv, 'exit_code': result.returncode,
            'stdout_bytes': len(stdout), 'stderr_bytes': len(stderr),
            'stdout_sha256': hashlib.sha256(stdout).hexdigest(),
            'stderr_sha256': hashlib.sha256(stderr).hexdigest(),
            'stdout_base64': base64.b64encode(stdout[:RAW_CAP]).decode('ascii'),
            'stderr_base64': base64.b64encode(stderr[:RAW_CAP]).decode('ascii'),
            'raw_complete': len(stdout) <= RAW_CAP and len(stderr) <= RAW_CAP}


def process_identities(raw):
    rows = {}
    if not raw or len(raw) > RAW_CAP: raise ValueError('Incomplete process snapshot')
    for line in exact_lines(raw):
        fields = line.decode('ascii').split()
        if len(fields) != 7: raise ValueError('Malformed process identity')
        pid, pgid = int(fields[0]), int(fields[6])
        if pid <= 0 or pgid <= 0 or pid in rows: raise ValueError('Ambiguous process identity')
        rows[pid] = dict(pid=pid, birth=' '.join(fields[1:6]), pgid=pgid)
    return rows


def parse_fields(raw):
    """Preserve even empty n fields; require identity metadata, never infer it."""
    if len(raw) > RAW_CAP: raise ValueError('Handle output exceeds retained bound')
    records, pid, current = [], None, None
    for raw_line in exact_lines(raw):
        line = raw_line.decode('ascii')
        if not line: raise ValueError('Malformed lsof field')
        key, value = line[0], line[1:]
        if key == 'p':
            pid = int(value)
            if pid <= 0: raise ValueError('Malformed lsof PID')
            current = None
        elif key == 'f':
            if pid is None or not value: raise ValueError('Unbound descriptor')
            current = dict(pid=pid, fd=value)
            records.append(current)
        elif key in ('t', 'D', 'i', 'n'):
            if current is None or key in current: raise ValueError('Unbound/duplicate descriptor field')
            current[key] = value
        else:
            raise ValueError('Unexpected lsof field')
    return records


def handle_receipt(result, argv, before, after):
    receipt = raw_record(result, argv)
    receipt.update(selector_scope='exact-existing-subtree', global_coverage_claimed=False,
                   historical_object_custody_claimed=False, available_no_match=False)
    try:
        if not receipt['raw_complete']: raise ValueError('Raw output truncated')
        records = parse_fields(result.stdout)
        for record in records:
            old, new = before.get(record['pid']), after.get(record['pid'])
            record['process_before'], record['process_after'] = old, new
            record['same_process_incarnation'] = old is not None and old == new
            record['filesystem_identity_fields_present'] = bool(
                record.get('t') in ('REG', 'DIR', 'VREG', 'VDIR') and record.get('D')
                and record.get('i') and record.get('n'))
        receipt['descriptors'] = records
        receipt['unnamed_or_incomplete_descriptors'] = sum(
            not r['filesystem_identity_fields_present'] or not r['same_process_incarnation']
            for r in records)
        receipt['available_no_match'] = (result.returncode == 1 and not result.stdout and not result.stderr)
    except (ValueError, UnicodeError) as error:
        receipt['parse_error'] = str(error)
    return receipt

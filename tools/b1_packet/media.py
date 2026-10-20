"""Finite B1 read-only payload checks. Never mount or extract an archive."""
import hashlib
import io
import tarfile
import warnings


ARCHIVE_CAP = 134217728


def require(condition, message):
    if not condition:
        raise ValueError(message)


def canonical_name(name, directory=False):
    raw = name.encode('ascii', 'strict')
    require(raw.decode('ascii') == name and all(32 <= b < 127 for b in raw),
            'Nonliteral archive path')
    require('\\' not in name and not name.startswith('/'), 'Unsafe archive path')
    if directory and name in ('.', './'):
        return '.'
    if name.startswith('./'):
        name = name[2:]
    if directory and name.endswith('/'):
        name = name[:-1]
    require(name and all(p not in ('', '.', '..') for p in name.split('/')),
            'Unsafe archive component')
    return name


def audit_pax(raw):
    """Inspect every physical header/PAX record, padding and complete EOF."""
    require(type(raw) is bytes and len(raw) <= ARCHIVE_CAP, 'Archive byte bound')
    offset, records, pending, global_values = 0, [], {}, {}
    while offset + 512 <= len(raw):
        header = raw[offset:offset + 512]
        offset += 512
        if not any(header):
            require(offset + 512 <= len(raw) and not any(raw[offset:offset + 512]),
                    'Missing two-block tar end')
            require(not any(raw[offset:]), 'Trailing nonpadding tar data')
            require(not pending, 'Orphan PAX header')
            return records
        checksum = int(header[148:156].strip(b'\0 ') or b'0', 8)
        require(checksum == sum(header[:148]) + 8 * 32 + sum(header[156:]),
                'Tar checksum')
        require(header[257:263] in (b'ustar\0', b'ustar '), 'Unexpected tar format')
        require(not header[124] & 128, 'Non-octal size')
        size = int(header[124:136].strip(b'\0 ') or b'0', 8)
        padded = ((size + 511) // 512) * 512
        require(size >= 0 and offset + padded <= len(raw), 'Truncated tar member')
        data, padding = raw[offset:offset + size], raw[offset + size:offset + padded]
        require(not any(padding), 'Nonzero tar padding')
        offset += padded
        kind = header[156:157]
        for field in (header[:100], header[345:500]):
            if b'\0' in field:
                require(not any(field[field.index(b'\0'):]), 'Hidden pathname bytes')
        name_bytes = header[:100].split(b'\0', 1)[0]
        prefix = header[345:500].split(b'\0', 1)[0]
        if prefix:
            name_bytes = prefix + b'/' + name_bytes
        if kind in (b'x', b'g'):
            values, at = {}, 0
            while at < len(data):
                space = data.index(b' ', at)
                digits = data[at:space]
                require(digits.isdigit() and not digits.startswith(b'0'), 'PAX length')
                length = int(digits)
                require(length > space - at + 2 and at + length <= len(data), 'PAX span')
                item = data[space + 1:at + length]
                require(item.endswith(b'\n') and b'=' in item, 'PAX record')
                key, value = item[:-1].split(b'=', 1)
                key, value = key.decode('ascii'), value.decode('ascii')
                require(key not in values and key in (
                    'path', 'size', 'mtime', 'atime', 'ctime', 'uid', 'gid', 'uname', 'gname'),
                    'Unknown/duplicate PAX key')
                require(all(32 <= ord(c) < 127 for c in value), 'Nonliteral PAX value')
                if key == 'path':
                    canonical_name(value, value.endswith('/'))
                if key == 'size':
                    require(value.isdigit(), 'PAX size')
                values[key] = value
                at += length
            if kind == b'g':
                require(not any(k in values for k in ('path', 'size')),
                        'Consequential global override')
                global_values.update(values)
            else:
                require(not pending, 'Stacked PAX headers')
                pending = values
            records.append(dict(header_type=kind.decode(), raw_header_name_hex=name_bytes.hex(),
                                values=values))
            continue
        require(kind in (b'\0', b'0', b'5'), 'Forbidden tar member type')
        require(not any(header[157:257]), 'Linkname on regular/directory member')
        name = name_bytes.decode('ascii', 'strict')
        effective = {**global_values, **pending}
        final_name = effective.get('path', name)
        require(canonical_name(final_name, kind == b'5') == canonical_name(name, kind == b'5'),
                'PAX pathname changes raw path')
        if 'size' in effective:
            require(int(effective['size']) == size, 'PAX size override')
        records.append(dict(header_type=kind.hex(), raw_name=name, final_name=final_name,
                            bytes=size, pax=dict(effective)))
        pending = {}
    raise ValueError('Incomplete tar stream/end')


def validate_archive(raw, expected):
    """Compare a byte-safe PAX conversion with the independent frozen inventory."""
    headers = audit_pax(raw)
    inventory, aliases = {}, set()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        with tarfile.open(fileobj=io.BytesIO(raw), mode='r|', encoding='ascii', errors='strict') as tar:
            for member in tar:
                require((member.isdir() or member.isfile()) and not member.issparse()
                        and not member.linkname, 'Forbidden decoded member')
                name = canonical_name(member.name, member.isdir())
                require(name not in inventory and name.casefold() not in aliases,
                        'Duplicate/casefold archive alias')
                aliases.add(name.casefold())
                if member.isdir():
                    require(member.size == 0, 'Nonempty directory member')
                    item = dict(kind='directory', mode=member.mode)
                else:
                    stream = tar.extractfile(member)
                    require(stream is not None, 'Missing member stream')
                    count, digest = 0, hashlib.sha256()
                    with stream:
                        while block := stream.read(1048576):
                            count += len(block)
                            digest.update(block)
                    require(count == member.size, 'Decoded member length')
                    item = dict(kind='file', mode=member.mode, bytes=count, sha256=digest.hexdigest())
                inventory[name] = item
        require(not caught, 'Tar parser warning')
    if '.' not in inventory:
        inventory['.'] = dict(kind='directory', mode=0o755)
    require(inventory == expected, 'Complete ISO payload inventory mismatch')
    return dict(inventory=inventory, raw_pax_headers=headers, archive_bytes=len(raw),
                archive_sha256=hashlib.sha256(raw).hexdigest(), extraction_performed=False)

"""Find stripped instbin builtin pointer tables; names alone are not proof."""
import hashlib
import json
from pathlib import Path
import struct
root = Path(__file__).resolve().parent
raw = (root/'instbin.audit-data').read_bytes()
digest = hashlib.sha256(raw).hexdigest()
assert digest == '1d84976b533a19eb0d26b40d19b56798868032c6fde8db84dc6af905eace3c6c'
h = struct.unpack_from('<16sHHIQQQIHHHHHH',raw)
assert raw[:6] == b'\x7fELF\x02\x01' and h[2] == 183 and h[9] == 56
loads = [struct.unpack_from('<IIQQQQQQ',raw,h[5]+i*56) for i in range(h[10])]
loads = [p for p in loads if p[0] == 1]
def file_offset(va):
    matches = [p[2]+va-p[3] for p in loads if p[3] <= va < p[3]+p[5]]
    assert len(matches) == 1
    return matches[0]
def address(offset):
    matches = [p[3]+offset-p[2] for p in loads if p[2] <= offset < p[2]+p[5]]
    assert len(matches) == 1
    return matches[0]
def executable(va):
    return any(p[1]&1 and p[3] <= va < p[3]+p[5] for p in loads)
def table(offset):
    entries = []
    for i in range(128):
        name,func = struct.unpack_from('<QQ',raw,offset+16*i)
        if name == func == 0: return entries
        assert name and func and executable(func)
        start = file_offset(name);end = raw.find(b'\0',start,start+64)
        assert end > start
        encoded = raw[start:end].decode('ascii')
        name = encoded.lstrip('*=+')
        assert name and all(c.isalnum() or c in '.:[' for c in name)
        entries.append(dict(encoded_name=encoded,name=name,function_address=func))
    raise AssertionError('unbounded table')
tables = []
for label,anchor in [('shbuiltins',b'*=.\0'),('kshbuiltins',b'+alias\0')]:
    starts = [i for i in range(len(raw)) if raw.startswith(anchor,i)]
    assert starts
    needles = {struct.pack('<Q',address(start)) for start in starts}
    valid = []
    for offset in range(0,len(raw)-16,8):
        if raw[offset:offset+8] not in needles:continue
        try:
            entries = table(offset)
            if len(entries) >= 10:valid.append((offset,entries))
        except (AssertionError,UnicodeError,struct.error):pass
    assert len(valid) == 1
    offset,entries = valid[0]
    tables.append(dict(table=label,file_offset=offset,entries=entries))
result = dict(shell_inode=18,shell_sha256=digest,
    method='Read-only ELF mapped-pointer table extraction; names and function pointers resolved into file-backed/executable segments; no binary execution',
    tables=tables,builtin_names=sorted({e['name'] for t in tables for e in t['entries']}))
(root/'actual-builtins.json').write_text(json.dumps(result,indent=2)+'\n')

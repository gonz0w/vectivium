"""Inspect authenticated AArch64 ELF as data; never execute or mount it."""
import hashlib
import json
from pathlib import Path
import struct

root = Path(__file__).resolve().parent
raw = (root/'bsd.rd').read_bytes()
assert len(raw) == 18732300
assert hashlib.sha256(raw).hexdigest() == 'ca9da7ec817f5a51dd75dd72a107022bc00290a42e968e205fb37765c1b0c55a'
assert raw[:6] == b'\x7fELF\x02\x01'
h = struct.unpack_from('<16sHHIQQQIHHHHHH', raw)
assert h[2] == 183 and h[9] == 56 and h[11] == 64

def take(offset, size):
    assert 0 <= offset <= len(raw) and 0 <= size <= len(raw)-offset
    return raw[offset:offset+size]

loads = [struct.unpack('<IIQQQQQQ',take(h[5]+i*56,56)) for i in range(h[10])]
loads = [p for p in loads if p[0] == 1]
def location(va, size):
    matches = [p[2]+va-p[3] for p in loads if p[3] <= va and size <= p[5]-(va-p[3])]
    assert len(matches) == 1
    take(matches[0],size)
    return matches[0]

sections = [struct.unpack('<IIQQQQIIQQ',take(h[6]+i*64,64)) for i in range(h[12])]
symbols = {}
for section in sections:
    if section[1] != 2: continue
    assert section[9] == 24 and section[5] % 24 == 0 and section[6] < len(sections)
    strings = sections[section[6]]
    strings = take(strings[4],strings[5])
    for offset in range(section[4],section[4]+section[5],24):
        name,info,other,index,va,size = struct.unpack('<IBBHQQ',take(offset,24))
        assert name < len(strings)
        end = strings.find(b'\0',name);assert end >= name
        name = strings[name:end].decode('ascii')
        if name in ['rd_root_image','rd_root_size']:
            assert name not in symbols
            symbols[name] = va
size = struct.unpack('<I',take(location(symbols['rd_root_size'],4),4))[0]
assert size == 12582912
offset = location(symbols['rd_root_image'],size)
image = take(offset,size)
(root/'ramdisk.fs').write_bytes(image)
(root/'extraction.json').write_text(json.dumps({'kernel_sha256':hashlib.sha256(raw).hexdigest(),
    'symbols':symbols,'offset':offset,'bytes':size,'filesystem_sha256':hashlib.sha256(image).hexdigest(),
    'method':'ELF symbols and unique file-backed PT_LOAD mapping; data only'},indent=2)+'\n')

"""Read-only bounded FFS1 data inspection; never mount or execute image bytes."""
import hashlib
import json
from pathlib import Path
import struct

root = Path(__file__).resolve().parent
image = (root/'ramdisk.fs').read_bytes()
assert len(image) == 12582912 and struct.unpack_from('<I',image,8192+1372)[0] == 0x11954
v = struct.unpack_from('<48i',image,8192)
iblk,cgoff,cgmask,ncg,bs,frag,ipb,ipg,fpg = (v[i] for i in [4,6,7,11,12,13,30,46,47])
assert bs==4096 and frag==512 and ipb==32 and ncg==1 and ipg==3072 and fpg==24576

def take(offset,size):
    assert 0<=offset<=len(image) and 0<=size<=len(image)-offset
    return image[offset:offset+size]

def inode(number):
    assert 0<number<ncg*ipg
    cg=number//ipg
    offset=(fpg*cg+cgoff*(cg&~cgmask)+iblk+(number%ipg//ipb)*(bs//frag))*frag+(number%ipb)*128
    raw=take(offset,128)
    return {'number':number,'mode':struct.unpack_from('<H',raw)[0],
            'size':struct.unpack_from('<Q',raw,8)[0],
            'direct':struct.unpack_from('<12i',raw,40),
            'indirect':struct.unpack_from('<3i',raw,88),'raw':raw}

def contents(info):
    size=info['size'];assert 0<=size<=len(image)
    if info['mode']&0o170000==0o120000 and size<=60:return info['raw'][40:40+size]
    count=(size+bs-1)//bs;assert count<=len(image)//bs+1
    pointers=list(info['direct'])
    def indirect(pointer,level,needed):
        if needed<=0:return []
        if not pointer:return [0]*needed
        entries=struct.unpack('<1024i',take(pointer*frag,bs));out=[]
        for entry in entries:
            if len(out)>=needed:break
            if level==1:out.append(entry)
            else:out.extend(indirect(entry,level-1,min(needed-len(out),1024**(level-1))))
        assert len(out)==needed
        return out
    for level,pointer in enumerate(info['indirect'],1):
        needed=min(max(0,count-len(pointers)),1024**level)
        pointers.extend(indirect(pointer,level,needed))
    assert len(pointers)>=count
    out=bytearray()
    for pointer in pointers[:count]:
        length=min(bs,size-len(out))
        assert pointer>=0
        out.extend(take(pointer*frag,length) if pointer else bytes(length))
    assert len(out)==size
    return bytes(out)

records=[];visited=set();cache={}
def visit(number,path,depth):
    assert depth<=12 and len(records)<4096
    info=inode(number);kind=info['mode']&0o170000
    record={'path':path,'inode':number,'mode':oct(info['mode']),'bytes':info['size'],'kind':kind}
    if kind in [0o100000,0o120000]:
        raw=cache.setdefault(number,contents(info))
        record['sha256']=hashlib.sha256(raw).hexdigest()
        if kind==0o120000:record['target']=raw.decode('ascii')
    records.append(record)
    if kind!=0o040000:return
    assert number not in visited;visited.add(number)
    raw=contents(info);offset=0;assert len(raw)<=1048576 and len(raw)%512==0
    while offset<len(raw):
        ino,length,type_,namelen=struct.unpack_from('<IHBB',raw,offset)
        assert length>=8 and length%4==0 and length<=512-offset%512 and offset+length<=len(raw)
        assert namelen<=length-9 and raw[offset+8+namelen]==0
        name=raw[offset+8:offset+8+namelen].decode('ascii')
        assert '/' not in name and '\x00' not in name
        if ino and name not in ['.','..']:visit(ino,path.rstrip('/')+'/'+name,depth+1)
        offset+=length

visit(2,'/',0)
executables=[r for r in records if r['kind']==0o100000 and int(r['mode'],8)&0o111]
sh=next(x for x in executables if x['path']=='/bin/sh')
(root/'instbin.audit-data').write_bytes(cache[sh['inode']])
result={'method':'bounded ELF rd_root extraction plus FFS1 inode/directory interpretation; no mount/execution',
        'filesystem_sha256':hashlib.sha256(image).hexdigest(),'entries':records,'executables':executables}
(root/'actual-inventory.json').write_text(json.dumps(result,indent=2)+'\n')
print('Actual directory entries',len(records),'executable paths',len(executables),'crunched shell inode',sh['inode'],'bytes',sh['bytes'])
print('\n'.join(x['path'] for x in executables))

(root/"MAKEDEV.image-script").write_bytes(cache[next(r["inode"] for r in records if r["path"]=="/dev/MAKEDEV")])

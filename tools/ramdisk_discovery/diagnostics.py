"""Strict finite diagnostic transport; collection is not product acceptance."""
import re

METADATA=['/mnt','/mnt/etc','/mnt/etc/signify','/mnt/bsd','/mnt/bsd.rd',
          '/mnt/etc/rc.conf.local','/mnt/etc/installurl','/mnt/etc/fstab','/mnt/etc/myname']
KEY_FILES=['/mnt/etc/signify/openbsd-79-'+k+'.pub' for k in ['base','pkg','syspatch']]
PUBLIC_FILES=['/mnt/etc/rc.conf.local','/mnt/etc/installurl','/mnt/etc/fstab','/mnt/etc/myname']


def block(text, marker, identity='', limit=1024, success=False):
    prefix=marker+'_BEGIN'+(' '+identity if identity else '')
    pattern='^'+re.escape(prefix)+r' status=([0-9]+) bytes=([0-9]+)\n(.*?)^'+re.escape(marker+'_END')+r'\n'
    found=list(re.finditer(pattern,text,re.M|re.S))
    if len(found)!=1:raise ValueError('Missing/duplicate diagnostic block: '+prefix)
    match=found[0];status=int(match[1]);size=int(match[2]);body=match[3]
    # Shell command substitution removes trailing newlines. Export adds framing.
    data=body.rstrip('\n')
    if size>limit or len(data.encode('ascii'))!=size or status>255:
        raise ValueError('Truncated/oversize/invalid diagnostic: '+prefix)
    if success and status!=0:raise ValueError('Failed diagnostic producer: '+prefix)
    return {'record':prefix,'status':status,'bytes':size,'data':data}


def preflight(text,phase):
    if phase=='device':return [block(text,'D1_DEVICE',success=True)]
    if phase=='media':
        rows=[block(text,'D1_MOUNT_COMMAND',success=True),block(text,'D1_MOUNT_TABLE',limit=4096,success=True)]
        if not rows[1]['data']:raise ValueError('Empty mount snapshot')
        return rows
    raise ValueError('Unknown phase')


def observations(text,context):
    if len(re.findall(r'^D1_OBSERVATIONS_BEGIN '+re.escape(context)+r'\n',text,re.M))!=1:
        raise ValueError('Missing/duplicate observation start')
    if len(re.findall(r'^D1_OBSERVATIONS_END\n',text,re.M))!=1:
        raise ValueError('Missing/duplicate observation end')
    required=['D1_SHELL_SHA256 1d84976b533a19eb0d26b40d19b56798868032c6fde8db84dc6af905eace3c6c',
              'D1_REQUIRED ramdisk-root=matched','D1_REQUIRED installed-target=matched','D1_REQUIRED payload-readonly=matched']
    for line in required:
        if len(re.findall('^'+re.escape(line)+r'\n',text,re.M))!=1:raise ValueError('Missing/duplicate required check')
    rows=[block(text,'N3_MOUNT_DIAG',limit=4096,success=True)]
    for path in METADATA:rows.append(block(text,'D1_METADATA','path='+path))
    for path in PUBLIC_FILES:rows.append(block(text,'D1_PUBLIC_FILE','path='+path,limit=2048))
    for kind in ['base','pkg','syspatch']:rows.append(block(text,'D1_PUBLIC_KEY','kind='+kind,limit=512))
    for path in PUBLIC_FILES+KEY_FILES:rows.append(block(text,'D1_PUBLIC_HASH','path='+path,limit=512))
    # Unknown labels/paths cannot be silently skipped as complete collection.
    expected=len(METADATA)+len(PUBLIC_FILES)*2+6
    actual=len(re.findall(r'^D1_(?:METADATA|PUBLIC_FILE|PUBLIC_KEY|PUBLIC_HASH)_BEGIN ',text,re.M))
    if actual!=expected:raise ValueError('Unexpected diagnostic inventory')
    return rows

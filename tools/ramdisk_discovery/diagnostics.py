"""Strict finite diagnostic transport; collection is not product acceptance."""
import re

METADATA=['/mnt','/mnt/etc','/mnt/etc/signify','/mnt/bsd','/mnt/bsd.rd',
          '/mnt/etc/rc.conf.local','/mnt/etc/installurl','/mnt/etc/fstab','/mnt/etc/myname']
KEY_FILES=['/mnt/etc/signify/openbsd-79-'+k+'.pub' for k in ['base','pkg','syspatch']]
PUBLIC_FILES=['/mnt/etc/rc.conf.local','/mnt/etc/installurl','/mnt/etc/fstab','/mnt/etc/myname']


def block(text, marker, identity='', limit=1024, success=False):
    prefix=marker+'_BEGIN'+(' '+identity if identity else '')
    pattern='^'+re.escape(prefix)+r' status=([0-9]+) bytes=([0-9]+)\n(.*?)^'+re.escape(marker+'_END')+r'\n'
    if len(re.findall('^'+re.escape(prefix)+r'(?: |$)',text,re.M))!=1:
        raise ValueError('Missing/duplicate raw diagnostic header: '+prefix)
    found=list(re.finditer(pattern,text,re.M|re.S))
    if len(found)!=1:raise ValueError('Missing/duplicate diagnostic block: '+prefix)
    match=found[0];status=int(match[1]);size=int(match[2]);body=match[3]
    # Shell command substitution removes trailing newlines. Export adds framing.
    if re.search(r'^(?:D1_[^\s]*|N3_MOUNT_DIAG)_(?:BEGIN|END)(?:[^\n]*)$',body,re.M|re.I):
        raise ValueError('Nested/mismatched control frame in diagnostic: '+prefix)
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
    if re.findall(r'^D1_OBSERVATIONS_BEGIN([^\n]*)\n',text,re.M)!=[' '+context]:
        raise ValueError('Missing/duplicate observation start')
    if re.findall(r'^D1_OBSERVATIONS_END([^\n]*)\n',text,re.M)!=['']:
        raise ValueError('Missing/duplicate observation end')
    begin=re.search(r'^D1_OBSERVATIONS_BEGIN[^\n]*\n',text,re.M)
    end=re.search(r'^D1_OBSERVATIONS_END\n',text,re.M)
    receipts=list(re.finditer(r'^D1_COMPLETE ([^\n]*)\n',text,re.M))
    if begin.end()>end.start() or len(receipts)!=1 or receipts[0][1]!=context or receipts[0].start()<end.end():
        raise ValueError('Invalid observation envelope/receipt order')
    errors=framing_errors(text)
    if errors:raise ValueError('; '.join(errors))
    outside=text[:begin.start()]+text[end.end():]
    if re.search(r'^(?:N3_MOUNT_DIAG_|D1_(?:METADATA_|PUBLIC_|REQUIRED |SHELL_SHA256 |INSTALLED_SHAPE ))',outside,re.M):
        raise ValueError('Observation outside its context envelope')
    text=text[begin.end():end.start()]
    if re.search(r'^D1_(?:DEVICE|MOUNT_COMMAND|MOUNT_TABLE)_(?:BEGIN|END)',text,re.M):
        raise ValueError('Preflight record inside observation envelope')
    shell='D1_SHELL_SHA256 1d84976b533a19eb0d26b40d19b56798868032c6fde8db84dc6af905eace3c6c'
    if len(re.findall('^'+shell+r'\n',text,re.M))!=1:
        raise ValueError('Missing/duplicate shell check')
    interpretation(text)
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


def interpretation(text):
    checks={}
    for name in ['ramdisk-root','installed-target','payload-readonly']:
        found=re.findall(r'^D1_REQUIRED '+name+r'=([^\n]*)\n',text,re.M)
        if len(found)!=1 or found[0] not in ['matched','inconclusive']:
            raise ValueError('Missing/duplicate/unsafe required check: '+name)
        checks[name]=found[0]
    if len(re.findall(r'^D1_REQUIRED ',text,re.M))!=3:
        raise ValueError('Unexpected required-check inventory')
    shape=re.findall(r'^D1_INSTALLED_SHAPE ([^\n]*)\n',text,re.M)
    if len(shape)!=1 or shape[0] not in ['observed','inconclusive']:
        raise ValueError('Missing/duplicate installed-shape observation')
    return {'safety_invariants_verified':True,'mount_checks':checks,
            'mount_interpretation_complete':all(v=='matched' for v in checks.values()),
            'installed_shape':shape[0]}


def record_specs():
    specs=[('D1_DEVICE','',1024),('D1_MOUNT_COMMAND','',1024),
           ('D1_MOUNT_TABLE','',4096),('N3_MOUNT_DIAG','',4096)]
    specs += [('D1_METADATA','path='+p,1024) for p in METADATA]
    specs += [('D1_PUBLIC_FILE','path='+p,2048) for p in PUBLIC_FILES]
    specs += [('D1_PUBLIC_KEY','kind='+k,512) for k in ['base','pkg','syspatch']]
    specs += [('D1_PUBLIC_HASH','path='+p,512) for p in PUBLIC_FILES+KEY_FILES]
    return specs


def framing_errors(text):
    """Frames cannot nest; unknown headers and orphan ends remain explicit errors."""
    prefixes={marker+'_BEGIN'+(' '+identity if identity else '') for marker,identity,_ in record_specs()}
    errors=[];opened=None;envelopes={'BEGIN':0,'END':0}
    for match in re.finditer(r'^(D1_[^\s]*|N3_MOUNT_DIAG)_(BEGIN|END)([^\n]*)$',text,re.M|re.I):
        marker,phase,tail=match.groups()
        if marker=='D1_OBSERVATIONS':
            phase=phase.upper();envelopes[phase]+=1
            if envelopes[phase]>1 or (phase=='BEGIN' and not re.fullmatch(' [a-f0-9]{64}',tail)) or (phase=='END' and tail):
                errors.append('Malformed/duplicate observation envelope: '+phase)
            continue
        if phase.upper()=='BEGIN':
            if opened is not None:errors.append('Nested/unclosed diagnostic frame: '+opened)
            opened=marker
            header=marker+'_BEGIN'+tail
            if not any(re.fullmatch(re.escape(prefix)+r' status=[0-9]+ bytes=[0-9]+',header) for prefix in prefixes):
                errors.append('Unknown/malformed diagnostic header: '+header[:256])
        else:
            if tail or opened!=marker:errors.append('Orphan/mismatched diagnostic end: '+marker)
            opened=None
    if opened is not None:errors.append('Unclosed diagnostic frame: '+opened)
    return errors


def partial_records(text):
    """Retain each valid bounded block independently; never assert completion."""
    rows=[];errors=framing_errors(text)
    for marker,identity,limit in record_specs():
        prefix=marker+'_BEGIN'+(' '+identity if identity else '')
        if not re.search('^'+re.escape(prefix)+r'(?: |$)',text,re.M):continue
        try:rows.append(block(text,marker,identity,limit))
        except ValueError as error:errors.append(str(error))
    return rows,errors

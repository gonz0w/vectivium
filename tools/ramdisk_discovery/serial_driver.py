"""One installer-to-RAMDISK discovery protocol. No reboot or installed command."""
import re
from diagnostics import observations, preflight

class SerialError(RuntimeError):
    pass

PASSWORD = 'VectiviumN1Only'
PROMPT = 'vectivium-n1# '

# Diagnostic commands run in the authenticated SMALL shell before payload access.
def device_command(context):
    return ('S=0; E=0; D=$( { cd /dev && /bin/sh MAKEDEV cd1 && ls -ln /dev/cd1c; } 2>&1) || S=$?; '
            'print -r -- "D1_DEVICE_BEGIN status=$S bytes=${#D}"; '
            'print -r -- "$D" | dd bs=1 count=1024 2>/dev/null || E=1; print -r -- ""; '
            'print -r -- D1_DEVICE_END; '
            'if test "$E" = 0 && test "$S" = 0 && test ${#D} -le 1024; then set -- $D; '
            'test "${1#b}" != "$1" && test "$5" = 6, && test "$6" = 66 && '
            'print -r -- D1_DEVICE_READY_'+context+' || print -r -- "D1_FAIL device-identity"; '
            'else print -r -- "D1_FAIL device-observation"; fi')

def media_command(context):
    return ('S=0; E=0; D=$(mkdir /probe 2>&1 && mount_cd9660 -o ro /dev/cd1c /probe 2>&1) || S=$?; '
            'print -r -- "D1_MOUNT_COMMAND_BEGIN status=$S bytes=${#D}"; '
            'print -r -- "$D" | dd bs=1 count=1024 2>/dev/null || E=1; print -r -- ""; '
            'print -r -- D1_MOUNT_COMMAND_END; '
            'T=0; A=$(mount 2>&1) || T=$?; '
            'print -r -- "D1_MOUNT_TABLE_BEGIN status=$T bytes=${#A}"; '
            'print -r -- "$A" | dd bs=1 count=4096 2>/dev/null || E=1; print -r -- ""; '
            'print -r -- D1_MOUNT_TABLE_END; '
            'if test "$E" = 0 && test "$S" = 0 && test "$T" = 0 && test -n "$A" && test ${#D} -le 1024 && test ${#A} -le 4096; '
            'then print -r -- D1_MEDIA_READY_'+context+'; else print -r -- "D1_FAIL media-observation"; fi')

def steps(context):
    s = [('boot>', ''),
         ('(I)nstall, (U)pgrade, (A)utoinstall or (S)hell?', 'i'),
         ('Terminal type? [vt220]', ''),
         ("System hostname? (short form, e.g. 'foo')", 'vectivium-n1.fixture.invalid'),
         ("DNS domain name? (e.g. 'example.com') [fixture.invalid]", ''),
         ("DNS nameservers? (IP address list or 'none') [none]", 'none'),
         ('Password for root account? (will not echo)', PASSWORD),
         ('Password for root account? (again)', PASSWORD),
         ('Start sshd(8) by default? [yes]', 'no'),
         ("Setup a user? (enter a lower-case loginname, or 'no') [no]", 'no'),
         ("Which disk is the root disk? ('?' for details) [sd0]", 'sd0'),
         ("Encrypt the root disk with a (p)assphrase or (k)eydisk? [no]", 'no'),
         ('Use (W)hole disk or (E)dit the MBR? [whole]', 'whole'),
         ('Use (A)uto layout, (E)dit auto layout, or create (C)ustom layout? [a]', 'a'),
         ("Location of sets? (cd0 cd1 disk or 'done') [cd0]", 'cd0'),
         ("Pathname to the sets? (or 'done') [7.9/arm64]", ''),
         ("Set name(s)? (or 'abort' or 'done') [done]", '-comp* -game* -x*'),
         ("Set name(s)? (or 'abort' or 'done') [done]", 'done'),
         ('Directory does not contain SHA256.sig. Continue without verification? [no]', 'yes'),
         ("Location of sets? (cd0 cd1 disk or 'done') [done]", 'done'),
         ("What timezone are you in? ('?' for list) [Canada/Mountain]", 'UTC'),
         ('Exit to (S)hell, (H)alt or (R)eboot? [reboot]', 's'),
    ]
    s.extend([(PROMPT,device_command(context)),(PROMPT,media_command(context)),
              (PROMPT,'/bin/sh /probe/discover.sh '+context),(PROMPT,None)])
    return s

class Driver:
    def __init__(self,context,now,outer_verified):
        if not re.fullmatch('[a-f0-9]{64}',context) or not outer_verified:
            raise SerialError('Unverified packet/outer media')
        self.context,self.now=context,now
        self.steps=steps(context)
        self.index,self.buffer,self.deadline,self.done=0,'',now()+120,False

    def check(self):
        if self.now()>=self.deadline:raise SerialError('Serial phase timeout; no retry')

    def feed(self,data):
        self.check()
        if self.done:
            if data.strip():raise SerialError('Output after completed discovery')
            return None
        self.buffer+=data.replace('\r','')
        if len(self.buffer)>262144:raise SerialError('Serial phase bound')
        if re.search(r'^D1_FAIL [^\n]*\n',self.buffer,re.M) or re.search(r'OpenBSD[^\n]*\(GENERIC(?:\.MP)?\)',self.buffer):
            raise SerialError('Discovery failure or forbidden installed boot')
        expected,response=self.steps[self.index]
        for marker,allowed in [('D1_DEVICE_READY_',23),('D1_MEDIA_READY_',24),('D1_COMPLETE ',25)]:
            found=re.findall('^'+marker+'[^\n]*\n',self.buffer,re.M)
            if found and (self.index!=allowed or found!=[marker+self.context+'\n']):
                raise SerialError('Stale/duplicate/wrong discovery receipt')
        if expected not in self.buffer:
            if re.search(r'\?[^\n]*\]\s*$',self.buffer):raise SerialError('Unexpected installer prompt')
            return None
        if self.buffer.count(expected)!=1 or self.buffer[self.buffer.rfind(expected)+len(expected):].strip():
            raise SerialError('Queued/repeated/stale prompt')
        if self.index==0 and 'OpenBSD/arm64 BOOTAA64 1.24' not in self.buffer:raise SerialError('Unexpected bootloader')
        if self.index==1 and 'OpenBSD 7.9 (RAMDISK) #211' not in self.buffer:raise SerialError('Expected RAMDISK')
        if self.index==10 and 'Available disks are: sd0.' not in self.buffer:raise SerialError('Ambiguous disk')
        if self.index==17 and sorted(re.findall(r'\[X\]\s+(\S+)',self.buffer))!=sorted(['bsd','bsd.rd','base79.tgz','man79.tgz']):raise SerialError('Unexpected sets')
        if self.index==21 and 'successfully completed!' not in self.buffer:raise SerialError('Incomplete install')
        for index,marker in [(23,'D1_DEVICE_READY_'),(24,'D1_MEDIA_READY_'),(25,'D1_COMPLETE ')]:
            if self.index==index and not re.search('^'+marker+self.context+'\n',self.buffer,re.M):raise SerialError('Missing discovery receipt')
        if self.index in [23,24]:
            try:preflight(self.buffer,'device' if self.index==23 else 'media')
            except ValueError as error:raise SerialError(str(error)) from error
        if self.index==25:
            try:observations(self.buffer,self.context)
            except ValueError as error:raise SerialError(str(error)) from error
            if self.buffer.count('D1_OBSERVATIONS_END\n')!=1:raise SerialError('Missing observation end')
            self.done=True
        self.index+=1;self.buffer='';self.deadline=self.now()+600
        return None if response is None else (response+'\n').encode('ascii')

    def eof(self):
        if not self.done:raise SerialError('EOF before discovery receipt and prompt')

class ConsoleFilter:
    """Incremental CSI/control normalization before prompt parsing and redaction."""
    def __init__(self):
        self.escape=b''

    def feed(self,data):
        output=bytearray()
        for byte in data:
            if self.escape:
                self.escape+=bytes([byte])
                if len(self.escape)==2 and byte!=ord('['):
                    raise SerialError('Unsupported terminal escape')
                if len(self.escape)>64:raise SerialError('Unbounded terminal escape')
                if len(self.escape)>2 and 0x40<=byte<=0x7e:self.escape=b''
            elif byte==27:self.escape=b'\x1b'
            elif byte in [9,10,13] or 32<=byte<127:output.append(byte)
        return bytes(output)

    def eof(self):
        if self.escape:raise SerialError('Truncated terminal escape')

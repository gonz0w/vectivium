"""Finite one-response serial protocol; no operator input or repair commands."""
import hashlib
import re


class SerialError(RuntimeError):
    pass


RC = hashlib.sha256(b'sshd_flags=NO\nntpd_flags=NO\nsmtpd_flags=NO\nunwind_flags=NO\nsndiod_flags=NO\n').hexdigest()
URL = hashlib.sha256(b'file:///mnt/probe\n').hexdigest()
PASSWORD = 'VectiviumN1Only'
PROMPT = 'vectivium-n1# '
PATCHES_SHA256 = 'fd11078ec8240ffdc6fb876e156d4ccdec648516c217dffe8d4fba6a28ed1917'


def steps(context):
    """Prompts are bound to retained N1 console, not an unattended install API."""
    ready = f'N2_BOOTSTRAP_READY {context} {RC} {URL}'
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
         (PROMPT, 'cd /dev && /bin/sh MAKEDEV cd1 && cd / && D=$(ls -ln /dev/cd1c) && test ${#D} -le 256 && print -r -- "N3_DEVICE $D" && set -- $D && test "${1#b}" != "$1" && test "$5" = 6, && test "$6" = 66 && mkdir /probe && mount_cd9660 -o ro /dev/cd1c /probe && print N2_MEDIA_'+context),
         (PROMPT, '/bin/sh /probe/ramdisk.sh '+context),
         (PROMPT, 'reboot')]
    # Same guest/disk only; verify firmware mapping each time, never fallback.
    for mode in ['patch', 'all']:
        s.extend([('boot>', 'ls sd1a:/'), ('boot>', 'boot sd1a:/bsd'),
                  ('login:', 'root'), ('Password:', PASSWORD),
                  (PROMPT, 'mkdir -p /mnt/probe && mount_cd9660 -o ro /dev/cd1c /mnt/probe && /bin/ksh /mnt/probe/guest.sh '+mode+' '+context)])
        if mode == 'patch': s.append((PROMPT, 'reboot'))
    return s, ready


class Driver:
    def __init__(self, context, now, outer_verified):
        if not re.fullmatch('[a-f0-9]{64}', context) or not outer_verified:
            raise SerialError('Unverified packet/outer media')
        self.context, self.now = context, now
        self.steps, self.receipt = steps(context)
        self.index, self.buffer, self.deadline, self.done = 0, '', now()+120, False
        self.seen_bootstrap = False

    def check(self):
        if self.now() >= self.deadline:
            raise SerialError('Serial phase timeout; no repair/retry')

    def feed(self, data):
        self.check()
        if self.done: return None
        self.buffer += data.replace('\r', '')
        if len(self.buffer) > 262144:
            raise SerialError('Serial phase bound')
        if any(token in self.buffer for token in ['N2_BOOTSTRAP_FAIL', 'N1_FAIL ', 'sh: ', 'not found', 'Login incorrect']):
            raise SerialError('Guest error; stop')
        marker = 'N2_BOOTSTRAP_READY '
        if re.search(r'^N2_BOOTSTRAP_READY [^\n]*\n', self.buffer, re.M):
            if self.index != 24 or len(re.findall(r'^N2_BOOTSTRAP_READY ',self.buffer,re.M)) != 1 or self.receipt+'\n' not in self.buffer:
                raise SerialError('Premature/duplicate/wrong bootstrap receipt')
            self.seen_bootstrap = True
        expected, response = self.steps[self.index]
        if expected not in self.buffer:
            # Unrecognized question at line end must not hang awaiting a known prompt.
            if re.search(r'\?[^\n]*\]\s*$', self.buffer) and self.buffer.rstrip().endswith(']'):
                raise SerialError('Unexpected installer prompt')
            return None
        # A chunk cannot smuggle a second prompt/receipt through one transition.
        if self.buffer.count(expected) != 1:
            raise SerialError('Repeated prompt; no queued response')
        at = self.buffer.rfind(expected)
        if self.buffer[at+len(expected):].strip():
            raise SerialError('Output after prompt; queued or stale protocol data')
        if self.index in [0,25,31] and 'OpenBSD/arm64 BOOTAA64 1.24' not in self.buffer:
            raise SerialError('Unexpected bootloader')
        if self.index == 1 and 'OpenBSD 7.9 (RAMDISK) #211' not in self.buffer:
            raise SerialError('Expected RAMDISK kernel')
        if self.index == 10 and 'Available disks are: sd0.' not in self.buffer:
            raise SerialError('Ambiguous install disk')
        if self.index == 17:
            selected = re.findall(r'\[X\]\s+(\S+)', self.buffer)
            if sorted(selected) != sorted(['bsd', 'bsd.rd', 'base79.tgz', 'man79.tgz']):
                raise SerialError('Unexpected selected sets')
        if self.index == 21 and 'successfully completed!' not in self.buffer:
            raise SerialError('Installer did not complete')
        if self.index == 23 and not re.search(r'^N2_MEDIA_'+self.context+r'\n',self.buffer,re.M):
            raise SerialError('Unverified payload device/mount')
        if self.index == 24 and not self.seen_bootstrap:
            raise SerialError('Bootstrap not committed/read back; reboot forbidden')
        if response == 'boot sd1a:/bsd':
            # Actual BOOTAA64 ls grammar from retained M1a trace. Names must be
            # complete entries; substrings such as bsd.old/backup-etc cannot pass.
            entries = re.findall(r'^[|/\\-]*([d-])[rwx-]{9}\s+\d+,\d+\s+\d+\s+(\S+)\s*$',self.buffer,re.M)
            if entries.count(('-', 'bsd')) != 1 or entries.count(('d', 'etc')) != 1:
                raise SerialError('Firmware target not identified')
        if expected == 'login:':
            build = '211' if self.index == 27 else '16'
            if not re.search(r'OpenBSD 7\.9 \(GENERIC\) #'+build+r':',self.buffer):
                raise SerialError('Expected installed GENERIC build')
        if self.index == 30:
            ready = f'N3_INSTALLED_READY patch {self.context} GENERIC#211\n'
            patched = f'N3_PATCHES_READY {self.context} {PATCHES_SHA256}\n'
            if self.buffer.count(ready) != 1 or self.buffer.count(patched) != 1:
                raise SerialError('Patch/context/readback receipt absent; reboot forbidden')
        self.index += 1
        self.buffer = ''
        self.deadline = self.now()+600  # installer/set extraction/patch command bound
        self.done = self.index == len(self.steps)
        return (response+'\n').encode('ascii')

    def eof(self):
        if not self.done:
            raise SerialError('Serial EOF before finite bootstrap completed')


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

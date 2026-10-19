"""Real shell logic in a translated private namespace, with mocked native tools."""
import hashlib
import os
import re
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from diagnostics import observations, preflight
from serial_driver import device_command, media_command
from test_discovery import CONTEXT, ROOT

MOCK=r'''
import os,sys,hashlib
from pathlib import Path
name=Path(sys.argv[0]).name;args=sys.argv[1:];root=Path(os.environ['MOCK_ROOT']);fail=os.environ['MOCK_FAIL']
with (root/'events').open('a') as stream:stream.write(name+' '+repr(args)+'\n')
if name=='print':print(' '.join(args[2:]));sys.exit(0)
if name=='dd':
    n=int(next(x.split('=')[1] for x in args if x.startswith('count=')))
    sys.stdout.buffer.write(sys.stdin.buffer.read()[:n]);sys.exit(1 if fail=='export' else 0)
if name=='ls':
    if args==['-ln',str(root/'dev/cd1c')]:
        print(('crw-r-----' if fail=='device-type' else 'brw-r-----')+' 1 0 5 '+('7,' if fail=='major' else '6,')+' '+('67' if fail=='minor' else '66')+' Oct 18 00:00 cd1c')
        sys.exit(1 if fail=='device-producer' else 0)
    print('public metadata '+args[-1]);sys.exit(1 if fail=='ls-producer' else 0)
if name=='mkdir':Path(args[0]).mkdir();sys.exit(0)
if name=='mount_cd9660':sys.exit(1 if fail=='mount-command' else 0)
if name=='mount':
    print('/dev/rd0a on / type ffs (local)')
    print('/dev/sd0a on '+str(root/'installed')+' type ffs (asynchronous, local)')
    print(('/dev/cd0c' if fail=='wrong-media' else '/dev/cd1c')+' on '+str(root/'media')+' type cd9660 ('+('local' if fail=='writable-media' else 'local, read-only')+')')
    sys.exit(1 if fail=='mount-producer' else 0)
if name=='sha256':
    print('1d84976b533a19eb0d26b40d19b56798868032c6fde8db84dc6af905eace3c6c');sys.exit(1 if fail=='hash-producer' else 0)
if name in ['cat','sed']:
    data=Path(args[-1]).read_bytes()
    if name=='sed':data=b'\n'.join(data.splitlines()[:2])+b'\n'
    sys.stdout.buffer.write(data);sys.exit(1 if fail==name+'-producer' else 0)
raise RuntimeError(name)
'''


class ShellTests(unittest.TestCase):
    def run_code(self,kind,fail=''):
        with tempfile.TemporaryDirectory(prefix='d1-shell-') as directory:
            root=Path(directory)
            for name in ['bin','dev','installed','installed/etc','installed/etc/signify']:(root/name).mkdir()
            (root/'dev/MAKEDEV').write_text('exit '+('1' if fail=='makedev' else '0')+'\n')
            (root/'installed/bsd').write_bytes(b'not executable')
            for name in ['rc.conf.local','installurl','fstab','myname']:(root/'installed/etc'/name).write_text('public fixture\n')
            if fail=='absent':(root/'installed/etc/rc.conf.local').unlink()
            if fail=='oversize':(root/'installed/etc/installurl').write_text('x'*2049)
            if fail=='symlink':
                (root/'installed/etc/installurl').unlink();(root/'installed/etc/installurl').symlink_to(root/'installed/etc/myname')
            for name in ['base','pkg','syspatch']:(root/'installed/etc/signify'/('openbsd-79-'+name+'.pub')).write_text('untrusted comment: public fixture\n'+'RWR'+'A'*53+'\n')
            for name in ['print','dd','ls','mkdir','mount_cd9660','mount','sha256','cat','sed']:
                q=root/'bin'/name;q.write_text('#!'+sys.executable+'\n'+MOCK);q.chmod(0o700)
            if kind=='device':code=device_command(CONTEXT)
            elif kind=='media':code=media_command(CONTEXT)
            else:
                (root/'media').mkdir();(root/'media/context.txt').write_text(('b'*64 if fail=='context' else CONTEXT)+'\n')
                (root/'media/bootstrap_checks.sh').write_text((ROOT/'tools/ramdisk_discovery/bootstrap_checks.sh').read_text())
                code=(ROOT/'tools/ramdisk_discovery/discover.sh').read_text()
                code=code.replace('PATH=/bin:/sbin:/usr/bin:/usr/sbin','PATH='+str(root/'bin'))
            # Preserve /dev/null and device identity names; translate only setup cd1c and paths.
            if kind=='device':code=code.replace('cd /dev ', 'cd '+str(root/'dev')+' ').replace('ls -ln /dev/cd1c','ls -ln '+str(root/'dev/cd1c'))
            code=code.replace('/probe',str(root/'media')).replace('/mnt',str(root/'installed'))
            q=root/'script.sh';q.write_text(code)
            env={'PATH':str(root/'bin'),'HOME':str(root),'TMPDIR':str(root),'LC_ALL':'C','MOCK_ROOT':str(root),'MOCK_FAIL':fail,'PYTHONDONTWRITEBYTECODE':'1'}
            r=subprocess.run(['/bin/sh',str(q),CONTEXT],cwd=root,env=env,capture_output=True,text=True,timeout=15)
            # Check raw framing before private-path normalization, then adjust only
            # normalized record byte counts. This is explicitly mock transport.
            def normalize(match):
                header,size,body,end=match.groups()
                normalized_body=body.replace(str(root/'installed'),'/mnt').replace(str(root/'media'),'/probe')
                normalized_header=header.replace(str(root/'installed'),'/mnt').replace(str(root/'media'),'/probe')
                count=len(normalized_body.rstrip('\n')) if len(body.rstrip('\n'))==int(size) else int(size)
                return normalized_header+str(count)+'\n'+normalized_body+end
            out=re.sub(r'(^[A-Z0-9_]+_BEGIN[^\n]*bytes=)([0-9]+)\n(.*?)(^[A-Z0-9_]+_END\n)',normalize,r.stdout,flags=re.M|re.S)
            out=out.replace(str(root/'installed'),'/mnt').replace(str(root/'media'),'/probe')
            events=(root/'events').read_text()
            # Read-only diagnostics must leave every existing public file intact.
            after={x.name:x.read_bytes() for x in (root/'installed/etc').iterdir() if x.is_file() and not x.is_symlink()}
            return r,out,events,after

    def test_device_status_identity_and_export(self):
        for fail in ['', 'device-type','major','minor','device-producer','makedev','export']:
            with self.subTest(fail=fail):
                r,out,events,_=self.run_code('device',fail)
                self.assertIn('D1_DEVICE_BEGIN',out)
                if not fail:
                    self.assertIn('D1_DEVICE_READY_'+CONTEXT,out);preflight(out,'device')
                else:
                    self.assertIn('D1_FAIL ',out);self.assertNotIn('D1_DEVICE_READY_',out)

    def test_media_failure_preserves_actual_snapshot_and_no_ready(self):
        for fail in ['', 'mount-command','mount-producer','export']:
            with self.subTest(fail=fail):
                r,out,events,_=self.run_code('media',fail)
                self.assertIn('D1_MOUNT_TABLE_BEGIN',out);self.assertIn('cd9660 (local, read-only)',out)
                if not fail:preflight(out,'media');self.assertIn('D1_MEDIA_READY_',out)
                else:self.assertNotIn('D1_MEDIA_READY_',out);self.assertIn('D1_FAIL ',out)

    def test_actual_diagnostic_script_public_only_readonly_and_optional_status(self):
        for fail in ['', 'absent','symlink','ls-producer','sed-producer']:
            with self.subTest(fail=fail):
                r,out,events,after=self.run_code('discover',fail)
                self.assertEqual(r.returncode,0,(out,r.stderr))
                rows=observations(out,CONTEXT);self.assertEqual(len(rows),24)
                self.assertIn('D1_COMPLETE '+CONTEXT,out)
                self.assertTrue(all(data==b'public fixture\n' for data in after.values()))
                self.assertFalse(any(word in events for word in ['master.passwd','random.seed','host.random','mv ','sync ','reboot']))
                if fail:self.assertTrue(any(row['status']!=0 for row in rows))

    def test_required_failed_or_oversize_producers_never_complete(self):
        for fail in ['hash-producer','mount-producer','wrong-media','writable-media','context','cat-producer','oversize','export']:
            with self.subTest(fail=fail):
                r,out,events,_=self.run_code('discover',fail)
                self.assertNotEqual(r.returncode,0,(out,r.stderr))
                self.assertNotIn('D1_COMPLETE ',out)

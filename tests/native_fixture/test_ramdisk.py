"""Run the real script's logic in a private translated path/utility namespace.

This is Mac shell/mock evidence. The separate actual-image phase audit establishes
RAMDISK command availability; Mac shell builtins establish no OpenBSD fact.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SOURCE=Path(__file__).resolve().parents[2]/'tools/native_fixture/ramdisk.sh'
RC=b'sshd_flags=NO\nntpd_flags=NO\nsmtpd_flags=NO\nunwind_flags=NO\nsndiod_flags=NO\n'
URL=b'file:///mnt/probe\n'
CONTEXT='a'*64
DISPATCH=r'''
import hashlib,json,os,sys
from pathlib import Path
name=Path(sys.argv[0]).name
args=sys.argv[1:]
root=Path(os.environ['MOCK_ROOT']);fail=os.environ.get('MOCK_FAIL','')
with (root/'events').open('a') as stream:stream.write(name+' '+repr(args)+'\n')
if fail=='missing-cat' and name=='cat':sys.exit(127)
if name=='print':print(' '.join(args[2:]));sys.exit(0)
if name=='mount':
    print(('/dev/sd0a' if fail=='root' else '/dev/rd0a')+' on / type ffs (local)')
    print('/dev/sd0d on '+str(root/'target')+'/usr type ffs (asynchronous, local, nodev)')
    print('/dev/sd0e on '+str(root/'target')+'/home type ffs (asynchronous, local, nodev, nosuid)')
    print('/dev/sd0a on '+str(root/'target')+' type ffs ('+('read-only, ' if fail=='readonly' else '')+'asynchronous, local)')
    print(('/dev/cd0c' if fail=='media' else '/dev/cd1c')+' on '+str(root/'media')+' type cd9660 (local, read-only, norrip)');sys.exit(0)
if name=='sha256':
    path=args[-1]
    if path=='/bin/sh' and fail=='shell':print('0'*64);sys.exit(0)
    if path=='/bin/sh':print('1d84976b533a19eb0d26b40d19b56798868032c6fde8db84dc6af905eace3c6c');sys.exit(0)
    if fail=='readback' and path.endswith('/installurl') and '.vectivium' not in path:print('0'*64);sys.exit(0)
    print(hashlib.sha256(Path(path).read_bytes()).hexdigest())
    phase='stage' if '.vectivium' in path else 'final'
    sys.exit(1 if fail==phase+'-producer-'+Path(path).name or fail=='key-producer' and path.endswith('.pub') else 0)
if name=='cat':
    if args:sys.stdout.buffer.write(Path(args[0]).read_bytes())
    else:
        data=sys.stdin.buffer.read()
        if fail=='write-failure':sys.exit(1)
        if fail!='empty-redirection':sys.stdout.buffer.write(data)
    sys.exit(1 if args and fail=='context-producer' else 0)
if name=='mkdir':
    try:Path(args[0]).mkdir()
    except FileExistsError:sys.exit(1)
    sys.exit(0)
if name=='mv':
    if fail=='move':sys.exit(1)
    os.replace(*args);sys.exit(0)
if name=='sync':sys.exit(0)
raise RuntimeError(name)
'''


class RamdiskTests(unittest.TestCase):
    def run_script(self,fail='',preexisting=False):
        with tempfile.TemporaryDirectory(prefix='n2mock-') as directory:
            root=Path(directory)
            for name in ['bin','target','target/etc','target/etc/signify','target/usr','target/home','media']:(root/name).mkdir()
            records=json.loads((SOURCE.parents[2]/'docs/milestones/M2a/B1/evidence/d1-v2-discovery.json').read_text())['records']
            for kind in ['base','pkg','syspatch']:
                text=next(r['data'] for r in records if r['record']=='D1_PUBLIC_KEY_BEGIN kind='+kind)+'\n'
                (root/f'target/etc/signify/openbsd-79-{kind}.pub').write_text(text)
            if fail=='wrong-installed-key':(root/'target/etc/signify/openbsd-79-pkg.pub').write_text('wrong public bytes')
            (root/'media/context.txt').write_text(('b'*64 if fail=='context' else CONTEXT)+'\n')
            if preexisting:(root/'target/etc/.vectivium-n2-bootstrap').mkdir()
            if fail=='etc-link':
                (root/'target/etc').rename(root/'target/saved-etc')
                (root/'target/etc').symlink_to(root/'target/saved-etc')
            (root/'media/bootstrap_checks.sh').write_text(SOURCE.with_name('bootstrap_checks.sh').read_text().replace('/mnt',str(root/'target')))
            for name in ['cat','sha256','print','mount','mkdir','mv','sync']:
                path=root/'bin'/name;path.write_text('#!'+sys.executable+'\n'+DISPATCH);path.chmod(0o700)
            # grep is a host text matcher only; no mount/OpenBSD/product runs.
            (root/'bin/grep').symlink_to('/usr/bin/grep')
            (root/'bin/dd').symlink_to('/bin/dd')
            script=SOURCE.read_text()
            script=script.replace('PATH=/bin:/sbin:/usr/bin:/usr/sbin','PATH='+str(root/'bin'))
            script=script.replace('/mnt/etc/',str(root/'target/etc')+'/')
            script=script.replace('vx_bootstrap_files /mnt/etc ', 'vx_bootstrap_files '+str(root/'target/etc')+' ')
            script=script.replace(' /mnt ffs ', ' '+str(root/'target')+' ffs ')
            script=script.replace('/probe/bootstrap_checks.sh',str(root/'media/bootstrap_checks.sh'))
            script=script.replace('/probe/context.txt',str(root/'media/context.txt'))
            script=script.replace(' /probe cd9660 ', ' '+str(root/'media')+' cd9660 ')
            path=root/'script.sh';path.write_text(script)
            env={'PATH':str(root/'bin'),'HOME':str(root),'TMPDIR':str(root),
                 'LC_ALL':'C','MOCK_ROOT':str(root),'MOCK_FAIL':fail,'PYTHONDONTWRITEBYTECODE':'1'}
            result=subprocess.run(['/bin/sh',str(path),CONTEXT],env=env,cwd=root,capture_output=True,timeout=15)
            return result,{p.name:p.read_bytes() for p in (root/'target/etc').iterdir() if p.is_file()},(root/'events').read_text()

    def test_exact_write_and_final_readback_receipt(self):
        result,files,events=self.run_script()
        self.assertEqual(result.returncode,0,(result.stdout,result.stderr,events))
        self.assertEqual(files,{'rc.conf.local':RC,'installurl':URL})
        self.assertTrue(result.stdout.decode().endswith('N2_BOOTSTRAP_READY '+CONTEXT+' '+hashlib.sha256(RC).hexdigest()+' '+hashlib.sha256(URL).hexdigest()+'\n'))
        self.assertIn(b'N3_MOUNT_DIAG_BEGIN',result.stdout)
        self.assertIn(b'cd9660 (local, read-only, norrip)',result.stdout)
        self.assertNotIn('reboot',events)

    def test_missing_empty_partial_move_readback_and_readonly_stop(self):
        for failure in ['missing-cat','empty-redirection','write-failure','move','readback','readonly','shell','root','media','context','etc-link','wrong-installed-key','key-producer']:
            with self.subTest(failure=failure):
                result,files,events=self.run_script(failure)
                self.assertNotEqual(result.returncode,0)
                self.assertNotIn(b'N2_BOOTSTRAP_READY',result.stdout)
                self.assertNotIn('reboot',events)

    def test_existing_stage_never_reused(self):
        result,files,events=self.run_script(preexisting=True)
        self.assertNotEqual(result.returncode,0)
        self.assertFalse(files)
        self.assertNotIn(b'N2_BOOTSTRAP_READY',result.stdout)

    def test_plausible_hash_or_context_with_failed_producer_stops(self):
        for failure in ['context-producer','stage-producer-rc.conf.local','stage-producer-installurl',
                        'final-producer-rc.conf.local','final-producer-installurl']:
            with self.subTest(failure=failure):
                result,files,events=self.run_script(failure)
                self.assertNotEqual(result.returncode,0)
                self.assertNotIn(b'N2_BOOTSTRAP_READY',result.stdout)
                self.assertNotIn('reboot',events)
                if failure.startswith(('context','stage')):
                    self.assertFalse(files)
                    self.assertNotIn('mv ',events)


if __name__ == '__main__':unittest.main()

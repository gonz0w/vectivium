"""Real shell checks under private command/path translation; no native execution.

Release-output spans are retained M1a output. Payload mount syntax is explicitly
source-derived, and matching installed public keys are a constructed positive
control, never a claim that N3 native key readback has happened.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
SHARED = ROOT/'tools/native_fixture/bootstrap_checks.sh'
INSTALLED = ROOT/'tools/native_fixture/installed_checks.sh'
RELEASE = json.loads(Path(__file__).with_name('release-output.json').read_text())
RC = b'sshd_flags=NO\nntpd_flags=NO\nsmtpd_flags=NO\nunwind_flags=NO\nsndiod_flags=NO\n'
URL = b'file:///mnt/probe\n'
KEY = 'RWR'+'A'*53  # constructed public payload; no actual native-key claim
PRINT = 'print() { test "$1" = -r && shift; test "$1" = -- && shift; printf "%s\\n" "$*"; }\n'


class MountTests(unittest.TestCase):
    def test_public_key_reader_failure_is_not_empty_valid_trailer(self):
        with tempfile.TemporaryDirectory(prefix='n3key-') as directory:
            root=Path(directory);script=root/'case.sh'
            script.write_text(PRINT+'. "$SHARED"\nsed() { if test "$2" = 2p; then printf "%s\\n" "$KEY"; else return 1; fi; }\nvx_public_key_equal left right\n')
            result=subprocess.run(['/bin/sh',str(script)],env={'PATH':'/usr/bin:/bin','HOME':str(root),
                'TMPDIR':str(root),'LC_ALL':'C','SHARED':str(SHARED),'KEY':KEY},capture_output=True,timeout=5)
            self.assertNotEqual(result.returncode,0)

    def run_check(self, output, source='/dev/cd1c', target='/probe', fs='cd9660', mode='ro', status=0):
        with tempfile.TemporaryDirectory(prefix='n3mount-') as directory:
            root=Path(directory);(root/'mounts').write_text(output)
            script=root/'check.sh'
            script.write_text(PRINT+'. "$SHARED"\nmount() { /bin/cat "$ROOT/mounts"; return "$STATUS"; }\n'
                              'vx_mount_snapshot && vx_mount_require "$SOURCE" "$TARGET" "$FS" "$MODE"\n')
            return subprocess.run(['/bin/sh',str(script)],env={'PATH':'/usr/bin:/bin','HOME':str(root),
                'TMPDIR':str(root),'LC_ALL':'C','ROOT':str(root),'SHARED':str(SHARED),'SOURCE':source,
                'TARGET':target,'FS':fs,'MODE':mode,'STATUS':str(status)},capture_output=True,timeout=5)

    def test_option_set_source_derived_order_and_permutations(self):
        for options in ['local, read-only','read-only, local','local, nodev, read-only, nosuid']:
            raw='/dev/cd1c on /probe type cd9660 ('+options+')\n'
            result=self.run_check(raw)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertIn(raw.encode(),result.stdout)
            self.assertIn(b'N3_MOUNT_DIAG_END',result.stdout)

    def test_readonly_is_exact_required_noncontradictory_token(self):
        for options in ['local','local, rw','local, not-read-only','local, readonly','local, read-only, rw',
                        'local, read-only, read-only','read-only','local,, read-only','local, read-only,',
                        'local,  read-only','local, read-only extra','local, read-only, unknown']:
            with self.subTest(options=options):
                result=self.run_check('/dev/cd1c on /probe type cd9660 ('+options+')\n')
                self.assertNotEqual(result.returncode,0)

    def test_source_target_filesystem_alias_and_duplicate_identity(self):
        good='/dev/cd1c on /probe type cd9660 (local, read-only)\n'
        for raw in [good.replace('cd1c','cd0c'),good.replace('/dev/cd1c','/dev/rcd1c'),
                    good.replace('/dev/cd1c','0123456789abcdef.c'),good.replace('/probe','/probe-other'),
                    good.replace('cd9660','ffs'),good+good,good.replace('cd1c','cd1c (0123456789abcdef.c)')]:
            with self.subTest(raw=raw):self.assertNotEqual(self.run_check(raw).returncode,0)

    def test_exact_disklabel_annotation_and_retained_ramdisk_rows(self):
        self.assertEqual(self.run_check(RELEASE['ramdisk_mounts'],'/dev/rd0a','/','ffs','rw').returncode,0)
        self.assertEqual(self.run_check(RELEASE['ramdisk_mounts'],'/dev/sd0a','/mnt','ffs','rw').returncode,0)
        raw='/dev/sd0a (b32ebef392fa86d9.a) on /mnt type ffs (rw, asynchronous, local)\n'
        self.assertEqual(self.run_check(raw,'/dev/sd0a','/mnt','ffs','rw').returncode,0)
        for bad in [raw.replace('.a)','.b)'),raw.replace('b32ebef392fa86d9','bad'),
                    raw.replace('(rw,','(read-only,'),raw.replace('/dev/sd0a ','')]:
            self.assertNotEqual(self.run_check(bad,'/dev/sd0a','/mnt','ffs','rw').returncode,0)

    def test_failed_empty_and_oversize_observations_keep_bounded_diagnostics(self):
        for raw,status in [('',0),('mount: permission denied\n',1),('x'*5000,0)]:
            result=self.run_check(raw,status=status)
            self.assertNotEqual(result.returncode,0)
            self.assertIn(b'N3_MOUNT_DIAG_BEGIN',result.stdout)
            self.assertIn(b'N3_MOUNT_DIAG_END',result.stdout)
            self.assertLess(len(result.stdout),4300)


MOCK = r'''
import hashlib,json,os,sys
from pathlib import Path
root=Path(os.environ['ROOT']);name=Path(sys.argv[0]).name;args=sys.argv[1:]
with (root/'events').open('a') as f:f.write(name+' '+repr(args)+'\n')
data=json.loads((root/'data.json').read_text())
if name=='sha256':
    p=Path(args[-1]);print(hashlib.sha256(p.read_bytes()).hexdigest())
elif name in ['mount','uname','id','ifconfig','syspatch','pkg_info']:
    sys.stdout.write(data[name]);sys.exit(data.get(name+'_status',0))
else:raise RuntimeError(name)
'''


class InstalledTests(unittest.TestCase):
    def run_case(self, failure='', phase='patch', inventory=None):
        with tempfile.TemporaryDirectory(prefix='n3installed-') as directory:
            root=Path(directory)
            for d in ['bin','etc','etc/signify','media','media/packages']:(root/d).mkdir()
            (root/'etc/rc.conf.local').write_bytes(RC)
            (root/'etc/installurl').write_bytes(URL if failure!='installurl' else b'https://cdn.openbsd.org/pub/OpenBSD\n')
            if failure=='rc':(root/'etc/rc.conf.local').write_bytes(b'sshd_flags=YES\n')
            for kind in ['base','pkg','syspatch']:
                value=KEY if failure!='wrong-key' or kind!='pkg' else 'RWS'+'B'*53
                if failure=='empty-keys':value=''
                (root/f'etc/signify/openbsd-79-{kind}.pub').write_text('untrusted comment: native\n'+value+'\n')
                ref='' if failure=='empty-keys' else KEY
                (root/f'media/openbsd-79-{kind}-reference.pub').write_text('untrusted comment: reference\n'+ref+'\n')
            (root/'media/context.txt').write_text(('b'*64 if failure=='context' else 'a'*64)+'\n')
            for i in range(7):(root/f'media/packages/{i}.tgz').write_text('synthetic archive name only')
            kernel='211' if phase=='patch' else '16'
            data={'mount':'/dev/sd0a on / type ffs (local)\n/dev/cd1c on '+str(root/'media')+' type cd9660 (local, read-only)\n',
                  'uname':RELEASE['uname_patched'].replace('GENERIC#16','GENERIC#'+kernel),
                  'id':'0\n','ifconfig':RELEASE['interfaces'],'syspatch':RELEASE['patches'],'pkg_info':RELEASE['packages']}
            if failure=='kernel':data['uname']=data['uname'].replace('GENERIC#'+kernel,'GENERIC#99')
            if failure=='iface':data['ifconfig']+='vio0: flags=0<>\n'
            if failure=='readonly':data['mount']=data['mount'].replace('(local)','(local, read-only)')
            if failure=='wrong-root':data['mount']=data['mount'].replace('/dev/sd0a','/dev/sd1a')
            if failure=='producer':data['syspatch_status']=1;data['pkg_info_status']=1
            if failure=='inventory':data['syspatch']+='999_unknown\n';data['pkg_info']+='unexpected-1.0\n'
            (root/'data.json').write_text(json.dumps(data))
            for name in ['sha256','mount','uname','id','ifconfig','syspatch','pkg_info']:
                q=root/'bin'/name;q.write_text('#!'+sys.executable+'\n'+MOCK);q.chmod(0o700)
            installed=INSTALLED.read_text().replace('/etc',str(root/'etc'))
            (root/'installed.sh').write_text(installed)
            script=PRINT+'. "$SHARED"\n. "$ROOT/installed.sh"\n'
            if inventory:
                expected=RELEASE[inventory];(root/'expected').write_text(expected)
                script+='vx_inventory "$KIND" "$ROOT/actual" "$ROOT/expected"\n'
            else:
                script+='vx_installed_preflight "$PHASE" "$ROOT/media" "'+('a'*64)+'" || exit 1\nset -- "$ROOT"/media/packages/*.tgz\ntest "$#" = 7\n'
            (root/'case.sh').write_text(script)
            result=subprocess.run(['/bin/sh',str(root/'case.sh')],env={'PATH':str(root/'bin')+':/usr/bin:/bin',
                'ROOT':str(root),'SHARED':str(SHARED),'PHASE':phase,'KIND':inventory or '',
                'HOME':str(root),'TMPDIR':str(root),'LC_ALL':'C','PYTHONDONTWRITEBYTECODE':'1'},capture_output=True,timeout=10)
            return result,(root/'events').read_text(),(root/'etc/installurl').read_bytes()

    def test_both_boots_config_readback_keys_interfaces_and_globs(self):
        for phase in ['patch','all']:
            result,events,url=self.run_case(phase=phase)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertIn(('N3_INSTALLED_READY '+phase).encode(),result.stdout)
            self.assertEqual(url,URL)
            self.assertNotIn('pkg_add',events)

    def test_pre_mutation_unknowns_fail_and_never_rewrite_installsource(self):
        for failure in ['installurl','rc','wrong-key','empty-keys','kernel','iface','readonly','wrong-root','context']:
            with self.subTest(failure=failure):
                result,events,url=self.run_case(failure)
                self.assertNotEqual(result.returncode,0)
                self.assertNotIn(b'N3_INSTALLED_READY',result.stdout)
                self.assertNotRegex(events,r'(?m)^syspatch ')
                if failure=='installurl':self.assertEqual(url,b'https://cdn.openbsd.org/pub/OpenBSD\n')

    def test_retained_patch_and_package_inventories_status_and_closure(self):
        for kind in ['patches','packages']:
            for failure in ['', 'inventory','producer']:
                with self.subTest(kind=kind,failure=failure):
                    result,events,url=self.run_case(failure,inventory=kind)
                    self.assertEqual(result.returncode==0,not failure,result.stderr)
                    self.assertIn(b'N3_INVENTORY_BEGIN',result.stdout)
                    self.assertIn(RELEASE[kind].strip().encode(),result.stdout)


if __name__ == '__main__':unittest.main()

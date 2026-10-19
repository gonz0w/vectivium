import ast
import json
from pathlib import Path
import unittest
from diagnostics import METADATA, PUBLIC_FILES, KEY_FILES, block, observations, preflight
from serial_driver import Driver, PROMPT, SerialError, device_command, media_command

ROOT=Path(__file__).resolve().parents[2]
CONTEXT='a'*64
RECORDED=json.loads((ROOT/'tests/native_fixture/recorded-installer.json').read_text())['frames']
RELEASE=json.loads((ROOT/'tests/native_fixture/release-output.json').read_text())
CAPTURED=json.loads((ROOT/'tests/ramdisk_discovery/captured-d1.json').read_text())
MOUNTS=CAPTURED['mounts']+'\n'


def record(marker,data='',identity='',status=0):
    data=data.rstrip('\n')
    return marker+'_BEGIN'+(' '+identity if identity else '')+f' status={status} bytes={len(data)}\n'+data+'\n\n'+marker+'_END\n'


def observe():
    text='D1_OBSERVATIONS_BEGIN '+CONTEXT+'\n'
    text+='D1_SHELL_SHA256 1d84976b533a19eb0d26b40d19b56798868032c6fde8db84dc6af905eace3c6c\n'
    text+=record('N3_MOUNT_DIAG',MOUNTS)
    text+='D1_REQUIRED ramdisk-root=matched\nD1_REQUIRED installed-target=matched\nD1_REQUIRED payload-readonly=matched\n'
    text+='D1_INSTALLED_SHAPE observed\n'
    for path in METADATA:text+=record('D1_METADATA','public metadata','path='+path)
    for path in PUBLIC_FILES:text+=record('D1_PUBLIC_FILE','absent-or-unstatable','path='+path,status=127)
    for kind in ['base','pkg','syspatch']:text+=record('D1_PUBLIC_KEY','synthetic public comment\n'+'RWR'+'A'*53,'kind='+kind)
    for path in PUBLIC_FILES+KEY_FILES:text+=record('D1_PUBLIC_HASH','b'*64,'path='+path)
    return text+'D1_OBSERVATIONS_END\nD1_COMPLETE '+CONTEXT+'\n'


def frames():
    return RECORDED+[device_command(CONTEXT)+'\n'+record('D1_DEVICE','brw-r----- 1 0 5 6, 66 Oct 18 00:00 cd1c')+'D1_DEVICE_READY_'+CONTEXT+'\n'+PROMPT,
                     media_command(CONTEXT)+'\n'+record('D1_MOUNT_COMMAND')+record('D1_MOUNT_TABLE',MOUNTS)+'D1_MEDIA_READY_'+CONTEXT+'\n'+PROMPT,
                     '/bin/sh /probe/discover.sh '+CONTEXT+'\n'+observe()+PROMPT]


class DiscoveryTests(unittest.TestCase):
    def replay(self,stop=None,width=None):
        d=Driver(CONTEXT,lambda:0,True);sent=[]
        for i,text in enumerate(frames()[:stop]):
            got=[]
            for chunk in [text] if width is None else [text[j:j+width] for j in range(0,len(text),width)]:
                response=d.feed(chunk)
                if response is not None:got.append(response)
            expected=d.steps[i][1]
            self.assertEqual(got,[] if expected is None else [(expected+'\n').encode()])
            sent+=got
        return d,sent

    def test_actual_installer_and_constructed_diagnostics_split_replay(self):
        for width in [None,1,7,31]:
            d,sent=self.replay(width=width);self.assertTrue(d.done);d.eof()
            self.assertEqual(len(sent),25)
            self.assertEqual(sent[21],b's\n')
            self.assertFalse(any(x.strip() in [b'reboot',b'halt'] or b'guest.sh' in x for x in sent))

    def test_missing_duplicate_wrong_context_or_inventory_fails(self):
        good=observe()+PROMPT
        variants=[PROMPT,good.replace('a'*64,'b'*64),good.replace('D1_OBSERVATIONS_END\n',''),
                  good.replace('D1_PUBLIC_KEY_BEGIN kind=base','D1_PUBLIC_KEY_BEGIN kind=unknown'),
                  good.replace('status=127 bytes=20','status=127 bytes=21',1),
                  good.replace('D1_COMPLETE '+CONTEXT+'\n',('D1_COMPLETE '+CONTEXT+'\n')*2),
                  good.replace('D1_OBSERVATIONS_END\n',record('D1_METADATA','extra','path=/other')+'D1_OBSERVATIONS_END\n')]
        for text in variants:
            with self.subTest(text=text[:80]):
                d,_=self.replay(25)
                with self.assertRaises(SerialError):d.feed(text)
                self.assertFalse(d.done)

    def test_literal_command_echo_does_not_count_as_terminal_failure(self):
        d,_=self.replay(23)
        text=device_command(CONTEXT)+'\n'+frames()[23]
        self.assertEqual(d.feed(text),(media_command(CONTEXT)+'\n').encode())

    def test_failed_export_and_unexpected_native_boot_stop(self):
        for index,text in [(23,'D1_FAIL device-observation\n'+PROMPT),(24,'D1_FAIL media-observation\n'+PROMPT),
                           (25,'OpenBSD 7.9 (GENERIC) #211:\n'),(25,'D1_FAIL key-export\n'+PROMPT)]:
            d,_=self.replay(index)
            with self.assertRaises(SerialError):d.feed(text)
            self.assertFalse(d.done)

    def test_transport_status_count_bounds_and_optional_missing(self):
        self.assertEqual(len(observations(observe(),CONTEXT)),24)
        self.assertEqual([r['status'] for r in observations(observe(),CONTEXT) if 'PUBLIC_FILE' in r['record']],[127]*4)
        for data in [record('D1_DEVICE','x',status=1),record('D1_DEVICE','x'*1025),record('D1_DEVICE','x')*2]:
            with self.assertRaises(ValueError):preflight(data,'device')
        with self.assertRaises(ValueError):preflight(record('D1_MOUNT_COMMAND')+record('D1_MOUNT_TABLE'),'media')

    def test_timeout_eof_unknown_disk_sets_and_prompt(self):
        for index,old,new in [(0,'BOOTAA64 1.24','BOOTAA64 0'),(1,'RAMDISK','GENERIC'),
                             (10,'sd0.','sd0 sd1.'),(17,'[X] man79.tgz','[X] comp79.tgz'),
                             (21,'successfully completed!','FAILED')]:
            d,_=self.replay(index)
            with self.assertRaises(SerialError):d.feed(frames()[index].replace(old,new))
        d=Driver(CONTEXT,lambda:0,True)
        with self.assertRaises(SerialError):d.eof()
        with self.assertRaises(SerialError):d.feed('Unknown question? [yes]')
        d.now=lambda:9999
        with self.assertRaises(SerialError):d.check()

    def test_no_full_fixture_import_or_dispatch_and_exact_budget_argv(self):
        import host
        self.assertEqual((host.TOTAL_SECONDS,host.CLEANUP_RESERVE_SECONDS,host.CAP),(1800,900,805306368))
        argv=host.qemu_argv('/pinned/qemu')
        self.assertIn('-no-reboot',argv);self.assertEqual(argv[argv.index('-nic')+1],'none')
        self.assertEqual(argv[argv.index('-smp')+1],'1');self.assertEqual(argv[argv.index('-m')+1],'1024')
        text=(ROOT/'tools/ramdisk_discovery/host.py').read_text()
        for forbidden in ['cross-build','GOTOOLCHAIN','pkg_add','syspatch79-','guest.sh','ramdisk.sh','native_fixture']:
            self.assertNotIn(forbidden,text)
        self.assertNotIn('reboot', '\n'.join(x[1] or '' for x in Driver(CONTEXT,lambda:0,True).steps))

import re
import json
from pathlib import Path
import unittest
from serial_driver import ConsoleFilter, Driver, PASSWORD, PROMPT, SerialError

CONTEXT = 'a'*64


def frame(driver, index):
    prompt, response = driver.steps[index]
    before = {
        0:'OpenBSD/arm64 BOOTAA64 1.24\n',
        1:'OpenBSD 7.9 (RAMDISK) #211\n',
        10:'Available disks are: sd0.\n',
        17:'[X] bsd [ ] comp79.tgz [X] bsd.rd [X] base79.tgz [X] man79.tgz\n',
        21:'CONGRATULATIONS! Your OpenBSD install has been successfully completed!\n',
        23:'N2_MEDIA_'+CONTEXT+'\n',
        24:driver.receipt+'\n',
        26:'rc.conf.local installurl\n',
        27:'OpenBSD 7.9 (GENERIC) #13\n',
        30:'N1_PATCHES_READY_REBOOT_SAME_GUEST\n',
        32:'rc.conf.local installurl\n',
        33:'OpenBSD 7.9 (GENERIC) #16\n',
    }.get(index,'')
    return before+prompt


class SerialTests(unittest.TestCase):
    def driver(self):
        return Driver(CONTEXT,lambda:0,True)

    def replay(self, driver, stop=None, width=None):
        responses=[]
        for index in range(len(driver.steps) if stop is None else stop):
            raw=frame(driver,index)
            chunks=[raw] if width is None else [raw[i:i+width] for i in range(0,len(raw),width)]
            got=[]
            for chunk in chunks:
                value=driver.feed(chunk)
                if value is not None:got.append(value)
            self.assertEqual(got,[(driver.steps[index][1]+'\n').encode()])
            responses.extend(got)
        return responses

    def test_every_prompt_split_and_coalesced_bytes(self):
        for width in [None,1,2,7,31]:
            with self.subTest(width=width):
                d=self.driver();responses=self.replay(d,width=width)
                self.assertTrue(d.done);d.eof()
                self.assertEqual(len(responses),len(d.steps))
                self.assertTrue(all(x.count(b'\n')==1 for x in responses))

    def test_split_terminal_controls_and_truncation(self):
        raw=b'abc\x1b[31mdef\x1b[0m\r\n'
        for width in [1,2,7,100]:
            cleaner=ConsoleFilter()
            got=b''.join(cleaner.feed(raw[i:i+width]) for i in range(0,len(raw),width))
            self.assertEqual(got,b'abcdef\r\n');cleaner.eof()
        cleaner=ConsoleFilter();cleaner.feed(b'abc\x1b[')
        with self.assertRaises(SerialError):cleaner.eof()

    def test_retained_actual_installer_trace_through_shell_entry(self):
        recorded=json.loads(Path(__file__).with_name('recorded-installer.json').read_text())
        self.assertEqual(len(recorded['frames']),23)
        for width in [None,1,7,31]:
            d=self.driver()
            for index,raw in enumerate(recorded['frames']):
                chunks=[raw] if width is None else [raw[i:i+width] for i in range(0,len(raw),width)]
                got=[]
                for chunk in chunks:
                    response=d.feed(chunk)
                    if response is not None:got.append(response)
                self.assertEqual(got,[(d.steps[index][1]+'\n').encode()])
            self.assertEqual(d.index,23)

    def test_unverified_outer_or_bad_context(self):
        for context,verified in [('bad',True),(CONTEXT,False)]:
            with self.assertRaises(SerialError):Driver(context,lambda:0,verified)

    def test_failure_or_missing_receipt_never_reboots(self):
        for bad in [PROMPT,'N2_BOOTSTRAP_FAIL rc-stage-readback\n'+PROMPT,
                    'N2_BOOTSTRAP_READY '+'b'*64+' other hashes\n'+PROMPT,
                    'sh: cat: not found\n'+PROMPT]:
            d=self.driver();self.replay(d,24)
            with self.assertRaises(SerialError):d.feed(bad)
            self.assertEqual(d.index,24)

    def test_empty_file_or_partial_write_receipt_is_not_enough(self):
        d=self.driver();self.replay(d,24)
        with self.assertRaises(SerialError):d.feed('N2_BOOTSTRAP_FAIL url-final-readback\n'+PROMPT)
        self.assertEqual(d.index,24)

    def test_marker_replay_duplicate_and_echo_fail(self):
        for index,bad in [(0,'N2_BOOTSTRAP_READY bad\n'),
                          (23,'print N2_MEDIA_'+CONTEXT+'\n'+PROMPT),
                          (24,None)]:
            d=self.driver();self.replay(d,index)
            if bad is None:bad=d.receipt+'\n'+d.receipt+'\n'+PROMPT
            with self.assertRaises(SerialError):d.feed(bad)

    def test_disk_sets_kernel_and_firmware_identity_guards(self):
        for index,old,new in [(0,'BOOTAA64 1.24','BOOTAA64 1.99'),
                             (1,'RAMDISK','GENERIC'),(10,'sd0.','sd0 sd1.'),
                             (17,'[X] man79.tgz','[X] comp79.tgz'),
                             (21,'successfully completed!','failed'),
                             (26,'installurl','other'),(27,'GENERIC','RAMDISK'),
                             (30,'N1_PATCHES_READY_REBOOT_SAME_GUEST','N1_PATCH_FAILED')]:
            d=self.driver();self.replay(d,index)
            with self.subTest(index=index),self.assertRaises(SerialError):
                d.feed(frame(d,index).replace(old,new))

    def test_no_multi_prompt_queue_eof_timeout_or_unknown_question(self):
        d=self.driver()
        with self.assertRaises(SerialError):d.feed(frame(d,0)+'\n'+frame(d,1))
        with self.assertRaises(SerialError):self.driver().eof()
        with self.assertRaises(SerialError):self.driver().feed('Unexpected disk repair? [yes]')
        clock=[0];d=Driver(CONTEXT,lambda:clock[0],True);clock[0]=121
        with self.assertRaises(SerialError):d.check()


if __name__ == '__main__':unittest.main()

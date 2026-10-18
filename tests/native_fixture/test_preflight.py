import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from serial_driver import Driver

CONTEXT='a'*64
MOCK=r'''
import os,sys
from pathlib import Path
name=Path(sys.argv[0]).name
fail=os.environ['MOCK_FAIL']
if name=='ls':
    if fail=='missing-ls':sys.exit(127)
    print(('crw-r-----' if fail=='type' else 'brw-r-----')+' 1 0 5 '+('7,' if fail=='major' else '6,')+' '+('67' if fail=='minor' else '66')+' Oct 18 00:00 cd1c')
elif name=='mkdir':Path(sys.argv[1]).mkdir()
elif name=='mount_cd9660':sys.exit(1 if fail=='mount' else 0)
elif name=='print':print(' '.join(sys.argv[3:] if sys.argv[1:3]==['-r','--'] else sys.argv[1:]))
else:raise RuntimeError(name)
'''


class PreflightTests(unittest.TestCase):
    def test_actual_controller_preflight_missing_wrong_device_and_mount(self):
        command=Driver(CONTEXT,lambda:0,True).steps[22][1]
        for fail in ['', 'missing-ls','type','major','minor','mount','makedev']:
            with self.subTest(fail=fail),tempfile.TemporaryDirectory(prefix='n2media-') as directory:
                root=Path(directory);(root/'bin').mkdir();(root/'dev').mkdir()
                (root/'dev/MAKEDEV').write_text('exit '+('1' if fail=='makedev' else '0')+'\n')
                for name in ['ls','mkdir','mount_cd9660','print']:
                    path=root/'bin'/name;path.write_text('#!'+sys.executable+'\n'+MOCK);path.chmod(0o700)
                translated=command.replace('/dev',str(root/'dev')).replace('/probe',str(root/'media'))
                result=subprocess.run(['/bin/sh','-c',translated],env={'PATH':str(root/'bin'),'HOME':str(root),
                    'TMPDIR':str(root),'MOCK_FAIL':fail,'LC_ALL':'C','PYTHONDONTWRITEBYTECODE':'1'},capture_output=True,timeout=10)
                if not fail:
                    self.assertEqual(result.returncode,0,result.stderr)
                    self.assertTrue(result.stdout.decode().endswith('N2_MEDIA_'+CONTEXT+'\n'))
                    self.assertIn('N3_DEVICE brw-r-----',result.stdout.decode())
                else:
                    self.assertNotEqual(result.returncode,0)
                    self.assertNotIn(b'N2_MEDIA_',result.stdout)


if __name__ == '__main__':unittest.main()

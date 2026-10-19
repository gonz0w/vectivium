"""Preparation failure retains partial timing without starting native tools."""
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import host
from test_discovery import ROOT


class PrepareTests(unittest.TestCase):
    def test_failed_single_download_retains_setup_signature_bytes_and_duration(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);packet=root/'packet';packet.mkdir();(packet/'verification').mkdir()
            job=root/'job'
            pins=json.loads((ROOT/'docs/milestones/M2a/D1/input-pins.json').read_text())
            verification=json.loads((ROOT/'docs/milestones/M2a/D1/verification.json').read_text())
            (packet/'inputs.json').write_text(json.dumps(pins));(packet/'verification.json').write_text(json.dumps(verification))
            for name in ['7.9-arm64-SHA256.sig','7.9-arm64-SHA256']:(packet/'verification'/name).write_bytes(b'constructed public checksum')
            mapping={x.get('path',x.get('source')):x['sha256'] for x in pins['tools'].values()}
            def popen(*args,**kwargs):
                (job/'control/jobwatch.ready').write_text('ready\n')
                return SimpleNamespace(pid=43,poll=lambda:None)
            class Response:
                count=0
                def __enter__(self):return self
                def __exit__(self,*args):pass
                def geturl(self):return pins['objects'][0]['url']
                def read(self,size):
                    self.count+=1
                    if self.count==1:return b'x'*1024
                    raise TimeoutError('constructed interrupted download')
            opener=SimpleNamespace(open=lambda *args,**kwargs:Response())
            with patch.object(host,'PACKET',packet),patch.object(host,'JOB',job),\
                 patch.object(host,'verify_packet',return_value='a'*64),\
                 patch.object(host,'process',return_value={'birth':'owned'}),\
                 patch.object(host.subprocess,'Popen',side_effect=popen),\
                 patch.object(host,'capacity',return_value={'constructed':True}),\
                 patch.object(host,'limits_ok'),patch.object(host,'sha',side_effect=lambda p:mapping[str(p)]),\
                 patch.object(host,'signed_message',return_value=b'constructed public checksum'),\
                 patch.object(host,'checksum_manifest',return_value={'install79.iso':pins['objects'][0]['sha256']}),\
                 patch.object(host.urllib.request,'build_opener',return_value=opener):
                with self.assertRaises(TimeoutError):
                    host.prepare({'source_commit':'b'*40,'authorization_reference':'synthetic test only'},(host.time.time(),host.time.monotonic()))
            timing=host.load(job/'evidence/timings.json')
            self.assertEqual(timing['download_bytes'],1024)
            for name in ['setup_seconds','signature_seconds','download_seconds','preparation_elapsed_seconds']:
                self.assertGreaterEqual(timing[name],0)
            self.assertFalse(timing['shared_cache_used']);self.assertFalse(timing.get('preparation_complete',False))
            self.assertFalse(host.load(job/'state.json')['launched'])
            self.assertEqual(list((job/'run').iterdir()),[])

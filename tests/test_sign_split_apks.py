import io
import os
import shutil
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch
from tools.sign_split_apks import SplitReader, apk_members, sign_archive


def apkzip(names):
    b=io.BytesIO()
    with zipfile.ZipFile(b,'w') as z:
        for name in names:z.writestr(name,b'fake apk '+name.encode())
        z.writestr('toc.pb',b'stale metadata')
    return b.getvalue()

def runner(args,**kwargs):
    class Result: stdout='Signer #1 certificate SHA-256 digest: '+('ab'*32)+'\n'
    if args[:3]==['zipalign','-p','-f']:
        shutil.copyfile(args[-2],args[-1])
    elif args[:2]==['apksigner','sign']:
        shutil.copyfile(args[-1],args[args.index('--out')+1])
    return Result()

class SplitSignTests(unittest.TestCase):
    def test_split_reader(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);(p/'1').write_bytes(b'abc');(p/'2').write_bytes(b'def')
            with io.BufferedReader(SplitReader([p/'1',p/'2'])) as f:
                f.seek(2);self.assertEqual(f.read(3),b'cde');f.seek(-2,2);self.assertEqual(f.read(),b'ef')
    def test_sign_flow_preserves_apks_and_excludes_metadata(self):
        data=apkzip(['base.apk','splits/part.apk']); cut=len(data)//2
        with tempfile.TemporaryDirectory() as t, patch.dict(os.environ,{'ANDROID_DEBUG_KEY_PASSWORD':'test'}):
            p=Path(t);(p/'part1').write_bytes(data[:cut]);(p/'part2').write_bytes(data[cut:]);(p/'key').write_bytes(b'key')
            report=sign_archive([p/'part1',p/'part2'],p/'out.apks',p/'key',runner=runner)
            self.assertEqual(len(report),2)
            with zipfile.ZipFile(p/'out.apks') as z:
                self.assertEqual(z.namelist(),['base.apk','part.apk'])
                self.assertEqual(z.read('part.apk'),b'fake apk splits/part.apk')
            with self.assertRaises(FileExistsError):sign_archive([p/'part1',p/'part2'],p/'out.apks',p/'key',runner=runner)
    def test_reject_bad_names_missing_base_and_incomplete_output(self):
        for names in (['../base.apk'],['split.apk'],['base.apk','x/base.apk']):
            with zipfile.ZipFile(io.BytesIO(apkzip(names))) as z:
                with self.assertRaises(ValueError):apk_members(z)
        with tempfile.TemporaryDirectory() as t, patch.dict(os.environ,{'ANDROID_DEBUG_KEY_PASSWORD':'test'}):
            p=Path(t);(p/'part').write_bytes(apkzip(['base.apk']));(p/'key').write_bytes(b'key')
            def fail(*a,**k):raise RuntimeError('failed')
            with self.assertRaises(RuntimeError):sign_archive([p/'part'],p/'out',p/'key',runner=fail)
            self.assertFalse((p/'out').exists())

if __name__=='__main__':unittest.main()

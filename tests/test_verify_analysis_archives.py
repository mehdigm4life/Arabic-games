import hashlib
import tempfile
import unittest
import zipfile
from pathlib import Path
from tools.verify_analysis_archives import verify

class VerifyTests(unittest.TestCase):
    def test_valid_and_missing(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d);payload=b'abc';m={'files':[{'archive':'a.zip','member':'x','size':3,'sha256':hashlib.sha256(payload).hexdigest()}]}
            self.assertTrue(verify(path,m))
            with zipfile.ZipFile(path/'a.zip','w') as z:z.writestr('x',payload)
            self.assertEqual(verify(path,m),[])
            m['files'][0]['sha256']='bad'; self.assertEqual(len(verify(path,m)),1)
    def test_unsafe_path(self):
        with self.assertRaises(ValueError):verify(Path('.'),{'files':[{'archive':'../a.zip'}]})
if __name__=='__main__':unittest.main()

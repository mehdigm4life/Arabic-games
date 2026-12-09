import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from build_arabic_test_apks import rewrite_zip

class TestRewrite(unittest.TestCase):
 def test_replace_and_preserve(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)
   with zipfile.ZipFile(p/'in','w') as z:
    z.writestr('unchanged',b'abc');z.writestr('changed',b'old')
   (p/'rep').write_bytes(b'newer')
   rewrite_zip(p/'in',p/'out',{'changed':p/'rep'})
   with zipfile.ZipFile(p/'out') as z:
    self.assertEqual(z.read('changed'),b'newer');self.assertEqual(z.read('unchanged'),b'abc')
 def test_missing_replacement_fails(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)
   with zipfile.ZipFile(p/'in','w') as z: z.writestr('a',b'x')
   with self.assertRaises(ValueError): rewrite_zip(p/'in',p/'out',{'b':p/'fake'})
   self.assertFalse((p/'out').exists())

 def test_pipeline_wires_obb_and_splits(self):
  import hashlib, struct
  from unittest.mock import patch
  import build_arabic_test_apks as builder
  with tempfile.TemporaryDirectory() as d:
   p=Path(d); r=p/'resources';r.mkdir();(r/'replacement').write_bytes(b'new payload')
   names=b'target\0'; records=struct.pack('<QQIIHH',1,0,3,0,0,0)
   raw=b'3ATT'+struct.pack('<III',2,len(names),1)+records+names+b'old'
   obb=b'NCTT'+struct.pack('<Q',len(raw))+raw
   with zipfile.ZipFile(p/'base','w') as z: z.writestr('assets/cache_episode_01.obb',obb);z.writestr('classes.dex',b'dex')
   with zipfile.ZipFile(p/'source','w') as z: z.write(p/'base','base.apk');z.writestr('split.apk',b'unchanged split')
   def fake_sign(parts,output,keystore):
    with zipfile.ZipFile(parts[0]) as outer:
     self.assertEqual(outer.read('split.apk'),b'unchanged split')
     (p/'result-base').write_bytes(outer.read('base.apk'))
    with zipfile.ZipFile(p/'result-base') as inner:
     self.assertEqual(inner.read('classes.dex'),b'dex');self.assertIn(b'new payload',inner.read('assets/cache_episode_01.obb'))
    return [{'name':'base.apk','certificate_sha256':'mock'}]
   targets={'target':('replacement',hashlib.sha256(b'old').hexdigest())}
   with patch.object(builder,'TARGETS',targets),patch.object(builder,'sign_archive',fake_sign):
    self.assertEqual(builder.build(p/'source',r,p/'output',p/'key')[0]['certificate_sha256'],'mock')

import hashlib
import struct
import tempfile
import unittest
from pathlib import Path
from tools.nctt_replace_probe import index,replace,digest_region

class TestNcttReplace(unittest.TestCase):
 def test_replace_and_exclusive(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d); names=b'a\0b\0'; records=struct.pack('<QQIIHH',1,0,3,0,0,0)+struct.pack('<QQIIHH',2,3,2,0,0,2)
   raw=b'3ATT'+struct.pack('<III',2,len(names),2)+records+names+b'abcde'
   (p/'in').write_bytes(b'NCTT'+struct.pack('<Q',len(raw))+raw);(p/'new').write_bytes(b'longer')
   replace(p/'in',p/'out',{'a':(p/'new',hashlib.sha256(b'abc').hexdigest())})
   with (p/'out').open('rb') as f:
    _,_,_,base,rows=index(f); self.assertEqual(rows,[('a',0,6),('b',6,2)]); self.assertEqual(digest_region(f,base+6,2),hashlib.sha256(b'de').hexdigest())
   with self.assertRaises(FileExistsError): replace(p/'in',p/'out',{'a':(p/'new',hashlib.sha256(b'abc').hexdigest())})
 def test_wrong_hash(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d); raw=b'3ATT'+struct.pack('<III',2,2,1)+struct.pack('<QQIIHH',1,0,1,0,0,0)+b'a\0x'
   (p/'in').write_bytes(b'NCTT'+struct.pack('<Q',len(raw))+raw); (p/'new').write_bytes(b'y')
   with self.assertRaises(ValueError): replace(p/'in',p/'out',{'a':(p/'new','bad')})
   self.assertFalse((p/'out').exists())

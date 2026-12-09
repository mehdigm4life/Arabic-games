import hashlib
import struct
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from archive_fixed_patch import replace_entry
from telltale_inspect import entries

def archive():
    names=b'a.landb\0b.landb\0'; data=b'abcdef'
    return (b'3ATT'+struct.pack('<III',2,len(names),2)+
            struct.pack('<QQIIHH',0,0,3,0,0,0)+
            struct.pack('<QQIIHH',0,3,3,0,0,8)+names+data)

class ArchivePatchTests(unittest.TestCase):
    def test_one_entry(self):
        raw=archive(); h=hashlib.sha256(b'abc').hexdigest()
        out=replace_entry(raw,'a.landb',b'xyz',h)
        self.assertEqual(entries(out)[1], [('a.landb',b'xyz'),('b.landb',b'def')])
        self.assertEqual(len(out),len(raw))
    def test_rejections(self):
        raw=archive(); h=hashlib.sha256(b'abc').hexdigest()
        for name,data,hashval in [('missing',b'xyz',h),('a.landb',b'x',h),('a.landb',b'xyz','bad')]:
            with self.assertRaises(ValueError): replace_entry(raw,name,data,hashval)
    def test_overlap_rejected(self):
        raw=bytearray(archive()); struct.pack_into('<Q',raw,16+28+8,2)
        with self.assertRaises(ValueError): replace_entry(bytes(raw),'a.landb',b'xyz',hashlib.sha256(b'abc').hexdigest())

if __name__ == '__main__': unittest.main()

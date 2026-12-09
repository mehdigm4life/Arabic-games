import hashlib
import struct
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from landb_fixed_patch import patch
from landb_export import read_records

def field(x): return struct.pack('<II',len(x)+8,len(x))+x

def fixture():
    sp, text = field(b'BIGBY'), field(b'Hello')
    rec = struct.pack('<IQI',42,123,42) + bytes(40) + struct.pack('<I',4+len(sp)+len(text)+8)+sp+text+struct.pack('<II',8,1)
    return b'5VSM'+struct.pack('<IIII',len(rec),0,0,0)+rec

class PatchTests(unittest.TestCase):
    def setUp(self):
        self.data=fixture(); self.row={'entry':'test.landb','id':42,'entry_sha256':hashlib.sha256(self.data).hexdigest(),'translation_ar':'آه!'}
    def test_fixed_bytes(self):
        result=patch(self.data,'test.landb',[self.row]); off=list(read_records(self.data))[0]['text_offset']
        self.assertEqual(result[off:off+5], 'آه!'.encode())
        self.assertEqual(result[:off],self.data[:off]); self.assertEqual(result[off+5:],self.data[off+5:])
    def test_reject_length(self):
        with self.assertRaises(ValueError): patch(self.data,'test.landb',[dict(self.row,translation_ar='مرحبا')])
    def test_reject_hash_id_duplicate(self):
        for rows in ([dict(self.row,entry_sha256='bad')], [dict(self.row,id=99)], [self.row,self.row], []):
            with self.assertRaises(ValueError): patch(self.data,'test.landb',rows)
    def test_reject_tags(self):
        with self.assertRaises(ValueError): patch(self.data,'test.landb',[dict(self.row,translation_ar='[x]')])

if __name__ == '__main__': unittest.main()

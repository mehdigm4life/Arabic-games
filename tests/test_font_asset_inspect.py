import struct
import unittest
from tools.font_asset_inspect import inspect

def fixture():
    name=b'Font'; names=struct.pack('<II',len(name)+8,len(name))+name
    glyphs=b''.join(struct.pack('<I',n)+bytes(44) for n in (65,0x627,0xfe8e))
    body=names+b'0'+bytes(12)+struct.pack('<II',len(glyphs)+8,3)+glyphs
    return b'5VSM'+struct.pack('<IIII',len(body),0,0,0)+body

class FontAssetTests(unittest.TestCase):
    def test_counts(self):
        result=inspect(fixture())
        self.assertEqual((result['glyph_count'],result['arabic_block_ids'],result['arabic_presentation_ids']), (3,1,1))
    def test_truncated_and_bad_magic(self):
        for data in (b'x',fixture()[:-1],b'6VSM'+fixture()[4:]):
            with self.assertRaises(ValueError): inspect(data)

if __name__ == '__main__': unittest.main()

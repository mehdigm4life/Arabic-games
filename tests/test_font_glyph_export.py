import struct
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from font_glyph_export import extract

def fixture(uv=(0.1,0.2,0.3,0.4)):
    name=b'Test'; nameblock=struct.pack('<II',len(name)+8,len(name))+name
    glyph=struct.pack('<Iii9f',65,0,15,*uv,10,20,-1,2,11)
    body=nameblock+b'0'+bytes(12)+struct.pack('<II',56,1)+glyph
    return b'5VSM'+struct.pack('<IIII',len(body),0,0,0)+body

class GlyphExportTests(unittest.TestCase):
    def test_export(self):
        x=extract(fixture()); self.assertEqual(x['glyphs'][0]['id'],65)
        self.assertEqual(x['glyphs'][0]['page'],0); self.assertEqual(x['glyphs'][0]['advance'],11)
    def test_reject_bad_coordinates(self):
        with self.assertRaises(ValueError): extract(fixture((0.3,0.2,0.3,0.4)))
        with self.assertRaises(ValueError): extract(fixture((float('nan'),0.2,0.3,0.4)))

if __name__=='__main__': unittest.main()

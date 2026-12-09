import struct
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
try:
    from font_slot_probe import patch_slot
except ImportError:
    patch_slot = None

FONT=Path(__file__).resolve().parents[1]/'fonts/NotoSansArabic-Regular.ttf'
def field(x): return struct.pack('<II',len(x)+8,len(x))+x

def make_font(overlap=False):
    glyph=struct.pack('<Iii9f',65,0,15,0,.5,0,1,32,64,0,0,32)
    if overlap: glyph+=struct.pack('<Iii9f',66,0,15,0,.5,0,1,32,64,0,0,32)
    count=2 if overlap else 1
    body=field(b'font')+b'0'+bytes(12)+struct.pack('<II',len(glyph)+8,count)+glyph
    body+=struct.pack('<II5I',0,1,4,8,273,8,2)+field(b'name')+field(b'path')+struct.pack('<f',1)+b'0'+struct.pack('<IIII',1,64,64,4)
    pixel=bytes([0xf0,0xff])*64*64
    return b'5VSM'+struct.pack('<IIII',len(body),0,len(pixel)+20,0)+body+pixel

@unittest.skipIf(patch_slot is None, 'install requirements-font.txt')
class SlotTests(unittest.TestCase):
    def test_patch_changes_only_selected_rectangle(self):
        source=make_font(); out=patch_slot(source,65,'ﻣ',FONT,20); start=len(source)-64*64*2
        self.assertEqual(out[:start],source[:start]); self.assertEqual(len(out),len(source))
        self.assertNotEqual(out,source)
        for y in range(64):
            self.assertEqual(out[start+2*(y*64+32):start+2*(y+1)*64],source[start+2*(y*64+32):start+2*(y+1)*64])
    def test_invalid(self):
        for source,ident,char in [(make_font(),99,'م'),(make_font(overlap=True),65,'م'),(make_font(),65,'ab'),(make_font(),65,'\U0010ffff')]:
            with self.assertRaises(ValueError): patch_slot(source,ident,char,FONT,20)

if __name__=='__main__': unittest.main()

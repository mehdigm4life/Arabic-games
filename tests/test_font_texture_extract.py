import struct
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools'))
try:
    from font_texture_extract import decode
except ImportError:
    decode = None

def field(x): return struct.pack('<II',len(x)+8,len(x))+x

def fixture(pages=1, fmt=4, kind=4, platform=2, async_extra=20):
    glyph=struct.pack('<Iii9f',65,0,15,0,1,0,1,2,2,0,0,2)
    names=field(b'font')+b'0'+bytes(12)
    glyph_map=struct.pack('<II',56,1)+glyph
    texture=struct.pack('<II5I',0,pages,kind,8,273,8,platform)+field(b'name')+field(b'path')+struct.pack('<f',1)+b'0'+struct.pack('<IIII',1,2,2,fmt)
    body=names+glyph_map+texture
    pixels=struct.pack('<4H',0xfff0,0xffff,0x000f,0xf0ff)
    return b'5VSM'+struct.pack('<IIII',len(body),0,len(pixels)+async_extra,0)+body+pixels

@unittest.skipIf(decode is None,'install requirements-font.txt')
class TextureTests(unittest.TestCase):
    def test_decode(self):
        img,info=decode(fixture())
        self.assertEqual(img.size,(2,2))
        self.assertEqual(img.getpixel((0,0)),(255,255,255,0))
        self.assertEqual(img.getpixel((1,0)),(255,255,255,255))
        self.assertEqual(img.getpixel((0,1)),(0,0,0,255))
    def test_original_platform_variant(self):
        img,_=decode(fixture(kind=7,platform=0,async_extra=0))
        self.assertEqual(img.getpixel((1,0)),(255,255,255,255))
    def test_unsupported(self):
        for sample in (fixture(pages=2),fixture(fmt=5),fixture()[:-2],fixture(kind=7,platform=0,async_extra=20),fixture(kind=7,platform=2)):
            with self.assertRaises(ValueError): decode(sample)
if __name__=='__main__': unittest.main()

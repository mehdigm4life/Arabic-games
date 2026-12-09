import struct
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
try:
    from font_unicode_probe import build, find_space
    from font_glyph_export import extract
    from font_texture_extract import decode
    from test_font_slot_probe import make_font, FONT
except ImportError:
    build = None

@unittest.skipIf(build is None, 'install requirements-font.txt')
class UnicodeFontProbeTests(unittest.TestCase):
    def test_packing_and_fail_closed(self):
        occupied = [0] * 4
        self.assertEqual(find_space(occupied, 4, 4, 2, 2), (0, 0))
        self.assertEqual(find_space(occupied, 4, 4, 2, 2), (2, 0))
        with self.assertRaises(ValueError): find_space([15]*4, 4, 4, 1, 1)

    def test_preserves_existing_glyphs_and_pixels(self):
        data = make_font()
        out = build(data, FONT, [ord('ﻣ')], size=16, baseline=30)
        start = 20 + 12*struct.unpack_from('<I', out, 16)[0]
        flag = start + 8 + struct.unpack_from('<I', out, start + 4)[0]
        self.assertEqual(out[flag], ord('1'))
        checked = bytearray(out); checked[flag] = ord('0')
        old_rows = extract(data)['glyphs']; new_rows = extract(bytes(checked))['glyphs']
        self.assertEqual(old_rows[0], new_rows[0])
        self.assertIn(ord('ﻣ'), {r['id'] for r in new_rows})
        old_im, _ = decode(data); new_im, _ = decode(bytes(checked))
        self.assertEqual(old_im.crop((0,0,32,64)).tobytes(), new_im.crop((0,0,32,64)).tobytes())
        self.assertNotEqual(old_im.tobytes(), new_im.tobytes())
    def test_original_platform_variant(self):
        data=bytearray(make_font())
        marker=struct.pack('<II5I',0,1,4,8,273,8,2)
        at=data.find(marker)
        self.assertNotEqual(at,-1)
        data[at:at+len(marker)]=struct.pack('<II5I',0,1,7,8,273,8,0)
        struct.pack_into('<I',data,12,64*64*2)
        result=build(bytes(data),FONT,[ord('ﻣ')],size=16,baseline=30)
        start=20+12*struct.unpack_from('<I',result,16)[0]
        flag=start+8+struct.unpack_from('<I',result,start+4)[0]
        check=bytearray(result);check[flag]=ord('0')
        self.assertEqual(decode(bytes(check))[0].size,(64,64))
    def test_reject_invalid_or_existing_characters(self):
        for cps in ([], [65], [0x10ffff], [0xffff]):
            with self.assertRaises(ValueError): build(make_font(), FONT, cps, size=16)

if __name__ == '__main__': unittest.main()

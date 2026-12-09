import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
try:
    from font_unicode_probe import build
    from render_unicode_font_probe import render
    from test_font_slot_probe import make_font, FONT
except ImportError:
    build = None

@unittest.skipIf(build is None, 'install requirements-font.txt')
class RenderTests(unittest.TestCase):
    def test_render_and_reject_unsupported_text(self):
        data = build(make_font(), FONT, [ord('ﻡ')],size=16,baseline=25)
        im = render(data,['م'],canvas_width=128,line_height=64)
        self.assertNotEqual(im.getbbox(),None)
        self.assertGreater(im.getchannel('R').getextrema()[1], 22)
        for text in ('سَلام','[tag] م','سلام'):
            with self.assertRaises(ValueError): render(data,[text],128,64)
        self.assertEqual(render(data,['مَ'],128,64,omit_optional_vowels=True).size,(128,64))
        with self.assertRaises(ValueError): render(make_font(),['م'],128,64)

if __name__ == '__main__': unittest.main()

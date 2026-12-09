import os
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
try:
    from engine_text_probe import run, lookup_glyph, run_font_pipeline
except ImportError:
    run = None

@unittest.skipIf(run is None, 'install optional unicorn dependency')
class EngineProbeTests(unittest.TestCase):
    def test_reject_unknown_engine(self):
        with self.assertRaises(ValueError): run(b'not the game engine','ﻣ',True)

    @unittest.skipUnless(os.environ.get('WOLF_ENGINE_PATH'), 'set WOLF_ENGINE_PATH for the private engine binary')
    def test_real_iterator(self):
        data = Path(os.environ['WOLF_ENGINE_PATH']).read_bytes()
        for text in ('A','م','ﻣ','😀'):
            self.assertTrue(lookup_glyph(data,text))
            r = run(data,text,True)
            self.assertEqual(r['returned_codepoint'],ord(text))
            self.assertEqual(r['input_bytes_consumed'],len(text.encode('utf8')))
            r = run(data,text,False)
            self.assertEqual(r['returned_codepoint'],text.encode('utf8')[0])
            self.assertEqual(r['input_bytes_consumed'],1)
        with self.assertRaises(ValueError): run(data,'ab',True)

    @unittest.skipUnless(os.environ.get('WOLF_ENGINE_PATH'), 'set WOLF_ENGINE_PATH for the private engine binary')
    def test_pipeline_with_synthetic_font(self):
        try:
            from font_unicode_probe import build
            from test_font_slot_probe import make_font, FONT
        except ImportError:
            self.skipTest('install requirements-font.txt')
        data = Path(os.environ['WOLF_ENGINE_PATH']).read_bytes()
        font = build(make_font(), FONT, [ord('ﻡ')], size=16)
        result = run_font_pipeline(data,font,'ﻡA؟')
        self.assertEqual([r['codepoint'] for r in result],list(map(ord,'ﻡA؟')))
        self.assertEqual([r['exact_glyph_found'] for r in result],[True,True,False])
        with self.assertRaises(ValueError): run_font_pipeline(data,make_font(),'A')

if __name__ == '__main__': unittest.main()

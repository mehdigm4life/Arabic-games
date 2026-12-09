import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
try:
    from font_probe import probe
except ImportError:
    probe = None

@unittest.skipIf(probe is None, 'install requirements-font.txt to run font checks')
class FontTests(unittest.TestCase):
    def test_candidate(self):
        root = Path(__file__).resolve().parents[1]
        result = probe(root / 'fonts/NotoSansArabic-Regular.ttf')
        self.assertEqual(result['missing_sample_characters'], [])
        self.assertEqual(result['missing_glyph_count'], 0)
        self.assertEqual(result['direction'], 'rtl')
        self.assertIn('arab', result['gsub_scripts'])
        self.assertFalse(result['variable_font'])

if __name__ == '__main__': unittest.main()

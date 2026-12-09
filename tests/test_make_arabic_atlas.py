import tempfile
import unittest
from pathlib import Path
try:
    from tools.make_arabic_atlas import make_atlas
except ImportError:
    make_atlas = None

@unittest.skipIf(make_atlas is None, 'install requirements-font.txt')
class AtlasTests(unittest.TestCase):
    def test_atlas_bounds_and_coverage(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(__file__).resolve().parents[1]; out=Path(d)/'new'
            m=make_atlas(root/'fonts/NotoSansArabic-Regular.ttf',out,32,512)
            self.assertTrue((out/'atlas.png').exists())
            self.assertTrue({0x633,0xfeb3}.issubset({g['codepoint'] for g in m['glyphs']}))
            for g in m['glyphs']:
                self.assertLessEqual(g['x']+g['width'],m['width'])
                self.assertLessEqual(g['y']+g['height'],m['height'])
            with self.assertRaises(FileExistsError): make_atlas(root/'fonts/NotoSansArabic-Regular.ttf',out)
    def test_bad_dimensions(self):
        with self.assertRaises(ValueError): make_atlas('none','none',3,512)

if __name__=='__main__': unittest.main()

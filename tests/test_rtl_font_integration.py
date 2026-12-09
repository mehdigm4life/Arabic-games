import unittest
from pathlib import Path
try:
    from fontTools.ttLib import TTFont
    from tools.rtl_legacy_probe import visual_order
except ImportError:
    visual_order = None

@unittest.skipIf(visual_order is None, 'install requirements-font.txt')
class CandidateFontTextTests(unittest.TestCase):
    def test_visual_forms_exist_in_candidate_font(self):
        path = Path(__file__).resolve().parents[1]/'fonts/NotoSansArabic-Regular.ttf'
        font = TTFont(path)
        cmap = font.getBestCmap()
        for text in ('سلام يا بيغبي', 'تود! ماذا تفعل بحق الجحيم؟', 'الساعة 12:30 يا Bigby!'):
            missing = [c for c in visual_order(text) if not c.isspace() and ord(c) not in cmap]
            self.assertEqual(missing, [])
        font.close()

if __name__=='__main__': unittest.main()

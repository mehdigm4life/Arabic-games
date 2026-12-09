import unittest
try:
    from tools.rtl_legacy_probe import visual_order
except ImportError:
    visual_order = None

@unittest.skipIf(visual_order is None, 'install requirements-font.txt')
class VisualOrderTests(unittest.TestCase):
    def test_arabic(self):
        self.assertEqual(visual_order('سلام'), 'ﻡﻼﺳ')
    def test_mixed(self):
        s=visual_order('مرحبا Bigby 12')
        self.assertIn('Bigby 12',s)
    def test_reject_markup_and_combining(self):
        for s in ('[happy] مرحبا','مرحبا %s','سَلام','x\nمرحبا','a\u202eb',''):
            with self.assertRaises(ValueError): visual_order(s)
if __name__ == '__main__': unittest.main()

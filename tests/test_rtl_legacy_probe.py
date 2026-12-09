import unittest
try:
    from tools.rtl_legacy_probe import visual_order, visual_order_without_optional_vowels
except ImportError:
    visual_order = None

@unittest.skipIf(visual_order is None, 'install requirements-font.txt')
class VisualOrderTests(unittest.TestCase):
    def test_arabic(self):
        self.assertEqual(visual_order('سلام'), 'ﻡﻼﺳ')
    def test_mixed(self):
        s=visual_order('مرحبا Bigby 12')
        self.assertIn('Bigby 12',s)
    def test_opt_in_optional_vowel_removal_is_reported(self):
        visual, removed = visual_order_without_optional_vowels('سَلامٌ')
        self.assertEqual(visual, visual_order('سلام'))
        self.assertEqual(removed, {'U+064E': 1, 'U+064C': 1})
        with self.assertRaises(ValueError): visual_order_without_optional_vowels('أ')
        with self.assertRaises(ValueError): visual_order_without_optional_vowels('[tag] سَلام')
    def test_reject_markup_and_combining(self):
        for s in ('[happy] مرحبا','مرحبا %s','سَلام','x\nمرحبا','a\u202eb',''):
            with self.assertRaises(ValueError): visual_order(s)
if __name__ == '__main__': unittest.main()

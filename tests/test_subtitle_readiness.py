import unittest
try:
    from tools import subtitle_readiness as audit_module
except ImportError:
    audit_module = None

@unittest.skipIf(audit_module is None, 'install requirements-font.txt and include tools in PYTHONPATH')
class SubtitleReadinessTests(unittest.TestCase):
    def test_counts_and_rejects_marks_without_stripping(self):
        source = [(1, {'entry': 'scene', 'id': 1, 'entry_sha256': 'abc', 'source_ru': 'Привет'}),
                  (2, {'entry': 'scene', 'id': 2, 'entry_sha256': 'abc', 'source_ru': 'Да'})]
        translations = [(1, {'entry': 'scene', 'id': 1, 'entry_sha256': 'abc', 'translation_ar': 'سلام'}),
                        (2, {'entry': 'scene', 'id': 2, 'entry_sha256': 'abc', 'translation_ar': 'سَلام'})]
        result = audit_module.audit(source, translations)
        self.assertEqual(result['visual_probe_accepted'], 1)
        self.assertEqual(result['visual_probe_rejected'], 1)
        self.assertEqual(result['contains_combining_marks'], 1)
        self.assertEqual(result['utf8_same_byte_length'], 0)
        self.assertEqual(translations[1][1]['translation_ar'], 'سَلام')

    def test_rejects_wrong_hash(self):
        source = [(1, {'entry': 'scene', 'id': 1, 'entry_sha256': 'abc', 'source_ru': 'Да'})]
        translated = [(1, {'entry': 'scene', 'id': 1, 'entry_sha256': 'wrong', 'translation_ar': 'نعم'})]
        with self.assertRaises(ValueError):
            audit_module.audit(source, translated)

if __name__ == '__main__': unittest.main()

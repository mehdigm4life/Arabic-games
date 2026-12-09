import json
import tempfile
import unittest
from pathlib import Path
from tools.dialogue_report import report

class ReportTests(unittest.TestCase):
    def test_summary(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'data.jsonl'
            row = {'entry':'test.landb', 'id':1, 'source_ru':'[sad] Привет %s', 'speaker':'Bigby'}
            p.write_text('\n'.join(json.dumps(row) for _ in range(2)), encoding='utf-8')
            result = report(p)
            self.assertEqual(result['summary']['records'], 2)
            self.assertEqual(result['summary']['duplicate_keys'], 1)
            self.assertEqual(result['summary']['cyrillic'], 2)
            self.assertEqual(result['tag_types'], {'square': 2, 'format': 2})
    def test_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'data.jsonl'
            p.write_text('{}', encoding='utf-8')
            with self.assertRaises(ValueError): report(p)

if __name__ == '__main__': unittest.main()

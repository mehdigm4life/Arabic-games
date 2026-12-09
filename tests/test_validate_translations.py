import unittest
from tools.validate_translations import validate

class ValidationTests(unittest.TestCase):
    def setUp(self):
        self.source = [(1, {'entry':'a.landb', 'id':1, 'entry_sha256':'abc', 'source_ru':'[happy] Привет %s'})]
        self.valid = {'entry':'a.landb', 'id':1, 'entry_sha256':'abc', 'translation_ar':'[happy] مرحبًا %s'}
    def test_valid(self):
        self.assertEqual(validate(self.source, [(1,self.valid)])[2], [])
    def test_missing_tag_and_hash(self):
        row = dict(self.valid, entry_sha256='wrong', translation_ar='مرحبًا')
        self.assertEqual(len(validate(self.source, [(1,row)])[2]), 2)
    def test_duplicate_unknown_empty(self):
        rows = [(1,self.valid), (2,self.valid), (3,dict(self.valid,id=3)), (4,dict(self.valid,id=2))]
        source = self.source + [(2,dict(self.source[0][1], id=2))]
        rows[-1][1]['translation_ar'] = ''
        self.assertEqual(len(validate(source, rows)[2]), 3)
    def test_duplicate_source(self):
        with self.assertRaises(ValueError): validate(self.source * 2, [])

if __name__ == '__main__': unittest.main()

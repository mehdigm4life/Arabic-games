import hashlib
import struct
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from landb_resize_probe import parse, patch


def field(data): return struct.pack('<II', len(data) + 8, len(data)) + data

def fixture():
    records = []
    for ident, text in ((1, b'Hello'), (2, b'World')):
        speaker = field(b'BIGBY')
        speech = field(text)
        local = struct.pack('<I', 4 + len(speaker) + len(speech) + 8) + speaker + speech + struct.pack('<II', 8, 1)
        records.append(struct.pack('<IQII', ident, ident + 10, ident, 0) + struct.pack('<IQIQ', 12, 0, 12, 0) + field(b'') + struct.pack('<I', 0) + local + struct.pack('<I', 74))
    body = struct.pack('<IIII', 8, 1, 8, 2) + struct.pack('<II', 8 + sum(map(len, records)), len(records)) + b''.join(records) + b'tail'
    classes = bytes.fromhex('b09fd86334024f00') + bytes(4)
    return b'5VSM' + struct.pack('<IIII', len(body), 0, 0, 1) + classes + body

class ResizeTests(unittest.TestCase):
    def setUp(self):
        self.data = fixture()
        self.sha = hashlib.sha256(self.data).hexdigest()
    def tr(self, ident, text):
        return {'entry':'test.landb', 'entry_sha256':self.sha, 'id':ident, 'translation_ar':text}
    def test_grow_shrink_multiple_and_preserve_tail(self):
        result = patch(self.data, 'test.landb', [self.tr(1, 'مرحبا بك'), self.tr(2, 'آه')])
        old, new = parse(self.data), parse(result)
        self.assertEqual([r['id'] for r in new['rows']], [1, 2])
        for row, text in zip(new['rows'], ['مرحبا بك', 'آه']):
            self.assertEqual(result[row['text_start']:row['text_end']], text.encode())
        self.assertTrue(result.endswith(b'tail'))
        self.assertEqual(len(result) - len(self.data), len('مرحبا بك'.encode()) + len('آه'.encode()) - 10)
        self.assertEqual(result[old['start']:old['map_pos']], self.data[old['start']:old['map_pos']])
    def test_bad_inputs_rejected(self):
        for trs in ([], [self.tr(3, 'نعم')], [self.tr(1, 'x'), self.tr(1, 'y')], [dict(self.tr(1, 'x'), entry_sha256='wrong')], [self.tr(1, '[x]')]):
            with self.assertRaises(ValueError): patch(self.data, 'test.landb', trs)
        broken = bytearray(self.data); struct.pack_into('<I', broken, parse(self.data)['map_pos'], 9)
        with self.assertRaises(ValueError): parse(broken)

if __name__ == '__main__': unittest.main()

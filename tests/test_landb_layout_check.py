import struct
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from landb_layout_check import inspect

def field(data):
    return struct.pack('<II', len(data) + 8, len(data)) + data

def fixture(parent_adjust=0, tail=8):
    speaker, text = field(b'BIGBY'), field('Привет'.encode('cp1251'))
    parent = struct.pack('<I', 4 + len(speaker) + len(text) + 8 + parent_adjust)
    record = struct.pack('<IQI', 42, 123, 42) + bytes(40) + parent + speaker + text + struct.pack('<II', tail, 1)
    return b'5VSM' + struct.pack('<IIII', len(record), 0, 0, 0) + record

class LayoutTests(unittest.TestCase):
    def test_expected_layout(self):
        self.assertEqual(inspect(fixture())['locally_consistent'], 1)
    def test_invalid_parent(self):
        self.assertEqual(inspect(fixture(parent_adjust=1))['parent_size_mismatch'], 1)
    def test_invalid_tail(self):
        self.assertEqual(inspect(fixture(tail=9))['trailing_block_mismatch'], 1)
    def test_bad_header(self):
        with self.assertRaises(ValueError): inspect(b'bad')

if __name__ == '__main__': unittest.main()

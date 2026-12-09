import struct
import unittest
from tools.landb_export import read_records


def field(s):
    b = s.encode('cp1251')
    return struct.pack('<II', len(b) + 8, len(b)) + b

class LandbTests(unittest.TestCase):
    def test_record_and_offsets(self):
        record = struct.pack('<IQI', 42, 123, 42) + field('BIGBY') + field('Привет!')
        data = b'5VSM' + struct.pack('<IIII', len(record), 0, 0, 0) + record
        records = list(read_records(data))
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]['id'], 42)
        self.assertEqual(records[0]['source_ru'], 'Привет!')
        offset = records[0]['text_offset']
        self.assertTrue(data[offset:].startswith('Привет!'.encode('cp1251')))
    def test_invalid(self):
        with self.assertRaises(ValueError): list(read_records(b'5VSM'))
        with self.assertRaises(ValueError): list(read_records(b'5VSM' + struct.pack('<IIII', 99, 0, 0, 0)))

if __name__ == '__main__': unittest.main()

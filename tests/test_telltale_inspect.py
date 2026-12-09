import struct
import unittest
import zlib
from tools.telltale_inspect import unpack, entries, candidates


def make_archive():
    name = b'sample.landb\0'
    data = struct.pack('<I', 16) + 'Выглядит дешево.'.encode('cp1251')
    info = struct.pack('<QQIIHH', 0, 0, len(data), 0, 0, 0)
    return b'3ATT' + struct.pack('<III', 2, len(name), 1) + info + name + data

class InspectTests(unittest.TestCase):
    def test_parse(self):
        raw = make_archive()
        version, files = entries(raw)
        self.assertEqual(version, 2)
        self.assertEqual(files[0][0], 'sample.landb')
        self.assertEqual(list(candidates(files[0][1]))[0]['source_ru'], 'Выглядит дешево.')
    def test_zctt(self):
        data = make_archive()
        compressor = zlib.compressobj(wbits=-15)
        chunk = compressor.compress(data) + compressor.flush()
        wrapped = b'ZCTT' + struct.pack('<IIQQ', 65536, 1, 28, 28 + len(chunk)) + chunk
        self.assertEqual(unpack(wrapped), data)
    def test_zctt_stored_and_zlib(self):
        data = make_archive()
        for chunk, block_size in [(data, len(data)), (zlib.compress(data), 65536)]:
            wrapped = b'ZCTT' + struct.pack('<IIQQ', block_size, 1, 28, 28 + len(chunk)) + chunk
            self.assertEqual(unpack(wrapped), data)
    def test_truncated_index(self):
        with self.assertRaises(ValueError): entries(b'3ATT' + struct.pack('<III', 2, 10, 1))
    def test_invalid(self):
        for data in (b'ECTTxxxx', b'ZCTT', b'NCTT'):
            with self.assertRaises(ValueError): unpack(data)
    def test_nctt(self):
        data = make_archive()
        self.assertEqual(unpack(b'NCTT' + struct.pack('<Q', len(data)) + data), data)

if __name__ == '__main__': unittest.main()

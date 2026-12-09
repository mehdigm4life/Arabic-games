import os
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from zctt_repack import encode
from telltale_inspect import unpack

class RepackTests(unittest.TestCase):
    def test_round_trip(self):
        for data, size in [(b'A' * 100000, 65536), (os.urandom(250), 100), (b'abc', 65536)]:
            self.assertEqual(unpack(encode(data, size)), data)
    def test_bad_parameters(self):
        for data, size in [(b'', 1), (b'a', 0), (b'a', 1048577)]:
            with self.assertRaises(ValueError): encode(data, size)

if __name__ == '__main__': unittest.main()

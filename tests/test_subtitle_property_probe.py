import struct
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from subtitle_property_probe import inspect
from find_font_refs import symbol_crc

def candidate(name, raw): return struct.pack('<Q',symbol_crc(name))+raw

class SubtitlePropertyTests(unittest.TestCase):
    def test_candidates(self):
        data=b'5VSM'+candidate('Text Scale',struct.pack('<f',0.7))+candidate('Text Alignment Horizontal',struct.pack('<i',2))
        props=inspect(data)['candidate_properties']
        self.assertAlmostEqual(props['Text Scale']['candidate_value'],0.7)
        self.assertEqual(props['Text Alignment Horizontal']['candidate_value'],2)
    def test_reject_invalid_ambiguous_truncated(self):
        for data in (b'wrong', b'5VSM'+candidate('Text Width',b''), b'5VSM'+candidate('Text Scale',bytes(4))*2):
            with self.assertRaises(ValueError):inspect(data)

if __name__=='__main__':unittest.main()

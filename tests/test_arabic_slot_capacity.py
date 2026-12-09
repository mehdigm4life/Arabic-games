import struct
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
try:
    from arabic_slot_capacity import basic_forms, calculate
except ImportError:
    basic_forms = None

def field(x): return struct.pack('<II',len(x)+8,len(x))+x

def sample():
    records = b''.join(struct.pack('<Iii9f',v,0,15,0,1,0,1,1,1,0,0,1) for v in (32,128,129,129))
    body=field(b'test')+b'0'+bytes(12)+struct.pack('<II',len(records)+8,4)+records
    return b'5VSM'+struct.pack('<IIII',len(body),0,0,0)+body

@unittest.skipIf(basic_forms is None,'install requirements-font.txt')
class CapacityTests(unittest.TestCase):
    def test_forms(self):
        forms=basic_forms()
        self.assertIn('ﺳ',forms); self.assertIn('ﻼ',forms); self.assertIn('؟',forms)
    def test_unique_slots(self):
        root=Path(__file__).resolve().parents[1]
        r=calculate(sample(),root/'fonts/NotoSansArabic-Regular.ttf')
        self.assertEqual(r['potential_8bit_slots'],2)
        self.assertEqual(r['shortfall'],r['basic_arabic_forms_and_punctuation']-2)
        self.assertEqual(r['missing_in_candidate_font'],[])
if __name__=='__main__': unittest.main()

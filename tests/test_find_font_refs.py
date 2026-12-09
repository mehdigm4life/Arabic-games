import struct
import tempfile
import unittest
from pathlib import Path
from tools.find_font_refs import symbol_crc,find_refs

class FontRefTests(unittest.TestCase):
    def test_crc(self):
        self.assertEqual(symbol_crc('123456789'), 0x6c40df5f0b497347)
        self.assertEqual(symbol_crc('X.FONT'),symbol_crc('x.font'))
    def test_references(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d); data=b'x'+struct.pack('<Q',symbol_crc('a.font'))+b'x'
            (path/'0001.bin').write_bytes(data)
            manifest={'entries':[{'name':'a.font','file':'0000.bin'},{'name':'scene.scene','file':'0001.bin'}]}
            self.assertEqual(find_refs(manifest,path)['a.font'],[{'entry':'scene.scene','offset':1}])
    def test_traversal(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError): find_refs({'entries':[{'name':'x','file':'../x'}]},Path(d))
if __name__=='__main__': unittest.main()

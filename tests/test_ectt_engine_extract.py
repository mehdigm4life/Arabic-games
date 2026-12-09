import os
import struct
import sys
import unittest
import zlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
try:
    from ectt_engine_extract import EngineDecryptor, unpack_ectt
    from lenc_engine_extract import decrypt_lenc
    from test_telltale_inspect import make_archive
except ImportError:
    EngineDecryptor = None

class Identity:
    def decrypt(self, data): return data

@unittest.skipIf(EngineDecryptor is None,'install requirements-engine-probe.txt')
class EngineArchiveTests(unittest.TestCase):
    def test_extract_container_and_validate(self):
        raw=make_archive(); c=zlib.compressobj(wbits=-15); chunk=c.compress(raw)+c.flush()
        wrapped=b'ECTT'+struct.pack('<IIQQ',65536,1,28,28+len(chunk))+chunk
        self.assertEqual(unpack_ectt(wrapped,Identity()),raw)
        for bad in (b'ECTT',b'ZCTT'+wrapped[4:],wrapped[:-1],wrapped[:28]+bytes(len(chunk))):
            with self.assertRaises((ValueError,zlib.error)):unpack_ectt(bad,Identity())
        with self.assertRaises(ValueError):EngineDecryptor(b'wrong engine')
    def test_lenc_type_validation(self):
        for data in (b'\x1bLuaQ\x00',b'local a=1\n'):
            self.assertEqual(decrypt_lenc(data,Identity())[0],data)
        for data in (b'\xff\xfe',b'\x00bad'):
            with self.assertRaises(ValueError):decrypt_lenc(data,Identity())
    @unittest.skipUnless(os.environ.get('WOLF_ENGINE_PATH') and os.environ.get('WOLF_MENU_ARCHIVE_PATH'), 'set private binary paths for actual engine test')
    def test_real_decryption(self):
        decoder=EngineDecryptor(Path(os.environ['WOLF_ENGINE_PATH']).read_bytes())
        raw=unpack_ectt(Path(os.environ['WOLF_MENU_ARCHIVE_PATH']).read_bytes(),decoder)
        self.assertEqual(raw[:4],b'3ATT')
        from telltale_inspect import entries
        self.assertEqual(len(entries(raw)[1]),484)

if __name__=='__main__':unittest.main()

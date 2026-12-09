#!/usr/bin/env python3
"""Find potential little-endian Telltale CRC64 font references, read-only.

A match is only a candidate, not proof of a reference or of in-game use.
CRC convention informed by TelltaleModdingStudio (MIT; see licenses/).
"""
import argparse
import json
import struct
from pathlib import Path


def symbol_crc(name):
    crc = 0
    for b in name.lower().encode('ascii'):
        crc ^= b << 56
        for _ in range(8):
            crc = ((crc << 1) ^ (0x42F0E1EBA9EA3693 if crc & (1 << 63) else 0)) & 0xffffffffffffffff
    return crc


def find_refs(manifest, directory):
    records = manifest['entries']
    names = [row['name'] for row in records if row['name'].lower().endswith('.font')]
    patterns = [(name, struct.pack('<Q',symbol_crc(name))) for name in names]
    result = {name: [] for name in names}
    for item in records:
        if item['name'].lower().endswith('.font'): continue
        file = item['file']
        # The manifest is user-provided: do not permit reading outside the directory.
        if Path(file).name != file: raise ValueError('unsafe manifest file path')
        data = (directory / file).read_bytes()
        for name, pattern in patterns:
            pos = data.find(pattern)
            while pos >= 0:
                result[name].append({'entry': item['name'], 'offset':pos})
                pos = data.find(pattern, pos+1)
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('input_dir',type=Path); a=p.parse_args()
    manifest=json.loads((a.input_dir/'manifest.json').read_text(encoding='utf8'))
    print(json.dumps(find_refs(manifest,a.input_dir),ensure_ascii=False,indent=2))
    print('Matches are candidates, not proof of a reference or in-game use.')
if __name__ == '__main__': main()

#!/usr/bin/env python3
"""Read-only export of glyph coordinates from observed MSV5 bitmap fonts.

Outputs metadata, not bitmap textures; not a font editor or game patch.
Only the layout supported by font_asset_inspect is accepted.
"""
import argparse
import hashlib
import json
import math
import struct
from pathlib import Path
from font_asset_inspect import inspect

FIELDS = ('id', 'page', 'channel', 'u_start', 'u_end', 'v_start', 'v_end',
          'width', 'height', 'x_offset', 'y_offset', 'advance')

def extract(data):
    info = inspect(data)
    classes = struct.unpack_from('<I', data, 16)[0]
    start = 20 + 12 * classes
    name_len = struct.unpack_from('<I', data, start + 4)[0]
    offset = start + 8 + name_len + 13
    rows = []
    for i in range(info['glyph_count']):
        v = struct.unpack_from('<Iii9f', data, offset + 8 + 48*i)
        row = dict(zip(FIELDS, v))
        if any(not math.isfinite(x) for x in v[3:]):
            raise ValueError('non-finite glyph metric')
        if row['page'] < 0 or not (0 <= row['u_start'] <= row['u_end'] <= 1 and 0 <= row['v_start'] <= row['v_end'] <= 1):
            raise ValueError('invalid page or glyph coordinates')
        rows.append(row)
    return {'source_sha256':hashlib.sha256(data).hexdigest(), 'font':info, 'glyphs':rows}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('font',type=Path); p.add_argument('output',type=Path)
    a=p.parse_args()
    result=extract(a.font.read_bytes())
    with a.output.open('x',encoding='utf8') as out:
        json.dump(result,out,ensure_ascii=False,indent=2); out.write('\n')
    print(f"Exported {len(result['glyphs'])} glyph records; metadata only, not a game patch.")

if __name__=='__main__': main()

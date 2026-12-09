#!/usr/bin/env python3
"""Inspect the observed MSV5 bitmap-font layout, read-only.

Only the layout observed in the five Russian-mod font files is supported;
this is not a general Telltale font parser and does not edit font assets.
"""
import argparse
import json
import struct
from pathlib import Path


def inspect(data):
    if len(data) < 20 or data[:4] != b'5VSM':
        raise ValueError('expected MSV5')
    default, debug, async_size, classes = struct.unpack_from('<IIII', data, 4)
    if classes > 4096: raise ValueError('invalid class count')
    start = 20 + classes * 12
    end = start + default
    # The observed font assets report an async section 20 bytes larger than
    # the remaining payload; do not assume this convention for other files.
    if end + debug + async_size not in (len(data), len(data) + 20) or start + 8 > end or end > len(data):
        raise ValueError('invalid section sizes')
    block, length = struct.unpack_from('<II', data, start)
    if block != length + 8 or length > 1024 or start + block + 21 > end:
        raise ValueError('unsupported font name block')
    name = data[start+8:start+8+length].decode('ascii')
    p = start + block
    if data[p] != 0x30: raise ValueError('unsupported font flags')
    # Three floats precede this layout's fixed-length glyph map.
    p += 1 + 12
    map_size, count = struct.unpack_from('<II', data, p)
    if count > 100000 or map_size != 8 + count * 48 or p + map_size > end:
        raise ValueError('unsupported or invalid glyph map')
    glyph_ids = [struct.unpack_from('<I', data, p+8+i*48)[0] for i in range(count)]
    return {'name': name, 'glyph_count': count, 'unique_ids': len(set(glyph_ids)),
            'min_id': min(glyph_ids, default=None), 'max_id': max(glyph_ids, default=None),
            'arabic_block_ids': sum(0x600 <= x <= 0x6ff for x in glyph_ids),
            'arabic_presentation_ids': sum(0xfb50 <= x <= 0xfdff or 0xfe70 <= x <= 0xfeff for x in glyph_ids)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('font', type=Path, nargs='+')
    a = p.parse_args()
    for path in a.font:
        print(json.dumps({'file': path.name, **inspect(path.read_bytes())}, ensure_ascii=False))
    print('Codepoint coverage alone does not prove renderer support.')

if __name__ == '__main__': main()

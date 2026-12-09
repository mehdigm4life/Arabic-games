#!/usr/bin/env python3
"""Experimental read-only decoder for one-page MSV5 font texture samples.

Only the observed single-page, single-mip, 0x04 layouts are accepted:
kind 4/platform 2 with a 20-byte async-size adjustment, or kind 7/platform 0
with an exact async size. Color interpretation is based on TTG Tools and visual
inspection; results are not validated in-game. Requires Pillow.
"""
import argparse
import struct
from pathlib import Path
from PIL import Image
from font_asset_inspect import inspect


def decode(data):
    info = inspect(data)
    default, debug, async_size, classes = struct.unpack_from('<IIII', data, 4)
    if debug != 0: raise ValueError('debug section unsupported')
    start = 20 + 12*classes
    end = start + default
    name_len = struct.unpack_from('<I', data, start+4)[0]
    map_offset = start + 8 + name_len + 13
    map_size = struct.unpack_from('<I', data, map_offset)[0]
    pos = map_offset + map_size
    if pos + 28 > end: raise ValueError('truncated texture header')
    _, count = struct.unpack_from('<II', data, pos); pos += 8
    if count != 1: raise ValueError('only one-page textures supported')
    kind, flag_size, _, platform_size, platform = struct.unpack_from('<5I', data, pos); pos += 20
    if flag_size != 8 or platform_size != 8 or (kind,platform) not in ((4,2),(7,0)):
        raise ValueError('unsupported texture platform/header')
    for _ in range(2):
        if pos + 8 > end: raise ValueError('truncated texture name')
        size, length = struct.unpack_from('<II', data, pos); pos += 8
        if size != length + 8 or length > 65536 or pos + length > end: raise ValueError('invalid texture name')
        pos += length
    if pos + 21 > end: raise ValueError('truncated dimensions')
    pos += 4  # float value
    if data[pos] != 0x30: raise ValueError('unsupported texture flags')
    pos += 1
    mips, width, height, fmt = struct.unpack_from('<IIII', data, pos)
    if mips != 1 or fmt != 4 or not (1 <= width <= 4096 and 1 <= height <= 4096):
        raise ValueError('unsupported texture dimensions, mips, or format')
    payload = data[end:]
    expected_async = len(payload) + (20 if (kind,platform)==(4,2) else 0)
    if len(payload) != width*height*2 or async_size != expected_async:
        raise ValueError('texture payload does not match single-page dimensions')
    rgba=bytearray(width*height*4)
    for i in range(width*height):
        value = payload[i*2] | payload[i*2+1]<<8
        rgba[i*4:i*4+4] = bytes((((value>>4)&15)*17,((value>>8)&15)*17,((value>>12)&15)*17,(value&15)*17))
    return Image.frombytes('RGBA',(width,height),bytes(rgba)), info


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('font',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args(); image,info=decode(a.font.read_bytes())
    with a.output.open('xb') as f: image.save(f,format='PNG')
    print(f"Extracted {info['name']} texture {image.width}x{image.height}; experimental decode, not a game patch.")

if __name__=='__main__':main()

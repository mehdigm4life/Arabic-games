#!/usr/bin/env python3
"""Draw plain Arabic samples from an experimental .font outside the game.

This approximate renderer is NOT the game engine. It assumes visual-order
preprocessing and uses glyph metrics directly; tags, retained combining marks
and line wrapping are unsupported. Optional removal of vowel marks is explicit,
lossy and reported. Do not treat output as in-game evidence.
"""
import argparse
import struct
from pathlib import Path
from PIL import Image
from font_glyph_export import extract
from font_texture_extract import decode
from rtl_legacy_probe import visual_order, visual_order_without_optional_vowels


def render(data, lines, canvas_width=960, line_height=80, omit_optional_vowels=False):
    if not lines or not 64 <= canvas_width <= 4096 or not 16 <= line_height <= 512 or len(lines) > 50:
        raise ValueError('invalid canvas or lines')
    if len(data) < 20: raise ValueError('truncated font')
    classes = struct.unpack_from('<I',data,16)[0]
    start = 20 + 12*classes
    if classes > 4096 or start+8 > len(data): raise ValueError('invalid header')
    length = struct.unpack_from('<I',data,start+4)[0]
    flag = start+8+length
    if flag >= len(data) or data[flag] != ord('1'):
        raise ValueError('expected experimental Unicode flag')
    # Only check the rest of the observed layout; this does NOT validate how
    # the game reads the Unicode variant.
    copy = bytearray(data); copy[flag] = ord('0')
    image,_ = decode(bytes(copy))
    glyphs = extract(bytes(copy))['glyphs']
    by_id = {}
    for glyph in glyphs: by_id.setdefault(glyph['id'],glyph)
    visual_lines = [(visual_order_without_optional_vowels(line)[0] if omit_optional_vowels else visual_order(line)) for line in lines]
    output = Image.new('RGB',(canvas_width,line_height*len(lines)),(22,23,27))
    for line_no, line in enumerate(visual_lines):
        missing = sorted(set(ord(ch) for ch in line if ord(ch) not in by_id))
        if missing: raise ValueError('missing glyphs: '+', '.join(f'U+{x:04X}' for x in missing))
        line_width = sum(by_id[ord(ch)]['advance'] for ch in line)
        if line_width > canvas_width-16: raise ValueError('line is too wide; wrapping is unsupported')
        x = (canvas_width-line_width)/2
        for ch in line:
            g = by_id[ord(ch)]
            if g['page'] != 0: raise ValueError('unsupported glyph page')
            box = (round(g['u_start']*image.width),round(g['v_start']*image.height),
                   round(g['u_end']*image.width),round(g['v_end']*image.height))
            if box[2] > box[0] and box[3] > box[1]:
                mask = image.crop(box).getchannel('A')
                at = (round(x+g['x_offset']),round(line_no*line_height+g['y_offset']))
                output.paste((255,255,255),at,mask)
            x += g['advance']
    return output


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('font',type=Path);p.add_argument('output',type=Path)
    p.add_argument('lines',nargs='+',help='plain logical-order lines, without markup')
    p.add_argument('--omit-optional-vowels',action='store_true',help='omit common vowel marks and report them; can lose meaning')
    a=p.parse_args(); image=render(a.font.read_bytes(),a.lines,omit_optional_vowels=a.omit_optional_vowels)
    if a.omit_optional_vowels:
        for index,line in enumerate(a.lines,1):
            print(f'Line {index} omitted marks: {visual_order_without_optional_vowels(line)[1]}')
    with a.output.open('xb') as f: image.save(f,format='PNG')
    print('Approximate independent renderer only; not evidence of display in game.')

if __name__ == '__main__':main()

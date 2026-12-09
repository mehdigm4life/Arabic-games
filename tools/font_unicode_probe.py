#!/usr/bin/env python3
"""Experimental bitmap font with added Arabic presentation glyphs.

Produces a LABORATORY COPY, NOT an installable font. Unicode mode, glyph
metrics, selected subtitle font, shaping and text layout are unverified in game.
Existing non-ASCII single-byte Russian text may break if Unicode mode is enabled.
Requires Pillow, fonttools and arabic-reshaper from requirements-font.txt.
"""
import argparse
import struct
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont
from arabic_slot_capacity import basic_forms
from font_texture_extract import decode
from font_glyph_export import extract
from font_slot_probe import slot_rect


def find_space(occupied, width, height, w, h):
    """First-fit rectangle packing using bitsets, without overlapping content."""
    if w < 1 or h < 1 or w > width or h > height:
        raise ValueError('glyph does not fit texture')
    bits = (1 << w) - 1
    for y in range(height - h + 1):
        used = 0
        for row in occupied[y:y+h]: used |= row
        for x in range(width - w + 1):
            mask = bits << x
            if not used & mask:
                for iy in range(y, y+h): occupied[iy] |= mask
                return x, y
    raise ValueError('not enough unoccupied texture space')


def build(data, font_path, codepoints, size=24, baseline=35):
    if not 8 <= size <= 48 or not 0 <= baseline <= 100:
        raise ValueError('unsupported font size or baseline')
    image, _ = decode(data)
    rows = extract(data)['glyphs']
    if any(row['page'] != 0 or row['channel'] != 15 for row in rows):
        raise ValueError('unsupported glyph page or channel')
    ids = {r['id'] for r in rows}
    # Some observed templates contain duplicate legacy IDs; keep their raw
    # order and bytes intact rather than guessing which the engine selects.
    codepoints = sorted(set(codepoints))
    if not codepoints or any(type(cp) is not int or not 128 <= cp <= 0xffff or cp in ids for cp in codepoints):
        raise ValueError('invalid, empty or existing Unicode glyph IDs')
    with TTFont(font_path) as candidate:
        cmap = candidate.getBestCmap() or {}
        if any(cp not in cmap for cp in codepoints): raise ValueError('font lacks requested characters')
    face = ImageFont.truetype(str(font_path), size)
    width, height = image.size
    occupied = [0] * height
    for row in rows:
        if row['u_start'] == row['u_end'] or row['v_start'] == row['v_end']: continue
        x0, y0, x1, y1 = slot_rect(row, width, height)
        mask = ((1 << (x1-x0))-1) << x0
        for y in range(y0,y1): occupied[y] |= mask
    # Also protect opaque pixels not referenced by any known glyph rectangle.
    alpha = image.getchannel('A')
    for y in range(height):
        for x in range(width):
            if alpha.getpixel((x,y)): occupied[y] |= 1 << x
    glyphs = []
    for cp in codepoints:
        char = chr(cp)
        left, top, right, bottom = face.getbbox(char, anchor='ls')
        w, h = right-left+2, bottom-top+2
        if w < 2 or h < 2 or face.getmask(char).getbbox() is None:
            raise ValueError(f'empty glyph U+{cp:04X}')
        glyphs.append((cp, left, top, w, h))
    glyphs.sort(key=lambda g: (-(g[3]*g[4]), g[0]))
    pixel = bytearray(data[-width*height*2:])
    records = []
    for cp, left, top, w, h in glyphs:
        x, y = find_space(occupied, width, height, w, h)
        mask = Image.new('L',(w,h),0)
        ImageDraw.Draw(mask).text((1-left,1-top),chr(cp),font=face,fill=255,anchor='ls')
        for py in range(h):
            for px in range(w):
                a = (mask.getpixel((px,py))*15+127)//255
                value = 0xfff0 | a
                pos = 2*((y+py)*width+x+px)
                pixel[pos:pos+2] = value.to_bytes(2,'little')
        records.append((cp, struct.pack('<Iii9f', cp, 0, 15, x/width, (x+w)/width,
            y/height, (y+h)/height, float(w), float(h), float(left-1), float(baseline+top-1), float(face.getlength(chr(cp))))))
    classes = u32(data, 16)
    start = 20 + classes * 12
    name_len = u32(data, start+4)
    flag_pos = start+8+name_len
    map_pos = flag_pos+13
    old_size, old_count = struct.unpack_from('<II',data,map_pos)
    old_entries = [data[map_pos+8+i*48:map_pos+8+(i+1)*48] for i in range(old_count)]
    all_entries = old_entries + [item[1] for item in sorted(records)]
    new_map = struct.pack('<II', 8+48*len(all_entries), len(all_entries)) + b''.join(all_entries)
    result = bytearray(data[:map_pos]+new_map+data[map_pos+old_size:-width*height*2]+pixel)
    struct.pack_into('<I',result,4,u32(data,4)+len(records)*48)
    # MetaStream bool uses ASCII '0'/'1' in the consulted reference; this
    # candidate's byte is at the observed location, but game loading is untested.
    result[flag_pos] = ord('1')
    # Existing read-only parser only accepts '0'; use a copy solely to check
    # the rest of the generated layout, not to assert interpretation of '1'.
    check = bytearray(result); check[flag_pos] = ord('0')
    exported = extract(bytes(check))
    decode(bytes(check))
    if {r['id'] for r in exported['glyphs']} != ids.union(codepoints):
        raise ValueError('glyph map verification failed')
    return bytes(result)


def u32(data, pos):
    return struct.unpack_from('<I',data,pos)[0]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('template',type=Path);p.add_argument('ttf',type=Path);p.add_argument('output',type=Path)
    p.add_argument('--size',type=int,default=24);p.add_argument('--baseline',type=int,default=35)
    a=p.parse_args()
    result=build(a.template.read_bytes(), a.ttf, [ord(c) for c in basic_forms()],a.size,a.baseline)
    with a.output.open('xb') as f: f.write(result)
    print('Experimental font COPY only; no game compatibility, text shaping, or RTL has been established.')

if __name__ == '__main__': main()

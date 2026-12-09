#!/usr/bin/env python3
"""Replace one existing glyph image in a COPY of a single-page bitmap font.

Laboratory probe only: glyph ID and all metadata remain unchanged. It does NOT
add Unicode support, Arabic shaping, RTL or create an installable game patch.
A rendered glyph replaces the selected original character, so never install it.
"""
import argparse
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont
from font_texture_extract import decode
from font_glyph_export import extract


def slot_rect(row, width, height):
    values = [row['u_start']*width, row['v_start']*height,
              row['u_end']*width, row['v_end']*height]
    if any(abs(v-round(v)) > 0.01 for v in values):
        raise ValueError('coordinates do not align to whole pixels')
    x0,y0,x1,y1=map(round,values)
    if not (0 <= x0 < x1 <= width and 0 <= y0 < y1 <= height):
        raise ValueError('empty or invalid glyph rectangle')
    return x0,y0,x1,y1


def patch_slot(data, glyph_id, character, font_path, size):
    if len(character) != 1 or ord(character) < 32: raise ValueError('character must be one printable Unicode codepoint')
    if not 6 <= size <= 200: raise ValueError('invalid font size')
    image, info = decode(data)
    rows = extract(data)['glyphs']
    matches = [r for r in rows if r['id'] == glyph_id]
    if len(matches) != 1: raise ValueError('glyph id not found or not unique')
    selected = matches[0]
    if selected['page'] != 0 or selected['channel'] != 15: raise ValueError('unsupported page or channel')
    x0,y0,x1,y1=slot_rect(selected,image.width,image.height)
    for r in rows:
        if r is selected or r['page'] != 0: continue
        # Zero-area glyphs do not occupy any pixels.
        if r['u_start'] == r['u_end'] or r['v_start'] == r['v_end']: continue
        a,b,c,d=slot_rect(r,image.width,image.height)
        if x0 < c and a < x1 and y0 < d and b < y1:
            raise ValueError('selected rectangle overlaps another glyph')
    with TTFont(font_path) as font:
        if ord(character) not in (font.getBestCmap() or {}):
            raise ValueError('font has no mapping for this character')
    face = ImageFont.truetype(str(font_path), size)
    if face.getmask(character).getbbox() is None: raise ValueError('character has no visible glyph')
    left,top,right,bottom=face.getbbox(character)
    gw,gh=right-left,bottom-top
    w,h=x1-x0,y1-y0
    if gw > w or gh > h: raise ValueError('glyph does not fit in selected rectangle')
    mask=Image.new('L',(w,h),0)
    ImageDraw.Draw(mask).text(((w-gw)//2-left,(h-gh)//2-top),character,font=face,fill=255)
    # The tested template uses 16-bit BGRA4444, with low alpha nibble.
    # Change only texture bytes inside the existing glyph rectangle.
    out=bytearray(data)
    payload_start=len(data)-image.width*image.height*2
    for y in range(h):
        for x in range(w):
            alpha=(mask.getpixel((x,y))*15+127)//255
            value=0xfff0 | alpha
            pos=payload_start+2*((y0+y)*image.width+x0+x)
            out[pos:pos+2]=value.to_bytes(2,'little')
    return bytes(out)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('template',type=Path);p.add_argument('output',type=Path)
    p.add_argument('--id',required=True,type=int);p.add_argument('--char',required=True)
    p.add_argument('--font',type=Path,required=True);p.add_argument('--size',type=int,default=32)
    a=p.parse_args(); result=patch_slot(a.template.read_bytes(),a.id,a.char,a.font,a.size)
    with a.output.open('xb') as f:f.write(result)
    print('One glyph slot replaced in a copy. This is NOT Arabic or RTL support and is not installable.')
if __name__=='__main__': main()

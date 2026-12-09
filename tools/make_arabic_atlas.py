#!/usr/bin/env python3
"""Build a generic experimental Arabic bitmap atlas, NOT a Telltale .font.

It cannot be installed in the game. Rendering individual Unicode characters is
not equivalent to Arabic shaping or bidi; proper integration remains unknown.
Requires Pillow and fonttools.
"""
import argparse
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont


def make_atlas(font_path, output_dir, pixel_size=40, width=1024, padding=2):
    if not 8 <= pixel_size <= 200 or not 128 <= width <= 4096 or not 1 <= padding <= 16:
        raise ValueError('invalid atlas settings')
    font_path, output_dir = Path(font_path), Path(output_dir)
    cmap = TTFont(font_path).getBestCmap()
    codepoints = sorted(k for k in cmap if 0x20 <= k <= 0x7e or 0x600 <= k <= 0x6ff or 0xfb50 <= k <= 0xfdff or 0xfe70 <= k <= 0xfeff)
    face = ImageFont.truetype(str(font_path), pixel_size)
    placements, x, y, row_h = [], padding, padding, 0
    for cp in codepoints:
        char = chr(cp)
        x0, y0, x1, y1 = face.getbbox(char, anchor='ls')
        w, h = x1-x0, y1-y0
        if w + 2*padding > width: raise ValueError('glyph wider than atlas')
        if x + w + padding > width:
            x, y, row_h = padding, y + row_h + padding, 0
        if y+h+padding > 8192: raise ValueError('atlas height limit exceeded')
        placements.append({'codepoint': cp, 'x': x, 'y': y, 'width': w, 'height': h,
                           'bearing_x': x0, 'bearing_y': y0, 'advance': face.getlength(char)})
        x += w + padding
        row_h = max(row_h, h)
    height = max(1, y + row_h + padding)
    image = Image.new('L', (width, height), 0)
    draw = ImageDraw.Draw(image)
    for g in placements:
        if g['width'] and g['height']:
            draw.text((g['x']-g['bearing_x'],g['y']-g['bearing_y']),chr(g['codepoint']),font=face,fill=255,anchor='ls')
    output_dir.mkdir(parents=True, exist_ok=False)
    image.save(output_dir / 'atlas.png')
    manifest = {'format':'experimental-generic-atlas-v1','font':font_path.name,'pixel_size':pixel_size,
                'width':width,'height':height,'padding':padding,'glyphs':placements}
    (output_dir/'glyphs.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    return manifest


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('font',type=Path); p.add_argument('output_dir',type=Path)
    p.add_argument('--size',type=int,default=40); p.add_argument('--width',type=int,default=1024)
    a=p.parse_args(); info=make_atlas(a.font,a.output_dir,a.size,a.width)
    print(f"Created experimental atlas: {len(info['glyphs'])} codepoints, {info['width']}x{info['height']}")
    print('Not a game font. Arabic shaping, bidi and game compatibility are unverified.')
if __name__=='__main__': main()

#!/usr/bin/env python3
"""Inspect a candidate Arabic font outside the game (fonttools, uharfbuzz)."""
import argparse
import json
from pathlib import Path
from fontTools.ttLib import TTFont
import uharfbuzz as hb

# Basic Arabic letters, marks and Arabic punctuation used by our test corpus.
SAMPLE = 'ابتثجحخدذرزسشصضطظعغفقكلمنهويءأةإآؤئًٌٍَُِّْ٠١٢٣٤٥٦٧٨٩،؛؟'

def probe(path):
    data = path.read_bytes()
    font = TTFont(path)
    cmap = font.getBestCmap() or {}
    missing = sorted(set(c for c in SAMPLE if ord(c) not in cmap))
    scripts = []
    if 'GSUB' in font and font['GSUB'].table.ScriptList:
        scripts = sorted(s.ScriptTag for s in font['GSUB'].table.ScriptList.ScriptRecord)
    hbfont = hb.Font(hb.Face(data))
    buffer = hb.Buffer()
    buffer.add_str('مرحبا بالعالم')
    buffer.direction = 'rtl'
    buffer.script = 'arab'
    buffer.language = 'ar'
    hb.shape(hbfont, buffer)
    glyphs = [info.codepoint for info in buffer.glyph_infos]
    return {'missing_sample_characters': missing, 'gsub_scripts': scripts,
            'sample_glyph_count': len(glyphs), 'missing_glyph_count': glyphs.count(0),
            'direction': buffer.direction, 'variable_font': 'fvar' in font}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('font', type=Path)
    a = p.parse_args()
    result = probe(a.font)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if result['missing_sample_characters'] or result['missing_glyph_count'] or 'arab' not in result['gsub_scripts']:
        raise SystemExit(1)
    print('Font shaping succeeded in HarfBuzz, not in the game.')

if __name__ == '__main__': main()

#!/usr/bin/env python3
"""Estimate byte-slot pressure for an experimental legacy Arabic font.

This is not a character remapper or game patch: it models one conservative
basic-Arabic repertoire and the distinct pre-existing glyph IDs 128..255.
It assumes a hypothetical one-byte path and does not establish that it works.
"""
import argparse
import json
from pathlib import Path
from arabic_reshaper.letters import LETTERS_ARABIC
from fontTools.ttLib import TTFont
from font_glyph_export import extract


def basic_forms():
    result = set()
    for char, variants in LETTERS_ARABIC.items():
        if len(char) == 1 and 0x621 <= ord(char) <= 0x64a:
            result.update(x for x in variants if x)
    result.update(chr(x) for x in range(0xfef5, 0xfefd))  # lam-alef forms
    result.update('،؛؟')
    return result


def calculate(data, ttf_path):
    records = extract(data)['glyphs']
    ids = {row['id'] for row in records}
    available = ids.intersection(range(128,256))
    repertoire = basic_forms()
    with TTFont(ttf_path) as font:
        cmap = font.getBestCmap() or {}
        missing = sorted(f'U+{ord(ch):04X}' for ch in repertoire if ord(ch) not in cmap)
    return {'potential_8bit_slots':len(available),'basic_arabic_forms_and_punctuation':len(repertoire),
            'shortfall':max(0,len(repertoire)-len(available)),'missing_in_candidate_font':missing,
            'scope':'Hypothetical only: does not prove encoding, font selection, RTL or renderer compatibility.'}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('game_font',type=Path);p.add_argument('candidate_font',type=Path)
    a=p.parse_args();print(json.dumps(calculate(a.game_font.read_bytes(),a.candidate_font),ensure_ascii=False,indent=2))
if __name__=='__main__': main()

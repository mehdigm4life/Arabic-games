#!/usr/bin/env python3
"""Experimental visual-order text for a possible legacy left-to-right renderer.

Not a game patch. Use only with a renderer proven NOT to do bidi or shaping;
otherwise this would reorder or shape text twice. Input must be plain text with
no markup, control characters or combining marks. Do not use as translation
source or install into the game without real device testing.
"""
import argparse
import unicodedata
import arabic_reshaper
from bidi.algorithm import get_display


def visual_order(text):
    if not isinstance(text, str) or not text:
        raise ValueError('expected nonempty plain text')
    if any(c in text for c in '[]{}<>%'):
        raise ValueError('markup or placeholders are not supported')
    for c in text:
        category = unicodedata.category(c)
        if category.startswith('C') or category.startswith('M'):
            raise ValueError('control characters and combining marks are not supported')
    shaped = arabic_reshaper.reshape(text)
    return get_display(shaped, base_dir='R')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('text', help='single line of plain logical-order text')
    a = p.parse_args()
    print(visual_order(a.text))
    print('Experimental visual order; not verified in game.')

if __name__ == '__main__': main()

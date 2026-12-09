#!/usr/bin/env python3
"""Audit sample translations against the current *experimental* insertion limits.

This does not prepare a game patch, remove diacritics, or establish RTL support.
"""
import argparse
import collections
import json
import unicodedata
from pathlib import Path
from validate_translations import load, validate, key
from rtl_legacy_probe import visual_order


def audit(source, translations):
    checked, total, issues = validate(source, translations)
    if issues:
        raise ValueError('; '.join(issues))
    originals = {key(row): row for _, row in source}
    counts = collections.Counter()
    non_ascii_visual = set()
    for _, row in translations:
        text = row['translation_ar']
        original = originals[key(row)]['source_ru']
        try:
            old_length = len(original.encode('cp1251', errors='strict'))
        except UnicodeEncodeError as exc:
            raise ValueError('source cannot be measured losslessly as CP1251') from exc
        counts['utf8_same_byte_length'] += len(text.encode('utf-8')) == old_length
        counts['contains_combining_marks'] += any(unicodedata.category(c).startswith('M') for c in text)
        try:
            visual = visual_order(text)
        except ValueError:
            counts['visual_probe_rejected'] += 1
        else:
            counts['visual_probe_accepted'] += 1
            non_ascii_visual.update(c for c in visual if ord(c) > 127)
    return {'checked': checked, 'source_records': total,
            'utf8_same_byte_length': counts['utf8_same_byte_length'],
            'contains_combining_marks': counts['contains_combining_marks'],
            'visual_probe_accepted': counts['visual_probe_accepted'],
            'visual_probe_rejected': counts['visual_probe_rejected'],
            'accepted_non_ascii_visual_codepoints': len(non_ascii_visual),
            'warning': 'Experimental sample only; not proof of engine encoding, font, RTL, or display.'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path)
    p.add_argument('translations', type=Path)
    args = p.parse_args()
    print(json.dumps(audit(list(load(args.source)), list(load(args.translations))), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()

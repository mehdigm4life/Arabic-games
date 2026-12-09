#!/usr/bin/env python3
"""Experimental fixed-byte-length .landb edits; never overwrites the source.

UTF-8 output has NOT been shown to work in the game. This cannot resize fields
or rebuild surrounding metadata; it is solely a conservative laboratory probe.
"""
import argparse
import collections
import hashlib
import json
from pathlib import Path
from landb_export import read_records
from landb_layout_check import inspect
from validate_translations import TAG


def patch(data, entry_name, translations, encoding='utf-8'):
    rows = list(read_records(data))
    layout = inspect(data)
    if not rows or layout['locally_consistent'] != len(rows):
        raise ValueError('unsupported or inconsistent record layout')
    by_id = {}
    for row in rows:
        if row['id'] in by_id:
            raise ValueError('duplicate record id in source')
        by_id[row['id']] = row
    source_hash = hashlib.sha256(data).hexdigest()
    edits, seen = [], set()
    for translation in translations:
        ident = translation.get('id')
        if type(ident) is not int or ident in seen:
            raise ValueError('missing or duplicate translation id')
        seen.add(ident)
        if translation.get('entry') != entry_name or translation.get('entry_sha256') != source_hash:
            raise ValueError('entry name or source hash does not match')
        row = by_id.get(ident)
        if row is None: raise ValueError('translation id not found')
        text = translation.get('translation_ar')
        if not isinstance(text, str) or not text.strip(): raise ValueError('empty translation')
        if any(ord(c) < 32 and c not in '\t\n\r' for c in text): raise ValueError('invalid control character')
        if collections.Counter(TAG.findall(text)) != collections.Counter(TAG.findall(row['source_ru'])):
            raise ValueError('tags differ from source')
        encoded = text.encode(encoding, errors='strict')
        start = row['text_offset']
        length = int.from_bytes(data[start-4:start], 'little')
        if len(encoded) != length:
            raise ValueError(f'id {ident}: replacement needs exactly {length} bytes, got {len(encoded)}')
        edits.append((start, start + length, encoded))
    if not edits: raise ValueError('no translations supplied')
    edits.sort()
    if any(left[1] > right[0] for left, right in zip(edits, edits[1:])):
        raise ValueError('overlapping text fields')
    output = bytearray(data)
    for start, end, encoded in edits: output[start:end] = encoded
    return bytes(output)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path)
    p.add_argument('entry_name')
    p.add_argument('translations', type=Path)
    p.add_argument('output', type=Path, help='new file, never overwritten')
    p.add_argument('--encoding', choices=('utf-8','cp1251'), default='utf-8')
    a = p.parse_args()
    data = a.source.read_bytes()
    with a.translations.open(encoding='utf-8') as f:
        rows = [json.loads(line) for line in f if line.strip()]
    result = patch(data, a.entry_name, rows, a.encoding)
    with a.output.open('xb') as f: f.write(result)
    print(f'Experimental copy written: {len(rows)} fixed-length replacements, {len(result)} bytes.')
    print('Encoding and rendering in-game are unverified; never replace your original.')

if __name__ == '__main__': main()

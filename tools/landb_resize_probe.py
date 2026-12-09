#!/usr/bin/env python3
"""Experimental variable-length text replacement for observed Wolf LAND B files.

Not a game patch: encoding, font, RTL and engine compatibility are unverified.
Layout informed by TTG Tools LandbWorker; no files are overwritten.
"""
import argparse
import collections
import hashlib
import json
import struct
from pathlib import Path
from validate_translations import TAG


def u32(data, pos):
    if pos < 0 or pos + 4 > len(data):
        raise ValueError('truncated integer')
    return struct.unpack_from('<I', data, pos)[0]


def parse(data):
    if data[:4] not in (b'5VSM', b'MSV5') or len(data) < 20:
        raise ValueError('unsupported header')
    default, debug, async_size, classes = struct.unpack_from('<IIII', data, 4)
    start = 20 + 12 * classes
    if classes > 4096 or start + default + debug + async_size != len(data) or default < 24:
        raise ValueError('invalid section lengths')
    class_ids = [data[i:i+8] for i in range(20, start, 12)]
    if bytes.fromhex('b09fd86334024f00') not in class_ids or bytes.fromhex('53dca533dbd6dc7e') in class_ids:
        raise ValueError('unsupported class layout')
    if u32(data, start) != 8 or u32(data, start + 8) != 8:
        raise ValueError('unsupported database prefix')
    map_pos = start + 16
    map_size, count = u32(data, map_pos), u32(data, map_pos + 4)
    end = map_pos + map_size
    if map_size < 8 or end > start + default or count > 100000:
        raise ValueError('invalid resource map')
    pos = map_pos + 8
    rows = []
    def field(p):
        size, length = u32(data, p), u32(data, p + 4)
        if size != length + 8 or p + size > end:
            raise ValueError('invalid string block')
        return p + size
    for _ in range(count):
        record = pos
        if pos + 20 > end: raise ValueError('truncated record')
        ident = u32(data, pos)
        if not ident or ident != u32(data, pos + 12): raise ValueError('invalid resource ID')
        pos += 20
        for _ in range(2):
            if u32(data, pos) != 12 or pos + 12 > end: raise ValueError('unsupported handle')
            pos += 12
        pos = field(pos)  # unknown name
        pos += 4
        parent = pos
        parent_size = u32(data, pos)
        pos += 4
        pos = field(pos)  # speaker
        text_block = pos
        pos = field(pos)
        if u32(data, pos) != 8 or pos + 8 > end: raise ValueError('unsupported local data')
        pos += 8
        if pos - parent != parent_size: raise ValueError('invalid local data size')
        pos += 4  # flags
        if pos > end: raise ValueError('truncated flags')
        rows.append({'id': ident, 'record': record, 'parent': parent, 'text_block': text_block,
                     'text_start': text_block + 8, 'text_end': text_block + u32(data, text_block)})
    if pos != end: raise ValueError('resource map size mismatch')
    return {'start': start, 'map_pos': map_pos, 'rows': rows}


def patch(data, entry_name, translations):
    info = parse(data)
    source_hash = hashlib.sha256(data).hexdigest()
    by_id = {}
    for row in info['rows']:
        if row['id'] in by_id: raise ValueError('duplicate source ID')
        by_id[row['id']] = row
    edits = []
    seen = set()
    for tr in translations:
        ident = tr.get('id')
        if type(ident) is not int or ident in seen or ident not in by_id:
            raise ValueError('unknown or duplicate translation ID')
        seen.add(ident)
        if tr.get('entry') != entry_name or tr.get('entry_sha256') != source_hash:
            raise ValueError('entry or source hash mismatch')
        text = tr.get('translation_ar')
        if not isinstance(text, str) or not text.strip() or any(ord(c) < 32 and c not in '\t\n\r' for c in text):
            raise ValueError('invalid translation text')
        row = by_id[ident]
        old = data[row['text_start']:row['text_end']].decode('cp1251', errors='strict')
        if collections.Counter(TAG.findall(old)) != collections.Counter(TAG.findall(text)):
            raise ValueError('tag mismatch')
        encoded = text.encode('utf-8')
        if len(encoded) > 65536: raise ValueError('text too long')
        edits.append((row, encoded))
    if not edits: raise ValueError('no translations')
    result = bytearray(data)
    total_delta = 0
    for row, encoded in sorted(edits, key=lambda e: e[0]['text_start'], reverse=True):
        old_len = row['text_end'] - row['text_start']
        delta = len(encoded) - old_len
        result[row['text_start']:row['text_end']] = encoded
        struct.pack_into('<I', result, row['text_block'], len(encoded) + 8)
        struct.pack_into('<I', result, row['text_block'] + 4, len(encoded))
        struct.pack_into('<I', result, row['parent'], u32(result, row['parent']) + delta)
        total_delta += delta
    struct.pack_into('<I', result, 4, u32(data, 4) + total_delta)
    struct.pack_into('<I', result, info['map_pos'], u32(data, info['map_pos']) + total_delta)
    rebuilt = bytes(result)
    after = parse(rebuilt)
    if [x['id'] for x in after['rows']] != [x['id'] for x in info['rows']]:
        raise ValueError('record verification failed')
    new_rows = {row['id']: row for row in after['rows']}
    for row, encoded in edits:
        new = new_rows[row['id']]
        if rebuilt[new['text_start']:new['text_end']] != encoded:
            raise ValueError('text verification failed')
    return rebuilt


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path)
    p.add_argument('entry_name')
    p.add_argument('translations', type=Path)
    p.add_argument('output', type=Path, help='new output file; never overwritten')
    a = p.parse_args()
    with a.translations.open(encoding='utf-8') as f:
        rows = [json.loads(line) for line in f if line.strip()]
    result = patch(a.source.read_bytes(), a.entry_name, rows)
    with a.output.open('xb') as f: f.write(result)
    print('Experimental resized file only: not verified in game and not installable.')


if __name__ == '__main__': main()

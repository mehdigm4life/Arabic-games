#!/usr/bin/env python3
"""Experimental MSV5/MSV6 dialogue reader; does not modify game files.

Record discovery is adapted from TelltaleModdingStudio LandbFile.cs by
infernokun, MIT licensed; see licenses/TelltaleModdingStudio-MIT.txt.
It is heuristic, not a complete format specification or a patcher.
"""
import argparse
import hashlib
import json
import struct
from pathlib import Path


def u32(data, pos):
    return struct.unpack_from('<I', data, pos)[0]


def read_records(data):
    if len(data) < 20 or data[:4] not in (b'5VSM', b'6VSM', b'MSV5', b'MSV6'):
        raise ValueError('unsupported meta stream')
    default, debug, async_size, count = struct.unpack_from('<IIII', data, 4)
    start = 20 + count * 12
    if count > 4096 or start + default + debug + async_size != len(data):
        raise ValueError('invalid meta stream sizes')
    end = start + default
    def read_string(at):
        if at + 8 > end: return None
        block, length = struct.unpack_from('<II', data, at)
        if block != length + 8 or length > 65536 or at + block > end: return None
        raw = data[at+8:at+block]
        if any(c < 32 and c not in (9, 10, 13) for c in raw): return None
        return raw, at + block
    pos = start
    while pos + 16 <= end:
        ident = u32(data, pos)
        if not ident or u32(data, pos + 12) != ident:
            pos += 1
            continue
        found = None
        for q in range(pos + 16, min(end - 16, pos + 112) + 1, 4):
            speaker = read_string(q)
            if speaker is None: continue
            text = read_string(speaker[1])
            if text is None: continue
            found = (speaker, text, speaker[1] + 8)
            break
        if found is None:
            pos += 1
            continue
        speaker, text, text_offset = found
        yield {'id': ident, 'symbol': f'{struct.unpack_from("<Q", data, pos+4)[0]:016x}',
               'record_offset': pos, 'text_offset': text_offset,
               'speaker': speaker[0].decode('cp1251', errors='replace'),
               'source_ru': text[0].decode('cp1251', errors='replace'), 'translation_ar': ''}
        pos = text[1]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('input_dir', type=Path, help='inspection output containing manifest.json')
    p.add_argument('output', type=Path, help='new JSONL file')
    args = p.parse_args()
    manifest = json.loads((args.input_dir / 'manifest.json').read_text(encoding='utf-8'))
    total, errors = 0, []
    with args.output.open('x', encoding='utf-8') as out:
        for entry in manifest['entries']:
            if not entry['name'].lower().endswith('.landb'): continue
            data = (args.input_dir / entry['file']).read_bytes()
            try:
                rows = list(read_records(data))
            except ValueError as e:
                errors.append(f"{entry['name']}: {e}")
                continue
            for row in rows:
                row.update({'entry': entry['name'], 'entry_sha256': hashlib.sha256(data).hexdigest()})
                out.write(json.dumps(row, ensure_ascii=False) + '\n')
            total += len(rows)
            print(f"{entry['name']}: {len(rows)} records")
    print(f'{total} heuristic records; {len(errors)} files could not be parsed')
    for error in errors: print(error)
    print('Review required; duplicate records possible; do not use offsets for patching.')

if __name__ == '__main__': main()

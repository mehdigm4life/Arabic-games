#!/usr/bin/env python3
"""Read-only probe of the observed Wolf episode 1 LAND B record layout.

This checks local structure only, not the complete nested serialization or
whether translated text can be inserted safely.
"""
import argparse
import collections
import json
import struct
from pathlib import Path
from landb_export import read_records


def inspect(data):
    counts = collections.Counter()
    for row in read_records(data):
        pos, text_offset = row['record_offset'], row['text_offset']
        counts['records'] += 1
        speaker = pos + 60
        if speaker + 8 > len(data) or pos + 60 > text_offset - 8:
            counts['speaker_position_mismatch'] += 1; continue
        block, length = struct.unpack_from('<II', data, speaker)
        text_block_offset = text_offset - 8
        if block != length + 8 or speaker + block != text_block_offset:
            counts['speaker_position_mismatch'] += 1; continue
        text_block, text_len = struct.unpack_from('<II', data, text_block_offset)
        if text_block != text_len + 8 or text_offset + text_len + 8 > len(data):
            counts['text_block_mismatch'] += 1; continue
        parent = struct.unpack_from('<I', data, speaker - 4)[0]
        if parent != 4 + block + text_block + 8:
            counts['parent_size_mismatch'] += 1; continue
        trailing_size = struct.unpack_from('<I', data, text_offset + text_len)[0]
        if trailing_size != 8:
            counts['trailing_block_mismatch'] += 1; continue
        counts['locally_consistent'] += 1
    return {k: counts[k] for k in ('records', 'locally_consistent', 'speaker_position_mismatch', 'text_block_mismatch', 'parent_size_mismatch', 'trailing_block_mismatch')}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('input_dir', type=Path, help='inspection output containing manifest.json')
    args = p.parse_args()
    manifest = json.loads((args.input_dir / 'manifest.json').read_text(encoding='utf-8'))
    total = collections.Counter()
    for entry in manifest['entries']:
        if not entry['name'].lower().endswith('.landb'): continue
        data = (args.input_dir / entry['file']).read_bytes()
        try: counts = inspect(data)
        except ValueError as exc:
            print(f"{entry['name']}: unsupported ({exc})"); total['unsupported_files'] += 1; continue
        print(f"{entry['name']}: {counts['locally_consistent']}/{counts['records']} locally consistent")
        total.update(counts)
    print('Total:', dict(total))
    print('Local consistency is not proof of complete parsing or safe rewriting.')

if __name__ == '__main__': main()

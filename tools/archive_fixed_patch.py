#!/usr/bin/env python3
"""Create a test ZCTT copy with one equal-size entry replaced.

Experimental only: does not support ECTT, does not resize records, and has not
been tested inside the game. Inputs must already be lawfully available locally.
"""
import argparse
import hashlib
import struct
from pathlib import Path
from telltale_inspect import unpack, entries
from zctt_repack import encode


def replace_entry(raw, name, replacement, expected_hash):
    _, existing = entries(raw)
    matches = [(i, content) for i, (entry, content) in enumerate(existing) if entry == name]
    if len(matches) != 1: raise ValueError('entry not found or ambiguous')
    index, old = matches[0]
    if hashlib.sha256(old).hexdigest() != expected_hash: raise ValueError('source entry hash mismatch')
    if len(old) != len(replacement): raise ValueError('replacement must have exactly the same byte length')
    _, names_size, count = struct.unpack_from('<III', raw, 4)
    base = 16 + count * 28 + names_size
    start_offset, size = struct.unpack_from('<QI', raw, 16 + 28 * index + 8)
    start, end = base + start_offset, base + start_offset + size
    for i in range(count):
        if i == index: continue
        other, other_size = struct.unpack_from('<QI', raw, 16 + 28*i + 8)
        if size and other_size and start_offset < other + other_size and other < start_offset + size:
            raise ValueError('entry overlaps another entry')
    result = bytearray(raw)
    result[start:end] = replacement
    new_entries = entries(result)[1]
    if any(a != b for i, (a, b) in enumerate(zip(existing, new_entries)) if i != index):
        raise ValueError('another entry changed')
    if new_entries[index] != (name, replacement): raise ValueError('replacement verification failed')
    return bytes(result)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('archive', type=Path)
    p.add_argument('entry_name')
    p.add_argument('original_entry', type=Path, help='exact original extracted file, used to verify SHA-256')
    p.add_argument('replacement', type=Path)
    p.add_argument('output', type=Path, help='new file, never overwritten')
    a = p.parse_args()
    raw = unpack(a.archive.read_bytes())
    expected = hashlib.sha256(a.original_entry.read_bytes()).hexdigest()
    changed = replace_entry(raw, a.entry_name, a.replacement.read_bytes(), expected)
    result = encode(changed)
    if unpack(result) != changed: raise ValueError('compressed round trip failed')
    with a.output.open('xb') as f: f.write(result)
    print('Experimental archive written and verified; game compatibility is not established.')

if __name__ == '__main__': main()

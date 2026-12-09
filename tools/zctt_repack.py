#!/usr/bin/env python3
"""Experimental lossless ZCTT recompression. Does not alter archive entries.

This tool is for testing container round-trips, not for creating a game patch.
It does not support encrypted archives, and compatibility in-game is unverified.
"""
import argparse
import hashlib
import struct
import zlib
from pathlib import Path

from telltale_inspect import MAX_ARCHIVE, MAX_BLOCKS, entries, unpack


def encode(raw, block_size=65536):
    if not isinstance(block_size, int) or not 1 <= block_size <= 1024 * 1024:
        raise ValueError('invalid block size')
    if not raw or len(raw) > MAX_ARCHIVE:
        raise ValueError('invalid input size')
    chunks = []
    for i in range(0, len(raw), block_size):
        chunk = raw[i:i + block_size]
        compressor = zlib.compressobj(level=9, wbits=-15)
        compressed = compressor.compress(chunk) + compressor.flush()
        # A full-sized stored block is the format's uncompressed-block marker.
        # A compressed block of exactly that size would be ambiguous.
        if len(chunk) == block_size and len(compressed) >= block_size:
            chunks.append(chunk)
        elif len(compressed) == block_size:
            raise ValueError('ambiguous compressed short final block')
        else:
            chunks.append(compressed)
    if len(chunks) > MAX_BLOCKS:
        raise ValueError('too many blocks')
    offset = 12 + 8 * (len(chunks) + 1)
    offsets = [offset]
    for chunk in chunks:
        offset += len(chunk)
        offsets.append(offset)
    return b'ZCTT' + struct.pack('<II', block_size, len(chunks)) + struct.pack(f'<{len(offsets)}Q', *offsets) + b''.join(chunks)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path, help='new output path; never overwrites')
    args = parser.parse_args()
    source = args.source.read_bytes()
    if source[:4] not in (b'ZCTT', b'NCTT', b'3ATT'):
        raise ValueError('only unencrypted ZCTT, NCTT, and 3ATT are supported')
    raw = unpack(source)
    entries(raw)  # Reject unsupported/truncated 3ATT tables before writing.
    encoded = encode(raw)
    if unpack(encoded) != raw:
        raise ValueError('round-trip check failed')
    with args.output.open('xb') as out: out.write(encoded)
    print(f'Verified exact decompressed-byte round trip: {len(raw)} bytes')
    print('SHA-256:', hashlib.sha256(raw).hexdigest())
    print('No dialogue edited; no game compatibility is implied.')

if __name__ == '__main__': main()

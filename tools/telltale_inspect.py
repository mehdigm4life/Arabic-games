#!/usr/bin/env python3
"""Read-only inspection of unencrypted Telltale 3ATT/NCTT/ZCTT archives.

Candidate text is heuristic; it is NOT a .landb parser and must not be used to
rewrite files. Encrypted ECTT archives are intentionally unsupported.
"""
import argparse
import hashlib
import json
import re
import struct
import zlib
from pathlib import Path

MAX_ARCHIVE = 256 * 1024 * 1024
MAX_BLOCKS = 10000


def unpack(data):
    if data[:4] == b'ECTT':
        raise ValueError('ECTT is encrypted; no supported decryption is implemented')
    if data[:4] == b'NCTT':
        if len(data) < 12:
            raise ValueError('truncated NCTT header')
        size = struct.unpack_from('<Q', data, 4)[0]
        if size > len(data) - 12:
            raise ValueError('truncated NCTT payload')
        return data[12:12 + size]
    if data[:4] == b'3ATT':
        return data
    if data[:4] != b'ZCTT' or len(data) < 12:
        raise ValueError('unsupported or truncated archive header')
    block_size, count = struct.unpack_from('<II', data, 4)
    if not (0 < block_size <= 1024 * 1024 and 0 < count <= MAX_BLOCKS and block_size * count <= MAX_ARCHIVE):
        raise ValueError('invalid block sizes')
    end = 12 + 8 * (count + 1)
    if end > len(data):
        raise ValueError('truncated block table')
    offsets = struct.unpack_from(f'<{count + 1}Q', data, 12)
    if offsets[0] < end or offsets[-1] > len(data) or any(a >= b for a,b in zip(offsets, offsets[1:])):
        raise ValueError('invalid block offsets')
    parts = []
    for a, b in zip(offsets, offsets[1:]):
        chunk = data[a:b]
        if len(chunk) == block_size:
            parts.append(chunk)
            continue
        part = None
        for wbits in (-15, 15):
            try:
                obj = zlib.decompressobj(wbits)
                decoded = obj.decompress(chunk, block_size + 1)
                if obj.eof and len(decoded) <= block_size:
                    part = decoded
                    break
            except zlib.error:
                pass
        if part is None:
            raise ValueError('invalid compressed block')
        parts.append(part)
    return b''.join(parts)


def entries(raw):
    if len(raw) < 16 or raw[:4] != b'3ATT':
        raise ValueError('expected a 3ATT archive')
    version, names_size, count = struct.unpack_from('<III', raw, 4)
    if count > 100000 or names_size > 20 * 1024 * 1024:
        raise ValueError('invalid index size')
    names_start = 16 + 28 * count
    base = names_start + names_size
    if base > len(raw):
        raise ValueError('truncated index')
    result = []
    for i in range(count):
        _, offset, size, _, block, name_offset = struct.unpack_from('<QQIIHH', raw, 16 + 28 * i)
        pos = names_start + block * 65536 + name_offset
        if not names_start <= pos < base:
            raise ValueError('invalid name offset')
        end = raw.find(b'\0', pos, base)
        if end < 0 or base + offset + size > len(raw):
            raise ValueError('invalid entry bounds')
        name = raw[pos:end].decode('utf-8', errors='strict')
        result.append((name, raw[base + offset:base + offset + size]))
    return version, result


def candidates(content):
    # Consecutive Cyrillic strings, checked against a 32-bit length field.
    # This does not imply that all records or boundaries are captured.
    text = content.decode('cp1251', errors='replace')
    for match in re.finditer(r'[А-Яа-яЁё][А-Яа-яЁё ,.!?—:;\'"-]{9,}', text):
        start, end = match.span()
        length = end - start
        if start < 4:
            continue
        declared = struct.unpack_from('<I', content, start - 4)[0]
        if declared != length:
            continue
        yield {'offset': start, 'byte_length': length, 'source_ru': match.group(), 'translation_ar': ''}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('--output', type=Path, required=True, help='new directory for inspection outputs')
    args = parser.parse_args()
    data = args.archive.read_bytes()
    version, records = entries(unpack(data))
    args.output.mkdir(parents=True, exist_ok=False)
    manifest = {'source_sha256': hashlib.sha256(data).hexdigest(), 'version': version, 'entries': []}
    candidate_path = args.output / 'candidates.jsonl'
    with candidate_path.open('w', encoding='utf-8') as out:
        for idx, (name, content) in enumerate(records):
            # Indexed local names avoid traversing paths supplied by the archive.
            filename = f'{idx:04d}.bin'
            (args.output / filename).write_bytes(content)
            count = 0
            if name.lower().endswith('.landb'):
                for item in candidates(content):
                    item.update({'entry': name, 'entry_sha256': hashlib.sha256(content).hexdigest()})
                    out.write(json.dumps(item, ensure_ascii=False) + '\n')
                    count += 1
            manifest['entries'].append({'name': name, 'file': filename, 'size': len(content), 'candidate_count': count})
    (args.output / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'Inspected {len(records)} entries; candidates: {sum(x["candidate_count"] for x in manifest["entries"])}')
    print('Candidates are incomplete heuristics, not a translation or a safe patch format.')

if __name__ == '__main__':
    main()

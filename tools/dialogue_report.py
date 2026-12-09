#!/usr/bin/env python3
"""Summarize a dialogue JSONL export without copying game text into the report."""
import argparse
import collections
import json
import re
from pathlib import Path

TAG = re.compile(r'\[[^\[\]]+\]|\{[^{}]+\}|<<[^<>]*>>|%[0-9]*\$?[sdif]')

def report(path):
    result = collections.Counter()
    files = collections.Counter()
    ids = set()
    tags = collections.Counter()
    with path.open(encoding='utf-8') as f:
        for line_no, line in enumerate(f, 1):
            if not line.strip(): continue
            try:
                row = json.loads(line)
                entry, ident, text = row['entry'], row['id'], row['source_ru']
                if not isinstance(entry, str) or type(ident) is not int or not isinstance(text, str):
                    raise ValueError('unexpected field type')
            except (ValueError, KeyError, TypeError) as e:
                raise ValueError(f'line {line_no}: invalid record: {e}') from e
            result['records'] += 1
            files[entry] += 1
            if (entry, ident) in ids: result['duplicate_keys'] += 1
            ids.add((entry, ident))
            if text: result['nonempty'] += 1
            if re.search('[А-Яа-яЁё]', text): result['cyrillic'] += 1
            if re.search('[A-Za-z]', text): result['latin'] += 1
            if row.get('speaker'): result['with_speaker'] += 1
            found = TAG.findall(text)
            if found: result['with_detected_tags'] += 1
            for tag in found:
                tags['square' if tag.startswith('[') else 'curly' if tag.startswith('{') else 'angle' if tag.startswith('<<') else 'format'] += 1
    return {'summary': {name: result[name] for name in ('records','nonempty','cyrillic','latin','with_speaker','with_detected_tags','duplicate_keys')},
            'records_per_file': dict(sorted(files.items())), 'tag_types': dict(tags)}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('input', type=Path)
    p.add_argument('--output', type=Path)
    args = p.parse_args()
    content = json.dumps(report(args.input), ensure_ascii=False, indent=2) + '\n'
    if args.output:
        with args.output.open('x', encoding='utf-8') as f: f.write(content)
    else: print(content, end='')

if __name__ == '__main__': main()

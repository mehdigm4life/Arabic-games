#!/usr/bin/env python3
"""Validate experimental JSONL translations against a dialogue export.

This validates identity and common tag preservation only; it cannot prove that
translations are correct, complete, safe to insert, or renderable in-game.
"""
import argparse
import collections
import json
import re
import sys
from pathlib import Path

TAG = re.compile(r'\[[^\[\]]+\]|\{[^{}]+\}|<<[^<>]*>>|%[0-9]*\$?[sdif]')

def load(path):
    with path.open(encoding='utf-8') as f:
        for line_no, line in enumerate(f, 1):
            if line.strip():
                try:
                    obj = json.loads(line)
                    if not isinstance(obj, dict): raise ValueError('expected an object')
                    yield line_no, obj
                except (json.JSONDecodeError, ValueError) as exc:
                    raise ValueError(f'{path}:{line_no}: {exc}') from exc

def key(row):
    entry, ident = row.get('entry'), row.get('id')
    if not isinstance(entry, str) or not entry or type(ident) is not int:
        raise ValueError('entry must be a non-empty string and id must be an integer')
    return entry, ident

def validate(source, translated):
    issues, seen = [], set()
    index = {}
    for line, row in source:
        k = key(row)
        if k in index: raise ValueError(f'duplicate source key at line {line}: {k}')
        index[k] = row
    for line, row in translated:
        try: k = key(row)
        except ValueError as e:
            issues.append(f'line {line}: {e}'); continue
        if k in seen: issues.append(f'line {line}: duplicate key {k}'); continue
        seen.add(k)
        original = index.get(k)
        if original is None: issues.append(f'line {line}: unknown key {k}'); continue
        if row.get('entry_sha256') != original.get('entry_sha256'):
            issues.append(f'line {line}: source hash mismatch for {k}')
        text = row.get('translation_ar')
        if not isinstance(text, str) or not text.strip():
            issues.append(f'line {line}: translation is empty or not a string'); continue
        if any(ord(c) < 32 and c not in '\t\n\r' for c in text):
            issues.append(f'line {line}: disallowed control character')
        original_tags = collections.Counter(TAG.findall(original.get('source_ru', '')))
        translated_tags = collections.Counter(TAG.findall(text))
        if original_tags != translated_tags:
            issues.append(f'line {line}: tag mismatch: source={dict(original_tags)} translation={dict(translated_tags)}')
    return len(seen), len(index), issues

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path)
    p.add_argument('translations', type=Path)
    a = p.parse_args()
    try: count, total, issues = validate(load(a.source), load(a.translations))
    except (ValueError, OSError) as exc:
        print(exc, file=sys.stderr); return 2
    for issue in issues: print(issue, file=sys.stderr)
    print(f'{count} translated keys checked against {total} source records; {len(issues)} issue(s).')
    print('A clean result does not establish correctness, completeness or game compatibility.')
    return 1 if issues else 0

if __name__ == '__main__': sys.exit(main())

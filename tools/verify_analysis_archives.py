#!/usr/bin/env python3
"""Verify external analysis ZIPs against a local manifest without extracting."""
import argparse
import hashlib
import json
import sys
import zipfile
from pathlib import Path


def verify(directory, manifest):
    issues=[]
    for archive in sorted({row['archive'] for row in manifest['files']}):
        if Path(archive).name != archive: raise ValueError('unsafe archive name')
        path=directory/archive
        rows=[r for r in manifest['files'] if r['archive']==archive]
        if not path.is_file():
            issues.append(f'{archive}: missing archive'); continue
        try:
            with zipfile.ZipFile(path) as z:
                infos=z.infolist()
                for row in rows:
                    matches=[i for i in infos if i.filename==row['member']]
                    if len(matches)!=1:
                        issues.append(f"{archive}: missing or duplicate {row['member']}"); continue
                    item=matches[0]
                    if item.file_size!=row['size']:
                        issues.append(f"{archive}: size mismatch for {row['member']}"); continue
                    h=hashlib.sha256()
                    with z.open(item) as src:
                        for block in iter(lambda:src.read(1024*1024),b''): h.update(block)
                    if h.hexdigest()!=row['sha256']:
                        issues.append(f"{archive}: SHA-256 mismatch for {row['member']}")
        except (OSError,zipfile.BadZipFile,RuntimeError) as exc:
            issues.append(f'{archive}: {exc}')
    return issues


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('directory',type=Path)
    p.add_argument('--manifest',type=Path,default=Path(__file__).resolve().parents[1]/'assets/analysis_manifest.json')
    a=p.parse_args(); manifest=json.loads(a.manifest.read_text(encoding='utf8'))
    issues=verify(a.directory,manifest)
    for issue in issues: print(issue,file=sys.stderr)
    print(f"Checked {len(manifest['files'])} expected files; {len(issues)} problem(s).")
    return 1 if issues else 0
if __name__=='__main__':sys.exit(main())

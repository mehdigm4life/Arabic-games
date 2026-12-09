#!/usr/bin/env python3
"""Re-sign APKs from an existing split .apks archive with a supplied debug key.

Produces an APK-only .apks ZIP, not a bundletool archive: original metadata is
not carried over because it can contain stale hashes/signatures. This does not
modify APK contents intentionally, test installation, or build a translation.
All splits must be signed with the same key. Never commit the keystore.
Requires zipalign, apksigner and Java; see docs/debug-signing.md.
"""
import argparse
import bisect
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path, PurePosixPath


class SplitReader(io.RawIOBase):
    def __init__(self, paths):
        super().__init__()
        self.files=[]; self.starts=[]; self.sizes=[]; self.pos=0
        total=0
        try:
            for path in paths:
                f=open(path,'rb');self.files.append(f)
                size=os.fstat(f.fileno()).st_size
                if not size: raise ValueError('empty archive part')
                self.starts.append(total);self.sizes.append(size);total+=size
        except Exception:
            self.close();raise
        self.total=total
    def readable(self): return True
    def seekable(self): return True
    def tell(self): return self.pos
    def seek(self,offset,whence=0):
        base={0:0,1:self.pos,2:self.total}.get(whence)
        if base is None or base+offset<0: raise ValueError('invalid seek')
        self.pos=base+offset;return self.pos
    def readinto(self,buffer):
        view=memoryview(buffer);written=0
        while written<len(view) and self.pos<self.total:
            i=bisect.bisect_right(self.starts,self.pos)-1
            local=self.pos-self.starts[i];self.files[i].seek(local)
            block=self.files[i].read(min(len(view)-written,self.sizes[i]-local))
            if not block: raise EOFError('truncated archive part')
            view[written:written+len(block)]=block
            written+=len(block);self.pos+=len(block)
        return written
    def close(self):
        for f in self.files: f.close()
        super().close()


def apk_members(archive):
    entries=[info for info in archive.infolist() if not info.is_dir() and info.filename.lower().endswith('.apk')]
    if not entries or len(entries)>200: raise ValueError('invalid number of APK entries')
    names=set()
    for info in entries:
        p=PurePosixPath(info.filename)
        if p.is_absolute() or '..' in p.parts or '\\' in info.filename or not p.name:
            raise ValueError('unsafe APK entry name')
        if p.name.lower() in names: raise ValueError('duplicate APK basename')
        if not 0<info.file_size<=6*1024**3: raise ValueError('invalid APK size')
        names.add(p.name.lower())
    if 'base.apk' not in names: raise ValueError('base.apk is missing')
    return entries


def sign_archive(parts, output, keystore, alias='androiddebugkey', runner=subprocess.run):
    output=Path(output);keystore=Path(keystore)
    if not parts or not keystore.is_file(): raise ValueError('missing parts or keystore')
    if not os.environ.get('ANDROID_DEBUG_KEY_PASSWORD'): raise ValueError('ANDROID_DEBUG_KEY_PASSWORD is required')
    output.parent.mkdir(parents=True,exist_ok=True)
    # Exclusive creation prevents accidental overwrite. Remove only our own
    # incomplete output if any step fails.
    with open(output,'xb') as output_file:
        try:
            with tempfile.TemporaryDirectory(prefix='apk-sign-') as temp, io.BufferedReader(SplitReader(parts)) as stream:
                temp=Path(temp);cert=None;reports=[]
                with zipfile.ZipFile(stream) as source, zipfile.ZipFile(output_file,'w',compression=zipfile.ZIP_STORED,allowZip64=True) as target:
                    infos=apk_members(source)
                    for i, info in enumerate(infos):
                        name=PurePosixPath(info.filename).name
                        raw=temp/f'{i}-raw.apk';aligned=temp/f'{i}-aligned.apk';signed=temp/f'{i}-signed.apk'
                        with source.open(info) as inp,raw.open('xb') as dst:
                            shutil.copyfileobj(inp,dst,1024*1024)
                        runner(['zipalign','-p','-f','4',str(raw),str(aligned)],check=True,capture_output=True,text=True)
                        runner(['apksigner','sign','--ks',str(keystore),'--ks-key-alias',alias,
                                '--ks-pass','env:ANDROID_DEBUG_KEY_PASSWORD','--key-pass','env:ANDROID_DEBUG_KEY_PASSWORD',
                                '--out',str(signed),str(aligned)],check=True,capture_output=True,text=True)
                        runner(['zipalign','-c','-p','4',str(signed)],check=True,capture_output=True,text=True)
                        check=runner(['apksigner','verify','--verbose','--print-certs',str(signed)],check=True,capture_output=True,text=True)
                        matches=re.findall(r'Signer #\d+ certificate SHA-256 digest:\s*([0-9a-fA-F:]+)',check.stdout)
                        if len(matches)!=1: raise ValueError('expected exactly one signer certificate')
                        digest=matches[0].replace(':','').lower()
                        if not re.fullmatch(r'[0-9a-f]{64}',digest): raise ValueError('invalid certificate fingerprint')
                        if cert is None: cert=digest
                        if digest!=cert: raise ValueError('APK signer fingerprints differ')
                        target.write(signed,arcname=name)
                        reports.append({'name':name,'certificate_sha256':digest})
                        raw.unlink();aligned.unlink();signed.unlink()
            return reports
        except BaseException:
            output_file.close()
            output.unlink(missing_ok=True)
            raise


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--keystore',required=True,type=Path);p.add_argument('--alias',default='androiddebugkey')
    p.add_argument('--output',required=True,type=Path);p.add_argument('parts',nargs='+',type=Path)
    a=p.parse_args()
    try:
        reports=sign_archive(a.parts,a.output,a.keystore,a.alias)
    except subprocess.CalledProcessError as exc:
        print('Signing/alignment command failed:',exc, file=sys.stderr)
        if exc.stdout: print(exc.stdout,file=sys.stderr)
        if exc.stderr: print(exc.stderr,file=sys.stderr)
        return 1
    for r in reports:print(r['name'],r['certificate_sha256'])
    print(f"Verified {len(reports)} signatures and alignments; same certificate for all splits.")
    print('APK-only archive; it has NOT been installed or tested on a device.')

if __name__=='__main__':sys.exit(main())

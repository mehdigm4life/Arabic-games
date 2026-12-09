#!/usr/bin/env python3
"""Experimental streaming replacement of entries in a contiguous NCTT/3ATT file.

Only rewrites the observed uncompressed container layout, not APKs. Names and
hashes must be supplied by a trusted caller; in-game compatibility is unknown.
"""
import hashlib
import struct
from pathlib import Path


def digest_region(f, pos, size):
    f.seek(pos); h = hashlib.sha256()
    while size:
        data = f.read(min(size, 1024*1024))
        if not data: raise ValueError('truncated entry')
        h.update(data); size -= len(data)
    return h.hexdigest()


def index(f):
    f.seek(0, 2); total=f.tell(); f.seek(0)
    head=f.read(28)
    if len(head)!=28 or head[:4]!=b'NCTT' or head[12:16]!=b'3ATT': raise ValueError('expected NCTT/3ATT')
    declared=struct.unpack_from('<Q',head,4)[0]
    if declared != total-12: raise ValueError('NCTT length mismatch or trailing bytes')
    version, names_size, count=struct.unpack_from('<III',head,16)
    if count>100000 or names_size>20*1024*1024: raise ValueError('invalid index')
    records=f.read(28*count); names=f.read(names_size)
    if len(records)!=28*count or len(names)!=names_size: raise ValueError('truncated index')
    base=28+len(records)+len(names); rows=[]
    for i in range(count):
        crc, offset, size, flag, block, off=struct.unpack_from('<QQIIHH',records,i*28)
        pos=block*65536+off; end=names.find(b'\0',pos)
        if pos>=len(names) or end<0 or base+offset+size>total: raise ValueError('invalid entry')
        name=names[pos:end].decode('utf8'); rows.append((name,offset,size))
    if len({r[0] for r in rows})!=len(rows): raise ValueError('duplicate names')
    sorted_rows=sorted(rows,key=lambda x:x[1]); cursor=0
    for _,offset,size in sorted_rows:
        if offset != cursor: raise ValueError('non-contiguous or overlapping entries not supported')
        cursor += size
    if base+cursor != total: raise ValueError('unsupported data padding')
    return version, records, names, base, rows


def replace(source, destination, replacements):
    """replacements: name -> (path, expected original SHA-256). Never overwrite."""
    with open(source,'rb') as src:
        version,records,names,base,rows=index(src)
        if not replacements or set(replacements)-{x[0] for x in rows}: raise ValueError('missing replacement target')
        for name, offset, size in rows:
            if name in replacements and digest_region(src,base+offset,size)!=replacements[name][1]: raise ValueError('source digest mismatch: '+name)
        records=bytearray(records); offsets={};cursor=0
        for name, offset, size in sorted(rows,key=lambda x:x[1]):
            newsize=Path(replacements[name][0]).stat().st_size if name in replacements else size
            if newsize>0xffffffff: raise ValueError('entry too large')
            offsets[name]=(cursor,newsize);cursor+=newsize
        for i,(name,_,_) in enumerate(rows):
            offset,size=offsets[name]; struct.pack_into('<QI',records,i*28+8,offset,size)
        try:
            with open(destination,'xb') as out:
                out.write(b'NCTT'+struct.pack('<Q',16+len(records)+len(names)+cursor))
                out.write(b'3ATT'+struct.pack('<III',version,len(names),len(rows)));out.write(records);out.write(names)
                for name,offset,size in sorted(rows,key=lambda x:x[1]):
                    if name in replacements:
                        with open(replacements[name][0],'rb') as r:
                            for chunk in iter(lambda:r.read(1024*1024),b''): out.write(chunk)
                    else:
                        src.seek(base+offset);left=size
                        while left:
                            chunk=src.read(min(left,1024*1024))
                            if not chunk: raise ValueError('truncated source')
                            out.write(chunk);left-=len(chunk)
        except BaseException:
            # Do not remove a pre-existing destination if exclusive creation failed.
            raise
    with open(destination,'rb') as out:
        _,_,_,newbase,newrows=index(out)
        for name,offset,size in newrows:
            if name in replacements:
                with open(replacements[name][0],'rb') as r: expected=digest_region(r,0,Path(replacements[name][0]).stat().st_size)
            else:
                original=next(x for x in rows if x[0]==name)
                with open(source,'rb') as original_f: expected=digest_region(original_f,base+original[1],original[2])
            if digest_region(out,newbase+offset,size)!=expected: raise ValueError('output verification failed: '+name)

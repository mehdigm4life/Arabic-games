#!/usr/bin/env python3
"""Find candidate subtitle text settings by CRC64 in a property resource.

Heuristic, read-only: a matching hash is not a complete property parser, and
stored values do not establish which resources the game actually loads.
"""
import argparse
import hashlib
import json
import struct
from pathlib import Path
from find_font_refs import symbol_crc

FIELDS = {
    'Text Font': ('symbol', 8),
    'Text Alignment Horizontal': ('integer', 4),
    'Text Max Lines To Display': ('integer', 4),
    'Text Leading': ('float', 4),
    'Text Playback Speed': ('float', 4),
    'Text Scale': ('float', 4),
    'Text Shadow Height': ('float', 4),
    'Text Width': ('float', 4),
}

def inspect(data):
    if data[:4] != b'5VSM': raise ValueError('expected MSV5 property resource')
    result={}
    for name,(kind,size) in FIELDS.items():
        pattern=struct.pack('<Q',symbol_crc(name))
        positions=[];start=0
        while True:
            pos=data.find(pattern,start)
            if pos<0: break
            positions.append(pos);start=pos+1
        if len(positions)>1: raise ValueError(f'ambiguous property candidate: {name}')
        if not positions: continue
        pos=positions[0]
        if pos+8+size>len(data): raise ValueError(f'truncated property candidate: {name}')
        raw=data[pos+8:pos+8+size]
        if kind=='symbol': value=raw.hex()
        elif kind=='integer': value=struct.unpack('<i',raw)[0]
        else: value=struct.unpack('<f',raw)[0]
        result[name]={'offset':pos,'raw_value':raw.hex(),'candidate_value':value}
    return {'source_sha256':hashlib.sha256(data).hexdigest(),'candidate_properties':result,
            'warning':'Heuristic CRC matches only; no complete parsing or in-game validation.'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('property',type=Path);a=p.parse_args()
    print(json.dumps(inspect(a.property.read_bytes()),ensure_ascii=False,indent=2))

if __name__=='__main__':main()

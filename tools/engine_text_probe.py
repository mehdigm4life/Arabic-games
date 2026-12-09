#!/usr/bin/env python3
"""Emulate the observed ARM text iterator with synthetic objects, not the game.

Addresses and layout apply ONLY to the exact inspected engine hash. This does
not emulate loading .font or LAND B files, shaping, bidi, layout or rendering.
Requires optional Unicorn 2.x. No game files are modified.
"""
import argparse
import hashlib
import json
import struct
from pathlib import Path
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import (UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_R0, UC_ARM_REG_R1,
                               UC_ARM_REG_PC, UC_ARM_REG_C1_C0_2, UC_ARM_REG_FPEXC)

ENGINE_SHA256 = '365d46e5abc5ae0a90932b03ba43a16927cd8dbc1f7cfa194b9e63aac9f5f93b'


def run(data, text, unicode_mode):
    if hashlib.sha256(data).hexdigest() != ENGINE_SHA256:
        raise ValueError('engine SHA-256 does not match the inspected binary')
    if not isinstance(text, str) or len(text) != 1 or 0xd800 <= ord(text) <= 0xdfff:
        raise ValueError('expected one Unicode scalar')
    if type(unicode_mode) is not bool: raise ValueError('mode must be a boolean')
    u = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    u.mem_map(0, 0x1000000)
    u.mem_write(0, data[:0xc37445])  # first executable ELF LOAD, vaddr 0
    u.mem_map(0x2000000, 0x10000)
    obj, handle, font, iterator, text_addr, glob, stop = (
        0x2000000, 0x2001000, 0x2002000, 0x2003000, 0x2004000, 0x2005000, 0x2009000)
    def put(address, number): u.mem_write(address,struct.pack('<I',number))
    # Satisfy the iterator's unrelated global and handle bookkeeping with
    # synthetic memory. Font object and iterator are deliberately minimal.
    put(0xc63f18,glob); put(glob,123)
    put(obj+0x1c,handle); put(handle+0x24,font); put(font+4,int(unicode_mode))
    put(iterator,text_addr); u.mem_write(text_addr,text.encode('utf8') + b'\x00')
    u.reg_write(UC_ARM_REG_SP,0x200f000);u.reg_write(UC_ARM_REG_LR,stop)
    u.reg_write(UC_ARM_REG_R0,obj);u.reg_write(UC_ARM_REG_R1,iterator)
    u.emu_start(0x8082f8,stop,count=1000)
    if u.reg_read(UC_ARM_REG_PC) != stop: raise ValueError('iterator did not return')
    advance = struct.unpack('<I',u.mem_read(iterator,4))[0] - text_addr
    return {'unicode_mode':unicode_mode,'input':text,'returned_codepoint':u.reg_read(UC_ARM_REG_R0),
            'input_bytes_consumed':advance}


def lookup_glyph(data, character):
    """Execute GetGlyphInfo against a one-node synthetic font map."""
    if hashlib.sha256(data).hexdigest() != ENGINE_SHA256:
        raise ValueError('engine SHA-256 does not match the inspected binary')
    if not isinstance(character,str) or len(character) != 1 or 0xd800 <= ord(character) <= 0xdfff:
        raise ValueError('expected one Unicode scalar')
    u = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    u.mem_map(0, 0x1000000); u.mem_write(0, data[:0xc37445]); u.mem_map(0x2000000,0x10000)
    font, node, stop = 0x2000000, 0x2001000, 0x2009000
    def put(address, number): u.mem_write(address,struct.pack('<I',number))
    put(font+0x20,node); put(node+0x10,ord(character))
    put(node+0x1c,0); put(node+0x20,0x3f800000)  # nonzero synthetic glyph extent
    u.reg_write(UC_ARM_REG_C1_C0_2,0xf00000); u.reg_write(UC_ARM_REG_FPEXC,0x40000000)
    u.reg_write(UC_ARM_REG_SP,0x200f000); u.reg_write(UC_ARM_REG_LR,stop)
    u.reg_write(UC_ARM_REG_R0,font); u.reg_write(UC_ARM_REG_R1,ord(character))
    u.emu_start(0x7e0db8,stop,count=1000)
    if u.reg_read(UC_ARM_REG_PC) != stop: raise ValueError('lookup did not return')
    return u.reg_read(UC_ARM_REG_R0) == node + 0x14


def run_font_pipeline(data, font_data, visual_text):
    """Run both ARM functions using a synthetic map made from a font COPY.

    Does not call the engine's font deserializer or renderer. visual_text must
    already be shaped/reordered by the caller, not logical-order Arabic.
    """
    from font_glyph_export import extract
    if hashlib.sha256(data).hexdigest() != ENGINE_SHA256:
        raise ValueError('engine SHA-256 does not match the inspected binary')
    if not isinstance(visual_text,str) or not visual_text or len(visual_text.encode('utf8')) > 8192:
        raise ValueError('expected bounded nonempty visual text')
    if len(font_data) < 20: raise ValueError('truncated font')
    classes = struct.unpack_from('<I',font_data,16)[0]
    start = 20+12*classes
    if classes > 4096 or start+8 > len(font_data): raise ValueError('invalid font header')
    flag = start+8+struct.unpack_from('<I',font_data,start+4)[0]
    if flag >= len(font_data) or font_data[flag] != 49: raise ValueError('expected Unicode candidate font')
    copy = bytearray(font_data); copy[flag] = 48
    rows = extract(bytes(copy))['glyphs']
    unique = {}
    for row in rows: unique.setdefault(row['id'], row)
    if len(unique) > 4096: raise ValueError('too many glyphs')
    u=Uc(UC_ARCH_ARM,UC_MODE_ARM)
    u.mem_map(0,0x1000000);u.mem_write(0,data[:0xc37445]);u.mem_map(0x2000000,0x200000)
    obj,handle,font,iterator,text_addr,glob,stop,node_base=(0x2000000,0x2001000,0x2002000,0x2003000,0x2004000,0x2007000,0x2009000,0x2010000)
    def put(address, number): u.mem_write(address,struct.pack('<I',number))
    put(0xc63f18,glob);put(glob,123);put(obj+0x1c,handle);put(handle+0x24,font);put(font+4,1)
    # Reconstruct an in-memory search tree, not the engine's actual loader.
    ids=sorted(unique); nodes={cp:node_base+0x80*i for i,cp in enumerate(ids)}
    def tree(keys):
        if not keys: return 0
        mid=len(keys)//2;cp=keys[mid];node=nodes[cp]; row=unique[cp]
        put(node+8,tree(keys[:mid]));put(node+12,tree(keys[mid+1:]));put(node+16,cp)
        u.mem_write(node+0x1c,struct.pack('<ff',row['u_start'],row['u_end']))
        return node
    put(font+0x20,tree(ids));put(iterator,text_addr)
    encoded=visual_text.encode('utf8');u.mem_write(text_addr,encoded+b'\x00')
    u.reg_write(UC_ARM_REG_C1_C0_2,0xf00000);u.reg_write(UC_ARM_REG_FPEXC,0x40000000)
    results=[]
    while struct.unpack('<I',u.mem_read(iterator,4))[0] < text_addr+len(encoded):
        u.reg_write(UC_ARM_REG_SP,0x21ff000);u.reg_write(UC_ARM_REG_LR,stop)
        u.reg_write(UC_ARM_REG_R0,obj);u.reg_write(UC_ARM_REG_R1,iterator)
        u.emu_start(0x8082f8,stop,count=1000)
        if u.reg_read(UC_ARM_REG_PC) != stop: raise ValueError('iterator did not return')
        cp=u.reg_read(UC_ARM_REG_R0)
        u.reg_write(UC_ARM_REG_SP,0x21ff000);u.reg_write(UC_ARM_REG_LR,stop)
        u.reg_write(UC_ARM_REG_R0,font);u.reg_write(UC_ARM_REG_R1,cp)
        u.emu_start(0x7e0db8,stop,count=1000)
        if u.reg_read(UC_ARM_REG_PC) != stop: raise ValueError('lookup did not return')
        results.append({'codepoint':cp,'exact_glyph_found':cp in nodes and u.reg_read(UC_ARM_REG_R0)==nodes[cp]+0x14})
    if [r['codepoint'] for r in results] != list(map(ord,visual_text)):
        raise ValueError('iterator output did not match input codepoints')
    return results


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('engine',type=Path);p.add_argument('--character',default='ﻣ')
    a=p.parse_args(); data=a.engine.read_bytes()
    print(json.dumps({'iterator': [run(data,a.character,flag) for flag in (False,True)],
                      'synthetic_glyph_map_lookup_succeeded': lookup_glyph(data,a.character)},ensure_ascii=False,indent=2))
    print('Synthetic iterator and glyph lookup only; this is not an in-game test.')

if __name__ == '__main__':main()

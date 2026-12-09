#!/usr/bin/env python3
"""Experimental ECTT reader using ARM decryption from the inspected game engine.

Requires a locally supplied matching game engine and archive; no keys or game
assets are distributed. Output is an unencrypted 3ATT copy, never overwritten.
This is NOT an installer and does not edit or authenticate game files.
Requires optional Unicorn 2.x (requirements-engine-probe.txt).
"""
import argparse
import hashlib
import struct
import zlib
from pathlib import Path
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_LR, UC_ARM_REG_SP, UC_ARM_REG_PC
from engine_text_probe import ENGINE_SHA256
from telltale_inspect import entries, MAX_ARCHIVE, MAX_BLOCKS


class EngineDecryptor:
    """Run exact ARM implementation with minimal simulated libc functions."""
    def __init__(self, data):
        if hashlib.sha256(data).hexdigest() != ENGINE_SHA256:
            raise ValueError('engine SHA-256 does not match inspected binary')
        self.uc = Uc(UC_ARCH_ARM,UC_MODE_ARM)
        self.uc.mem_map(0,0x1000000)
        self.uc.mem_write(0,data[:0xc37445])
        self.uc.mem_map(0x2000000,0x100000)
        self.obj, self.buffer, self.stack, self.stop = 0x2000000, 0x2010000, 0x20f0000, 0x20fe000
        for address in (0x3f3b34,0x3f3b4c,0x3f4848):
            self.uc.hook_add(UC_HOOK_CODE,self._libc,begin=address,end=address)
        # Use the binary's default password address rather than copying it into
        # this repository. Key overrides during normal startup are not modeled.
        self._call(0x9321d4,self.obj,0xbdd488)

    def _libc(self, uc, address, size, user_data):
        r0, r1 = uc.reg_read(UC_ARM_REG_R0),uc.reg_read(UC_ARM_REG_R1)
        if address == 0x3f3b34:
            length = uc.reg_read(UC_ARM_REG_R2)
            if length > 0x10000: raise ValueError('unexpected memcpy length')
            uc.mem_write(r0,bytes(uc.mem_read(r1,length)))
        elif address == 0x3f3b4c:
            key = bytes(uc.mem_read(r0,256))
            uc.reg_write(UC_ARM_REG_R0,key.index(0))
        elif address == 0x3f4848:
            if not r1: raise ValueError('division by zero')
            uc.reg_write(UC_ARM_REG_R0,r0//r1)
            uc.reg_write(UC_ARM_REG_R1,r0%r1)
        uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))

    def _call(self, address, *args):
        uc=self.uc
        uc.reg_write(UC_ARM_REG_SP,self.stack);uc.reg_write(UC_ARM_REG_LR,self.stop)
        for register,value in zip((UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3),args):
            uc.reg_write(register,value)
        uc.emu_start(address,self.stop,count=10000000)
        if uc.reg_read(UC_ARM_REG_PC) != self.stop: raise ValueError('engine function did not return')

    def decrypt(self, data):
        if not 0 < len(data) <= 1024*1024: raise ValueError('invalid chunk size')
        self.uc.mem_write(self.buffer,data)
        whole = len(data) - len(data)%8
        if whole: self._call(0x9327d8,self.obj,self.buffer,whole)
        return bytes(self.uc.mem_read(self.buffer,len(data)))


def unpack_ectt(archive, decryptor):
    if len(archive)<20 or archive[:4]!=b'ECTT': raise ValueError('expected ECTT')
    block_size,count=struct.unpack_from('<II',archive,4)
    if not 0 < block_size <= 1024*1024 or not 0 < count <= MAX_BLOCKS or count*block_size > MAX_ARCHIVE:
        raise ValueError('invalid block size/count')
    table_end = 12 + 8*(count+1)
    if table_end > len(archive): raise ValueError('truncated block table')
    offsets = struct.unpack_from(f'<{count+1}Q',archive,12)
    if offsets[0] != table_end or offsets[-1] != len(archive) or any(a>=b or b-a>block_size for a,b in zip(offsets,offsets[1:])):
        raise ValueError('invalid block offsets')
    parts=[]
    for index,(start,end) in enumerate(zip(offsets,offsets[1:])):
        chunk=decryptor.decrypt(archive[start:end])
        if len(chunk)==block_size:
            part=chunk
        else:
            decompressor=zlib.decompressobj(-15)
            part=decompressor.decompress(chunk,block_size+1)
            if not decompressor.eof or decompressor.unused_data or decompressor.unconsumed_tail or len(part)>block_size:
                raise ValueError('invalid raw-deflate chunk')
        if index < count-1 and len(part)!=block_size: raise ValueError('short non-final block')
        parts.append(part)
    raw=b''.join(parts)
    entries(raw)
    return raw


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('engine',type=Path);p.add_argument('archive',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args()
    raw=unpack_ectt(a.archive.read_bytes(),EngineDecryptor(a.engine.read_bytes()))
    with a.output.open('xb') as f:f.write(raw)
    print(f'Experimental decrypted 3ATT copy: {len(raw)} bytes; {len(entries(raw)[1])} entries.')
    print('Do not publish game assets. This does not establish in-game compatibility.')

if __name__=='__main__':main()

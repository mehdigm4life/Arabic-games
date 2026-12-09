#!/usr/bin/env python3
"""Decrypt a locally supplied .lenc with the matching engine's ARM routine.

Experimental and read-only toward originals. Output is plaintext or Lua bytecode
and is not an installable patch. Never publish game resources. Cryptographic
integrity/authenticity is not guaranteed.
"""
import argparse
from pathlib import Path
from ectt_engine_extract import EngineDecryptor


def decrypt_lenc(data, decryptor):
    result=decryptor.decrypt(data)
    if result.startswith(b'\x1bLua'):
        return result, 'Lua bytecode'
    try:
        text=result.decode('utf-8',errors='strict')
    except UnicodeDecodeError as exc:
        raise ValueError('decrypted data is neither Lua bytecode nor UTF-8 text') from exc
    if not text or any(ord(c)<32 and c not in '\n\r\t' for c in text):
        raise ValueError('decrypted data is not plausible Lua text')
    return result, 'text (not authenticated)'


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('engine',type=Path);p.add_argument('input',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args()
    result,kind=decrypt_lenc(a.input.read_bytes(),EngineDecryptor(a.engine.read_bytes()))
    with a.output.open('xb') as f:f.write(result)
    print(f'Experimental decrypted copy: {len(result)} bytes, {kind}.')

if __name__=='__main__':main()

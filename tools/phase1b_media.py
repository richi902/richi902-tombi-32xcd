#!/usr/bin/env python3
"""Build an application-owned Mode-1 data track containing MCR1 at LBA 0.

Input: JSON list of {id, type, path, alignment?}. Payloads are already converted;
this tool does not interpret PS1 assets. All outputs stay in ignored build/.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import zlib
ROOT=Path(__file__).resolve().parents[1]
SECTOR=2048

def pack(entries):
    if not 1<=len(entries)<=63: raise ValueError('1..63 resources required')
    table=bytearray();payload=bytearray();previous=0
    for e in sorted(entries,key=lambda e:e['id']):
        rid,kind,data=e['id'],e['type'],e['data'];alignment=e.get('alignment',16)
        if not previous<rid<=0xffffffff or not 1<=kind<=0xffffffff: raise ValueError('invalid ID/type')
        if not 2<=len(data)<=0x700000 or len(data)%2: raise ValueError('invalid payload size')
        if not 2<=alignment<=0x80000 or alignment&(alignment-1): raise ValueError('invalid alignment')
        table.extend(struct.pack('>8I',rid,kind,SECTOR+len(payload),len(data),len(data),alignment,zlib.crc32(data),0))
        payload.extend(data);payload.extend(bytes(-len(data)%SECTOR));previous=rid
    header=struct.pack('>4sHH6I',b'MCR1',1,0,32,32,len(entries),zlib.crc32(table),0,0)
    return header+table+bytes(SECTOR-len(header)-len(table))+payload

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('manifest',type=Path);ap.add_argument('--out',type=Path,default=ROOT/'build/phase1b/media-private');a=ap.parse_args()
    out=a.out.resolve()
    if not out.is_relative_to(ROOT/'build'): ap.error('output must be inside ignored build/')
    entries=json.loads(a.manifest.read_text())
    for e in entries:e['data']=(a.manifest.resolve().parent/e['path']).read_bytes()
    track=pack(entries);out.mkdir(parents=True,exist_ok=True)
    files={'TOMBI-P1B-DATA.bin':track,'TOMBI-P1B-DATA.CUE':b'FILE "TOMBI-P1B-DATA.bin" BINARY\n  TRACK 01 MODE1/2048\n    INDEX 01 00:00:00\n'}
    for name,data in files.items():(out/name).write_bytes(data)
    (out/'SHA256SUMS').write_text(''.join(f'{hashlib.sha256(data).hexdigest()}  {name}\n' for name,data in files.items()))
if __name__=='__main__':main()

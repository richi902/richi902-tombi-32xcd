#!/usr/bin/env python3
"""Check real linked native artifacts, sector layout and all recorded hashes."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import zlib

def require(ok,message):
    if not ok:raise ValueError(message)

def check(root):
    root=Path(root);manifest=json.loads((root/'build.json').read_text())
    require(manifest['dependency']['commit']=='f758eb287d0a7156dfca3b956ac02b618419d95f','release pin')
    for line in (root/'SHA256SUMS').read_text().splitlines():
        digest,name=line.split('  ',1);p=(root/name).resolve()
        require(p.is_relative_to(root.resolve()),'checksum path escapes build')
        require(hashlib.sha256(p.read_bytes()).hexdigest()==digest,'SHA256 '+name)
    for name in ('CARTRAM','CDRAM'):
        data=(root/f'TOMBI-P1B3-{name}.32x').read_bytes();record=manifest['variants'][name]
        require(len(data)==record['rom_bytes']==0x100000,'actual padded ROM length')
        require(data[0x100:0x110]==b'SEGA SSF        ','SSF header')
        require(struct.unpack_from('>7I',data,0x3d4)==(0x10000,0,0x8000,0x06000240,0x06000244,0x06000000,0x06000120),'MARS copy/entry')
        require(hashlib.sha256(data[0x3f0:0x800]).hexdigest()==manifest['security_sha256'],'security input')
        require(struct.unpack_from('>I',data,0x1a4)[0]==len(data)-1,'ROM end includes padding')
        require(sum(struct.unpack_from('>'+str((len(data)-512)//2)+'H',data,512))&65535==struct.unpack_from('>H',data,0x18e)[0],'MD checksum')
        require(record['main_end']<=0xffe000 and record['sh2_end']<=0x06038000,'stack reservation')
        require(record['normalized_r3_sha256']=='deec72fe38ae36142eb765e054d04e966a6c3c1e423dc48fc2e3ee41e1d73190','R3 entry')
        sh=(root/name.lower()/'sh2.bin').read_bytes()
        require(sh==data[0x10000:0x18000],'SH2 image matches ELF extraction')
    iso=(root/'TOMBI-P1B3-DATA.bin').read_bytes();mcr=(root/'RES.MCR').read_bytes()
    require(iso[16*2048:16*2048+7]==b'\1CD001\1' and len(iso)%2048==0,'ISO9660 PVD')
    require(iso[32*2048:32*2048+len(mcr)]==mcr,'MCR1 LBA32')
    count=struct.unpack_from('>I',mcr,16)[0]
    require(zlib.crc32(mcr[32:32+count*32])==struct.unpack_from('>I',mcr,20)[0],'index CRC')
    for i in range(count):
        rid,kind,off,n,logical,alignment,crc,flags=struct.unpack_from('>8I',mcr,32+i*32)
        require(off%2048==0 and logical==n and off+n<=len(mcr),'resource bounds')
        payload=mcr[off:off+n];require(zlib.crc32(payload)==crc,'payload CRC')
        if kind==1:
            require(payload[:4]==b'TSC3','scene magic')
            total,triangles,textures,geometry,stride=struct.unpack_from('>5I',payload,8)
            require(total==n and stride==32 and geometry%32==0 and n-geometry==triangles*32,'all triangle records')
        if kind==3:
            require(payload[:4]==b'TSP3','sprite magic')
            total,frames,tiles,data=struct.unpack_from('>4I',payload,8)
            require(total==n and data%2048==0 and data+tiles*1024==n,'sprite tiles')
            for k in range(frames):require(struct.unpack_from('>I',payload,32+k*12+8)[0]<tiles,'sprite frame reference')
    print(f'P1B3 artifact PASS: {root}, {count} resources, hardware NOT verified')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);check(p.parse_args().root)

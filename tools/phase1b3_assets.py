#!/usr/bin/env python3
"""Private TSC3 scenes + ISO9660 MCR1 disc. Original polygons are not cropped.

Scene records have a 32-byte stride so every bank and lease boundary is also a
record boundary. UV/palette conversion uses the existing graphics profile.
"""
import hashlib
import json
from pathlib import Path
import struct
import sys
from phase1a_assets import Original, synthetic
from phase1b_media import pack
from phase1b3_sprites import sprites

ROOT=Path(__file__).resolve().parents[1]
SECTOR=2048

def align(n,a=32): return (n+a-1)&~(a-1)

def scene_bytes(scene):
    textures=scene['textures']
    if len(textures)>128: raise ValueError('texture metadata exceeds native cache')
    data=bytearray(align(64+32*len(textures)))
    for i,t in enumerate(textures):
        at=len(data);pixels=t['data'];data.extend(pixels);data.extend(bytes(align(len(data))-len(data)))
        struct.pack_into('>IIHHB3x16B',data,64+i*32,at,len(pixels),t['width'],t['height'],t['bpp'],*t['palette'])
    geometry=len(data)
    if geometry>65536: raise ValueError('texture working set exceeds native cache')
    # Fixed zero-yaw diagnostic camera: globally order original triangles back to
    # front before batching; preserve every original vertex and triangle.
    triangles=sorted(scene['triangles'],key=lambda t:sum(v[2] for v in t['vertices']),reverse=True)
    for t in triangles:
        for v in t['vertices']:data.extend(struct.pack('>hhhBB',*v))
        data.extend(struct.pack('>HBB4x',t['texture'],t['color'],t['light']))
    struct.pack_into('>4s7I3hH',data,0,b'TSC3',3,len(data),len(triangles),len(textures),geometry,32,0,*scene['center'],scene['radius'])
    return bytes(data)

def dual16(v):return struct.pack('<H',v)+struct.pack('>H',v)
def dual32(v):return struct.pack('<I',v)+struct.pack('>I',v)
def directory(name,lba,size,flags=0):
    n=33+len(name)+(len(name)%2==0)
    return (bytes([n,0])+dual32(lba)+dual32(size)+bytes([126,12,15,0,0,0,0])+bytes([flags,0,0])+dual16(1)+bytes([len(name)])+name).ljust(n,b'\0')

def iso(resource):
    sectors=max(300,32+(len(resource)+2047)//2048)
    image=bytearray(sectors*2048);pvd=bytearray(2048)
    pvd[:7]=b'\1CD001\1';pvd[8:40]=b'TOMBI'.ljust(32);pvd[40:72]=b'TOMBI_P1B3_DATA'.ljust(32)
    pvd[80:88]=dual32(sectors);pvd[120:132]=dual16(1)+dual16(1)+dual16(2048)
    pvd[132:140]=dual32(10);struct.pack_into('<I',pvd,140,18);struct.pack_into('>I',pvd,148,19)
    pvd[156:190]=directory(b'\0',20,2048,2);pvd[190:813]=b' '*(813-190)
    pvd[813:881]=b'2026121500000000\0'*2+b'0000000000000000\0'*2;pvd[881]=1
    def write(lba,data):image[lba*2048:lba*2048+len(data)]=data
    write(16,pvd);write(17,b'\xffCD001\1')
    write(18,struct.pack('<BBIHBB',1,0,20,1,0,0));write(19,struct.pack('>BBIHBB',1,0,20,1,0,0))
    write(20,directory(b'\0',20,2048,2)+directory(b'\1',20,2048,2)+directory(b'RES.MCR;1',32,len(resource)))
    write(32,resource)
    return bytes(image)

def generate(out,disc=None):
    out=Path(out).resolve()
    if not out.is_relative_to(ROOT/'build'):raise ValueError('private output must remain in ignored build/')
    out.mkdir(parents=True,exist_ok=True)
    s,r=synthetic();ss=[s];rr=[r]
    if disc:
        original=Original(disc)
        for area in ('AREA00','AREA06'):
            s,r=original.scene(area,1,cap=None,texture_limit=127)
            # The existing marker is explicitly synthetic, not an original actor.
            r['omitted']=[q for q in r['omitted'] if not q.startswith(('Original sprites','Unselected geometry'))]
            r['omitted'].append('Per-corner lighting collapsed; textures use existing 32x32 RGB332 profile; SPR bank is separate')
            ss.append(s);rr.append(r)
    palette=[((i>>5)*31//7)|((((i>>2)&7)*31//7)<<5)|(((i&3)*31//3)<<10) for i in range(256)]
    entries=[dict(id=1,type=2,data=struct.pack('>256H',*palette),alignment=32)]
    for i,s in enumerate(ss,2):entries.append(dict(id=i,type=1,data=scene_bytes(s),alignment=32))
    resource=pack(entries)
    sprite_reports=[]
    if disc:
        for i,area in enumerate(('AREA00','AREA06')):
            data,report=sprites(original,area)
            entries.append(dict(id=100+i,type=3,data=data,alignment=2048))
            sprite_reports.append(dict(area=area,**report))
    # Preserve the Phase-1B transfer medium's exact synthetic byte patterns.
    transfer_sizes=[12*1024,64*1024,256*1024,512*1024,1024*1024,2*1024*1024,4*1024*1024]
    for i,n in enumerate(transfer_sizes):
        entries.append(dict(id=200+i,type=4,data=bytes(range(256))*(n//256),alignment=32))
    cd_resource=pack(entries);image=iso(cd_resource)
    (out/'ROM.MCR').write_bytes(resource)
    (out/'RES.MCR').write_bytes(cd_resource)
    (out/'TOMBI-P1B3-DATA.bin').write_bytes(image)
    (out/'TOMBI-P1B3-DATA.CUE').write_text('FILE "TOMBI-P1B3-DATA.bin" BINARY\n  TRACK 01 MODE1/2048\n    INDEX 01 00:00:00\n')
    report=dict(protected=bool(disc),index_lba=32,file_sectors=len(cd_resource)//2048,rom_sectors=len(resource)//2048,
        transfer_sizes=transfer_sizes,resource_count=len(entries),scene_count=len(ss),scenes=rr,sprites=sprite_reports,
        payload_bytes=[len(e['data']) for e in entries],
        limitations=['SPR frames with missing static VRAM, object remaps or WPP state remain unresolved; actor placement not ported',
            'Textures use existing 32x32 RGB332 profile; static zero-yaw camera',
            'Global source-depth order for fixed zero-yaw camera, independent of bank boundaries; no Z buffer'])
    (out/'assets.json').write_text(json.dumps(report,indent=2)+'\n')
    return resource,report

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--disc',type=Path)
    a=p.parse_args();generate(a.out,a.disc)

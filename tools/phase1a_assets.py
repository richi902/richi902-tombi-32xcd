#!/usr/bin/env python3
"""Bounded native assets. Original derivatives only in ignored build/generated paths.

Reuses Phase-0 manifests and the Phase-0B WMD parser; never modifies collision.
Emits big-endian-target C initializers; no host struct serialization assumptions.
"""
import argparse
import collections
import functools
import hashlib
import json
from pathlib import Path
import struct
from phase0b_geometry import parse_mesh
from analyze_resources import decode_gam, ResourceError

ROOT = Path(__file__).resolve().parents[1]
PRIORITY = [('AREA00', 1), ('AREA06', 1), ('AREA09', 1), ('AREA03', 5), ('AREA09', 2)]


def rgb332(word):
    if not word:
        return 0
    r, g, b = word & 31, (word >> 5) & 31, (word >> 10) & 31
    return ((r * 7 // 31) << 5 | (g * 7 // 31) << 2 | b * 3 // 31) or 4


def pack_texture(pixels, width, height, force4=False):
    colors = list(dict.fromkeys([0] + pixels))
    if force4 and len(colors) > 16:
        # Fixed RGB222 reduction then deterministic nearest palette, transparent 0.
        common = [q for q, _ in collections.Counter(pixels).most_common() if q][:15]
        colors = [0] + common
        def distance(a, b):
            return ((a >> 5) - (b >> 5))**2 + (((a >> 2) & 7) - ((b >> 2) & 7))**2 + 4*((a & 3)-(b & 3))**2
        pixels = [0 if not q else min(common, key=lambda a: distance(a, q)) for q in pixels]
    if len(colors) <= 16:
        lut = {q: i for i, q in enumerate(colors)}
        indices = [lut[q] for q in pixels]
        data = bytes(indices[i] | ((indices[i+1] if i+1 < len(indices) else 0) << 4) for i in range(0, len(indices), 2))
        return dict(data=data, width=width, height=height, bpp=4, palette=colors+[0]*(16-len(colors)))
    return dict(data=bytes(pixels), width=width, height=height, bpp=8, palette=[0]*16)


def synthetic():
    textures = []
    textures.append(pack_texture([0 if x*x+y*y < 14 else 252 if (x+y)&4 else 31 for y in range(-8,8) for x in range(-8,8)],16,16))
    textures.append(pack_texture([((x*7//31)<<5)|((y*7//31)<<2)|((x+y)&3) or 4 for y in range(32) for x in range(32)],32,32))
    # Runtime consistently uses the final texture as the transparent sprite marker.
    textures.reverse()
    tris = []
    for i in range(1000):
        # Regular screen coverage versus intentional repeated overdraw via runtime limit.
        x, y = (i % 25)*24-300, (i//25 % 20)*24-240
        z = (i//500)*32
        tris.append(dict(vertices=[(x,y,z,0,0),(x,y+20,z,0,15),(x+20,y,z,15,0)],texture=i%2,color=252,light=160+i%96))
    return dict(name='SYNTHETIC',triangles=tris,textures=textures,center=[0,0,0],radius=220), dict(name='SYNTHETIC',triangles=1000,provenance='Original project-generated grid, checker/ring and RGB ramp; synthetic asset contents dedicated under CC0-1.0.')


class Original:
    def __init__(self, disc):
        self.disc = Path(disc).resolve()
        self.blocks = json.loads((ROOT/'reports/resources/resource_blocks.json').read_text())
        self.assets = {a['path']: a for a in json.loads((ROOT/'reports/resources/assets.json').read_text())}
        main = (self.disc/'EXE/MAIN0.EXE').read_bytes()
        if hashlib.sha1(main).hexdigest() != '118459cef9b3747f57b13a498c475ffb8ab512ec':
            raise ResourceError('SCES-01330 Rev.0 MAIN0 identity mismatch')

    @functools.lru_cache(maxsize=32)
    def source(self, name):
        p = (self.disc/name).resolve()
        if not p.is_relative_to(self.disc):
            raise ResourceError('source escapes disc')
        raw = p.read_bytes()
        if hashlib.sha256(raw).hexdigest() != self.assets[name]['sha256_stored']:
            raise ResourceError('source differs from validated Phase0: '+name)
        return decode_gam(raw)[0] if raw[:4] == b'GAM\0' else raw

    def slice(self, b):
        raw = self.source(b['source']); off, n = b['source_offset'], b['size_bytes']
        if off < 0 or n < 0 or off+n > len(raw):
            raise ResourceError('resource slice outside source')
        return raw[off:off+n]

    def scene(self, area, group, cap=250, texture_limit=31):
        blocks = [b for b in self.blocks if b['language_index']==0 and b['area']==area and b['group'] in (0,group)]
        vram = bytearray(1024*512*2); valid = bytearray(len(vram))
        for b in sorted(blocks,key=lambda b:(b['group'],b['record'])):
            if b['family'] != 'GRPX': continue
            data = self.slice(b); x,y,w,h = (b[k] for k in ('vram_x','vram_y','width_words','height'))
            if x+w > 1024 or y+h > 512: raise ResourceError('VRAM upload bounds')
            for row in range(h):
                off=((y+row)*1024+x)*2
                vram[off:off+w*2]=data[row*w*2:(row+1)*w*2]
                valid[off:off+w*2]=b'\1'*(w*2)
        missing = 0
        def word(x,y):
            nonlocal missing
            if not (0<=x<1024 and 0<=y<512): missing+=1; return 0
            off=(y*1024+x)*2
            if not all(valid[off:off+2]): missing+=1; return 0
            return struct.unpack_from('<H',vram,off)[0]
        polygons=[]; selected_blocks=[]
        for b in blocks:
            if b['family']=='WMD' and b['kind']==0x50:
                mesh=parse_mesh(self.slice(b));polygons.extend(mesh['polygons'])
                selected_blocks.append(dict(source=b['source'],offset=b['source_offset'],sha256=hashlib.sha256(self.slice(b)).hexdigest()))
        # No static WMD in AREA09/2: expose a labeled unplaced model-bank sample.
        fallback = not polygons
        if fallback:
            for b in blocks:
                if b['family']=='WMD' and b['group']==group:
                    polygons.extend(parse_mesh(self.slice(b))['polygons'])
                    selected_blocks.append(dict(source=b['source'],offset=b['source_offset'],sha256=hashlib.sha256(self.slice(b)).hexdigest()))
        total=len(polygons)
        if not total: raise ResourceError(f'{area}/{group}: no validated WMD')
        # Spatial neighborhood around an actual median-x polygon, retaining whole
        # polygons. A narrow x slab alone collapses the image into a vertical strip.
        polygons.sort(key=lambda p: sum(v[0] for v in p['vertices'])/len(p['vertices']))
        anchor=[sum(v[k] for v in polygons[total//2]['vertices'])/len(polygons[total//2]['vertices']) for k in range(3)]
        polygons.sort(key=lambda p:sum((sum(v[k] for v in p['vertices'])/len(p['vertices'])-anchor[k])**2 for k in range(3)))
        polygons=polygons[:cap]
        # Union UV rectangles per original page/CLUT, avoiding hundreds of copied
        # patches for the same material. Retain at most 31 bounded texture pages.
        bounds={}
        for p in polygons:
            if p['batch']>=4:continue
            key=struct.unpack_from('<HH',p['prefix']);uvs=[tuple(t) for t in p['tails']]
            lo=[min(v[k] for v in uvs) for k in (0,1)];hi=[max(v[k] for v in uvs) for k in (0,1)]
            if key in bounds:
                oldlo,oldhi=bounds[key];lo=[min(a,b) for a,b in zip(lo,oldlo)];hi=[max(a,b) for a,b in zip(hi,oldhi)]
            bounds[key]=(lo,hi)
        textures=[];texids={};tris=[];flat_fallback=0
        for p in polygons:
            uvs=[tuple(t) for t in p['tails']]; tid=65535
            if p['batch']<4:
                clut,tp=struct.unpack_from('<HH',p['prefix']);mode=(tp>>7)&3
                key=(clut,tp);lo,hi=bounds[key]
                if key not in texids and len(textures)<texture_limit and mode in (0,1):
                    size=32;pixels=[]
                    for y in range(size):
                        for x in range(size):
                            u=lo[0]+x*(hi[0]-lo[0])//(size-1);v=lo[1]+y*(hi[1]-lo[1])//(size-1)
                            w=word((tp&15)*64+u//(4 if mode==0 else 2),((tp>>4)&1)*256+v)
                            index=(w>>((u%(4 if mode==0 else 2))*(4 if mode==0 else 8)))&((15 if mode==0 else 255))
                            col=word((clut&63)*16+index,clut>>6)
                            pixels.append(rgb332(col))
                    texids[key]=len(textures);textures.append(pack_texture(pixels,size,size,force4=(mode==0)))
                tid=texids.get(key,65535)
                uvs=[((u-lo[0])*31//max(1,hi[0]-lo[0]),(v-lo[1])*31//max(1,hi[1]-lo[1])) for u,v in uvs]
                if tid==65535: flat_fallback+=1
            rgb=p['prefix'][4:7] if p['batch']<4 else p['prefix'][:3]
            color=((rgb[0]>>5)<<5)|((rgb[1]>>5)<<2)|(rgb[2]>>6) or 4
            indices=[(0,1,2)] if len(p['vertices'])==3 else [(0,1,2),(3,2,1)]
            for ids in indices:
                tris.append(dict(vertices=[(*p['vertices'][i],*uvs[i]) for i in ids],texture=tid,color=color,light=224))
        # Transparent synthetic marker is explicit, never presented as a Tombi actor.
        marker=synthetic()[0]['textures'][-1];textures.append(marker)
        verts=[v[:3] for t in tris for v in t['vertices']]
        lo=[min(v[k] for v in verts) for k in range(3)];hi=[max(v[k] for v in verts) for k in range(3)]
        center=[(a+b)//2 for a,b in zip(lo,hi)];radius=max(64,max(b-a for a,b in zip(lo,hi))//2)
        if radius>9000: raise ResourceError('crop too broad for bounded prototype camera')
        scene=dict(name=f'{area} G{group}',triangles=tris,textures=textures,center=center,radius=radius)
        report=dict(name=scene['name'],source_polygons=total,selected_polygons=len(polygons),triangles=len(tris),
            excluded_polygons=total-len(polygons),unplaced_model_bank=fallback,textures=len(textures)-1,
            texture_4bpp=sum(t['bpp']==4 for t in textures[:-1]),texture_8bpp=sum(t['bpp']==8 for t in textures[:-1]),
            texture_bytes=sum(len(t['data']) for t in textures),missing_vram_word_samples=missing,
            flat_material_fallback_polygons=flat_fallback,sources=selected_blocks,
            omitted=['Actor placement, animation, original camera, events, audio, semitransparency and texture windows',
                     'Original sprites are not converted; final texture is a synthetic transparent diagnostic marker',
                     'Unselected geometry; per-corner lighting collapsed; textures resampled to 32x32 RGB332',
                     'Collision WHM unchanged on disk and not loaded by renderer'])
        return scene,report


def emit(scenes, path):
    out=['/* Generated locally. Never publish original-derived builds. */','#include "renderer.h"',
         '#ifdef __sh__', '#define ASSET __attribute__((section(".assets"),aligned(16)))',
         '#else', '#define ASSET __attribute__((aligned(16)))', '#endif']
    for si,s in enumerate(scenes):
        for ti,t in enumerate(s['textures']):
            out.append(f'static const uint8_t px_{si}_{ti}[] ASSET = {{'+','.join(map(str,t['data']))+'};')
        out.append(f'static const ModelTriangle tri_{si}[] ASSET = {{')
        for t in s['triangles']:
            out.append('{ {'+','.join('{'+','.join(map(str,v))+'}' for v in t['vertices'])+'},'+f'{t["texture"]},{t["color"]},{t["light"]}'+'},')
        out.append('};')
        out.append(f'static const Texture tex_{si}[] = {{')
        for ti,t in enumerate(s['textures']):
            out.append('{{RES_ROM,px_'+f'{si}_{ti},sizeof(px_{si}_{ti}),0,1,2'+'},'+f'{t["width"]},{t["height"]},{t["bpp"]},'+'{'+','.join(map(str,t['palette']))+'}},')
        out.append('};')
    out.append('const Scene scenes[] = {')
    for si,s in enumerate(scenes):
        out.append('{"'+s['name']+'",{RES_ROM,(const uint8_t*)tri_'+f'{si},sizeof(tri_{si}),0,1,2'+'},'+f'{len(s["triangles"])},{len(s["textures"])},tex_{si},'+'{'+','.join(map(str,s['center']))+'},'+str(s['radius'])+'},')
    out.extend(['};','const unsigned scene_count=sizeof(scenes)/sizeof(scenes[0]);'])
    Path(path).write_text('\n'.join(out)+'\n')


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--disc',type=Path);a=ap.parse_args()
    target=a.out.resolve()
    if not any(target.is_relative_to(ROOT/p) for p in ('build','generated','private')):
        ap.error('output must be inside ignored build/, generated/ or private/')
    target.mkdir(parents=True,exist_ok=True)
    s,r=synthetic();ss=[s];rr=[r]
    if a.disc:
        source=Original(a.disc)
        for area,group in PRIORITY:
            s,r=source.scene(area,group);ss.append(s);rr.append(r)
    emit(ss,target/'assets.c')
    report=dict(protected=bool(a.disc),identity='SCES-01330 Rev.0' if a.disc else None,scenes=rr,
        assets_sha256=hashlib.sha256((target/'assets.c').read_bytes()).hexdigest())
    (target/'assets.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='scenes'}))
if __name__=='__main__':main()

"""Convert SPR frames resolvable from the area's static GRPX/CLUT uploads.

No guessed per-object tpage/CLUT or WPP state. Missing sources are counted and
excluded. All resolved frames are retained as deduplicated RGB332 32x32 tiles.
"""
import struct
from phase1a_assets import rgb332

def sprites(original,area,group=1):
    blocks=[b for b in original.blocks if b['language_index']==0 and b['area']==area and b['group'] in (0,group)]
    vram=bytearray(1024*512*2);valid=bytearray(len(vram))
    for b in sorted(blocks,key=lambda b:(b['group'],b['record'])):
        if b['family']!='GRPX':continue
        data=original.slice(b);x,y,w,h=(b[k] for k in ('vram_x','vram_y','width_words','height'))
        if x+w>1024 or y+h>512:raise ValueError('VRAM upload bounds')
        for row in range(h):
            at=((y+row)*1024+x)*2;vram[at:at+w*2]=data[row*w*2:(row+1)*w*2];valid[at:at+w*2]=b'\1'*(w*2)
    def word(x,y):
        if not(0<=x<1024 and 0<=y<512):raise ValueError('unresolved VRAM')
        at=(y*1024+x)*2
        if not all(valid[at:at+2]):raise ValueError('unresolved VRAM')
        return struct.unpack_from('<H',vram,at)[0]
    records=[];tiles=[];lookup={};unresolved=empty=total=0
    for bi,b in enumerate(x for x in blocks if x['family']=='SPR'):
        raw=original.slice(b);first=struct.unpack_from('<H',raw,2)[0]
        for frame in range(first//4):
            total+=1;count,off=struct.unpack_from('<HH',raw,frame*4)
            if not count:empty+=1;continue
            parts=[]
            for i in range(count):
                d=raw[off+i*16:off+(i+1)*16]
                u,v,clut,u1,v1,tp,u2,v2,w,h,u3,v3,dx,dy=struct.unpack('<BBHBBHBBBBBBbb',d)
                parts.append((u,v,clut,u1,v1,tp,u2,v2,w,h,u3,v3,dx,dy))
            x0=min(p[12] for p in parts);y0=min(p[13] for p in parts)
            x1=max(p[12]+p[8] for p in parts);y1=max(p[13]+p[9] for p in parts)
            if x1<=x0 or y1<=y0:empty+=1;continue
            pixels=bytearray(1024)
            try:
                for y in range(32):
                    for x in range(32):
                        sx=x0+x*(x1-x0)//32;sy=y0+y*(y1-y0)//32
                        q=0
                        for u,v,clut,u1,v1,tp,u2,v2,w,h,u3,v3,dx,dy in parts:
                            if not(dx<=sx<dx+w and dy<=sy<dy+h):continue
                            mode=(tp>>7)&3
                            if mode not in (0,1):raise ValueError('unsupported direct-color SPR')
                            tx=(u+(sx-dx if u1>=u else -(sx-dx)))&255
                            ty=(v+(sy-dy if v2>=v else -(sy-dy)))&255
                            per=4 if mode==0 else 2
                            packed=word((tp&15)*64+tx//per,((tp>>4)&1)*256+ty)
                            index=(packed>>((tx%per)*(4 if mode==0 else 8)))&(15 if mode==0 else 255)
                            color=rgb332(word((clut&63)*16+index,clut>>6))
                            if color:q=color
                        pixels[y*32+x]=q
            except ValueError:
                unresolved+=1;continue
            tile=bytes(pixels)
            if tile not in lookup:lookup[tile]=len(tiles);tiles.append(tile)
            records.append((bi,frame,lookup[tile]))
    dataoff=(32+len(records)*12+2047)&~2047
    payload=bytearray(dataoff)
    for bi,(table,frame,tile) in enumerate(records):struct.pack_into('>III',payload,32+bi*12,table,frame,tile)
    payload.extend(b''.join(tiles))
    struct.pack_into('>4s7I',payload,0,b'TSP3',3,len(payload),len(records),len(tiles),dataoff,32,32)
    report=dict(total_frames=total,resolved_frames=len(records),unique_tiles=len(tiles),unresolved_frames=unresolved,
        empty_frames=empty,bytes=len(payload),profile='32x32 RGB332; static GRPX/CLUT only; per-object remaps and WPP not guessed')
    return bytes(payload),report

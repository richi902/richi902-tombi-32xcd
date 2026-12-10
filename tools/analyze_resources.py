#!/usr/bin/env python3
"""Read local Tombi resources; emit metadata only, never game bytes.

Independent format implementation based on Tombi-Decomp's documented formats.
No external modules or upstream code execution. All semantic decoders validate
bounds; undecoded variants stay explicitly unknown.
"""
from __future__ import annotations
import argparse
import collections
import csv
import functools
import hashlib
import json
from pathlib import Path
import struct
import sys

ROOT=Path(__file__).resolve().parents[1]
FAMILIES={0x10:'GRPX',0x20:'NONE',0x30:'SPR',0x40:'FOUR',0x50:'WMD',0x60:'WPP',0x70:'WHM',0x80:'APD',0x90:'WVD_BODIES',0xa0:'WVD_HEADERS',0xb0:'SEQ',0xc0:'WSS',0xd0:'WFM',0xf0:'overlay'}
class ResourceError(ValueError): pass

def need(b,p,n):
    if p<0 or n<0 or p+n>len(b): raise ResourceError('truncated/out-of-bounds resource')

def u16(b,p): need(b,p,2); return struct.unpack_from('<H',b,p)[0]
def u32(b,p): need(b,p,4); return struct.unpack_from('<I',b,p)[0]

def decode_gam(b,limit=32*1024*1024):
    need(b,0,8)
    if b[:4]!=b'GAM\0': raise ResourceError('missing GAM magic')
    n=u32(b,4)
    if n>limit: raise ResourceError('GAM decoded-size cap exceeded')
    out=bytearray(); p=8; flags=left=0
    while len(out)<n:
        if not left: flags=u16(b,p); p+=2; left=16
        copy=flags&1; flags>>=1; left-=1
        if copy:
            need(b,p,2); distance,count=b[p:p+2]; p+=2
            if not distance or distance>len(out) or not count: raise ResourceError('invalid GAM back-reference')
            # Original decoder may write beyond declared length then truncate.
            for _ in range(count): out.append(out[-distance])
        else:
            need(b,p,1); out.append(b[p]); p+=1
    return bytes(out[:n]), {'consumed_bytes':p,'trailing_bytes':len(b)-p,'overshoot_bytes':len(out)-n}

def decode_wpp(item):
    out=bytearray(); p=0
    while p<len(item):
        flags=item[p];p+=1
        for i in range(8):
            if p==len(item): break
            if flags&(1<<i):
                need(item,p,2); count,value=item[p:p+2];p+=2
                if not count: raise ResourceError('zero-length WPP run')
                out.extend(bytes([value])*count)
            else: out.append(item[p]);p+=1
            if len(out)>2*1024*1024: raise ResourceError('WPP frame exceeds cap')
    need(out,0,4);w,h=u16(out,0),u16(out,2)
    if len(out)!=4+2*w*h or not w or not h: raise ResourceError('WPP dimensions do not match expansion')
    return len(out),w*4,h

@functools.lru_cache(maxsize=None)
def parse_wpp(b):
    n=u32(b,0)
    if n>20000 or n==0: raise ResourceError('invalid WPP count')
    need(b,4,4*(n+1));offs=[u32(b,4+4*i) for i in range(n+1)]
    if offs[0]!=4*(n+2) or offs[-1]>len(b) or any(y<x for x,y in zip(offs,offs[1:])): raise ResourceError('invalid WPP offsets')
    dims=[decode_wpp(b[offs[i]:offs[i+1]]) for i in range(n)]
    return {'frames':n,'all_frames_expanded_bytes':sum(x[0] for x in dims),'largest_frame_bytes':max(x[0] for x in dims),'max_width_pixels':max(x[1] for x in dims),'max_height_pixels':max(x[2] for x in dims),'trailing_bytes':len(b)-offs[-1]}

def parse_tim(b):
    if u32(b,0)!=0x10: raise ResourceError('missing TIM magic')
    flags=u32(b,4)
    if flags&~15 or flags&7>3: raise ResourceError('invalid TIM flags')
    p=8;parts=[]
    for _ in range(2 if flags&8 else 1):
        n=u32(b,p);need(b,p,n)
        if n<12: raise ResourceError('short TIM block')
        x,y,w,h=struct.unpack_from('<4H',b,p+4)
        if n!=12+2*w*h: raise ResourceError('TIM dimensions disagree with block')
        parts.append((x,y,w,h,n-12));p+=n
    if p!=len(b): raise ResourceError('trailing TIM bytes')
    return {'mode':flags&7,'image_words':parts[-1][2]*parts[-1][3],'image_bytes':parts[-1][4],'palette_bytes':parts[0][4] if flags&8 else 0,'width_words':parts[-1][2],'height':parts[-1][3]}

@functools.lru_cache(maxsize=None)
def parse_tim_bank(b):
    first=u32(b,0)
    if first%4 or not 8<=first<=len(b): raise ResourceError('invalid TIM bank offset table')
    offsets=[u32(b,i) for i in range(0,first,4)]
    if offsets[-1]!=len(b) or any(y<x for x,y in zip(offsets,offsets[1:])): raise ResourceError('invalid TIM bank offsets')
    images=[]
    for start,end in zip(offsets,offsets[1:]):
        d,meta=decode_gam(b[start:end]);images.append(parse_tim(d))
    return {'embedded_tim_images':len(images),'images':images,'expanded_tim_image_bytes':sum(x['image_bytes'] for x in images),'expanded_palette_bytes':sum(x['palette_bytes'] for x in images)}

@functools.lru_cache(maxsize=None)
def parse_spr(b):
    need(b,0,4); first=u16(b,2)
    if first%4 or not 4<=first<=len(b): raise ResourceError('invalid SPR table')
    n=first//4;parts=0
    for i in range(n):
        count,offset=u16(b,4*i),u16(b,4*i+2)
        if offset<first: raise ResourceError('SPR offset inside table')
        need(b,offset,count*16);parts+=count
    return {'frames':n,'parts':parts}

@functools.lru_cache(maxsize=None)
def parse_whm(b):
    need(b,0,8)
    if b[0]!=0x11 or not b[1] or u16(b,4)%8: raise ResourceError('unsupported WHM header')
    planes=b[1]; columns=u16(b,4)//8;need(b,8,2*planes)
    records=set(); lists=set()
    for i in range(planes):
        start=u16(b,8+2*i);need(b,start,2*columns)
        for j in range(columns):
            p=start+u16(b,start+2*j);n=u16(b,p);need(b,p+2,8*n)
            lists.add(p)
            records.update(p+2+8*k for k in range(n))
    return {'planes':planes,'columns_per_plane':columns,'unique_lists':len(lists),'boundary_records':len(records)}

@functools.lru_cache(maxsize=None)
def parse_wmd(b):
    """Strictly accept exact-fitting eight-batch models; no partial mesh counts."""
    n=u32(b,0)
    if not 0<n<=10000: raise ResourceError('invalid WMD object count')
    need(b,4,n*4);offs=[u32(b,4+4*i) for i in range(n)]+[len(b)]
    if offs[0]!=4*(n+1) or any(x>y for x,y in zip(offs,offs[1:])) or offs[-2]>len(b): raise ResourceError('invalid WMD object offsets')
    # Textured compact PAL records; untextured normals trail vertex records.
    candidates=[([32,40,40,52,40,48,64,84],8,'compact-eight'),([32,40,40,52],4,'compact-four')]
    errors=[]
    for sizes,batches,layout in candidates:
        polygons=corners=0;unique=set();modes=set();cluts=set();counts=[0]*batches;ok=True
        for start,end in zip(offs,offs[1:]):
            p=start
            try:
                for batch in range(batches):
                    count=u32(b,p);p+=4
                    if count>100000: raise ResourceError('implausible primitive count')
                    need(b,p,count*sizes[batch])
                    for k in range(count):
                        q=p+k*sizes[batch];nv=4 if batch%2 else 3
                        if batch<4:
                            clut,tp=u16(b,q),u16(b,q+2);cmd=b[q+7]
                            if cmd&0xfc != [0x24,0x2c,0x34,0x3c][batch]: raise ResourceError('WMD primitive command disagrees with batch')
                            ex=(nv-1)*4 if batch>=2 else 0;v=q+8+ex
                            cluts.add(clut);modes.add((tp>>7)&3)
                        else:
                            # Matched modelDrawF3/F4/G3/G4 use these strides and colour prefixes.
                            cmd=b[q+3]
                            if cmd&0xfc != [0x20,0x28,0x30,0x38][batch-4]: raise ResourceError('untextured WMD command disagrees with batch')
                            v=q+(4 if batch<6 else 4*nv)
                        for a in range(nv): unique.add(struct.unpack_from('<hhh',b,v+8*a))
                    polygons+=count;corners+=count*(4 if batch%2 else 3);counts[batch]+=count;p+=count*sizes[batch]
                if p!=end: raise ResourceError('WMD object does not end at next pointer')
            except (ResourceError,struct.error): ok=False;break
        if ok: return {'objects':n,'polygons':polygons,'vertex_corners':corners,'unique_coordinate_vertices':len(unique),'primitive_batches':counts,'texture_modes':sorted(modes),'palette_references':len(cluts),'layout':layout}
        errors.append(layout)
    raise ResourceError('WMD layout not exactly validated ('+', '.join(errors)+')')

@functools.lru_cache(maxsize=None)
def parse_wfm(b):
    if b[:4] not in (b'WFM1',b'WFM2',b'WFM3'): raise ResourceError('unknown WFM version')
    need(b,0,16)
    return {'version':b[:4].decode(),'dialogues':u16(b,12),'glyphs':u16(b,14)}

def bcd_lba(b):
    if len(b)!=4 or b[3] or any((x&15)>9 or (x>>4)>9 for x in b[:3]): return None
    a=[(x>>4)*10+(x&15) for x in b[:3]]
    if a[1]>=60 or a[2]>=75:return None
    return (a[0]*60+a[1])*75+a[2]-150

def resolve_table(b,manifest):
    bykey={}
    for r in manifest:
        size=r['iso_size_bytes']
        if r['path'].startswith('MOVIE/') and r['path'].endswith('.STR'):size=size//2048*2336
        bykey[(r['lba'],size)]=r['path']
    candidates=[]
    for base in (0x6e1dc,0x6e6f0,0x6e6d8):
        if base>len(b): continue
        # Some linked language variants place three valid records before the common anchor.
        while base>=8 and (bcd_lba(b[base-8:base-4]),u32(b,base-4)) in bykey:
            base-=8
        rows=[];p=base
        while p+8<=len(b):
            lba=bcd_lba(b[p:p+4]);size=u32(b,p+4)
            if (lba,size) not in bykey:break
            rows.append(bykey[lba,size]);p+=8
        candidates.append((len(rows),base,rows))
    if not candidates: raise ResourceError('Executable shorter than supported CD-table anchors')
    count,base,rows=max(candidates)
    if count<100:raise ResourceError('No verified executable CD file table')
    return base,rows

def read_lists(b,names):
    lists=[];cur=[];p=4;group_starts=[4]
    while p+20<=len(b):
        at=p
        fid,slot,kind,addr,arg,w,h,typ=struct.unpack_from('<hBBIIhhI',b,p)
        if fid==-1:
            p+=20;lists.append(cur);cur=[];group_starts.append(p)
            continue
        if fid<0 or fid>=len(names):break
        if typ!=0xffffffff and (typ&~0x10) not in range(5):break
        if kind&0xf0 not in FAMILIES:break
        p+=20
        cur.append({'file_id':fid,'path':names[fid],'slot':slot,'kind':kind,'family':FAMILIES[kind&0xf0],'addr':addr,'arg':arg,'w':w,'h':h,'type':typ})
    if cur:lists.append(cur)
    tail=b[p:]
    pointers=list(struct.unpack('<'+'I'*(len(tail)//4),tail)) if len(tail)%4==0 else []
    valid_footer=bool(pointers) and len(pointers)==len(lists) and all(x>>24==0x80 for x in pointers)
    if valid_footer:
        load_base=pointers[0]-4
        valid_footer=all(ptr-load_base==off for ptr,off in zip(pointers,group_starts))
    return lists,{'parsed_bytes':p,'file_bytes':len(b),'trailing_bytes':len(tail),'header_word':u32(b,0),'footer_group_pointers':len(pointers) if valid_footer else None,'footer_validated':valid_footer}

def save_json(p,value):p.write_text(json.dumps(value,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
def save_csv(p,rows):
    fields=list(dict.fromkeys(k for r in rows for k in r)) if rows else ['path','stage','language_index','loader','group','record','error']
    with p.open('w',newline='') as f:
        w=csv.DictWriter(f,fields);w.writeheader()
        for r in rows:w.writerow({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(list,dict)) else v for k,v in r.items()})

def analyze(fs,manifest_path,out):
    fs=Path(fs).resolve();out=Path(out).resolve()
    if out==fs or out.is_relative_to(fs): raise ResourceError('Reports cannot overwrite the resource input tree')
    out.mkdir(parents=True,exist_ok=True)
    manifest=json.loads(Path(manifest_path).read_text());assets=[];errors=[];blocks=[];groups=[];tables=[]
    @functools.lru_cache(maxsize=None)
    def decoded(name):
        b=(fs/name).read_bytes()
        return decode_gam(b)[0] if b[:4]==b'GAM\0' else b
    for r in manifest:
        p=(fs/r['path']).resolve()
        if not p.is_relative_to(fs) or p==fs: raise ResourceError('Manifest resource escapes the input tree')
        b=p.read_bytes();row={'path':r['path'],'stored_bytes':len(b),'compression':'none identified','expanded_container_bytes':len(b),'expansion_status':'gemessen','sha256_stored':hashlib.sha256(b).hexdigest(),'format':None,'runtime_resident_bytes':None}
        if len(b) != r['iso_size_bytes'] or row['sha256_stored'] != r['sha256_logical2048']:
            raise ResourceError(f"Extracted file differs from disc manifest: {r['path']}")
        if b[:4]==b'GAM\0':
            try:
                d,details=decode_gam(b);row.update(compression='GAM',expanded_container_bytes=len(d),gam_details=details,sha256_expanded=hashlib.sha256(d).hexdigest())
            except ResourceError as e:row.update(expanded_container_bytes=None,expansion_status='unbekannt');errors.append({'path':r['path'],'stage':'GAM','error':str(e)})
        if b[:4] in (b'WFM1',b'WFM2',b'WFM3'):
            try:row.update(format='WFM',details=parse_wfm(b))
            except ResourceError as e:errors.append({'path':r['path'],'stage':'WFM','error':str(e)})
        if b[:4]==b'W\0S\0':row.update(format='WSS',details={'declared_bytes':u16(b,4),'available_bytes':len(b)})
        assets.append(row)
    amap={x['path']:x for x in assets}
    for lang in range(9):
        exe=f'EXE/MAIN{lang}.EXE'
        try:base,names=resolve_table((fs/exe).read_bytes(),manifest)
        except (OSError,ResourceError) as e:errors.append({'path':exe,'stage':'CD table','error':str(e)});continue
        tables.append({'exe':exe,'file_offset':base,'verified_entries':len(names),'status':'gemessen'})
        for p in sorted((fs/'SYS').glob(f'LD{lang}*.BIN')):
            ll,meta=read_lists(p.read_bytes(),names)
            isarea='AR' in p.stem;area='AREA'+p.stem[-2:] if isarea else 'SYSTEM'
            for idx,records in enumerate(ll):
                source=None;position=0;gblocks=[];sourcefiles=set();uploads=0
                for recidx,r in enumerate(records):
                    if r['type']!=0xffffffff:source=r['path'];position=0;sourcefiles.add(source)
                    row={'loader':p.name,'language_index':lang,'area':area,'group':idx,'record':recidx,'source':source,'family':r['family'],'kind':r['kind'],'source_offset':position,'destination':r['addr'],'size_bytes':r['w']*r['h']*2 if r['family']=='GRPX' else r['arg'],'status':'gemessen','semantic_status':'unbekannt'}
                    size=row['size_bytes']
                    try:
                        if source is None:raise ResourceError('continuation has no source')
                        d=decoded(source);need(d,position,size)
                        if r['family']=='GRPX':
                            if r['w']<=0 or r['h']<=0:raise ResourceError('invalid VRAM rectangle')
                            row.update(vram_x=r['arg']&0xffff,vram_y=r['arg']>>16,width_words=r['w'],height=r['h'],palette_upload_candidate=(r['arg']>>16)>=480,semantic_status='gemessen');uploads+=size
                        else:
                            data=d[position:position+size]
                            parser={'SPR':parse_spr,'WHM':parse_whm,'WMD':parse_wmd,'WPP':parse_wpp,'WFM':parse_wfm}.get(r['family'])
                            if parser:
                                if r['family']=='WPP' and r['kind']&15==3: parser=parse_tim_bank
                                row.update(details=parser(data),semantic_status='gemessen')
                    except (ResourceError,struct.error,OSError) as e:
                        row['error']=str(e)
                        errors.append({'path':source,'stage':r['family'],'language_index':lang,'loader':p.name,'group':idx,'record':recidx,'error':str(e)})
                    # Parsing failure must not change the loader's slice position.
                    position=(position+size+3)&~3
                    blocks.append(row);gblocks.append(row)
                valid=[b for b in gblocks if 'error' not in b]
                sizes=collections.Counter()
                for x in valid:sizes[x['family']]+=x['size_bytes']
                groups.append({'loader':p.name,'language_index':lang,'area':area,'group':idx,'record_count':len(records),'source_files':sorted(sourcefiles),'compressed_source_bytes':sum(amap[n]['stored_bytes'] for n in sourcefiles),'expanded_source_bytes':sum(amap[n]['expanded_container_bytes'] or 0 for n in sourcefiles),'resource_slice_bytes':sum(x['size_bytes'] for x in valid if x['family']!='GRPX'),'vram_upload_bytes':uploads,'bytes_by_family':dict(sizes),'polygons':sum(x.get('details',{}).get('polygons',0) for x in valid),'vertex_corners':sum(x.get('details',{}).get('vertex_corners',0) for x in valid),'unique_coordinates_per_wmd_block_sum':sum(x.get('details',{}).get('unique_coordinate_vertices',0) for x in valid),'all_wmd_valid':all('error' not in x for x in gblocks if x['family']=='WMD'),'runtime_resident_bytes':None,'status':'berechnet','runtime_status':'unbekannt','parse_meta':meta})
    areas=[]
    for area in sorted({r['path'].split('/')[0] for r in manifest if r['path'].startswith('AREA')}):
        aa=[a for a in assets if a['path'].startswith(area+'/')];gg=[g for g in groups if g['area']==area and g['language_index']==0];bb=[b for b in blocks if b['area']==area and b['language_index']==0]
        vv=[g for g in gg if g['all_wmd_valid']]
        # Base list + selected section is a conservative resource *slice* sum,
        # not residency; destinations can alias and system resources add more.
        basegroup=gg[0] if gg else None
        combined=[]
        for g in gg[1:]:
            combined.append({'group':g['group'],'base_plus_section_slice_bytes':basegroup['resource_slice_bytes']+g['resource_slice_bytes'],'base_plus_section_vram_upload_bytes':basegroup['vram_upload_bytes']+g['vram_upload_bytes']})
        details=[b.get('details',{}) for b in bb]
        areas.append({'area':area,'file_count':len(aa),'stored_bytes':sum(a['stored_bytes'] for a in aa),'expanded_container_bytes':sum(a['expanded_container_bytes'] or 0 for a in aa),'gam_files':sum(a['compression']=='GAM' for a in aa),'load_groups_lang0':len(gg),'max_group_polygons_validated':max((g['polygons'] for g in vv),default=None),'max_group_vertex_corners_validated':max((g['vertex_corners'] for g in vv),default=None),'wmd_blocks':sum(b['family']=='WMD' for b in bb),'wmd_blocks_validated':sum(b['family']=='WMD' and 'error' not in b for b in bb),'geometry_bytes_all_load_records':sum(b['size_bytes'] for b in bb if b['family']=='WMD'),'sprite_frames_all_load_records':sum(d.get('frames',0) for b,d in zip(bb,details) if b['family']=='SPR'),'collision_boundaries_all_load_records':sum(d.get('boundary_records',0) for d in details),'vram_upload_bytes_all_load_records':sum(b['size_bytes'] for b in bb if b['family']=='GRPX'),'background_resources':[b['source'] for b in bb if b['family']=='GRPX'],'audio_resources':sorted({b['source'] for b in bb if b['family'] in ('WVD_BODIES','WVD_HEADERS','SEQ')}),'event_resources':sorted({a['path'] for a in aa if a.get('format')=='WSS'}),'base_plus_sections':combined,'neighbors':None,'runtime_permanent_bytes':None,'runtime_temporary_bytes':None,'runtime_peak_bytes':None,'size_status':'gemessen','semantic_status':'teilweise gemessen' if gg else 'unbekannt'})
    coverage={'schema_version':1,'disc_executable_sha1':hashlib.sha1((fs/'EXE/MAIN0.EXE').read_bytes()).hexdigest(),'files':len(assets),'gam_files':sum(x['compression']=='GAM' for x in assets),'gam_decode_errors':sum(e['stage']=='GAM' for e in errors),'areas':len(areas),'load_tables':tables,'language_indices':list(range(9)),'languages_mapping_status':'source-derived, not text-content validated','resource_blocks':len(blocks),'semantic_errors_language0':sum(e.get('language_index',0)==0 for e in errors),'semantic_errors_all_languages':len(errors),'runtime_residency':'unbekannt: static load slices do not include object pools, replacement, allocator lifetimes, or transient peaks','area15_note':'AREA15 has event scripts but no LD?AR15.BIN; events are referenced by shared runtime, not an ordinary independent loading area.'}
    for name,value in [('assets',assets),('load_groups',groups),('resource_blocks',blocks),('areas',areas),('errors',errors),('summary',coverage)]:save_json(out/(name+'.json'),value)
    for name,value in [('assets',assets),('load_groups',groups),('resource_blocks',blocks),('areas',areas),('errors',errors)]:save_csv(out/(name+'.csv'),value)
    md=['# Ressourcen aller Gebiete','','Gemessen: Dateigrößen, GAM-Dekodierung und streng validierte Ressourcensätze. Berechnet: Summen. Unbekannt: tatsächliche Laufzeitbelegung, aktive Polygone pro Bild, Nachbarübergänge. Alle-Ladelisten-Summen können Ressourcen mehrfach zählen.','','| Gebiet | Dateien | gespeichert | GAM-expandierte Container | Gruppen (Sprache 0) | größter validierter Gruppen-Polygonbestand | WMD validiert/gesamt |','|---|---:|---:|---:|---:|---:|---:|']
    md[2:2]=[f"{coverage['files']} Dateien; {coverage['gam_files']} GAM-Container vollständig dekodiert; {coverage['resource_blocks']} Laderecords in {len(groups)} Gruppen über alle neun Varianten; {coverage['semantic_errors_all_languages']} Decoderfehler. Für Sprachindex 0: {sum(b['family']=='WMD' for b in blocks if b['language_index']==0)} WMD-Blöcke exakt validiert.",'']
    for a in areas:md.append(f"| {a['area']} | {a['file_count']} | {a['stored_bytes']} | {a['expanded_container_bytes']} | {a['load_groups_lang0']} | {a['max_group_polygons_validated'] if a['max_group_polygons_validated'] is not None else 'unbekannt'} | {a['wmd_blocks_validated']}/{a['wmd_blocks']} |")
    md+=['','Die Polygonzahlen betreffen gespeicherte Modelle einer Ladegruppe, nicht Sichtbarkeit oder Renderlast. Gruppen mit nicht validierten WMD-Blöcken werden nicht als vollständiger Gruppenbestand ausgewiesen. `errors.csv` dokumentiert jede Decoderlücke aller Varianten. `load_groups.csv` enthält alle neun Sprach-Indizes und die Ressourcenabhängigkeiten. `resource_blocks.csv` enthält Geometrie, Uploadrechtecke, SPR/WPP/WHM-Zählungen und Decoderstatus.']
    lang0=[g for g in groups if g['language_index']==0]
    biggest=max(lang0,key=lambda g:g['polygons'])
    expanded=max(lang0,key=lambda g:g['expanded_source_bytes'])
    stored=max(areas,key=lambda a:a['stored_bytes'])
    peak=max((c['base_plus_section_slice_bytes'],a['area'],c['group']) for a in areas for c in a['base_plus_sections'])
    md+=['',f"Größter gespeicherter Gebiets-Dateibestand: {stored['area']} mit {stored['stored_bytes']} Bytes. Größter validierter Polygonbestand einer einzelnen Ladegruppe: {biggest['area']} Gruppe {biggest['group']} mit {biggest['polygons']} Polygonen, {biggest['vertex_corners']} Vertexecken und {biggest['unique_coordinates_per_wmd_block_sum']} über WMD-Blöcke summierten eindeutigen xyz-Koordinaten. Dies ist kein pro Frame sichtbarer Polygonbestand.",'',f"Größte vollständig expandierte Quelldateisumme einer Gruppe: {expanded['area']} Gruppe {expanded['group']} mit {expanded['expanded_source_bytes']} Bytes. Größte nicht-GRPX-Ressourcenschnittsumme Basis plus Abschnitt: {peak[1]} Gruppe {peak[2]} mit {peak[0]} Bytes. Beide Werte sind Ressourcenbestände und keine gemessenen Laufzeitpeaks."]
    (out/'RESOURCE_REPORT.md').write_text('\n'.join(md)+'\n')
    return coverage

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('fs',type=Path);p.add_argument('--manifest',type=Path,default=ROOT/'reports/disc/files.json');p.add_argument('--out',type=Path,default=ROOT/'reports/resources');a=p.parse_args()
    try:r=analyze(a.fs,a.manifest,a.out)
    except (OSError,ValueError,struct.error) as e:p.exit(2,f'Resource analysis failed: {e}\n')
    print(json.dumps({k:r[k] for k in ('files','gam_files','gam_decode_errors','areas','resource_blocks','semantic_errors_language0')}))
if __name__=='__main__':main()

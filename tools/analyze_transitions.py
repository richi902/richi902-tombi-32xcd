#!/usr/bin/env python3
"""Inventory Rev-0 camera/exit destinations without executing MIPS code.

Counts describe tables, not proven reachable exits. Special event/door handlers
can add routes. Table boundary inference is explicit and conservative.
"""
import argparse
import collections
import hashlib
import json
from pathlib import Path
import struct
from analyze_disc import write_json, write_csv, FormatError

MAIN_SHA1='118459cef9b3747f57b13a498c475ffb8ab512ec'
TABLE=0x80079534
OVL_BASE=0x800e7b28

def parse_entries(data):
    if len(data)%8:raise FormatError('Transition table not aligned to 8 bytes')
    result=[]
    for i in range(0,len(data),8):
        x,y,kind,area,section,spawn=struct.unpack_from('<hh4B',data,i)
        if kind>3 or area>=20:raise FormatError('Unvalidated transition field range')
        result.append({'entry':i//8,'x':x,'y':y,'type':kind,'destination_area':f'AREA{area:02}','destination_section':section,'destination_spawn':spawn})
    return result

def analyze(fs,resources,out):
    fs,resources,out=Path(fs),Path(resources),Path(out);out.mkdir(parents=True,exist_ok=True)
    exe=(fs/'EXE/MAIN0.EXE').read_bytes()
    if hashlib.sha1(exe).hexdigest()!=MAIN_SHA1:raise FormatError('Only exact verified PAL Rev-0 MAIN0 supported')
    main_base=struct.unpack_from('<I',exe,0x18)[0]
    if exe[:8]!=b'PS-X EXE' or main_base!=0x80010000:raise FormatError('Unrecognized executable load layout')
    # The local handler at 0x8002A484 loads TABLE[GAME.selectedArea].
    for addr,word in ((0x8002a5fc,0x3c018008),(0x8002a600,0x00220821),(0x8002a604,0x8c229534)):
        if struct.unpack_from('<I',exe,addr-main_base+2048)[0]!=word:raise FormatError('Camera handler/table binding mismatch')
    areas=json.loads((resources/'areas.json').read_text())
    blocks=json.loads((resources/'resource_blocks.json').read_text())
    entries=[];coverage=[];neighbors=[]
    for a in areas:
        name=a['area'];number=int(name[-2:]);count=max(0,a['load_groups_lang0']-1)
        ovl=next((x['source'] for x in blocks if x['language_index']==0 and x['area']==name and x['family']=='overlay'),None)
        overlay=(fs/ovl).read_bytes() if ovl else b''
        def read(addr,length):
            if main_base<=addr<main_base+len(exe)-2048:
                start=addr-main_base+2048;b=exe[start:start+length]
            else:
                start=addr-OVL_BASE
                if start<0:raise FormatError('Address not in MAIN0 or selected overlay')
                b=overlay[start:start+length]
            if len(b)!=length:raise FormatError('Table address outside available image')
            return b
        pointer=struct.unpack_from('<I',exe,TABLE-main_base+2048+number*4)[0]
        if not count:
            coverage.append({'area':name,'sections':0,'validated_sections':0,'status':'unbekannt','reason':'No standalone area loader; event-resource area'})
            neighbors.append({'area':name,'destination_candidates':[],'status':'unbekannt','complete':False})
            continue
        starts=list(struct.unpack('<'+'I'*count,read(pointer,count*4)))
        valid=[]
        for start in starts:
            try:
                if start<pointer and len(read(start,8))==8:valid.append(start)
            except FormatError:pass
        boundaries=sorted(set(valid+[pointer]))
        aa=[]
        for section,start in enumerate(starts):
            if start not in valid:
                coverage.append({'area':name,'section':section,'status':'unbekannt','reason':'No bounded camera destination table; separate handler required'})
                continue
            end=min(x for x in boundaries if x>start)
            if end-start>1024:raise FormatError('Implausibly large camera table')
            rr=parse_entries(read(start,end-start))
            for row in rr:
                target=next(a for a in areas if a['area']==row['destination_area'])
                row['destination_in_static_loader_range'] = row['destination_section'] < target['load_groups_lang0']-1 if target['load_groups_lang0'] else None
                e={'area':name,'section':section,'source_image':ovl if start>=OVL_BASE else 'EXE/MAIN0.EXE','address':hex(start+row['entry']*8),**row,'fields_status':'gemessen','bounds_status':'berechnet','reachability':'unbekannt'}
                aa.append(e);entries.append(e)
            coverage.append({'area':name,'section':section,'entries':len(rr),'status':'gemessen','boundary_method':'next distinct section start or start of containing pointer table'})
        nn=sorted({x['destination_area'] for x in aa if x['destination_area']!=name})
        neighbors.append({'area':name,'destination_candidates':nn,'status':'berechnet','complete':False})
    write_json(out/'entries.json',entries);write_json(out/'coverage.json',coverage);write_json(out/'neighbors.json',neighbors)
    write_csv(out/'entries.csv',entries,list(entries[0]))
    write_csv(out/'neighbors.csv',[{**r,'destination_candidates':';'.join(r['destination_candidates'])} for r in neighbors],['area','destination_candidates','status','complete'])
    summary={'entries':len(entries),'areas':len(neighbors),'entry_type_counts':dict(collections.Counter(x['type'] for x in entries)),'coverage_gaps':[x for x in coverage if x['status']=='unbekannt'],'out_of_static_loader_range':[x for x in entries if x['destination_in_static_loader_range'] is False],'source':'https://github.com/afsenovilla/Tombi-Decomp/blob/354570dd193441a81a77d1f9b83fe32743942b02/port/tools/exits.py','handler_source':'https://github.com/afsenovilla/Tombi-Decomp/blob/354570dd193441a81a77d1f9b83fe32743942b02/src/cameraEventScrollHandler.c','limitations':['Exact Rev0 MAIN0 hash and handler words bound table address 0x80079534; no Rev1 address reuse.', 'Table bounds inferred from adjacent distinct starts/pointer-array boundary; no sentinel or dynamic trace.', 'All destinations are candidates, not a proof of reachable area adjacency or event conditions.', 'AREA13 section1 has no bounded table; AREA15 has no standalone loader.', 'Topdown doors, scripted travel and special overlay handlers are not fully enumerated.']}
    write_json(out/'summary.json',summary)
    md=['# Übergangstabellen (Teilabdeckung)','','Gemessen sind Felder der Rev.-0-Kamera-/Ausgangstabellen; deren Grenzen und Nachbarkandidaten sind berechnet. Erreichbarkeit, Eventbedingungen und Vollständigkeit sind unbekannt. Kein vollständiger Weltgraph.','','| Gebiet | gebietsfremde Zielkandidaten | Vollständigkeit |','|---|---|---|']
    md += [f"| {r['area']} | {', '.join(r['destination_candidates']) or 'keine in erfassten Tabellen'} | unbekannt |" for r in neighbors]
    (out/'TRANSITION_REPORT.md').write_text('\n'.join(md)+'\n')
    return summary

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('fs',type=Path);p.add_argument('--resources',type=Path,default=Path('reports/resources'));p.add_argument('--out',type=Path,default=Path('reports/transitions'));a=p.parse_args()
    try:r=analyze(a.fs,a.resources,a.out)
    except (FormatError,OSError,ValueError,struct.error) as e:p.exit(2,f'Transition analysis failed: {e}\n')
    print(f"{r['entries']} bounded destination records; world graph incomplete")
if __name__=='__main__':main()

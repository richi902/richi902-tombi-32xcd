#!/usr/bin/env python3
"""Summarize measured static sections; these sums are not runtime working sets."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from statistics import mean, median


def summarize(group_rows, area_rows):
    sections=[r for r in group_rows if int(r['language_index'])==0 and
              r['area'].startswith('AREA') and int(r['group'])>0]
    if not sections:
        raise ValueError('no language-0 area sections')
    if any(str(r['all_wmd_valid']).lower()!='true' for r in sections):
        raise ValueError('incomplete WMD validation; no full geometry distribution')
    metrics=[(k,lambda r,k=k:int(r[k])) for k in
             ('compressed_source_bytes','expanded_source_bytes','resource_slice_bytes',
              'vram_upload_bytes','polygons','vertex_corners','unique_coordinates_per_wmd_block_sum')]
    metrics.append(('geometry_bytes',lambda r:json.loads(r['bytes_by_family']).get('WMD',0)))
    result=[]
    for key,getter in metrics:
        values=[getter(r) for r in sections]
        maximum=max(values)
        extrema=[{'area':r['area'],'group':int(r['group'])} for r in sections if getter(r)==maximum]
        result.append(dict(population='section_only_language0',metric=key,n=len(values),
                           mean=mean(values),median=median(values),maximum=maximum,
                           maximum_sections=extrema,evidence='berechnet aus gemessenen Ladegruppen'))
    combined=[]
    for area in area_rows:
        for entry in json.loads(area['base_plus_sections']):
            combined.append(dict(area=area['area'],**entry))
    for key in ('base_plus_section_slice_bytes','base_plus_section_vram_upload_bytes'):
        values=[r[key] for r in combined]
        maximum=max(values)
        extrema=[{'area':r['area'],'group':r['group']} for r in combined if r[key]==maximum]
        result.append(dict(population='base_plus_section_language0',metric=key,n=len(values),
                           mean=mean(values),median=median(values),maximum=maximum,
                           maximum_sections=extrema,evidence='berechnet aus gemessenen Ladegruppen'))
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--resources',type=Path,default=Path('reports/resources'))
    parser.add_argument('--output',type=Path,default=Path('reports/resource_pressure'))
    args=parser.parse_args()
    sources=[args.resources/'load_groups.csv',args.resources/'areas.csv']
    data=[]
    identities=[]
    for path in sources:
        identities.append(dict(path=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
        with path.open(newline='') as stream:data.append(list(csv.DictReader(stream)))
    rows=summarize(*data)
    obj=dict(schema_version=1,scope='19 independent loading areas, 134 sections expected for this disc; language index 0 only; SYSTEM and group0 excluded from section-only statistics',
             status='static_resource_pressure_not_runtime',sources=identities,metrics=rows,
             limitations=['All section rows weighted equally, not by player time or frames.',
                          'Resource slices may repeat referenced data; no liveness or simultaneous peak is inferred.',
                          'Vertex corners differ from unique coordinate triples per WMD block; sums across blocks are not global deduplication.',
                          'Base-plus-section is additive source evidence, not proof all buffers remain live.'])
    args.output.with_suffix('.json').write_text(json.dumps(obj,indent=2)+'\n')
    with args.output.with_suffix('.csv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]));writer.writeheader()
        for row in rows:
            row=dict(row);row['maximum_sections']=json.dumps(row['maximum_sections'],sort_keys=True);writer.writerow(row)
    print(f'{len(rows)} metrics; {rows[0]["n"]} language-0 sections; runtime remains unknown.')

if __name__=='__main__':
    main()

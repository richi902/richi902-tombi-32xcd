#!/usr/bin/env python3
"""Plot HLE-observed CAMERA_SCROLL coordinates without asserting world-camera mapping.

CAMERA_SCROLL.pos is signed 16.16 at byte 0x08 (words 2..4). It is
not the VIEW_CAMERA eye: initSectionCamera swaps targetX/targetZ for FLAG&1,
and computeCameraMatrix introduces offsets before building a separate matrix.
Consequently these samples are NEVER projected onto WMD world geometry.
The historical trace key "frame" increments once per DrawOTag table submission;
it does not identify a real video frame or establish a sampling rate.
"""
from __future__ import annotations
import argparse
import collections
import copy
import hashlib
import html
import json
from pathlib import Path
import re
import subprocess

import geometry_viewer

ROOT=Path(__file__).resolve().parents[1]
PIN='354570dd193441a81a77d1f9b83fe32743942b02'
SOURCE_FILES=('include/tomba/camera.h','src/initSectionCamera.c','src/computeCameraMatrix.c')


def signed_fixed(word):
    if type(word) is not int or not -(1<<31)<=word<(1<<32):
        raise ValueError('camera word must be signed32 or unsigned32 integer')
    return (word-(1<<32) if word >= (1<<31) else word)/65536


def scroll_position(row):
    words=row.get('camera_scroll_raw_words')
    if not isinstance(words,list) or len(words)!=8:
        raise ValueError('expected eight CAMERA_SCROLL words')
    return [signed_fixed(x) for x in words[2:5]]


def category(trace_class):
    if trace_class in ('normal_gameplay_input','normal_new_game_input','normal_input_only'):
        return 'normal_input_hle_observed'
    if trace_class=='artificial_debug_select':
        return 'artificial_debug_select_hle_observed'
    return 'unsupported_trace_class'


def read_segments(path):
    segments=[];current=None;skipped=collections.Counter();table_rows=0
    with Path(path).open() as source:
        for number,line in enumerate(source,1):
            try:row=json.loads(line)
            except json.JSONDecodeError as error:
                raise ValueError(f'invalid/incomplete trace JSONL line {number}') from error
            if row.get('event')!='frame':continue
            table_rows+=1
            cls=row.get('trace_class','unknown')
            cat=category(cls)
            if cat=='unsupported_trace_class' or row.get('gameplay_running') is not True:
                skipped[cat if cat=='unsupported_trace_class' else 'gameplay_running_not_confirmed']+=1
                current=None
                continue
            area,section,table_counter=row.get('area'),row.get('section'),row.get('frame')
            if any(type(x) is not int or x<0 for x in (area,section,table_counter)):
                raise ValueError(f'invalid area/section/source table counter on line {number}')
            position=scroll_position(row)
            key=(cls,str(row.get('scenario','unknown')),area,section)
            # Never join across gameplay/loader boundaries, snapshot rewinds,
            # changing areas, scenarios or trace provenance classes.
            if current is None or current['key']!=key or table_counter<=current['samples'][-1]['table_counter']:
                current={'key':key,'trace_class':cls,'category':cat,'scenario':key[1],
                         'area':area,'section':section,'load_group':section+1,'samples':[]}
                segments.append(current)
            current['samples'].append({'table_counter':table_counter,'position':position,'gameplay_running':True})
    return segments,{'draw_table_rows':table_rows,'excluded_tables':dict(skipped),'source_counter_key':'frame','counter_unit':'one_DrawOTag_table_submission_not_video_frame'}


PLOT=r'''<!doctype html><meta charset="utf-8"><title>HLE camera scroll trace</title>
<style>body{margin:24px;background:#111827;color:#e5e7eb;font:16px system-ui}h1{font-size:22px}canvas{width:100%;height:420px;background:#172033}label{margin-right:20px}a{color:#8cd3ff}.warning{padding:14px;background:#493c23}#readout{white-space:pre-wrap}iframe{width:100%;height:850px;border:1px solid #536078}</style>
<h1 id="title"></h1><p id="status"></p><p class="warning">Observed CAMERA_SCROLL.pos values, signed 16.16 converted to source coordinate units. These are scroll-control coordinates, not a proven world-space camera eye. Axis/offset interpretation is incomplete. No world overlay, frustum reconstruction or cell membership is inferred.</p>
<label>Observed sample <input id="sample" type="range" min="0" value="0"></label><span id="readout"></span><canvas id="plot"></canvas><p>Horizontal: ordered observed samples (source DrawOTag table counter shown at the cursor). Vertical: source coordinate units. Blue: scroll.pos.x; green: scroll.pos.y; purple: scroll.pos.z. A continuous segment never crosses scenario, loaded-area, gameplay-state or snapshot-table-counter rewind boundaries.</p>
<p><a href="geometry.html">Open independent geometry diagnostic</a>. Its cell selector is synthetic and is not synchronized to the observed scroll coordinates.</p><iframe title="Independent static geometry diagnostic" src="geometry.html"></iframe><script>
const D=__DATA__,samples=D.observed_scroll_path,$=x=>document.getElementById(x),c=$('plot'),ctx=c.getContext('2d');
$('title').textContent=`HLE camera scroll: ${D.area}/${D.group} — ${D.trace_scenario}`;
$('status').textContent=`Trace class: ${D.trace_class}; category: ${D.trace_category}; gameplay_running confirmed; ${samples.length} observed samples. ${D.path_kind}`;
$('sample').max=Math.max(0,samples.length-1);
function draw(){c.width=Math.max(800,c.clientWidth*devicePixelRatio);c.height=420*devicePixelRatio;ctx.clearRect(0,0,c.width,c.height);let w=c.width,h=c.height,lo=Infinity,hi=-Infinity;for(let s of samples)for(let v of s.position){lo=Math.min(lo,v);hi=Math.max(hi,v)}if(!samples.length)return;let span=Math.max(1,hi-lo),Y=v=>h-45-(v-lo)/span*(h-90),X=i=>70+i/Math.max(1,samples.length-1)*(w-100);ctx.font='14px system-ui';ctx.fillStyle='#eee';ctx.fillText('Source units',8,20);ctx.fillText(hi.toFixed(2),8,45);ctx.fillText(lo.toFixed(2),8,h-42);ctx.fillText('Observed sample index',w/2-70,h-8);ctx.strokeStyle='#536078';ctx.strokeRect(70,45,w-100,h-90);
for(let axis=0;axis<3;axis++){ctx.beginPath();samples.forEach((s,i)=>i?ctx.lineTo(X(i),Y(s.position[axis])):ctx.moveTo(X(i),Y(s.position[axis])));ctx.strokeStyle=['#56a5ff','#3cdca5','#d794ff'][axis];ctx.stroke()}
let i=+$('sample').value,s=samples[i];ctx.strokeStyle='#fff';ctx.beginPath();ctx.moveTo(X(i),45);ctx.lineTo(X(i),h-45);ctx.stroke();$('readout').textContent=`sample ${i}: source table counter ${s.table_counter}; scroll (${s.position.map(x=>x.toFixed(4)).join(', ')})`;
}
$('sample').oninput=draw;window.onresize=draw;draw();
</script>'''


def slug(text):
    return re.sub(r'[^a-zA-Z0-9_-]+','_',str(text))[:100] or 'unknown'


def make_payload(geometry,segment):
    data=copy.deepcopy(geometry)
    # Remove synthetic path so it cannot be mistaken for observed world motion.
    data['camera_path']=[]
    data.update(path_kind='hle_observed_scroll_only_no_world_mapping',
                observed_scroll_path=segment['samples'],trace_class=segment['trace_class'],
                trace_category=segment['category'],trace_scenario=segment['scenario'],
                coordinate_interpretation='CAMERA_SCROLL.pos signed16.16 words[2:5]; scroll control coordinates only',
                world_camera_mapping='unknown_not_applied',cell_membership='not_evaluated_incompatible_coordinate_spaces')
    return data


def export(trace,geometry_root,output,reference=None):
    trace,geometry_root,output=Path(trace).resolve(),Path(geometry_root).resolve(),Path(output).resolve()
    if output==ROOT or output.is_relative_to(ROOT):
        raise ValueError('runtime camera payloads must remain outside repository')
    if output.exists():
        raise ValueError('use a fresh runtime viewer output directory')
    if reference:
        commit=subprocess.check_output(['git','-C',str(reference),'rev-parse','HEAD'],text=True).strip()
        if commit!=PIN:
            raise ValueError('reference differs from pinned camera interpretation source')
    segments,coverage=read_segments(trace)
    rows=[];missing=[]
    for number,segment in enumerate(segments):
        source=geometry_root/f"AREA{segment['area']:02d}_{segment['load_group']}"/'viewer.json'
        source_available=source.exists()
        if not source_available:
            missing.append({'area':segment['area'],'group':segment['load_group'],
                            'trace_class':segment['trace_class'],'scenario':segment['scenario'],
                            'samples':len(segment['samples']),'reason':'no_selected_geometry_viewer_payload'})
        geometry=geometry_viewer.validate(json.loads(source.read_text())) if source_available else {
            'schema_version':1,'area':f"AREA{segment['area']:02d}",'group':segment['load_group'],
            'polygons':[],'converted_polygons':[],'cells':[],
            'geometry_scope':'unavailable_static_geometry_payload'}
        data=make_payload(geometry,segment)
        folder=output/f"{number:03d}_{slug(segment['trace_class'])}_AREA{segment['area']:02d}_{segment['load_group']}"
        folder.mkdir(parents=True)
        (folder/'viewer.json').write_text(json.dumps(data,separators=(',',':'))+'\n')
        if source_available:
            geometry_viewer.write_html(data,folder/'geometry.html')
        else:
            (folder/'geometry.html').write_text('<!doctype html><meta charset="utf-8"><style>body{background:#111827;color:#eee;font:18px system-ui;padding:30px}</style><h1>No selected static geometry payload for this group</h1><p>The observed CAMERA_SCROLL trace above is available. World-geometry comparison and cell membership are not evaluated for this segment.</p>')
        encoded=json.dumps({k:data[k] for k in ('area','group','observed_scroll_path','trace_class','trace_category','trace_scenario','path_kind')},separators=(',',':')).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
        (folder/'index.html').write_text(PLOT.replace('__DATA__',encoded))
        rows.append({'area':segment['area'],'group':segment['load_group'],'section':segment['section'],
                     'trace_class':segment['trace_class'],'category':segment['category'],'scenario':segment['scenario'],
                     'samples':len(segment['samples']),'first_table_counter':segment['samples'][0]['table_counter'],
                     'last_table_counter':segment['samples'][-1]['table_counter'],
                     'source_geometry_sha256':geometry_viewer.digest(source) if source_available else None,
                     'outside_cells_count':None,'cell_membership_status':'not_evaluated_scroll_is_not_world_camera',
                     'world_overlay_applied':False,
                     'artifacts':[{'path':str(folder/name),'sha256':geometry_viewer.digest(folder/name)} for name in ('viewer.json','geometry.html','index.html')]})
    output.mkdir(parents=True,exist_ok=True)
    links=['<li><a href="'+html.escape(str(Path(row['artifacts'][-1]['path']).relative_to(output)),quote=True)+'">'+html.escape(f"{row['trace_class']} · {row['scenario']} · AREA{row['area']:02d}/{row['group']} · {row['samples']} samples")+'</a></li>' for row in rows]
    (output/'index.html').write_text('<!doctype html><meta charset="utf-8"><title>Observed HLE camera scroll</title><style>body{background:#111827;color:#eee;font:16px system-ui;margin:30px}a{color:#8cd3ff}li{margin:12px}</style><h1>Observed HLE camera scroll</h1><p>Normal-input and artificial debug-select traces remain separate. Scroll axes are not overlaid on world geometry; cell membership and world camera frusta remain unknown.</p><ul>'+''.join(links)+'</ul>')
    sources=[]
    if reference:
        for name in SOURCE_FILES:
            path=Path(reference)/name
            sources.append({'reference_commit':PIN,'path':name,'sha256':geometry_viewer.digest(path)})
    return {'schema_version':1,'evidence':'gemessen_HLE_scroll_words_and_berechnet_fixedpoint_values',
            'mode':'scroll_coordinates_only_no_world_camera_inference','trace_sha256':geometry_viewer.digest(trace),
            'source_evidence':sources,'coverage':coverage,'segments':rows,'missing_geometry':missing,
            'index':{'path':str(output/'index.html'),'sha256':geometry_viewer.digest(output/'index.html')},
            'limitations':['HLE-observed reference behavior is not PS1 hardware or target-hardware performance.',
                'Signed16.16 CAMERA_SCROLL.pos has offsets and potentially swapped axes, not a proven world-camera eye.',
                'No coordinates were clamped, no nearest cells assigned; outside-cell counts are unknown because coordinate spaces differ.',
                'Only gameplay_running=true DrawOTag-table samples in recognized normal-input or debug-select classes are exported.',
                'The historical source key frame increments once per DrawOTag table submission, not per real video frame; no sampling rate is inferred.',
                'Static geometry cell selection remains a separate synthetic diagnostic; it is not synchronized to observed scroll samples.']}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--trace',type=Path,required=True)
    parser.add_argument('--geometry',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--reference',type=Path)
    parser.add_argument('--report',type=Path,required=True)
    args=parser.parse_args()
    report=export(args.trace,args.geometry,args.output,args.reference)
    args.report.parent.mkdir(parents=True,exist_ok=True)
    args.report.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps({'exported_segments':len(report['segments']),
                      'samples':sum(x['samples'] for x in report['segments']),
                      'unmatched_geometry_segments':len(report['missing_geometry']),
                      'index':report['index']['path']},indent=2))


if __name__=='__main__':main()

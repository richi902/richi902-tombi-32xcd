#!/usr/bin/env python3
"""Observe PAL Rev-0 original MIPS execution in the pinned upstream Python HLE.

No instruction/clock counts are performance estimates. Normal boot/input and
artificial debug selection are separate trace classes. Payloads/savestates stay
under generated/, only statistical metadata is published in reports/.
Requires numpy/Pillow only for `capture`; `summarize` uses the standard library.
"""
import argparse
import collections
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import time

PIN = '354570dd193441a81a77d1f9b83fe32743942b02'
MAIN_SHA1 = '118459cef9b3747f57b13a498c475ffb8ab512ec'
PRIORITIES = [(6, 1), (9, 1), (3, 5), (9, 2), (5, 1), (5, 3), (0, 1), (0, 2), (0, 3), (13, 1)]
LIMITATIONS = [
    'Original MIPS code in a Python interpreter with HLE libraries; not a compiled native reference.',
    'HLE sound is stubbed, FMV skipped, CD reads synchronous, VBlank cadence instruction-driven: no audio, CD timing, FPS or original simulation-rate measurement.',
    'Polygon counts are submitted DrawOTag GP0 primitives; final pixel-visible polygons after occlusion/transparency remain unknown.',
    'Models are distinct WMD pointers submitted per ordering table, not a complete live-resource census.',
    'Allocation/free hooks cover named object pool operations, not all heap/resource lifetimes; sizes and permanence remain unknown.',
    'Debug-selected rooms are artificial test states, not proof of normal gameplay reachability or event completeness.',
    'Texture uploads include overlapping rectangles; upload volume is not resident texture memory.',
]

def stats(values):
    """Linear interpolation, identical to the inclusive p*(n-1) convention."""
    v = sorted(values)
    if not v:
        return {'n': 0, 'min': None, 'median': None, 'max': None, 'p90': None, 'p95': None, 'p99': None}
    def p(q):
        x = q * (len(v) - 1); a = math.floor(x); b = math.ceil(x)
        return v[a] + (v[b] - v[a]) * (x - a)
    return dict(n=len(v), min=v[0], median=p(.5), max=v[-1], p90=p(.9), p95=p(.95), p99=p(.99))

def read_symbols(reference):
    syms = {}
    for p in (reference / 'config/sces01331r0').glob('symbol_addrs_sces01331r0.txt'):
        for name, addr in re.findall(r'(?m)^([\w]+)\s*=\s*(0x[0-9A-Fa-f]+)', p.read_text()):
            syms[name] = int(addr, 16)
    return syms

def summarize(rows):
    """Never combine artificial debug traces with normal new-game traces."""
    groups = collections.defaultdict(list)
    for r in rows:
        if r.get('event') == 'frame':
            groups[(r['trace_class'], r['scenario'], r['area'], r['section'], r.get('gameplay_running', False))].append(r)
    out = []
    keys = ('submitted_polygons', 'submitted_sprites', 'submitted_tiles', 'ordering_table_packets',
            'render_list_bytes', 'transformed_vertices', 'model_draw_calls', 'distinct_submitted_models',
            'texture_switches', 'palette_switches', 'texture_upload_bytes', 'cd_read_bytes',
            'allocation_calls', 'free_calls', 'animation_calls', 'audio_command_calls')
    for (kind, scenario, area, section, running), rs in sorted(groups.items()):
        out.append(dict(trace_class=kind, scenario=scenario, area=area, section=section,
                        load_group=section + 1, gameplay_running=running, evidence='measured_hle_execution',
                        metrics={k: stats([r[k] for r in rs if k in r]) for k in keys},
                        visible_polygons=None, live_resource_bytes=None, active_texture_residency_bytes=None,
                        permanent_resource_bytes=None, actual_audio_bytes=None))
    return dict(schema_version=1, evidence='measured_hle_execution', groups=out,
                percentile_convention='linear interpolation at q*(n-1), per DrawOTag table', limitations=LIMITATIONS)

def coverage_matrix(load_groups, measurements):
    """List every Phase-0 language-0 section, including every unexamined group."""
    rows = []
    for g in load_groups:
        if g.get('language_index') != 0 or g['group'] < 1 or not re.fullmatch(r'AREA[0-9]{2}', g['area']):
            continue
        area = int(g['area'][4:]); section = g['group'] - 1
        samples = [x for x in measurements['groups'] if x['area'] == area and x['section'] == section
                   and x.get('gameplay_running') and x['trace_class'] != 'bootstrap']
        classes = sorted({x['trace_class'] for x in samples})
        rows.append(dict(area=g['area'], load_group=g['group'], debug_section=section,
                         status='observed_hle_execution' if classes else 'not_examined',
                         trace_classes=classes,
                         normal_input_observed='normal_new_game_input' in classes,
                         artificial_state_observed='artificial_debug_select' in classes,
                         gameplay_tables=sum(x['metrics']['submitted_polygons']['n'] for x in samples),
                         evidence='measured_hle_execution' if classes else 'unknown',
                         real_hardware_gameplay_observed=False))
    return dict(schema_version=1, group_count=len(rows),
                observed_groups=sum(x['status']=='observed_hle_execution' for x in rows),
                unexamined_groups=sum(x['status']=='not_examined' for x in rows),
                groups=sorted(rows,key=lambda x:(x['area'],x['load_group'])),
                extra_unexamined=['AREA15 event-only scripts', 'AREA18/debug-section0 to AREA01/debug-section5 transition',
                                  'AREA13/debug-section1 = load-group2 (open Phase-0 transition question)',
                                  'event/animation branches outside captured windows'],
                limitation='An artificial debug-state observation is not a normal gameplay traversal. No hardware trace exists.')

class Observer:
    def __init__(self, m, syms, output):
        self.m = m; self.syms = syms; self.output = output
        self.trace_class = 'bootstrap'; self.scenario = 'boot'
        self.counts = collections.Counter(); self.models = set(); self.pending = {}
        self.last_area = None; self.tpage = None; self.clut = None
        self.frame_rows = []; self.resource_ids = set(); self.anim_ids = set()
        self.live_objects = set(); self.allocation_results = collections.Counter()
        self.last_instructions = m.cpu.icount
        self.bind()
    def emit(self, event, **kw):
        r = dict(event=event, trace_class=self.trace_class, scenario=self.scenario,
                 frame=self.m.frame_count, **kw)
        self.output.write(json.dumps(r, sort_keys=True) + '\n')
        if event == 'frame': self.frame_rows.append(r)
    def scope(self, kind, scenario):
        self.trace_class=kind; self.scenario=scenario
        self.counts.clear(); self.models.clear()
    def bind(self):
        m=self.m; c=m.cpu
        # Observe API operations without replacing game behavior.
        for name, method in [('CdRead', m.h_cd_read), ('LoadImage', m.h_load_image)]:
            for addr in m.names.get(name, []):
                def hook(cpu, name=name, method=method):
                    if name == 'CdRead':
                        self.counts['cd_read_bytes'] += cpu.R[4] * 2048
                        self.emit('cd_read', lba=m.loc, sectors=cpu.R[4], destination=cpu.R[5])
                    else:
                        x,y,w,h = m._rect(cpu.R[4]); self.counts['texture_upload_bytes'] += max(w,0)*max(h,0)*2
                        self.emit('vram_upload', x=x,y=y,width=w,height=h,bytes=max(w,0)*max(h,0)*2)
                    method(cpu)
                c.hle[addr] = hook
        gte_command = c.gte.command
        def command(cmd):
            self.counts['transformed_vertices'] += 3 if cmd & 63 == 0x30 else 1 if cmd & 63 == 1 else 0
            return gte_command(cmd)
        c.gte.command=command
        alloc_names = {'ObjAlloc', 'allocObjectLayer1', 'allocObjectLayer', 'allocObjectLayer2', 'allocObjectLayer4',
                       'allocObjectLayer5', 'allocObjectLayer7', 'allocObjectLayer8', 'allocObjectUnlayered'}
        free_names = {'ObjFree','freeObjectLayer1','freeObjectLayer2','freeObjectLayer5','freeObjectLayer7','freeObjectLayer8','PoolFree_1F800210'}
        models = {'drawModel','drawModelVtx','drawModelUnlit'}
        resources={'enqueueCdRead','queueLoadList','queueSystemLoadList','loadWssFile','loadSoundSet','loadCurrentArea','queueAreaSectionLists'}
        anim={'AnimAdvance','AnimLoadDuration','setAnimation','uploadSpriteFrameToVram'}
        audio={'loadSoundSet','queueSoundCommand','queueSfxKeyOff','startAreaBgm','openAreaBgm','SfxPlay2'}
        hooks={a:n for n,a in self.syms.items() if n in alloc_names|free_names|models|resources|anim|audio}
        def trace(cpu, pc):
            if pc in self.pending:
                for name in self.pending.pop(pc):
                    obj=cpu.R[2]; self.allocation_results['successful' if obj else 'failed'] += 1
                    if obj: self.live_objects.add(obj)
            n=hooks.get(pc)
            if n is None:return
            if n in alloc_names:
                self.counts['allocation_calls'] += 1; self.pending.setdefault(cpu.R[31],[]).append(n)
            if n in free_names:
                self.counts['free_calls'] += 1; self.live_objects.discard(cpu.R[4])
            if n in models:
                self.counts['model_draw_calls'] += 1; self.models.add(cpu.R[4])
            if n in resources:
                arg=cpu.R[4]; self.resource_ids.add((n,arg))
                self.emit('resource_call', function=n, argument=arg, argument2=cpu.R[5])
            if n in anim:
                self.counts['animation_calls'] += 1; self.anim_ids.add((n,cpu.R[4]))
            if n in audio:self.counts['audio_command_calls']+=1
        c.trace=trace
        m.on_draw=self.on_draw
    def on_draw(self, m, packets):
        from psxemu.gpu import cmd_len
        c=m.cpu; area=c.r16(self.syms['LOADED_AREA']);section=c.r16(self.syms['LOADED_SECTION'])
        counts=collections.Counter(); counts.update(self.counts)
        for _,words in packets:
            i=0
            while i<len(words):
                n=cmd_len(words,i)
                if n<=0:raise ValueError('zero-length GP0 command')
                w=words[i:i+n]; cmd=w[0]>>24
                if 0x20<=cmd<0x40:
                    counts['submitted_polygons']+=1
                    if cmd&4:
                        uv0=2; uv1=5 if cmd&0x10 else 4
                        tp=w[uv1]>>16;cl=w[uv0]>>16
                        counts['texture_switches']+=self.tpage is not None and tp!=self.tpage
                        counts['palette_switches']+=self.clut is not None and cl!=self.clut
                        self.tpage=tp;self.clut=cl
                elif 0x60<=cmd<0x80:
                    counts['submitted_sprites' if cmd&4 else 'submitted_tiles']+=1
                    if cmd&4:
                        cl=w[2]>>16;counts['palette_switches']+=self.clut is not None and cl!=self.clut;self.clut=cl
                elif cmd==0xE1:
                    tp=w[0]&0xffff;counts['texture_switches']+=self.tpage is not None and tp!=self.tpage;self.tpage=tp
                i+=n
        cam=self.syms.get('CAMERA_SCROLL')
        if (area,section)!=self.last_area:
            self.emit('area_change', area=area,section=section,previous=self.last_area);self.last_area=(area,section)
        camera=[c.r32(cam+i*4) for i in range(8)] if cam else None
        names=('submitted_polygons','submitted_sprites','submitted_tiles','transformed_vertices','model_draw_calls',
               'texture_switches','palette_switches','texture_upload_bytes','cd_read_bytes','allocation_calls','free_calls','animation_calls','audio_command_calls')
        self.emit('frame', area=area,section=section,load_group=section+1,
                  selected_area=c.r16(0x8009C450), selected_section=c.r16(0x8009C452), gameplay_running=bool(c.r8(0x1F8001CF) and c.r16(0x801FD84C) in (1,2,4,5,6) and c.r16(0x801FD84E)==1), ordering_table_packets=len(packets), render_list_bytes=sum(4+4*len(w) for _,w in packets),
                  distinct_submitted_models=len(self.models), camera_scroll_raw_words=camera,
                  instructions_since_table=c.icount-self.last_instructions,
                  **{n:counts[n] for n in names})
        self.last_instructions=c.icount;self.counts.clear();self.models.clear()


def capture(args):
    ref=Path(args.reference).resolve();out=Path(args.out);private=Path(args.private)
    if 'generated' not in private.resolve().parts:raise ValueError('private output must be under generated/')
    commit=subprocess.check_output(['git','-C',str(ref),'rev-parse','HEAD'],text=True).strip()
    if commit!=PIN:raise ValueError('reference commit differs from pinned input')
    exe=Path(args.extracted)/'EXE/MAIN0.EXE'
    if hashlib.sha1(exe.read_bytes()).hexdigest()!=MAIN_SHA1:raise ValueError('not PAL Rev-0 MAIN0')
    sys.path.insert(0,str(ref/'tools'))
    from psxemu.machine import Machine
    from psxemu import capture as cap
    out.mkdir(parents=True,exist_ok=True); private.mkdir(parents=True,exist_ok=True)
    m=Machine(build='rev0',exe=str(exe.resolve()),disc=str(Path(args.disc).resolve()));m.render=False
    f=(private/'trace.jsonl').open('w'); obs=Observer(m,read_symbols(ref),f)
    # The upstream helper's title recognition installs on_draw; compose callbacks explicitly.
    task=m.fn(cap.TITLE_TASK);settled=[0]
    def bootdraw(mm,pk):
        obs.on_draw(mm,pk)
        if any(f==task for _,f in mm.opened) and len(pk)>=40:settled[0]+=1
    m.on_draw=bootdraw
    cap.run_until(m,lambda mm:settled[0]>=150,max_instr=100000000)
    m.on_draw=obs.on_draw
    title=private/'title.state';m.save_state(str(title))
    print('title',m.frame_count,flush=True)
    obs.scope('normal_new_game_input','new_game')
    cap.play(m,[(cap.START,4),(0,500)],max_instr=100000000)
    # Normal input only: no memory writes, debug flags or forced resource loads.
    cap.play(m,[(cap.CROSS,3),(0,30)]*8+[(0x20,120),(0x20|0x2000,60),(0,120)],max_instr=100000000)
    normal_end=dict(area=m.cpu.r16(0x8009C450),section=m.cpu.r16(0x8009C452),frames=m.frame_count)
    print('new_game',normal_end,flush=True)
    m.load_state(str(title));m.cpu.w8(cap.DEBUG_FLAG,1)
    obs.scope('artificial_debug_select','debug_menu_boot')
    cap.play(m,[(cap.START,4),(0,200)],max_instr=100000000)
    debug=private/'debug.state';m.save_state(str(debug))
    targets=[]
    if args.all_sections:
        for area,count in cap.ROOM_COUNTS:targets.extend((area,s+1) for s in range(count))
    else:targets=PRIORITIES+[(2,2),(4,15)]
    if args.targets:targets=[tuple(map(int,x.split(':'))) for x in args.targets.split(',')]
    coverage=[]
    for area,group in targets:
        section=group-1;scenario='AREA%02d/group%d'%(area,group)
        if (area,section) in cap.DOOR_ROOMS:
            coverage.append(dict(area=area,load_group=group,section=section,status='not_examined_requires_inherited_state'));continue
        m.load_state(str(debug));obs.scope('artificial_debug_select',scenario)
        m.cpu.w16(0x8009C450,area);m.cpu.w16(0x8009C452,section)
        first=len(obs.frame_rows);start=time.monotonic()
        try:
            cap.play(m,[(0,2),(cap.CIRCLE_BTN,3),(0,1)],max_instr=100000000)
            # Fixed window includes loading and settling; per-frame state remains observable.
            m.run_frames(args.frames,max_instr=args.max_instructions)
            end=(m.cpu.r16(obs.syms['LOADED_AREA']),m.cpu.r16(obs.syms['LOADED_SECTION']))
            rs=obs.frame_rows[first:]
            status='observed_requested_state' if end==(area,section) and any(r.get('gameplay_running') for r in rs) else 'requested_gameplay_not_confirmed'
            coverage.append(dict(area=area,load_group=group,section=section,status=status,
                                 tables=len(rs),end_state=end,wall_seconds=time.monotonic()-start))
        except Exception as e:
            coverage.append(dict(area=area,load_group=group,section=section,status='failed',error=type(e).__name__+': '+str(e)))
        print(scenario,coverage[-1]['status'],coverage[-1].get('tables'),flush=True)
    f.close()
    result=summarize(obs.frame_rows)
    result.update(reference_commit=commit,main_sha1=MAIN_SHA1,normal_input_end=normal_end,
                  capture_window_tables=args.frames,coverage=coverage,
                  raw_trace=str(private/'trace.jsonl'),raw_trace_sha256=hashlib.sha256((private/'trace.jsonl').read_bytes()).hexdigest(),
                  allocation_return_results=dict(obs.allocation_results),
                  unexamined=['AREA15 event-only scripts','door/inherited-state sections','full event/animation dependency closure',
                              'AREA18/0 -> AREA01/5 transition','all states beyond the scripted input and debug windows'])
    (out/'measurements.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='command',required=True)
    c=sub.add_parser('capture');c.add_argument('--reference',default='/Volumes/TombiPhase0B/Tombi-Decomp');c.add_argument('--extracted',default='generated/disc');c.add_argument('--disc',default='original/TOMBI.BIN');c.add_argument('--out',default='reports/runtime');c.add_argument('--private',default='generated/phase0b/runtime');c.add_argument('--frames',type=int,default=300);c.add_argument('--max-instructions',type=int,default=50000000);c.add_argument('--all-sections',action='store_true');c.add_argument('--targets')
    s=sub.add_parser('summarize');s.add_argument('trace');s.add_argument('--out',required=True)
    cv=sub.add_parser('coverage');cv.add_argument('--groups',default='reports/resources/load_groups.json');cv.add_argument('--measurements',default='reports/runtime/measurements.json');cv.add_argument('--out',default='reports/runtime/coverage_master.json')
    a=p.parse_args()
    if a.command=='capture':capture(a)
    elif a.command=='coverage':
        result=coverage_matrix(json.loads(Path(a.groups).read_text()),json.loads(Path(a.measurements).read_text()))
        Path(a.out).write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    else:
        with open(a.trace) as f:rows=[json.loads(line) for line in f]
        Path(a.out).write_text(json.dumps(summarize(rows),indent=2,sort_keys=True)+'\n')
if __name__=='__main__':main()

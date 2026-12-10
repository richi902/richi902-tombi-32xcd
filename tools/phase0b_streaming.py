#!/usr/bin/env python3
"""Conservative Phase-0B working-set simulation. Never executes game code.

Input geometry cells are synthetic camera envelopes, not gameplay traces.
Only aggregate metadata is written; source resources are never copied.
"""
from __future__ import annotations

import argparse
import collections
import csv
import hashlib
import json
import math
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KIB = 1024
CAPACITIES = {'sdram': 256*KIB, 'cd_program_ram': 512*KIB,
              'cd_word_ram': 256*KIB, 'cartridge_rom': 4096*KIB,
              'framebuffer_bank0': 128*KIB, 'framebuffer_bank1': 128*KIB,
              'md_work_ram': 64*KIB, 'md_vram': 64*KIB,
              'cd_pcm_ram': 64*KIB, 'z80_ram': 8*KIB}
BUDGETS = (32, 40, 48, 64)
IO_SCENARIOS = (
    {'name': 'slow_data_with_pcm', 'gross_bytes_s': 100*KIB, 'audio_bytes_s': 24*KIB,
     'seek_ms': 500, 'resume_ms': 0, 'cdda': False},
    {'name': 'ideal_1x_data_with_pcm', 'gross_bytes_s': 150*KIB, 'audio_bytes_s': 24*KIB,
     'seek_ms': 150, 'resume_ms': 0, 'cdda': False},
    {'name': 'cdda_interrupted_for_data', 'gross_bytes_s': 100*KIB, 'audio_bytes_s': 0,
     'seek_ms': 500, 'resume_ms': 500, 'cdda': True},
)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path, data):
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True)+'\n')


def write_csv(path, rows):
    if not rows:
        Path(path).write_text('')
        return
    with Path(path).open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def rectangle_union(rectangles):
    """Exact number of PS1 16-bit VRAM words touched; overlapping writes count once."""
    rows = [0]*512
    uploads = 0
    for x, y, width, height in rectangles:
        if min(x, y) < 0 or width <= 0 or height <= 0 or x+width > 1024 or y+height > 512:
            raise ValueError('GRPX rectangle outside 1024 x 512 word VRAM')
        mask = ((1 << width)-1) << x
        for line in range(y, y+height):
            rows[line] |= mask
        uploads += width*height*2
    unique = sum(row.bit_count() for row in rows)*2
    return {'upload_bytes': uploads, 'touched_union_bytes': unique,
            'repeated_write_bytes': uploads-unique,
            'lower_480_rows_bytes': sum(row.bit_count() for row in rows[:480])*2,
            'upper_32_rows_bytes': sum(row.bit_count() for row in rows[480:])*2}


class ResourceCache:
    """Abstract ownership model: evict every unreferenced resource BEFORE acquiring.

    Meant for the target protocol and unit tests. Scalar camera-cell reports
    cannot identify chunk overlap, so the report uses whole-snapshot reloads.
    """
    def __init__(self):
        self.live = {}

    def transition(self, required, permanent=None):
        wanted = dict(permanent or {})
        for key, size in required.items():
            if key in wanted and wanted[key] != size:
                raise ValueError('Inconsistent resource identity/size')
            wanted[key] = size
        if any(not isinstance(n, int) or n < 0 for n in wanted.values()):
            raise ValueError('Resource sizes must be nonnegative integers')
        if any(key in self.live and self.live[key] != n for key, n in wanted.items()):
            raise ValueError('Live resource identity changed size')
        evicted = sorted(set(self.live)-set(wanted))
        retained = {k: n for k, n in self.live.items() if k in wanted}
        loaded = sorted(set(wanted)-set(retained))
        self.live = wanted
        return {'evicted': evicted, 'loaded': loaded, 'resident_bytes': sum(wanted.values()),
                'transfer_bytes': sum(wanted[k] for k in loaded),
                'after_evict_bytes': sum(retained.values())}


def pool_plan(base, architecture, geometry_budget, width):
    """All reservations count, including buffers, slack and physical bank ownership."""
    result = []
    for row in base:
        if row['architecture'] != architecture or row['scenario'] != 'stress_estimate':
            continue
        alloc = dict(row['allocations_bytes'])
        region = row['region']
        if region == 'sdram':
            alloc['geometry'] = geometry_budget
        if region.startswith('framebuffer_bank'):
            alloc = {'line_table': 512, 'pixels_8bpp': width*224,
                     'unused_display_reservation': 128*KIB-512-width*224}
        if region == 'cd_program_ram':
            # Partition the EXISTING 96 KiB cold-area ceiling; never borrow from another pool.
            cold = alloc.pop('cold_area_data', 0)
            alloc['geometry_backing_window'] = min(64*KIB, cold)
            alloc['other_cold_area_data'] = max(0, cold-64*KIB)
        total = sum(alloc.values())
        capacity = 0 if region == 'cartridge_rom' and architecture in ('cd_only', 'cd') else CAPACITIES[region]
        result.append({'region': region, 'capacity_bytes': capacity,
                       'allocations_bytes': alloc, 'reserved_bytes': total,
                       'overflow_bytes': max(0, total-capacity),
                       'fits_reservation': total <= capacity,
                       'evidence': 'geschaetzt; Summen berechnet'})
    return result


def io_cost(byte_count, scenario, reads=1):
    if byte_count < 0 or reads < 0:
        raise ValueError('Negative I/O demand')
    usable = scenario['gross_bytes_s']-scenario['audio_bytes_s']
    if usable <= 0:
        return {'load_ms': None, 'bandwidth_sufficient': False}
    if not byte_count:
        return {'load_ms': 0.0, 'bandwidth_sufficient': True}
    return {'load_ms': round(byte_count*1000/usable + reads*scenario['seek_ms'] + scenario['resume_ms'], 3),
            'bandwidth_sufficient': True}


def cell_cost(cell, count, budget):
    # G0B includes its own headers and PVS. This adds only host/target cache management.
    active, prefetch, total = (int(cell[k]) for k in ('active_bytes', 'prefetch_bytes', 'total_geometry_bytes'))
    if min(active, prefetch, total) < 0 or total < active+prefetch:
        raise ValueError('Invalid geometry-cell accounting')
    directory = 64+16*count
    if directory >= 65536:
        raise ValueError('Cell directory exceeds experiment bound')
    # Converter includes its stored dynamic model banks in active_bytes.
    # Multiple gameplay instances are still unknown, not invented here.
    working = total+directory
    polygons = int(cell['active_polygons']) if cell.get('active_polygons') not in (None, '') else None
    vertices = int(cell['active_vertices']) if cell.get('active_vertices') not in (None, '') else None
    render_work = 12*vertices+8*polygons if polygons is not None and vertices is not None else None
    return {'active_bytes': active, 'prefetch_bytes': prefetch, 'cell_serialized_bytes': total,
            'cache_directory_bytes': directory,
            'complete_geometry_bytes': working, 'budget_bytes': budget,
            'fits_geometry_slot': working <= budget,
            'candidate_active_polygons': polygons, 'candidate_active_vertices': vertices,
            'render_work_required_bytes': render_work,
            'render_work_budget_bytes': 16*KIB,
            'fits_render_work_arrays': render_work <= 16*KIB if render_work is not None else None,
            'overflow_bytes': max(0, working-budget)}


def required_chunks(cell):
    """Identity-aware snapshot. A model bank is shared within one loader group only."""
    prefix = f'{cell["area"]}/{int(cell["group"])}/'
    if not cell.get('chunk_sizes'):
        # Older aggregate reports cannot support a reuse claim.
        return {prefix+'snapshot/'+str(cell['cell_id']): int(cell['total_geometry_bytes'])}
    sizes = json.loads(cell['chunk_sizes'])
    active = json.loads(cell['active_chunk_ids'])
    prefetch = json.loads(cell['prefetch_chunk_ids'])
    required = {prefix+'chunk/'+str(k): int(sizes[str(k)]) for k in set(active+prefetch)}
    if sum(int(sizes[str(k)]) for k in set(active)) + int(cell['dynamic_bank_bytes']) != int(cell['active_bytes']):
        raise ValueError('Active chunk accounting disagrees with cell report')
    if sum(int(sizes[str(k)]) for k in set(prefetch)-set(active)) != int(cell['prefetch_bytes']):
        raise ValueError('Prefetch chunk accounting disagrees with cell report')
    required[prefix+'dynamic-banks'] = int(cell['dynamic_bank_bytes'])
    required[prefix+'metadata/'+str(cell['cell_id'])] = int(cell['metadata_bytes'])
    if sum(required.values()) != int(cell['total_geometry_bytes']):
        raise ValueError('Chunk residency does not reproduce serialized geometry total')
    return required


def stat(values):
    values = sorted(values)
    if not values:
        return {'n': 0, 'minimum': None, 'median': None, 'p95': None, 'maximum': None}
    n = len(values)
    return {'n': n, 'minimum': values[0], 'median': (values[(n-1)//2]+values[n//2])/2,
            'p95': values[math.ceil(.95*n)-1], 'maximum': values[-1]}


def static_vram(blocks, groups):
    indexed = collections.defaultdict(list)
    for b in blocks:
        if b['language_index'] == 0 and b['family'] == 'GRPX' and 'error' not in b:
            indexed[b['area'], b['group']].append((b['vram_x'], b['vram_y'], b['width_words'], b['height']))
    out = []
    for g in groups:
        if g['group'] <= 0 or g['area'] == 'SYSTEM':
            continue
        rectangles = indexed[g['area'], 0] + indexed[g['area'], g['group']]
        out.append({'area': g['area'], 'group': g['group'],
                    'runtime_section': g['group']-1,
                    **rectangle_union(rectangles), 'evidence': 'berechnet',
                    'actual_sampled_texture_bytes': None,
                    'scope': 'base + section GRPX write union, not texel liveness'})
    return out


def open_issues(fs, blocks, groups, transitions):
    # This is intentionally metadata and bounded source inspection, never reachability proof.
    area15 = sorted(p.name for p in (fs/'AREA15').glob('*') if p.is_file())
    area13 = [g for g in groups if g['area'] == 'AREA13']
    area18 = [r for r in transitions if r['area'] == 'AREA18' and r['section'] == 0]
    main = (fs/'EXE/MAIN0.EXE').read_bytes()
    if hashlib.sha1(main).hexdigest() != '118459cef9b3747f57b13a498c475ffb8ab512ec':
        raise ValueError('Open-issue address probes require exact PAL Rev0 MAIN0')
    area13_table = struct.unpack_from('<I', main, 0x79534-0x10000+2048+13*4)[0]
    ovl = (fs/'AREA13/X013.BIN').read_bytes()
    p = area13_table-0x800e7b28
    if p < 0 or p+8 > len(ovl):
        raise ValueError('Rev0 AREA13 pointer table out of bounds')
    area13_fields = struct.unpack_from('<2I', ovl, p)
    issues = [
        {'issue': 'AREA13/runtime-section1', 'status': 'teilweise geklaert',
         'loader_group': 2, 'loader_source_files': next((g['source_files'] for g in area13 if g['group']==2), []),
         'rev0_main0_sha1': hashlib.sha1(main).hexdigest(),
         'section_table_address': hex(area13_table),
         'first_two_section_table_words': [hex(v) for v in area13_fields],
         'source_observation': 'x013/dispatchAreaScroll.c calls updateAreaScroll only for selectedSection==0; other sections use direct camera follow.',
         'table_observation': 'Rev0 section table has one bounded entry; section1 field is not a valid mapped pointer.',
         'interpretation': 'Section1 needs its ending/event path, not extension of the ordinary exit table.',
         'unknown': 'Ending event reachability, active models and resource binding lifetime have no gameplay trace.',
         'evidence': 'quellenbasiert/berechnet'},
        {'issue': 'AREA15', 'status': 'teilweise geklaert', 'files': area15,
         'script_files': sum(p.endswith('.WSS') for p in area15),
         'palette_container_files': sum(p.endswith('.GAM') for p in area15),
         'standalone_loader_groups': sum(g['area']=='AREA15' for g in groups),
         'source_observation': 'cdLoadTask file table lists AREA15 WSS; no standalone loader or X015.',
         'unknown': 'Which event phases retain scripts/palettes and their concurrent set.',
         'evidence': 'gemessen/quellenbasiert'},
        {'issue': 'AREA18/runtime-section0 -> AREA01/runtime-section5', 'status': 'unbekannt',
         'records': area18,
         'source_observation': 'x018/updateAreaScroll.c switch handles selectedSection 1 and 2, not 0; AREA18 loader group1 is empty.',
         'interpretation': 'A stored table row does not establish an executable transition; unused/legacy candidate remains possible.',
         'unknown': 'No proof that scripts or special handlers cannot reach this row.',
         'evidence': 'gemessen/quellenbasiert; Erreichbarkeit unbekannt'},
        {'issue': 'dynamic bindings / animation / events', 'status': 'unbekannt',
         'source_observation': 'queueLoadList changes indexed SPR/FOUR/WMD/WPP/WHM/APD/SEQ/WSS/WFM pointers; group lists alone are not all live objects.',
         'unknown': 'Permanence, stale references and event-owned resources need runtime reference tracing.',
         'evidence': 'quellenbasiert'},
    ]
    return issues


def analyze(resources, geometry, budgets, fs, out):
    resources, geometry, budgets, fs, out = map(Path, (resources, geometry, budgets, fs, out))
    blocks = json.loads((resources/'resource_blocks.json').read_text())
    groups = [g for g in json.loads((resources/'load_groups.json').read_text()) if g['language_index'] == 0]
    base = json.loads(budgets.read_text())['budgets']
    out.mkdir(parents=True, exist_ok=True)
    vram = static_vram(blocks, groups)
    write_csv(out/'vram_footprints.csv', vram)
    gsummary = json.loads((geometry/'summary.json').read_text())
    with (geometry/'cells.csv').open() as f:
        cells = list(csv.DictReader(f))
    bygroup = collections.defaultdict(list)
    for c in cells:
        bygroup[c['area'], int(c['group'])].append(c)
    layouts = {(g['area'], int(g['group'])): g for g in gsummary['groups']}
    cell_results, group_results, pool_results, latency = [], [], [], []
    for arch in ('hybrid', 'cd_only'):
        # Phase0 uses cd_only (assert rather than silently accepting an empty plan).
        if not any(r['architecture']==arch for r in base):
            if arch == 'cd_only' and any(r['architecture']=='cd' for r in base):
                architecture_key = 'cd'
            else:
                raise ValueError(f'No memory budget for {arch}')
        else:
            architecture_key = arch
        for kib in BUDGETS:
            for width in (320, 256):
                plan = pool_plan(base, architecture_key, kib*KIB, width)
                if {p['region'] for p in plan} != set(CAPACITIES):
                    raise ValueError('Budget must include all ten physical pools')
                pool_results.append({'architecture': arch, 'geometry_budget_bytes': kib*KIB,
                                     'width': width, 'height': 224, 'pools': plan,
                                     'fits_all_pool_reservations': all(p['fits_reservation'] for p in plan)})
    for g in groups:
        if g['area'] == 'SYSTEM' or g['group'] <= 0:
            continue
        key = g['area'], g['group']
        gg = layouts.get(key)
        whole = gg['layouts']['packed']['bytes'] if gg else None
        for kib in BUDGETS:
            cc = []
            for c in bygroup[key]:
                row = {'area': key[0], 'group': key[1], 'runtime_section': key[1]-1,
                       'cell_id': c['cell_id'], **cell_cost(c, len(bygroup[key]), kib*KIB),
                       'evidence': 'simuliert aus synthetischen Sichtzellen'}
                cell_results.append(row)
                cc.append(row)
            group_results.append({'area': key[0], 'group': key[1], 'runtime_section': key[1]-1,
                                  'budget_bytes': kib*KIB, 'cells': len(cc), 'whole_packed_bytes': whole,
                                  'maximum_complete_geometry_bytes': max((c['complete_geometry_bytes'] for c in cc), default=None),
                                  'maximum_render_work_required_bytes': max((c['render_work_required_bytes'] for c in cc if c['render_work_required_bytes'] is not None), default=None),
                                  'cells_fitting': sum(c['fits_geometry_slot'] for c in cc),
                                  'cells_fitting_render_work': sum(c['fits_render_work_arrays'] is True for c in cc),
                                  'all_sampled_cells_fit': all(c['fits_geometry_slot'] for c in cc) if cc else None,
                                  'all_sampled_cells_fit_geometry_and_workspace': all(c['fits_geometry_slot'] and c['fits_render_work_arrays'] is True for c in cc) if cc else None,
                                  'real_gameplay_fit': None, 'evidence': 'simuliert'})
        # Full source files, deduplicated base+section, give an ORIGINAL-data load envelope.
        names = set(g['source_files'])
        bg = next((r for r in groups if r['area']==g['area'] and r['group']==0), None)
        if bg:
            names.update(bg['source_files'])
        assets = {r['path']: r for r in json.loads((resources/'assets.json').read_text())}
        original_stored = sum(assets[n]['stored_bytes'] for n in names)
        original_expanded_max = max((assets[n]['expanded_container_bytes'] or 0 for n in names), default=0)
        for scenario in IO_SCENARIOS:
            latency.append({'area': key[0], 'group': key[1], 'scenario': scenario['name'],
                            'original_base_plus_section_source_bytes': original_stored,
                            'source_reads_assumed': len(names),
                            'original_largest_expanded_container_bytes': original_expanded_max,
                            'original_monolithic_decode_fits_64k': original_expanded_max <= 64*KIB,
                            'contiguous_load_ms': io_cost(original_stored, scenario)['load_ms'],
                            'scattered_load_ms': io_cost(original_stored, scenario, len(names))['load_ms'],
                            'converted_geometry_only_load_ms': io_cost(whole, scenario)['load_ms'] if whole is not None else None,
                            'cdda_pause_required': scenario['cdda'], 'evidence': 'simuliert; I/O assumptions geschaetzt'})
    # A reversible transition test: old section resources are released before new loads.
    lifecycle, cell_io = [], []
    cache = ResourceCache()
    for key in sorted(bygroup):
        for c in bygroup[key]:
            required = required_chunks(c)
            row = cache.transition(required)
            lifecycle.append({'area': key[0], 'group': key[1], 'cell_id': c['cell_id'],
                              'resident_geometry_payload_bytes': row['resident_bytes'],
                              'released_before_load_bytes': row['after_evict_bytes'],
                              'transfer_bytes': row['transfer_bytes'],
                              'evicted_resource_count': len(row['evicted']), 'loaded_resource_count': len(row['loaded'])})
            for scenario in IO_SCENARIOS:
                cell_io.append({'area': key[0], 'group': key[1], 'cell_id': c['cell_id'],
                                'scenario': scenario['name'], 'transfer_bytes': row['transfer_bytes'],
                                'contiguous_transfer_ms': io_cost(row['transfer_bytes'], scenario)['load_ms'],
                                'scattered_transfer_ms': io_cost(row['transfer_bytes'], scenario, len(row['loaded']))['load_ms'],
                                'fragment_count_32k': sum(math.ceil(required[k]/(32*KIB)) for k in row['loaded']),
                                'sdram_subfragment_count_8k': sum(math.ceil(required[k]/(8*KIB)) for k in row['loaded']),
                                'actual_camera_dwell_ms': None, 'deadline_met': None,
                                'evidence': 'simuliert; keine Kamerazeitmessung'})
    final = cache.transition({})
    transitions_path = ROOT/'reports/transitions/entries.json'
    issues = open_issues(fs, blocks, groups, json.loads(transitions_path.read_text()))
    write_json(out/'open_issues.json', {'issues': issues, 'evidence': 'statisch; Laufzeit unbekannt'})
    write_csv(out/'cells.csv', cell_results)
    write_csv(out/'groups.csv', group_results)
    write_csv(out/'io_scenarios.csv', latency)
    write_csv(out/'lifecycle.csv', lifecycle)
    write_csv(out/'cell_io.csv', cell_io)
    write_json(out/'pool_scenarios.json', {'scenarios': pool_results, 'evidence': 'geschaetzt/simuliert'})
    sources = [resources/'resource_blocks.json', resources/'load_groups.json', resources/'assets.json',
               geometry/'summary.json', geometry/'cells.csv', budgets, transitions_path]
    summary = {'schema_version': 1, 'units': 'bytes', 'scope': 'language0; static base+section; synthetic camera cells',
               'status': 'simuliert; keine Gameplay-Messung oder FPS-Prognose',
               'sources': [{'path': str(p.resolve().relative_to(ROOT)) if p.resolve().is_relative_to(ROOT) else str(p), 'sha256': sha(p)} for p in sources],
               'section_count': len(vram), 'geometry_cell_count': len(cells),
               'gameplay_coverage': {'observed_sections': 0, 'unobserved_sections': [f'{r["area"]}/group{r["group"]}' for r in vram], 'event_resource_area15': 'unbeobachtet'},
               'camera_cell_distribution_bytes': stat([int(c['total_geometry_bytes']) for c in cells]),
               'budgets': [{'bytes': kib*KIB, 'groups_with_cells': sum(r['budget_bytes']==kib*KIB and r['cells']>0 for r in group_results),
                            'groups_all_sampled_cells_fit': sum(r['budget_bytes']==kib*KIB and r['all_sampled_cells_fit'] is True for r in group_results),
                            'groups_geometry_and_workspace_fit': sum(r['budget_bytes']==kib*KIB and r['all_sampled_cells_fit_geometry_and_workspace'] is True for r in group_results),
                            'max_complete_geometry_bytes': max((r['maximum_complete_geometry_bytes'] for r in group_results if r['budget_bytes']==kib*KIB and r['cells']), default=None)} for kib in BUDGETS],
               'vram_union_distribution_bytes': stat([r['touched_union_bytes'] for r in vram]),
               'prioritized_vram': [r for r in vram if (r['area'], r['group']) in {('AREA06',1),('AREA09',1),('AREA03',5),('AREA09',2),('AREA05',1),('AREA05',3),('AREA00',1),('AREA00',2),('AREA00',3)}],
               'io_assumptions': [{**s, 'evidence': 'geschaetzt; keine Laufwerksmessung'} for s in IO_SCENARIOS],
               'lifecycle': {'simulation': 'evict-before-load required chunk identities, keep prefetched chunks only while referenced; all old group resources dropped at group boundary',
                             'snapshots': len(lifecycle), 'final_resident_bytes': final['resident_bytes'],
                             'old_and_new_area_overlap': False, 'stored_dynamic_banks_included': True,
                             'additional_dynamic_instance_bytes': None},
               'permanence_model': {'rom': 'bootstrap/code/static tables/common textures/animation under 4 MiB ceiling; actual linker map unknown',
                                    'program_ram': '64 KiB bounded geometry backing window + 32 KiB other cold data within existing 96 KiB reservation',
                                    'word_ram': 'two 128 KiB banks; 112 KiB payload + 4 KiB control + 12 KiB reserve each; ownership transfer required',
                                    'transport': 'up to 32 KiB Word/Program transport fragments copied in up to 8 KiB SDRAM staging subfragments, fitting separate 12 KiB SDRAM transfer reservation',
                                    'sdram': 'synthetic active+neighbor payload, stored dynamic banks, serialized headers/PVS + 64+16*N byte cache directory inside geometry slot; transfer/decode in separate explicit allocations',
                                    'render_workspace': 'estimated design: 12 bytes per candidate transformed vertex + 8 bytes per polygon sorting record, compared against separate 16 KiB render-list reservation'},
               'limitations': ['No measured chunk bus rate, seek latency, audio liveness, frame time or event coverage.',
                              'All pool reservations including reserve count; a geometry-slot fit alone is not architecture acceptance.',
                              'Original-data latency and converted-geometry-only latency are distinct envelopes, neither is a complete converted disc image.',
                              'Chunk identity reuse is modeled only within one loader group; byte-identical cross-group resources are not assumed persistent.',
                              'Stored dynamic banks are included, but gameplay object instances, transforms and bindings can require more; no proven dynamic maximum.',
                              'Textures/palettes must be converted separately: GRPX union is PS1 write footprint, not final 32X texture residency.',
                              'Original compression requires independently bounded repacking; the offline converter does not make all other original resources fit.',
                              'Synthetic visibility is conservative only within its documented camera envelopes. Real camera/event coverage is unknown.',
                              'CDDA and data use one drive; modeled pauses replace uninterrupted-CDDA claims. PCM reservation reduces useful data throughput.',
                              'No final CPU ownership follows from a memory allocation name.']}
    write_json(out/'summary.json', summary)
    report = ['# Phase 0B – Streaming-Simulation', '',
              '**Art:** berechnet/simuliert aus gemessenen statischen Metadaten; I/O-, Workspace- und Codeannahmen geschätzt. Keine Gameplay-Traces, keine Bildratenmessung.', '',
              f'{len(vram)} Abschnittsgruppen (Sprache 0), {len(cells)} synthetische Kamerazellen. `group` ist die Ladegruppennummer, `runtime_section = group - 1`. AREA15 hat keinen eigenständigen Loader.', '',
              '## Geometrie und Workspace', '',
              'Aktive/prefetched serialisierte Chunks, gespeicherte dynamische Banken, PVS/Header und zusätzlich 64 + 16 × Zellzahl Byte Cache-Verzeichnis zählen gleichzeitig. Konverterdaten enthalten die dynamischen Banken bereits; sie werden nicht nochmals pauschal addiert. Mehrfachinstanzen bleiben unbekannt.', '',
              '| Geometrieslot | Gruppen mit Zellen | alle Zellen im Slot | zusätzlich Workspace passend | größter kompletter Bedarf |',
              '|---:|---:|---:|---:|---:|']
    for r in summary['budgets']:
        report.append(f'| {r["bytes"]} B | {r["groups_with_cells"]} | {r["groups_all_sampled_cells_fit"]} | {r["groups_geometry_and_workspace_fit"]} | {r["max_complete_geometry_bytes"]} B |')
    report += ['', 'Workspace ist ein geschätztes Arraylayout: 12 B pro transformiertem Kandidatenvertex + 8 B pro Polygon-Sortierrecord, verglichen mit 16 KiB. Das ist eine explizite Speicherschranke, kein Zielrenderer. Ein anderer mehrstufiger Renderer könnte diese Arrays begrenzen, müsste dann aber erneut vermessen werden.', '',
               'Ein Slot-Fit allein bestätigt weder Textur-/Animationsbelegung noch Ereigniszustände, Kollisionsverarbeitung oder echte Framezeit. Die hier gespeicherten dynamischen Banken sind keine nachgewiesene Obergrenze mehrfach instanzierter Modelle.', '',
               '## Priorisierte Abschnitte bei 40 KiB', '',
               '| Ladegruppe | max. Geometrie inkl. Verwaltung | max. Workspace | Zellen passend |',
               '|---|---:|---:|---:|']
    prioritized = {('AREA06',1),('AREA09',1),('AREA03',5),('AREA09',2),('AREA05',1),('AREA05',3),('AREA00',1),('AREA00',2),('AREA00',3)}
    for r in group_results:
        if r['budget_bytes']==40*KIB and (r['area'],r['group']) in prioritized:
            report.append(f'| {r["area"]}/{r["group"]} | {r["maximum_complete_geometry_bytes"]} B | {r["maximum_render_work_required_bytes"]} B | {r["cells_fitting"]}/{r["cells"]} |')
    report += ['', '## Physisch getrennte Pools', '',
               'Jede Poolreservierung zählt einschließlich Reserve, Transfer, Dekompression, Stacks und Metadaten. Keine Framebuffer- oder CD-RAM-Reserve wird in SDRAM umgerechnet. Ausgangspunkt sind die Phase-0-Stressallokationen; der Geometrieslot wird variiert. Im Program RAM werden die bestehenden 96 KiB kalten Daten in 64 KiB Geometrie-Fenster und 32 KiB sonstige kalte Daten unterteilt.', '',
               '| Architektur | Slot | SDRAM-Überlauf | Program-RAM-Überlauf |',
               '|---|---:|---:|---:|']
    for r in pool_results:
        if r['width'] == 320:
            pp = {x['region']: x for x in r['pools']}
            report.append(f'| {r["architecture"]} | {r["geometry_budget_bytes"]} B | {pp["sdram"]["overflow_bytes"]} B | {pp["cd_program_ram"]["overflow_bytes"]} B |')
    report += ['', '320 × 224 × 8 Bit braucht 72.192 B je Framebufferbank einschließlich 512 B Zeilentabelle. 256 × 224 braucht 57.856 B. Die Einsparung von 14.336 B je Bank und 20 % Pixelarbeit erzeugt keine SDRAM-Erweiterung; eine Bildratensteigerung wurde nicht gemessen.', '',
               '## VRAM-Schreibbelegung', '',
               'Die exakte Rechteckunion dedupliziert überschreibende GRPX-Writes von Basis + Abschnitt. Sie beschreibt berührte PS1-VRAM-Wörter; SYSTEM- und dynamische WPP/Sprite-Uploads, tatsächlich abgetastete Texel, endgültige Zielpaletten und zeitliche Liveness sind damit nicht erfasst.', '',
               '| Ladegruppe | Uploadsumme | Rechteckunion | Wiederholte Writes |',
               '|---|---:|---:|---:|']
    for r in summary['prioritized_vram']:
        report.append(f'| {r["area"]}/{r["group"]} | {r["upload_bytes"]} B | {r["touched_union_bytes"]} B | {r["repeated_write_bytes"]} B |')
    report += ['', 'Die obersten 32 VRAM-Zeilen werden separat ausgegeben; die Lage allein klassifiziert sie nicht vollständig als tatsächlich verwendete Paletten.', '',
               '## Freigabe und I/O', '',
               f'Der synthetische Zellenlauf verarbeitet {len(lifecycle)} Snapshots mit echten Chunk-IDs. Nicht mehr referenzierte Chunks werden vor neuen Allokationen freigegeben; benötigte prefetched Chunks bleiben erhalten. Am Gruppenwechsel bleiben keine Daten der alten Gruppe liegen, nach Abschluss bleiben {final["resident_bytes"]} B. Permanente ROM-Kategorien sind im eigenen ROM-Pool reserviert; dynamische Referenzbindungen des Originals sind noch ungemessen.', '',
               'Die Transportsimulation fragmentiert Transfers rechnerisch in höchstens 32 KiB auf der Program-/Word-RAM-Seite und kopiert sie in höchstens 8-KiB-Teilfragmenten durch die separat reservierten 12 KiB SDRAM-Transferpuffer. Alle Dekodierpuffer und beide getrennten 128-KiB-Word-RAM-Banken bleiben zusätzlich reserviert. Es wird keine direkte SH2-Adressierbarkeit des Program RAM angenommen. Kein Hardware-Transfer wurde ausgeführt.', '',
               'Geschätzte Szenarien: 100 KiB/s effektive oder idealisierte 150 KiB/s 1x-Mode-1-Datenrate (75 Sektoren/s × 2048 B), 24 KiB/s PCM-Stromkonkurrenz, 500 oder 150 ms Seek; CDDA wird für Datenzugriffe unterbrochen und erhält zusätzlich 500 ms Wiederanlauf. 150 KiB/s ist eine theoretische sequenzielle Obergrenze, kein gemessener nachhaltiger Durchsatz. Gleichzeitige ununterbrochene CDDA-Wiedergabe und zufällige Datenzugriffe werden nicht vorausgesetzt. `io_scenarios.csv` trennt Originaldatei-Ladehüllen von konvertierter Geometrie allein; sie sind keine komplette Zielformat-Disc.', '',
               '`cell_io.csv` nennt nötige Transferzeit pro synthetischem Zellwechsel, aber keine eingehaltenen Fristen: reale Kamerageschwindigkeit/Verweildauer fehlen. Gebietswechsel dürfen Ladepausen verwenden. Monolithisch expandierende Originalcontainer oberhalb 64 KiB passen nicht in das reservierte Dekompressionsfenster und müssen vorab unabhängig neu gepackt werden.', '',
               '## Offene Semantik und nächste Messung', '',
               '`open_issues.json` bindet AREA13/1, AREA15, AREA18/0 → AREA01/5 sowie dynamische Bindungen an den untersuchten statischen Stand. Die letzte Route bleibt unerwiesen. Endszene und Eventressourcen werden nicht als normale Kamera-/Exit-Tabelle interpretiert.', '',
               'Vor Phase-1-Freigabe: (1) echte PAL-Rev0-Laufzeitpfade samt dynamischen Instanzen tracen; (2) Kamera-PVS mit realen Winkel-/Eventhüllen nachweisen; (3) Word-RAM-Ownership und 4/8/16/32-KiB-Transfers inklusive gleichzeitiger Audioarbeit messen; (4) Linkermaps/Stacks prüfen; (5) 320/256-Breite bei gleicher Szene auf Hardware testen. 25 FPS entsprechen berechnet 40 ms, 20 FPS 50 ms pro Renderbild. Eine CPU-Aufteilung ist damit noch nicht entschieden.', '',
               '## Reproduktion', '',
               '```sh', 'python3 tools/phase0b_streaming.py',
               "python3 -m unittest discover -s tests -p 'test_streaming_phase0b.py' -v", '```', '',
               'Eingangshashes: `summary.json`. Vollständige Allokationen: `pool_scenarios.json`. Zellen/Gruppen: `cells.csv`, `groups.csv`. Ownership und I/O: `lifecycle.csv`, `cell_io.csv`, `io_scenarios.csv`.']
    (out/'STREAMING_REPORT.md').write_text('\n'.join(report)+'\n')
    return summary


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--resources', type=Path, default=ROOT/'reports/resources')
    p.add_argument('--geometry', type=Path, default=ROOT/'reports/geometry')
    p.add_argument('--budgets', type=Path, default=ROOT/'reports/memory_budget.json')
    p.add_argument('--fs', type=Path, default=ROOT/'generated/disc')
    p.add_argument('--out', type=Path, default=ROOT/'reports/streaming')
    a = p.parse_args()
    try:
        result = analyze(a.resources, a.geometry, a.budgets, a.fs, a.out)
    except (OSError, ValueError, KeyError) as e:
        p.exit(2, f'Streaming analysis failed: {e}\n')
    print(f'{result["section_count"]} static sections; {result["geometry_cell_count"]} synthetic cells; no gameplay trace')


if __name__ == '__main__':
    main()

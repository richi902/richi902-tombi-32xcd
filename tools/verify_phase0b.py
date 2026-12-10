#!/usr/bin/env python3
"""Recheck Phase-0B artifacts against their measured hashes; no recapture required.

This verifies reproducibility of retained evidence, not hardware correctness.
All game-derived artifacts are read only from local non-versioned locations.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys

from phase0b_geometry import decode_mesh, wmd_bytes
from phase0b_runtime import summarize
from phase0b_streaming import cell_cost, required_chunks

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def check(condition, message):
    if not condition:
        raise ValueError(message)


def verify(private, disc=ROOT/'generated/disc'):
    private = Path(private).resolve()
    check(not private.is_relative_to(ROOT), 'converted artifacts are inside repository')
    report = ROOT/'reports'
    geometry = json.loads((report/'geometry/summary.json').read_text())
    streaming = json.loads((report/'streaming/summary.json').read_text())
    for data in (geometry, streaming):
        for source in data['sources']:
            check(sha(ROOT/source['path']) == source['sha256'], 'stale source: '+source['path'])
    blocks = json.loads((report/'geometry/blocks.json').read_text())
    check(len(blocks) == geometry['blocks'] == 227, 'unexpected block coverage')
    check(len(geometry['groups']) == streaming['section_count'] == 134, 'unexpected section coverage')
    checked = set()
    for block in blocks:
        for layout, value in block['layouts'].items():
            key = block['source_sha256'], layout
            if key in checked:
                continue
            path = private/'blocks'/f'{key[0]}.{layout}.g0b'
            data = path.read_bytes()
            check(len(data) == value['bytes'] and sha(path) == value['sha256'], 'converted artifact changed: '+str(path))
            original = wmd_bytes(decode_mesh(data))
            check(len(original) == block['source_bytes'], 'reconstructed source size differs')
            check(hashlib.sha256(original).hexdigest() == key[0], 'reconstructed source SHA differs')
            checked.add(key)
    manifest = json.loads((private/'artifact_manifest.json').read_text())
    for row in manifest['files']:
        path = (private/row['path']).resolve()
        check(path.is_relative_to(private), 'artifact manifest path escapes root')
        check(path.stat().st_size == row['bytes'] and sha(path) == row['sha256'], 'private artifact changed: '+row['path'])
    with (report/'geometry/cells.csv').open() as f:
        cells = list(csv.DictReader(f))
    check(len(cells) == streaming['geometry_cell_count'] == 329, 'unexpected cell coverage')
    counts = {}
    for cell in cells:
        key = cell['area'], cell['group']
        counts[key] = counts.get(key, 0)+1
        check(sum(required_chunks(cell).values()) == int(cell['total_geometry_bytes']), 'chunk accounting differs')
    for budget in streaming['budgets']:
        bygroup = {}
        for cell in cells:
            key = cell['area'], cell['group']
            bygroup.setdefault(key, []).append(cell_cost(cell, counts[key], budget['bytes']))
        fits = sum(all(c['fits_geometry_slot'] for c in cc) for cc in bygroup.values())
        both = sum(all(c['fits_geometry_slot'] and c['fits_render_work_arrays'] for c in cc) for cc in bygroup.values())
        check(fits == budget['groups_all_sampled_cells_fit'], 'geometry fit totals differ')
        check(both == budget['groups_geometry_and_workspace_fit'], 'workspace fit totals differ')
    check(streaming['lifecycle']['final_resident_bytes'] == 0, 'model has retained end-of-run geometry')
    viewer = json.loads((report/'geometry/viewer.json').read_text())
    for row in viewer['sections']:
        payload = private/f"{row['area']}_{row['group']}"/'viewer.json'
        check(sha(payload) == row['input_sha256'], 'viewer input differs')
        check(row['comparison']['exact_coordinate_attribute_order_match'], 'viewer mismatches')
        for artifact in row['artifacts']:
            path = Path(artifact['path']).resolve()
            check(not path.is_relative_to(ROOT), 'viewer artifact inside repository')
            check(sha(path) == artifact['sha256'], 'viewer artifact changed')
    runtime = json.loads((report/'runtime/measurements.json').read_text())
    trace = ROOT/runtime['raw_trace']
    check(sha(trace) == runtime['raw_trace_sha256'], 'runtime trace changed')
    with trace.open() as f:
        rows = [json.loads(line) for line in f]
    check(summarize(rows)['groups'] == runtime['groups'], 'runtime statistics do not reproduce')
    coverage = json.loads((report/'runtime/coverage_master.json').read_text())
    check(len(coverage['groups']) == 134, 'incomplete explicit runtime coverage')
    camera = json.loads((report/'runtime/camera_viewer.json').read_text())
    check(camera['trace_sha256'] == runtime['raw_trace_sha256'], 'camera trace differs')
    for segment in camera['segments']:
        check(segment['world_overlay_applied'] is False, 'unverified world camera overlay')
        for artifact in segment['artifacts']:
            path = Path(artifact['path']).resolve()
            check(not path.is_relative_to(ROOT), 'camera artifact inside repository')
            check(sha(path) == artifact['sha256'], 'camera artifact changed')
    build = json.loads((report/'runtime/reference_build.json').read_text())
    ref = Path(build['reference_path'])
    for source in camera['source_evidence']:
        check(sha(ref/source['path']) == source['sha256'], 'camera source interpretation differs')
    for program in build['programs']:
        original = (Path(disc)/program['original']).read_bytes()
        linked = (ref/'build/sces01331r0/full'/Path(program['original']).name).read_bytes()
        check(original == linked, 'reference link differs: '+program['program'])
        check(hashlib.sha1(original).hexdigest() == program['expected_sha1'], 'reference profile differs')
    check(build['byte_identical_links'] == len(build['programs']) == 26, 'reference coverage differs')
    return {'status': 'PASS', 'evidence': 'berechnet_from_retained_local_artifacts',
            'geometry_blocks': len(blocks), 'unique_converted_layout_files': len(checked),
            'private_artifacts_hashed': len(manifest['files']), 'sections': len(geometry['groups']),
            'synthetic_cells': len(cells), 'viewer_groups': len(viewer['sections']),
            'runtime_tables_recomputed': sum(row['event'] == 'frame' for row in rows),
            'observed_scroll_segments_hashed': len(camera['segments']),
            'reference_programs_byte_equal': len(build['programs']),
            'limitations': ['No new gameplay execution or hardware validation.',
                            'Unavailable native execution and unknown liveness remain unknown.',
                            'Unit tests and repository safety are separate checks.']}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--geometry-private', type=Path, required=True)
    p.add_argument('--disc', type=Path, default=ROOT/'generated/disc')
    p.add_argument('--out', type=Path, default=ROOT/'reports/PHASE_0B_VERIFICATION.json')
    a = p.parse_args()
    try:
        result = verify(a.geometry_private, a.disc)
    except (ValueError, KeyError, OSError) as exc:
        result = {'status': 'FAIL', 'error': str(exc)}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(result, indent=2, sort_keys=True)+'\n')
    print(json.dumps(result))
    return 0 if result['status'] == 'PASS' else 1


if __name__ == '__main__':
    sys.exit(main())

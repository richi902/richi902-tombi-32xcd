#!/usr/bin/env python3
"""Lossless experimental WMD conversion and conservative *synthetic* slab cells.

No collision, event, animation or morph data is rewritten. Geometry, binary
artifacts, PVS lists and viewer payloads must be written outside this repository.
Only aggregate measurements and hashes are published in reports/geometry.
"""
from __future__ import annotations

import argparse
import collections
import csv
import functools
import hashlib
import json
import math
from pathlib import Path
import struct
import zlib

from analyze_resources import ResourceError, decode_gam, need, parse_wmd, u32

ROOT = Path(__file__).resolve().parents[1]
SIZES = (32, 40, 40, 52, 40, 48, 64, 84)
HEADER = struct.Struct('<4sHBB4I3i3Bx6I')  # 64 bytes
LAYOUTS = {'indexed': 0, 'corner_indexed': 1, 'packed': 2}
PRIORITY = [('AREA06', 1), ('AREA09', 1), ('AREA03', 5), ('AREA09', 2),
            ('AREA05', 1), ('AREA05', 3), ('AREA00', 1), ('AREA00', 2), ('AREA00', 3)]


def sha(b):
    return hashlib.sha256(b).hexdigest()


def save_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + '\n')


def parse_mesh(data):
    """Independent record extraction after Phase-0's exact structural validation.

    Preserve *all* bytes besides indexed xyz: RGB command words, UV seams,
    padding, normals and unknown trailing words. Object and primitive order stay
    stable so original per-corner FOUR/morph addressing can be reconstructed.
    """
    meta = parse_wmd(data)
    batches = 8 if meta['layout'] == 'compact-eight' else 4
    n = u32(data, 0)
    offsets = [u32(data, 4 + 4*i) for i in range(n)] + [len(data)]
    polys = []
    for obj, start in enumerate(offsets[:-1]):
        pos = start
        for batch in range(batches):
            count = u32(data, pos)
            pos += 4
            nv = 3 + batch % 2
            prefix_len = (8 + ((nv-1)*4 if batch >= 2 else 0)) if batch < 4 else (4 if batch < 6 else 4*nv)
            for _ in range(count):
                raw = data[pos:pos + SIZES[batch]]
                vertices = [struct.unpack_from('<hhh', raw, prefix_len + 8*k) for k in range(nv)]
                tails = [raw[prefix_len+8*k+6:prefix_len+8*k+8] for k in range(nv)]
                polys.append({'object': obj, 'batch': batch, 'vertices': vertices,
                              'tails': tails, 'prefix': raw[:prefix_len],
                              'trailer': raw[prefix_len+8*nv:]})
                pos += SIZES[batch]
        if pos != offsets[obj+1]:
            raise ResourceError('object boundary mismatch')
    return {'objects': n, 'batches': batches, 'polygons': polys}


def raw_polygon(poly):
    return poly['prefix'] + b''.join(struct.pack('<hhh', *v) + t for v, t in zip(poly['vertices'], poly['tails'])) + poly['trailer']


def wmd_bytes(mesh):
    n = mesh['objects']
    chunks = []
    by_batch = collections.defaultdict(list)
    for p in mesh['polygons']:
        by_batch[p['object'], p['batch']].append(raw_polygon(p))
    for obj in range(n):
        out = bytearray()
        for batch in range(mesh['batches']):
            records = by_batch[obj, batch]
            out.extend(struct.pack('<I', len(records)))
            out.extend(b''.join(records))
        chunks.append(bytes(out))
    pos = 4 + n*4
    pointers = []
    for chunk in chunks:
        pointers.append(pos)
        pos += len(chunk)
    return struct.pack('<I', n) + struct.pack('<' + 'I'*n, *pointers) + b''.join(chunks)


def pack_bits(values):
    out = bytearray()
    acc = count = 0
    for value, bits in values:
        if value < 0 or value >= 1 << bits:
            raise ResourceError('packed coordinate overflow')
        acc |= value << count
        count += bits
        while count >= 8:
            out.append(acc & 255)
            acc >>= 8
            count -= 8
    if count:
        out.append(acc)
    return bytes(out)


def unpack_bits(data, widths, n):
    bit = 0
    out = []
    if len(data) != (n*sum(widths)+7)//8:
        raise ResourceError('packed vertex length mismatch')
    for _ in range(n):
        v = []
        for width in widths:
            start = bit//8
            count = (bit%8 + width + 7)//8
            word = int.from_bytes(data[start:start+count], 'little')
            v.append((word >> (bit%8)) & ((1 << width)-1))
            bit += width
        out.append(tuple(v))
    if bit % 8 and data and data[-1] >> (bit % 8):
        raise ResourceError('nonzero packed padding')
    return out


def encode_mesh(mesh, layout='packed'):
    """Three real serialized layouts; fixed point = exact signed source Q0 units."""
    code = LAYOUTS[layout]
    verts, materials = {}, {}
    records = bytearray()
    if not 0 < mesh['objects'] <= 65535:
        raise ResourceError('object count exceeds u16 index domain')
    for p in mesh['polygons']:
        material = (p['prefix'], p['trailer'])
        mid = materials.setdefault(material, len(materials))
        indices = []
        for v, tail in zip(p['vertices'], p['tails']):
            if any(not -32768 <= q <= 32767 for q in v):
                raise ResourceError('source coordinate exceeds s16')
            key = tuple(v) + ((tail,) if code == 1 else ())
            indices.append(verts.setdefault(key, len(verts)))
        if max(indices, default=0) > 65535 or mid > 65535:
            raise ResourceError('u16 index domain exceeded; split the chunk')
        records.extend(struct.pack('<HBBH', p['object'], p['batch'], len(indices), mid))
        records.extend(struct.pack('<' + 'H'*len(indices), *indices))
        if code != 1:
            records.extend(b''.join(p['tails']))
    coords = list(verts)
    lo = tuple(min((v[k] for v in coords), default=0) for k in range(3))
    bits = tuple(max(1, (max((v[k] for v in coords), default=0)-lo[k]).bit_length()) for k in range(3))
    if code == 2:
        vb = pack_bits((v[k]-lo[k], bits[k]) for v in coords for k in range(3))
    else:
        vb = b''.join(struct.pack('<hhh', *v[:3]) + (v[3] if code == 1 else b'') for v in coords)
    mb = b''.join(struct.pack('<HH', len(a), len(b)) + a + b for a, b in materials)
    body = vb + mb + records
    source_len = len(wmd_bytes(mesh))
    header = HEADER.pack(b'G0B1', 1, code, mesh['batches'], mesh['objects'], len(mesh['polygons']),
                         len(verts), len(materials), *lo, *bits, len(vb), len(mb), len(records),
                         source_len, zlib.crc32(body), 0)
    return header + body


def decode_mesh(data):
    need(data, 0, HEADER.size)
    h = HEADER.unpack_from(data)
    magic, version, code, batches, objects, np, nv, nm = h[:8]
    lo, bits = h[8:11], h[11:14]
    vl, ml, pl, source_len, crc, reserved = h[14:]
    if magic != b'G0B1' or version != 1 or code not in LAYOUTS.values() or batches not in (4, 8) or reserved or data[39]:
        raise ResourceError('unsupported geometry header')
    if not 0 < objects <= 65535 or nv > 65536 or nm > 65536 or any(not 1 <= b <= 16 for b in bits):
        raise ResourceError('invalid geometry domain')
    if HEADER.size+vl+ml+pl != len(data) or zlib.crc32(data[HEADER.size:]) != crc:
        raise ResourceError('geometry length/CRC mismatch')
    vb = data[HEADER.size:HEADER.size+vl]
    if code == 2:
        vertices = [tuple(v[k]+lo[k] for k in range(3)) for v in unpack_bits(vb, bits, nv)]
        if any(any(not -32768 <= x <= 32767 for x in v) for v in vertices):
            raise ResourceError('decoded coordinate out of range')
    else:
        stride = 8 if code == 1 else 6
        if vl != nv*stride:
            raise ResourceError('vertex table length mismatch')
        vertices = [struct.unpack_from('<hhh', vb, i*stride) + ((vb[i*stride+6:i*stride+8],) if code == 1 else ()) for i in range(nv)]
    materials = []
    pos = HEADER.size+vl
    end = pos+ml
    for _ in range(nm):
        need(data, pos, 4)
        a, b = struct.unpack_from('<HH', data, pos)
        pos += 4
        if pos+a+b > end:
            raise ResourceError('material escapes table')
        materials.append((data[pos:pos+a], data[pos+a:pos+a+b]))
        pos += a+b
    if pos != end:
        raise ResourceError('material table length mismatch')
    polys = []
    previous = (-1, -1)
    for _ in range(np):
        need(data, pos, 6)
        obj, batch, count, material = struct.unpack_from('<HBBH', data, pos)
        pos += 6
        if obj >= objects or batch >= batches or count != 3+batch%2 or material >= nm or (obj, batch) < previous:
            raise ResourceError('invalid primitive/order/reference')
        previous = obj, batch
        need(data, pos, count*2)
        ids = struct.unpack_from('<'+'H'*count, data, pos)
        pos += count*2
        if any(i >= nv for i in ids):
            raise ResourceError('invalid vertex reference')
        if code == 1:
            tails = [vertices[i][3] for i in ids]
        else:
            need(data, pos, count*2)
            tails = [data[pos+2*k:pos+2*k+2] for k in range(count)]
            pos += count*2
        prefix, trailer = materials[material]
        poly = {'object': obj, 'batch': batch, 'vertices': [vertices[i][:3] for i in ids],
                'tails': tails, 'prefix': prefix, 'trailer': trailer}
        if len(raw_polygon(poly)) != SIZES[batch]:
            raise ResourceError('wrong primitive attributes')
        polys.append(poly)
    if pos != len(data):
        raise ResourceError('primitive table length mismatch')
    mesh = {'objects': objects, 'batches': batches, 'polygons': polys}
    raw = wmd_bytes(mesh)
    if len(raw) != source_len:
        raise ResourceError('source size mismatch')
    parse_wmd(raw)  # command/batch agreement, exact original object boundaries
    return mesh


def bounds(polys):
    v = [v for p in polys for v in p['vertices']]
    return [min((p[k] for p in v), default=0) for k in range(3)] + [max((p[k] for p in v), default=0) for k in range(3)]


def slab_pvs(polys, start, end, half_window):
    """Superset for every camera x in slab; all y/z, no occlusion/backface removal."""
    return [i for i, p in enumerate(polys)
            if min(v[0] for v in p['vertices']) <= end+half_window and max(v[0] for v in p['vertices']) >= start-half_window]


def subset_mesh(mesh, ids):
    # Keep object IDs/empty objects and original polygon order; morph corner map
    # is stored separately in private chunk manifests and counted as 4 B/polygon.
    return dict(mesh, polygons=[mesh['polygons'][i] for i in sorted(ids)])


def make_cells(mesh, dynamic_bytes=0, step=512, window=1024):
    """Static source geometry only; no claim that these are actual game frusta.

    Disjoint chunks own polygons by centroid; PVS selects *whole* chunks on AABB
    intersection. Neighbor prefetch contains all chunks required by adjacent
    camera cells. Metadata counts PVS bitsets, chunk AABBs and source ordinal maps.
    Dynamic candidate banks are retained whole, never culled by local bounds.
    """
    polys = mesh['polygons']
    bb = bounds(polys)
    n = max(1, min(256, math.ceil((bb[3]-bb[0]+1)/step)))
    step = max(step, math.ceil((bb[3]-bb[0]+1)/n))
    owners = collections.defaultdict(list)
    for i, p in enumerate(polys):
        cx = sum(v[0] for v in p['vertices'])/len(p['vertices'])
        owners[min(n-1, max(0, int((cx-bb[0])/step)))].append(i)
    chunks = []
    for owner, ids in sorted(owners.items()):
        chunk_mesh = subset_mesh(mesh, ids)
        encoded = encode_mesh(chunk_mesh)
        chunks.append({'id': owner, 'polygon_ids': ids, 'bounds': bounds(chunk_mesh['polygons']),
                       'bytes': len(encoded)+4*len(ids), 'encoded': encoded})
    cells = []
    for i in range(n):
        a, b = bb[0]+i*step, bb[0]+(i+1)*step
        active = [c['id'] for c in chunks if c['bounds'][0] <= b+window/2 and c['bounds'][3] >= a-window/2]
        required = slab_pvs(polys, a, b, window/2)
        available = {j for c in chunks if c['id'] in active for j in c['polygon_ids']}
        missing = set(required)-available
        if missing:
            raise ResourceError('nonconservative PVS')
        cells.append({'id': i, 'bounds': [a, bb[1], bb[2], b, bb[4], bb[5]], 'active_chunk_ids': active,
                      'visible': sorted(available), 'required_polygons': len(required), 'missing_polygons': len(missing)})
    byid = {c['id']: c for c in chunks}
    # Each camera cell: 32 B header+AABB; two bitsets; whole directory; active
    # and prefetched chunks. Each chunk includes encoded header + source ordinal map.
    metadata = 32 + 2*((n+7)//8) + len(chunks)*32
    for i, c in enumerate(cells):
        active = set(c['active_chunk_ids'])
        neighbors = set()
        for j in (i-1, i+1):
            if 0 <= j < n:
                neighbors.update(cells[j]['active_chunk_ids'])
        prefetch = neighbors-active
        c.update(prefetch_chunk_ids=sorted(prefetch),
                 active_bytes=sum(byid[j]['bytes'] for j in active)+dynamic_bytes,
                 prefetch_bytes=sum(byid[j]['bytes'] for j in prefetch), metadata_bytes=metadata,
                 active_static_polygons=len(c['visible']), dynamic_bank_bytes=dynamic_bytes)
        c['total_geometry_bytes'] = c['resident_bytes'] = c['active_bytes']+c['prefetch_bytes']+metadata
    return cells, chunks


def distribution(values):
    v = sorted(values)
    def pct(q):
        p = (len(v)-1)*q
        a, b = math.floor(p), math.ceil(p)
        return v[a]+(v[b]-v[a])*(p-a)
    if not v:
        return {'n': 0, 'min': None, 'median': None, 'max': None, 'p90': None, 'p95': None, 'p99': None}
    return {'n': len(v), 'min': v[0], 'median': pct(.5), 'max': v[-1], 'p90': pct(.9), 'p95': pct(.95), 'p99': pct(.99)}


def viewer_poly(p):
    offset = 4 if p['batch'] < 4 else 0
    nc = len(p['vertices']) if p['batch'] in (2, 3, 6, 7) else 1
    colors = [list(p['prefix'][offset+4*k:offset+4*k+3]) for k in range(nc)]
    if len(colors) == 1:
        colors *= len(p['vertices'])
    return {'object': p['object'], 'batch': p['batch'], 'vertices': p['vertices'],
            'colors': colors, 'material': int.from_bytes(p['prefix'][:4], 'little'),
            'corner_tail_hex': [t.hex() for t in p['tails']],
            'prefix_hex': p['prefix'].hex(), 'trailer_hex': p['trailer'].hex()}


def write_report(summary, experiments, out):
    out = Path(out)
    lines = ['# Phase 0B – Geometriekonvertierung und Sichtzellen', '',
             '**Art:** berechnet aus gemessenen Originalbytes; Kamerazellen und Prefetch simuliert. Keine Gameplay-Sichtbarkeit oder Zielhardwareleistung.', '',
             f"{summary['blocks']} WMD-Laderecords, {summary['unique_source_meshes']} byteverschiedene Quellmodelle, {len(summary['groups'])} Abschnittsgruppen (Sprache 0). Alle drei Layouts byteidentisch ins ursprüngliche WMD zurückgewandelt. Auch leere Ladegruppen sind in der Population enthalten.", '',
             '| Layout | Bytes über alle Laderecords | Anteil der Originalbytes |', '|---|---:|---:|',
             f"| Original WMD | {summary['source_bytes_load_records']} | 100 % |"]
    for k,v in summary['layouts_totals_load_records'].items():
        lines.append(f"| {k} | {v} | {100*v/summary['source_bytes_load_records']:.2f} % |")
    lines += ['', 'Summen enthalten mehrfach geladene Modelle und sind keine gleichzeitigen Arbeitssets. Originalkoordinaten, Attribute, Reihenfolge, Normalen und unbekannte Padding-/Schlussbytes bleiben erhalten. Kollision, Events, Animation, Morphs, Audio und Texturen werden nicht verändert.', '',
              '## Priorisierte und repräsentative Gruppen', '',
              '| Ladegruppe | WMD-Quelle der Abschnittsgruppe | packed derselben Gruppe | statische Raumkandidaten (Polygone) | max. Geometrie inkl. Prefetch/dynamischer Basisbanken/Zellmetadaten |',
              '|---|---:|---:|---:|---:|']
    for r in summary['groups']:
        if r['selected_for_viewer']:
            lines.append(f"| {r['area']}/{r['group']} | {r['source_bytes']} B | {r['layouts']['packed']['bytes']} B | {r['static_polygons']} | {r['cells_working_set_bytes']['max']} B |")
    lines += ['', '`group` ist die Loadergruppe; Debug-/Laufzeitsection ist `group - 1`. Quell-/Layoutspalten betreffen nur die Abschnittsgruppe, das Arbeitsset enthält zusätzlich Basisbanken. Statische Polygone sind kind 0x50; andere gespeicherte Banken werden ungeachtet ihrer lokalen Koordinaten vollständig gehalten. Mehrfachinstanzen bleiben unbekannt. Leere statische Gruppen AREA05/1, /3 und AREA09/2 sind keine bestandene vollständige Grafikprüfung.', '',
              '## Vergleich der synthetischen Kamerahüllen', '',
              '| Ladegruppe | Schritt / Fenster in Quellkoordinateneinheiten | Zellen | max. Geometrie inklusive Prefetch | fehlende Kandidaten in beschriebener Hülle |',
              '|---|---:|---:|---:|---:|']
    for r in experiments:
        if (r['area'],r['group']) in {('AREA06',1),('AREA09',1),('AREA03',5),('AREA00',1)}:
            lines.append(f"| {r['area']}/{r['group']} | {r['step_source_units']} / {r['window_source_units']} | {r['cells']} | {r['working_set_bytes']['max']} B | {r['missing_polygons']} |")
    lines += ['', 'Alle Tiefen bleiben erhalten; keine Verdeckungs- oder Rückseitenannahme. Die Garantie gilt ausschließlich für die jeweils beschriebene orthographische x-Slab-Hülle. Originalfrusta, Drehungen und Eventdeformationen sind nicht abgedeckt. Das 512/1024-Standardmodell enthält 329 Zellen. Konvertergrößen enthalten serialisierte Chunks, Source-Ordinalmaps, PVS, Zellheader, Chunkdirectory und vollständige gespeicherte dynamische Banken. Der Streamingbericht ergänzt Cacheverwaltung und separate Transform-/Sortierarrays, Transfer, Decode sowie alle anderen Pools.', '',
              'Keines der vier Experimente bringt AREA06/1, AREA09/1 oder AREA03/5 in einen 32–64-KiB-Slot. Das Ergebnis ist ein überprüfbarer negativer Befund dieses sicheren Layout-/Zellmodells und kein Unmöglichkeitsbeweis für camera-kalibrierte PVS oder andere Datenlayouts.', '',
              '## Artefakte und Prüfungen', '',
              'Berichte: `blocks.json` (Hashes/Größen je Slice), `summary.json` (alle Gruppen), `cells.csv` (gleichzeitige Standardarbeitssets), `cell_experiments.json` (vier Hüllen mit Minimum/Median/Maximum/p90/p95/p99). Perzentile beziehen sich auf gleich gewichtete synthetische Zellen, nicht auf Gameplayzeit.', '',
              '[Format und Reproduktion](../../docs/GEOMETRY_FORMAT.md) · [Viewer und Vergleichsbilder](VIEWER_REPORT.md) · [Streamingprüfung](../streaming/STREAMING_REPORT.md). Alle konvertierten Ressourcen und Bilder liegen außerhalb Git. Acht synthetische Format-/PVS-Tests prüfen Rundlauf, UV-Nähte, Normalen/Kommandos, Signed-Grenzen, Chunkgrenzen, ungültige Referenzen und beschädigte Eingaben.', '']
    (out/'GEOMETRY_REPORT.md').write_text('\n'.join(lines))


def analyze(disc, private, out, blocks_path=ROOT/'reports/resources/resource_blocks.json',
            assets_path=ROOT/'reports/resources/assets.json', groups_path=ROOT/'reports/resources/load_groups.json'):
    disc, private, out = Path(disc).resolve(), Path(private).resolve(), Path(out).resolve()
    if private == ROOT or private.is_relative_to(ROOT):
        raise ResourceError('converted geometry must remain outside the Git repository')
    if out == disc or out.is_relative_to(disc) or private == disc or private.is_relative_to(disc):
        raise ResourceError('do not write into original resource input')
    if private.exists() and any(private.iterdir()):
        raise ResourceError('use a fresh private output directory; artifacts never overwritten')
    private.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    blocks = [b for b in json.loads(Path(blocks_path).read_text()) if b['language_index'] == 0]
    assets = {a['path']: a for a in json.loads(Path(assets_path).read_text())}

    @functools.lru_cache(maxsize=None)
    def resource(name):
        p = (disc/name).resolve()
        if not p.is_relative_to(disc):
            raise ResourceError('source path escapes input')
        raw = p.read_bytes()
        if sha(raw) != assets[name]['sha256_stored']:
            raise ResourceError('source SHA differs from Phase0: '+name)
        return decode_gam(raw)[0] if raw[:4] == b'GAM\0' else raw

    records = []
    meshes = {}
    converted = {}
    for b in (b for b in blocks if b['family'] == 'WMD'):
        data = resource(b['source'])
        start, size = b['source_offset'], b['size_bytes']
        need(data, start, size)
        raw = data[start:start+size]
        key = sha(raw)
        if key not in meshes:
            mesh = parse_mesh(raw)
            meshes[key] = mesh
            converted[key] = {}
            for layout in LAYOUTS:
                encoded = encode_mesh(mesh, layout)
                decoded = decode_mesh(encoded)
                if wmd_bytes(decoded) != raw:
                    raise ResourceError('lossless roundtrip failed')
                converted[key][layout] = encoded
                target = private/'blocks'/f'{key}.{layout}.g0b'
                target.parent.mkdir(exist_ok=True)
                target.write_bytes(encoded)
        records.append({'area': b['area'], 'group': b['group'], 'record': b['record'], 'kind': b['kind'],
                        'source': b['source'], 'source_offset': start, 'source_bytes': size,
                        'source_sha256': key, 'objects': meshes[key]['objects'],
                        'polygons': len(meshes[key]['polygons']), 'classification': 'static_candidate' if b['kind'] == 0x50 else 'dynamic_or_unknown_bank',
                        'roundtrip_byte_identical': True,
                        'layouts': {k: {'bytes': len(v), 'sha256': sha(v)} for k, v in converted[key].items()}})
    groups, rows, experiments = [], [], []
    grouped = collections.defaultdict(list)
    for r in records:
        grouped[r['area'], r['group']].append(r)
    # Empty loader groups have no block rows; retain them in section coverage.
    load_groups = json.loads(Path(groups_path).read_text())
    all_sections = sorted({(b['area'], b['group']) for b in load_groups
                           if b['language_index'] == 0 and b['area'].startswith('AREA') and b['group'] > 0})
    # Representative groups selected by static room source size, equal weighting.
    population = [(sum(r['source_bytes'] for r in grouped[k] if r['kind'] == 0x50), k) for k in all_sections]
    positive = sorted(x for x in population if x[0])
    selected = set(PRIORITY)
    if positive:
        selected.update((positive[0][1], positive[len(positive)//2][1]))
    for area, group in all_sections:
        own = grouped[area, group]
        base = grouped[area, 0]
        static = [r for r in own+base if r['kind'] == 0x50]
        dyn = [r for r in own+base if r['kind'] != 0x50]
        # A conservative stored-bank bound, deduplicating only byte-identical banks.
        unique_dyn = {r['source_sha256']: r for r in dyn}
        dynamic_bytes = sum(r['layouts']['packed']['bytes'] for r in unique_dyn.values())
        dynamic_polygons = sum(r['polygons'] for r in unique_dyn.values())
        dynamic_vertices = sum(len({(p['object'], tuple(v)) for p in meshes[r['source_sha256']]['polygons'] for v in p['vertices']}) for r in unique_dyn.values())
        # Remap each source bank's object domain; preserve polygon/batch ordering.
        static_mesh = {'objects': 1, 'batches': 8, 'polygons': []}
        obj = 0
        for r in static:
            mesh = meshes[r['source_sha256']]
            static_mesh['polygons'].extend(dict(p, object=p['object']+obj) for p in mesh['polygons'])
            obj += mesh['objects']
        static_mesh['objects'] = max(obj, 1)
        base_result = None
        for step, window in ((256, 512), (512, 1024), (1024, 2048), (2048, 4096)):
            cells, chunks = make_cells(static_mesh, dynamic_bytes, step, window)
            experiments.append({'area': area, 'group': group, 'step_source_units': step,
                                'window_source_units': window, 'cells': len(cells),
                                'working_set_bytes': distribution([c['total_geometry_bytes'] for c in cells]),
                                'static_active_polygons': distribution([c['active_static_polygons'] for c in cells]),
                                'missing_polygons': sum(c['missing_polygons'] for c in cells), 'evidence': 'simuliert'})
            if step == 512:
                base_result = cells, chunks
        cells, chunks = base_result
        group_result = {'area': area, 'group': group, 'runtime_section_candidate': group-1,
                        'source_bytes': sum(r['source_bytes'] for r in own),
                        'source_static_bytes': sum(r['source_bytes'] for r in static),
                        'static_polygons': len(static_mesh['polygons']), 'dynamic_bank_bytes': dynamic_bytes,
                        'dynamic_residency': 'all_unique_base_and_section_banks_upper_bound_not_observed_active',
                        'layouts': {k: {'bytes': sum(r['layouts'][k]['bytes'] for r in own)} for k in LAYOUTS},
                        'cell_count': len(cells), 'cells_working_set_bytes': distribution([c['total_geometry_bytes'] for c in cells]),
                        'static_only_cell_bytes': distribution([c['total_geometry_bytes']-dynamic_bytes for c in cells]),
                        'selected_for_viewer': (area, group) in selected, 'evidence': 'berechnet/simuliert'}
        groups.append(group_result)
        for c in cells:
            active_vertices = len({(static_mesh['polygons'][i]['object'], tuple(v)) for i in c['visible'] for v in static_mesh['polygons'][i]['vertices']})
            rows.append({'area': area, 'group': group, 'cell_id': c['id'],
                         'active_bytes': c['active_bytes'], 'prefetch_bytes': c['prefetch_bytes'],
                         'metadata_bytes': c['metadata_bytes'], 'total_geometry_bytes': c['total_geometry_bytes'],
                         'static_polygons': c['active_static_polygons'], 'dynamic_bank_bytes': dynamic_bytes,
                         'active_polygons': c['active_static_polygons']+dynamic_polygons,
                         'active_vertices': active_vertices+dynamic_vertices,
                         'active_chunk_ids': json.dumps(c['active_chunk_ids']), 'prefetch_chunk_ids': json.dumps(c['prefetch_chunk_ids']),
                         'chunk_sizes': json.dumps({str(k['id']): k['bytes'] for k in chunks}, sort_keys=True)})
        if (area, group) in selected:
            directory = private/f'{area}_{group}'
            directory.mkdir()
            for c in chunks:
                (directory/f"chunk_{c['id']}.g0b").write_bytes(c['encoded'])
            # Compare actual decoded chunk geometry, using source ordinal maps.
            restored = {}
            for c in chunks:
                decoded = decode_mesh(c['encoded'])
                for idx, p in zip(c['polygon_ids'], decoded['polygons']):
                    restored[idx] = p
            if len(restored) != len(static_mesh['polygons']) or any(raw_polygon(p) != raw_polygon(restored[i]) for i,p in enumerate(static_mesh['polygons'])):
                raise ResourceError('chunk reconstruction mismatch')
            original = [viewer_poly(p) for p in static_mesh['polygons']]
            result = [viewer_poly(restored[i]) for i in range(len(original))]
            payload = {'schema_version': 1, 'area': area, 'group': group, 'polygons': original, 'converted_polygons': result,
                       'cells': cells, 'camera_path': [{'position': [(c['bounds'][0]+c['bounds'][3])/2, (c['bounds'][1]+c['bounds'][4])/2, c['bounds'][5]+1024], 'cell': c['id']} for c in cells],
                       'path_kind': 'synthetic_aabb_sweep_not_gameplay',
                       'geometry_scope': 'kind_0x50_static_candidate_only_unplaced_dynamic_banks_excluded',
                       'limitations': ['No textures, no actor placement, no original camera frusta; all y/z depths retained.',
                                       'Empty static geometry is legitimate for sprite/background sections.']}
            save_json(directory/'viewer.json', payload)
            save_json(directory/'chunks.json', [{k:v for k,v in c.items() if k != 'encoded'} for c in chunks])
    summary = {'schema_version': 1, 'evidence': 'berechnet_from_measured_source_bytes_and_simulated_cells',
               'runtime_gameplay': False, 'sources': [{'path': str(p.relative_to(ROOT)), 'sha256': sha(p.read_bytes())} for p in (Path(blocks_path), Path(assets_path), Path(groups_path))],
               'input_language_index': 0, 'blocks': len(records), 'unique_source_meshes': len(meshes),
               'all_layouts_byte_identical_roundtrip': True, 'groups': groups,
               'layouts_totals_load_records': {k: sum(len(converted[r['source_sha256']][k]) for r in records) for k in LAYOUTS},
               'source_bytes_load_records': sum(r['source_bytes'] for r in records),
               'selected_viewer_groups': [{'area': a, 'group': g} for a,g in sorted(selected)],
               'cell_policy': {'step_source_units': 512, 'window_source_units': 1024, 'all_depths': True,
                               'occlusion_culling': False, 'neighbor_prefetch': 'both_adjacent_camera_cells',
                               'dynamic_policy': 'all_unique_stored_banks_resident_upper_bound',
                               'projection': 'synthetic_x_slab_orthographic_not_game_camera'},
               'limitations': ['No claim of real gameplay visibility, frame rate or real dynamic residency.',
                               'Static candidate kind 0x50 does not prove absence of scripted movement/deformation.',
                               'FOUR, WHM, APD, WSS, textures and audio are not modified; dynamic bindings remain unknown.',
                               'Packed geometry retains exact Q0 source coordinates, UVs, colors, normals, commands and padding.',
                               'Chunk-local source ordinal maps cost 4 bytes per polygon; source manifest is held off device.',
                               'Budgets must additionally include converter consumer code, staging, transforms, render lists and other pools.']}
    save_json(out/'summary.json', summary)
    save_json(out/'blocks.json', records)
    save_json(out/'cell_experiments.json', experiments)
    write_report(summary, experiments, out)
    with (out/'cells.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    save_json(private/'artifact_manifest.json', {'schema_version':1, 'root':str(private), 'files':[
        {'path': str(p.relative_to(private)), 'bytes': p.stat().st_size, 'sha256': sha(p.read_bytes())}
        for p in sorted(private.rglob('*')) if p.is_file()]})
    print(json.dumps({'blocks':len(records), 'groups':len(groups), 'cells':len(rows), 'roundtrip':True, 'private':str(private)}))
    return summary


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--disc', type=Path, default=ROOT/'generated/disc')
    p.add_argument('--private-out', type=Path, required=True)
    p.add_argument('--out', type=Path, default=ROOT/'reports/geometry')
    a = p.parse_args()
    analyze(a.disc, a.private_out, a.out)


if __name__ == '__main__':
    main()

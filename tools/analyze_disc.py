#!/usr/bin/env python3
"""Local-only ISO9660/PS-X inventory. Standard library; never execute disc code.

ISO file bytes (2048-byte logical view) are not decompressed bytes or live RAM.
For raw Mode2 Form2, --extract also writes complete .sectors2352 companions.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path, PurePosixPath
import re
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
SYNC = b'\x00' + b'\xff' * 10 + b'\x00'

class FormatError(ValueError):
    pass

def digest_file(path):
    hs = {k: hashlib.new(k) for k in ('md5', 'sha1', 'sha256')}
    with path.open('rb') as f:
        for b in iter(lambda: f.read(1024 * 1024), b''):
            for h in hs.values():
                h.update(b)
    return {k: h.hexdigest() for k, h in hs.items()}

def safe_relative(name):
    p = PurePosixPath(name)
    if p.is_absolute() or any(x in ('', '.', '..') for x in p.parts) or '\\' in name or ':' in name or '\x00' in name:
        raise FormatError(f'Unsafe resource path: {name!r}')
    return p

def protected_output(path):
    p = path.resolve()
    generated = (ROOT / 'generated').resolve()
    if not p.is_relative_to(generated) or p == generated:
        raise FormatError('Extraction must target a subdirectory of ignored generated/.')
    return p

def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + '\n')

def write_csv(path, rows, fields):
    with path.open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
        w.writeheader()
        w.writerows(rows)

def msf(v):
    m, s, f = map(int, v.split(':'))
    if s >= 60 or f >= 75:
        raise FormatError('Invalid CUE MSF')
    return (m * 60 + s) * 75 + f

def parse_cue(path):
    tracks, filename = [], None
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        line = line.strip()
        m = re.fullmatch(r'FILE\s+"(.+)"\s+BINARY', line, re.I)
        if m:
            filename = m[1]
            safe_relative(filename)
            continue
        m = re.fullmatch(r'TRACK\s+(\d+)\s+(\S+)', line, re.I)
        if m:
            if filename is None:
                raise FormatError('CUE TRACK without FILE')
            mode = m[2].upper()
            if mode not in ('AUDIO', 'MODE1/2352', 'MODE2/2352', 'MODE1/2048'):
                raise FormatError(f'Unsupported CUE mode {mode}')
            tracks.append({'number': int(m[1]), 'mode': mode, 'file': filename, 'index01': None, 'index00': None, 'pregap_sectors': 0})
            continue
        m = re.fullmatch(r'INDEX\s+(0[01])\s+(\d+:\d+:\d+)', line, re.I)
        if m and tracks:
            tracks[-1]['index' + m[1]] = msf(m[2])
            continue
        m = re.fullmatch(r'PREGAP\s+(\d+:\d+:\d+)', line, re.I)
        if m and tracks:
            tracks[-1]['pregap_sectors'] = msf(m[1])
            continue
        if line and not re.match(r'(REM|TITLE|PERFORMER|FLAGS|CATALOG|ISRC)\b', line, re.I):
            raise FormatError(f'Unsupported CUE directive: {line}')
    if not tracks or any(t['index01'] is None for t in tracks):
        raise FormatError('CUE requires tracks with INDEX 01')
    # Mixed 2048/2352 tracks in a shared file would require byte-offset mapping.
    for t in tracks:
        sector = 2048 if t['mode'].endswith('/2048') else 2352
        same = [x for x in tracks if x['file'] == t['file']]
        if len({2048 if x['mode'].endswith('/2048') else 2352 for x in same}) != 1:
            raise FormatError('Mixed sector sizes in one CUE FILE are unsupported')
        p = path.parent / t['file']
        if p.stat().st_size % sector:
            raise FormatError('Track file has partial trailing sector')
        later = [x['index00'] if x['index00'] is not None else x['index01'] for x in same if x['number'] > t['number']]
        end = min(later) if later else p.stat().st_size // sector
        t['sector_size'] = sector
        t['sectors'] = end - t['index01']
        if t['sectors'] < 0:
            raise FormatError('Invalid track extent')
    return tracks

class Disc:
    def __init__(self, path):
        self.path = Path(path)
        self.tracks = []
        self.carriers = []
        if self.path.suffix.lower() == '.cue':
            self.tracks = parse_cue(self.path)
            data = [t for t in self.tracks if t['mode'] != 'AUDIO']
            if len(data) != 1:
                raise FormatError('Exactly one data track supported; audio tracks inventoried')
            t = data[0]
            self.carrier = self.path.parent / t['file']
            self.sector_size, self.start, self.sectors = t['sector_size'], t['index01'], t['sectors']
            self.carriers = list(dict.fromkeys([self.path] + [self.path.parent / t['file'] for t in self.tracks]))
        else:
            self.carrier = self.path
            with self.path.open('rb') as f:
                prefix = f.read(16)
            self.sector_size = 2352 if prefix.startswith(SYNC) else 2048
            if self.path.stat().st_size % self.sector_size:
                raise FormatError('Image contains partial sector')
            self.start = 0
            self.sectors = self.path.stat().st_size // self.sector_size
            self.carriers = [self.path]
            self.tracks = [{'number': 1, 'mode': 'RAW/2352' if self.sector_size == 2352 else 'ISO/2048', 'index01': 0, 'file': self.path.name, 'sector_size': self.sector_size, 'sectors': self.sectors}]
        self.f = self.carrier.open('rb')
        self.volume = self.pvd()

    def close(self):
        self.f.close()

    def raw(self, lba, count=1):
        if lba < 0 or count < 0 or lba + count > self.sectors:
            raise FormatError(f'Out-of-image extent {lba}+{count}')
        self.f.seek((self.start + lba) * self.sector_size)
        b = self.f.read(count * self.sector_size)
        if len(b) != count * self.sector_size:
            raise FormatError('Truncated image')
        return b

    def blocks(self, lba, count):
        raw = self.raw(lba, count)
        if self.sector_size == 2048:
            return raw, 0
        out, form2 = bytearray(), 0
        for i in range(count):
            b = raw[i * 2352:(i + 1) * 2352]
            if b[:12] != SYNC:
                raise FormatError(f'Invalid data-sector sync at {lba+i}')
            if b[15] == 1:
                out.extend(b[16:2064])
            elif b[15] == 2:
                if b[16:20] != b[20:24]:
                    raise FormatError(f'Mode2 subheader mismatch at {lba+i}')
                form2 += bool(b[18] & 0x20)
                out.extend(b[24:2072])
            else:
                raise FormatError(f'Unsupported sector mode {b[15]}')
        return bytes(out), form2

    def pvd(self):
        for lba in range(16, min(80, self.sectors)):
            b, _ = self.blocks(lba, 1)
            if b[1:6] != b'CD001' or b[6] != 1:
                raise FormatError('Missing ISO9660 descriptor')
            if b[0] == 1:
                if int.from_bytes(b[128:130], 'little') != 2048:
                    raise FormatError('Only 2048-byte ISO blocks supported')
                self.root_record = self.record(b[156:156+b[156]])
                return {'volume_id': b[40:72].decode('ascii', 'replace').strip(), 'system_id': b[8:40].decode('ascii', 'replace').strip(), 'volume_blocks': int.from_bytes(b[80:84], 'little'), 'creation_raw': b[813:830].decode('ascii', 'replace')}
            if b[0] == 255:
                break
        raise FormatError('No primary volume descriptor')

    def record(self, b):
        if len(b) < 34 or b[0] != len(b):
            raise FormatError('Malformed directory record')
        lba, size = int.from_bytes(b[2:6], 'little'), int.from_bytes(b[10:14], 'little')
        if lba != int.from_bytes(b[6:10], 'big') or size != int.from_bytes(b[14:18], 'big'):
            raise FormatError('ISO endian copies disagree')
        if b[1] or b[26] or b[27] or b[25] & 0x80:
            raise FormatError('Extended attributes, interleaved or multi-extent files unsupported')
        if lba + math.ceil(size / 2048) > self.sectors:
            raise FormatError('Directory extent exceeds image')
        return {'lba': lba, 'iso_size_bytes': size, 'directory': bool(b[25] & 2), 'name': b[33:33+b[32]]}

    def files(self):
        result, seen, paths = [], set(), set()
        def visit(record, parent='', depth=0):
            if depth > 64:
                raise FormatError('Directory nesting too deep')
            key = (record['lba'], record['iso_size_bytes'])
            if key in seen:
                raise FormatError('Repeated/cyclic directory extent')
            seen.add(key)
            b, _ = self.blocks(record['lba'], math.ceil(record['iso_size_bytes'] / 2048))
            i = 0
            while i < record['iso_size_bytes']:
                n = b[i]
                if not n:
                    i = (i // 2048 + 1) * 2048
                    continue
                if i % 2048 + n > 2048:
                    raise FormatError('Directory record crosses sector')
                r = self.record(b[i:i+n]); i += n
                if r['name'] in (b'\0', b'\1'):
                    continue
                name = r.pop('name').decode('ascii', 'strict')
                name = re.sub(r';\d+$', '', name)
                r['path'] = parent + name
                safe_relative(r['path'])
                if r['path'] in paths:
                    raise FormatError('Duplicate normalized ISO path')
                paths.add(r['path'])
                if r['directory']:
                    visit(r, r['path'] + '/', depth + 1)
                else:
                    result.append(r)
        visit(self.root_record)
        return sorted(result, key=lambda x: x['path'])

    def read(self, record):
        b, form2 = self.blocks(record['lba'], math.ceil(record['iso_size_bytes'] / 2048))
        return b[:record['iso_size_bytes']], form2

def identify(b):
    result = {'format': 'unknown', 'compressed_size_bytes': None, 'decompressed_size_bytes': None, 'runtime_resident_bytes': None, 'format_status': 'unbekannt'}
    if b.startswith(b'PS-X EXE') and len(b) >= 0x800:
        pc, gp, addr, size = struct.unpack_from('<4I', b, 0x10)
        result.update(format='PS-X EXE', format_status='gemessen', exe_pc=pc, exe_gp=gp, exe_load_address=addr, exe_payload_bytes=size)
    elif b[:4] == b'\x10\0\0\0' and len(b) >= 8:
        flags = struct.unpack_from('<I', b, 4)[0]
        if flags & ~15 == 0 and flags & 7 <= 3:
            pos = 8; blocks = []
            try:
                for _ in range(2 if flags & 8 else 1):
                    length, x, y, w, h = struct.unpack_from('<I4H', b, pos)
                    if length < 12 or pos + length > len(b) or length != 12 + w*h*2:
                        raise ValueError()
                    blocks.append({'bytes': length-12, 'x': x, 'y': y, 'width_words': w, 'height': h})
                    pos += length
                mode = flags & 7
                image = blocks[-1]
                result.update(format='TIM', format_status='gemessen', tim_mode=mode, tim_blocks=blocks, texture_width_pixels=image['width_words'] * [4,2,1,2/3][mode], texture_height_pixels=image['height'], palette_bytes=blocks[0]['bytes'] if flags & 8 else 0)
            except (ValueError, struct.error):
                pass
    elif b[:4] == b'pBAV':
        result.update(format='VAB header candidate', format_status='geschätzt')
    elif b[:4] == b'pQES':
        result.update(format='SEQ candidate', format_status='geschätzt')
    elif b[:4] == b'VAGp':
        result.update(format='VAG', format_status='gemessen')
    elif b[:4] == b'RIFF':
        result.update(format='RIFF candidate', format_status='geschätzt')
    return result

def analyze(source, output, extract=None):
    source, output = Path(source).resolve(), Path(output).resolve()
    if output == source or output.is_relative_to(source) and not source.is_file():
        raise FormatError('Reports cannot be inside the input directory')
    output.mkdir(parents=True, exist_ok=True)
    extraction = protected_output(Path(extract)) if extract else None
    rows, tracks, carrier, volume, system = [], [], [], {}, ''
    disc = None
    try:
        if source.is_dir():
            files = sorted(p for p in source.rglob('*') if p.is_file() and p.name != '.DS_Store' and not p.name.endswith('.sectors2352'))
            if any(p.is_symlink() or not p.resolve().is_relative_to(source) for p in files):
                raise FormatError('Symlinked extracted resources unsupported')
            records = [{'path':p.relative_to(source).as_posix(), 'iso_size_bytes':p.stat().st_size, 'source':p} for p in files]
        else:
            disc = Disc(source); records = disc.files(); tracks = disc.tracks; volume = disc.volume
            carrier = [{'path': p.name, 'size_bytes': p.stat().st_size, **digest_file(p)} for p in disc.carriers]
        for r in records:
            safe_relative(r['path'])
            b, form2 = disc.read(r) if disc else (r['source'].read_bytes(), None)
            row = {k:v for k,v in r.items() if k not in ('source','directory')}
            row.update(sha256_logical2048=hashlib.sha256(b).hexdigest(), sha1_logical2048=hashlib.sha1(b).hexdigest(), form2_sectors=form2, size_status='gemessen', **identify(b))
            if form2:
                row['format_status'] = 'unbekannt'
                row['logical_view_warning'] = 'Form2: 2048-byte view is incomplete; raw sector companion required'
                row['raw_extent_bytes'] = math.ceil(len(b)/2048)*2352
            if r['path'].upper() == 'SYSTEM.CNF':
                system = b.decode('ascii', 'replace')
            if extraction:
                p = extraction.joinpath(*safe_relative(r['path']).parts)
                p.parent.mkdir(parents=True, exist_ok=True)
                if p.exists():
                    raise FormatError(f'Refusing to overwrite extraction {p}')
                p.write_bytes(b)
                if form2:
                    p.with_name(p.name + '.sectors2352').write_bytes(disc.raw(r['lba'], math.ceil(len(b)/2048)))
            rows.append(row)
    finally:
        if disc:
            disc.close()
    match = re.search(r'(S[CL][EUP][SPS]_\d{3}\.\d{2})', system, re.I)
    # Serial syntax differs (SCES, SCUS, SLPS, SLES); use explicit prefixes.
    match = re.search(r'((?:SCES|SCUS|SLPS|SLES)_\d{3}\.\d{2})', system, re.I) or match
    serial = match[1].upper() if match else None
    summary = {'schema_version':1, 'input_kind':'extracted' if source.is_dir() else source.suffix.lower()[1:], 'carriers':carrier, 'tracks':tracks, 'volume':volume, 'disc_id':serial, 'disc_id_status':'gemessen' if serial else 'unbekannt', 'revision':None, 'revision_status':'unbekannt', 'region':'PAL Europe (serial inference)' if serial and serial[:4] in ('SCES','SLES') else None, 'region_status':'berechnet' if serial and serial[:4] in ('SCES','SLES') else 'unbekannt', 'languages':None, 'languages_status':'unbekannt', 'file_count':len(rows), 'total_iso_file_bytes':sum(r['iso_size_bytes'] for r in rows), 'form2_file_count':sum(bool(r['form2_sectors']) for r in rows), 'system_cnf':system, 'limitations':['No ECC/EDC verification; catalogue hash comparison is not a physical-disc authenticity proof.', 'Revision and languages require external serial/hash mapping and resource validation.', 'No runtime residency inferred from file sizes.', 'ISO view of Mode2 Form2 excludes 276 payload bytes per sector; preserve raw companions.', 'No compression inferred from filename or entropy.']}
    identities_path = ROOT / 'config' / 'disc_identities.json'
    if identities_path.exists():
        identities = json.loads(identities_path.read_text())['identities']
        main = next((r for r in rows if r['path'] == 'EXE/MAIN0.EXE'), None)
        for identity in identities:
            if serial == identity['serial'] and main and main['sha1_logical2048'] == identity['main0_sha1']:
                summary.update(revision=identity['revision'], revision_status='berechnet', languages=identity['languages'], languages_status='berechnet', region=identity['region'], identity_sources=identity['sources'])
                raw = next((c for c in carrier if c['path'].lower().endswith('.bin')), None)
                summary['catalogue_raw_sha1_match'] = raw['sha1'] == identity['raw_track_sha1'] if raw else None
                summary['catalogue_source'] = identity['raw_track_source']
                summary['catalogue_source_kind'] = identity['raw_track_source_kind']
                break
    areas = []
    for area in sorted({r['path'].split('/')[0] for r in rows if re.match(r'AREA\d\d/', r['path'])}):
        rr = [r for r in rows if r['path'].startswith(area+'/')]
        areas.append({'area':area, 'file_count':len(rr), 'iso_file_bytes':sum(r['iso_size_bytes'] for r in rr), 'largest_file_bytes':max(r['iso_size_bytes'] for r in rr), 'tim_count':sum(r['format']=='TIM' for r in rr), 'decompressed_bytes':None, 'vertices':None, 'polygons':None, 'resident_bytes':None, 'peak_bytes':None, 'neighbors':None, 'size_status':'gemessen', 'semantic_status':'unbekannt'})
    write_json(output/'disc.json', summary); write_json(output/'files.json', rows)
    write_json(output/'areas.json', areas)
    fields = ['path','lba','iso_size_bytes','sha256_logical2048','sha1_logical2048','form2_sectors','format','compressed_size_bytes','decompressed_size_bytes','runtime_resident_bytes','size_status','format_status']
    write_csv(output/'files.csv', rows, fields)
    if areas:
        write_csv(output/'areas.csv', areas, list(areas[0]))
    md = ['# Disc- und Gebietsübersicht', '', 'Dateigrößen sind gemessen; Speicherbedarf, Geometrie und Übergänge bleiben ohne Formatdecoder unbekannt.', '', f"Disc-ID: `{serial}`; Dateien: {len(rows)}; ISO-Dateibytes: {summary['total_iso_file_bytes']}; Form2-Dateien: {summary['form2_file_count']}.", '', '| Gebiet | Dateien | ISO-Dateibytes | größte Datei | TIM | Laufzeitbedarf |', '|---|---:|---:|---:|---:|---|']
    md += [f"| {r['area']} | {r['file_count']} | {r['iso_file_bytes']} | {r['largest_file_bytes']} | {r['tim_count']} | unbekannt |" for r in areas]
    (output/'DISC_REPORT.md').write_text('\n'.join(md)+'\n')
    return summary

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path, help='CUE, raw BIN, ISO, or extracted directory')
    p.add_argument('--out', type=Path, default=ROOT/'reports'/'disc')
    p.add_argument('--extract', type=Path, help='New directory below ignored generated/; includes raw XA companions')
    a=p.parse_args()
    try:
        r=analyze(a.source,a.out,a.extract)
    except (FormatError, OSError, UnicodeError) as e:
        p.exit(2, f'Analysis failed: {e}\n')
    print(json.dumps({k:r[k] for k in ('disc_id','file_count','total_iso_file_bytes','form2_file_count')}, ensure_ascii=False))
if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""Inventory local WVD/VAB and SEQ metadata, without decoding/exporting audio.

Format evidence: Tombi-Decomp docs/FORMATS.md and tools/audio.py, commit
354570dd193441a81a77d1f9b83fe32743942b02. Independently implemented parser.
PCM capacities are upper bounds from ADPCM allocation, not resident sets,
playback durations, decoded audio measurements, or original sample rates.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import struct


class FormatError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise FormatError(message)


def offset_table(data, start, end):
    require(12 <= start <= end - 4 <= len(data) - 4, 'table offset outside container')
    first = struct.unpack_from('<I', data, start)[0]
    require(8 <= first <= end - start and first % 4 == 0, 'invalid offset table length')
    n = first // 4
    require(n <= 4096, 'unreasonable bank table count')
    offsets = struct.unpack_from('<%dI' % n, data, start)
    require(all(a <= b for a, b in zip(offsets, offsets[1:])), 'nonmonotonic offset table')
    require(offsets[-1] <= end - start, 'table member outside region')
    return [(start + a, start + b) for a, b in zip(offsets, offsets[1:])]


def parse_vab(header, body):
    require(len(header) >= 32 and header[:4] == b'pBAV', 'missing VAB header')
    ver, ident, file_size, reserved, programs, tones, samples = struct.unpack_from('<IIIHHHH', header, 4)
    require(file_size == len(header) + len(body), 'VAB declared size differs from header and body')
    require(0 < programs <= 128, 'VAB program count out of range')
    require(tones <= programs * 16 and samples <= 255, 'VAB tone/sample count out of range')
    size_pos = 32 + 128 * 16 + programs * 16 * 32
    require(size_pos + 512 <= len(header), 'truncated VAB program/tone/size tables')
    sizes = [x * 8 for x in struct.unpack_from('<256H', header, size_pos)]
    require(sizes[0] == 0, 'nonzero reserved sample size 0')
    allocated = sum(sizes[1:samples + 1])
    require(allocated <= len(body), 'sample sizes exceed bank body')
    program_tones = [header[32 + i * 16] for i in range(128)]
    require(all(n <= 16 for n in program_tones), 'program has more than 16 tones')
    sample_rows = []
    offset = 0
    for number, size in enumerate(sizes[1:samples + 1], 1):
        require(size % 16 == 0, 'SPU sample allocation not aligned to 16-byte ADPCM blocks')
        chunk = body[offset:offset + size]
        blocks = size // 16
        end_blocks = [i for i in range(blocks) if chunk[i * 16 + 1] & 1]
        loop_blocks = [i for i in range(blocks) if chunk[i * 16 + 1] & 4]
        sample_rows.append(dict(
            sample=number, body_offset=offset, allocated_adpcm_bytes=size,
            allocated_adpcm_blocks=blocks, pcm_capacity_samples=blocks * 28,
            pcm16_mono_capacity_bytes=blocks * 56,
            pcm8_mono_capacity_bytes=blocks * 28,
            first_end_flag_block=end_blocks[0] if end_blocks else None,
            first_loop_start_block=loop_blocks[0] if loop_blocks else None,
            sha256=hashlib.sha256(chunk).hexdigest(),
            original_rate_hz=None, playback_duration_seconds=None,
        ))
        offset += size
    return dict(
        version=ver, bank_id=ident, declared_vab_bytes=file_size,
        header_bytes=len(header), body_bytes=len(body),
        declared_programs=programs, active_program_records=sum(n > 0 for n in program_tones),
        declared_tones=tones, declared_samples=samples,
        nonempty_samples=sum(s['allocated_adpcm_bytes'] > 0 for s in sample_rows),
        allocated_adpcm_bytes=allocated, unassigned_body_bytes=len(body) - allocated,
        pcm16_mono_capacity_bytes=sum(s['pcm16_mono_capacity_bytes'] for s in sample_rows),
        pcm8_mono_capacity_bytes=sum(s['pcm8_mono_capacity_bytes'] for s in sample_rows),
        samples=sample_rows,
    )


def parse_wvd(data):
    require(len(data) >= 12, 'truncated WVD header')
    a, b, declared_end = struct.unpack_from('<III', data)
    require(declared_end == len(data), 'WVD declared container size differs from file')
    require(a != b, 'overlapping WVD tables')
    boundaries = sorted([a, b, len(data)])
    require(boundaries[0] >= 12 and boundaries[1] < len(data), 'WVD table outside file')
    regions = {boundaries[i]: offset_table(data, boundaries[i], boundaries[i + 1]) for i in range(2)}
    ar, br = regions[a], regions[b]
    require(len(ar) == len(br) and ar, 'WVD body/header bank counts differ or are empty')
    is_header = lambda spans: all(data[s:s + 4] == b'pBAV' for s, e in spans)
    require(is_header(ar) != is_header(br), 'cannot identify unique VAB header table')
    headers, bodies = (ar, br) if is_header(ar) else (br, ar)
    banks = []
    for number, ((hs, he), (bs, be)) in enumerate(zip(headers, bodies)):
        bank = parse_vab(data[hs:he], data[bs:be])
        bank.update(bank=number, header_file_offset=hs, body_file_offset=bs)
        banks.append(bank)
    return dict(file_bytes=len(data), bank_count=len(banks), banks=banks)


def parse_seq(data):
    require(len(data) >= 15 and data[:4] == b'pQES', 'missing or truncated SEQ header')
    version, ppqn = struct.unpack_from('>IH', data, 4)
    tempo = int.from_bytes(data[10:13], 'big')
    numerator, denominator_log2 = data[13:15]
    require(version == 1, 'unsupported SEQ version')
    require(ppqn > 0 and not ppqn & 0x8000, 'invalid SEQ PPQN')
    require(tempo > 0 and numerator > 0 and denominator_log2 <= 7, 'invalid SEQ tempo/time signature')
    return dict(file_bytes=len(data), version=version, ppqn=ppqn,
                initial_tempo_us_per_quarter=tempo, initial_bpm=60000000 / tempo,
                time_signature_numerator=numerator, time_signature_denominator=1 << denominator_log2,
                event_stream_bytes=len(data) - 15, duration_seconds=None,
                limitation='Header only: event stream, tempo changes, loops and note concurrency not validated')


def analyze(root):
    files, banks, samples, sequences, errors = [], [], [], [], []
    require(root.is_dir(), 'audio input directory absent')
    for path in sorted(root.rglob('*')):
        if not path.is_file() or path.suffix.upper() not in ('.WVD', '.SEQ'):
            continue
        relative = path.relative_to(root).as_posix()
        raw = path.read_bytes()
        record = dict(path=relative, sha256=hashlib.sha256(raw).hexdigest(), file_bytes=len(raw),
                      kind=path.suffix.upper()[1:], status='gemessen')
        try:
            if path.suffix.upper() == '.WVD':
                decoded = parse_wvd(raw)
                record['bank_count'] = decoded['bank_count']
                for bank in decoded['banks']:
                    bank = dict(bank)
                    nested = bank.pop('samples')
                    banks.append(dict(path=relative, **bank))
                    samples.extend(dict(path=relative, bank=bank['bank'], **s) for s in nested)
            else:
                sequences.append(dict(path=relative, **parse_seq(raw)))
        except (FormatError, struct.error) as error:
            record.update(status='unbekannt', error=str(error))
            errors.append(dict(path=relative, error=str(error)))
        files.append(record)
    nonempty = [s for s in samples if s['allocated_adpcm_bytes']]
    summary = dict(
        schema_version=1, evidence_date='2026-12-10',
        wvd_files=sum(f['kind'] == 'WVD' for f in files), seq_files=sum(f['kind'] == 'SEQ' for f in files),
        parsed_banks=len(banks), sample_occurrences=len(samples), nonempty_sample_occurrences=len(nonempty),
        unique_nonempty_sample_hashes=len({s['sha256'] for s in nonempty}),
        file_bytes=sum(f['file_bytes'] for f in files),
        allocated_adpcm_bytes_occurrence_sum=sum(b['allocated_adpcm_bytes'] for b in banks),
        pcm16_mono_capacity_bytes_occurrence_sum=sum(b['pcm16_mono_capacity_bytes'] for b in banks),
        pcm8_mono_capacity_bytes_occurrence_sum=sum(b['pcm8_mono_capacity_bytes'] for b in banks),
        max_bank=max(banks, key=lambda x: x['allocated_adpcm_bytes']) if banks else None,
        min_seq_ppqn=min((s['ppqn'] for s in sequences), default=None),
        max_seq_ppqn=max((s['ppqn'] for s in sequences), default=None),
        error_count=len(errors), errors=errors,
        limitations=[
            'ADPCM and audio waveforms are not decoded or exported.',
            'Capacity = allocated 16-byte blocks * 28 mono samples; end/loop flags can shorten playback.',
            'Original sample rate and pitch, song durations, peak voice counts and active soundbank sets remain unknown.',
            'Occurrence sums include repeated banks/samples; they are not concurrent runtime memory.',
            'SEQ header parsing does not validate MIDI event streams or determine total tempo/duration.',
        ],
    )
    return summary, files, banks, samples, sequences



REV0_MAIN0_SHA1 = '118459cef9b3747f57b13a498c475ffb8ab512ec'


def parse_sound_set_records(read, address, names):
    """Resolve one bounded MAIN0 sound load list. No retail bytes are retained."""
    records = []
    for number in range(16):
        fid, slot, kind, destination, length, width, height, flags = struct.unpack('<hBBIIhhI', read(address + number * 20, 20))
        if fid == -1:
            return records
        require(0 <= fid < len(names), 'sound set file id outside CD table')
        require(kind & 0xf0 in (0x90, 0xb0), 'unexpected sound set family')
        require(flags & ~0x10 in range(5), 'unsupported sound set loading flags')
        path = names[fid]
        require(path.startswith('SOUND/'), 'sound set does not reference SOUND directory')
        require(path.endswith('.WVD' if kind & 0xf0 == 0x90 else '.SEQ'), 'sound family and extension disagree')
        records.append(dict(path=path, file_id=fid, slot=kind & 15, family='WVD' if kind & 0xf0 == 0x90 else 'SEQ', load_bytes=length))
    raise FormatError('unterminated sound set load list')


def area_audio_map(disc_root, manifest_path):
    """Static candidates for the exact Rev-0 image; runtime/conditional activity remains unknown."""
    import importlib.util
    raw = (disc_root / 'EXE/MAIN0.EXE').read_bytes()
    require(hashlib.sha1(raw).hexdigest() == REV0_MAIN0_SHA1, 'area sound mapping supports only verified PAL Rev-0 MAIN0')
    require(raw[:8] == b'PS-X EXE', 'missing executable header')
    load = struct.unpack_from('<I', raw, 0x18)[0]
    require(load == 0x80010000, 'unexpected MAIN0 load address')

    def read(address, size):
        offset = address - load + 0x800
        require(offset >= 0x800 and offset + size <= len(raw), 'sound table outside executable')
        return raw[offset:offset + size]

    # These instruction operands bind the source data symbols to this retail revision.
    for address, expected in [(0x8001d1f8, 0x3c018007), (0x8001d200, 0x8c227738),
                              (0x8004fc08, 0x3c018008), (0x8004fc10, 0x8c24cca0)]:
        require(struct.unpack('<I', read(address, 4))[0] == expected, 'Rev-0 sound table operand mismatch')
    spec = importlib.util.spec_from_file_location('resource_audio_helpers', Path(__file__).with_name('analyze_resources.py'))
    helpers = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helpers)
    manifest = json.loads(manifest_path.read_text())
    cd_offset, names = helpers.resolve_table(raw, manifest)
    sets = []
    for index in range(52):
        pointer = struct.unpack('<I', read(0x8007cca0 + index * 4, 4))[0]
        records = parse_sound_set_records(read, pointer, names)
        for record in records:
            require((disc_root / record['path']).stat().st_size == record['load_bytes'], 'sound load record size differs from local file')
        sets.append(dict(sound_set=index, pointer_address=pointer, resources=records,
                         wvd=[r['path'] for r in records if r['family'] == 'WVD'],
                         seq=[r['path'] for r in records if r['family'] == 'SEQ']))
    pointers = struct.unpack('<20I', read(0x80077738, 80))
    unique = sorted(set(pointers) | {0x80077738})
    rows = []
    unresolved = []
    for area in range(20):
        loader = disc_root / ('SYS/LD0AR%02d.BIN' % area)
        if not loader.exists():
            unresolved.append(dict(area='AREA%02d' % area, reason='no independent language-0 area loader; selector reachability unknown'))
            continue
        groups, meta = helpers.read_lists(loader.read_bytes(), names)
        require(meta['footer_validated'], 'cannot validate area loader groups')
        n = len(groups) - 1
        start = pointers[area]
        end = next((p for p in unique if p > start), None)
        require(end is not None, 'cannot bound area sound selector table')
        table = read(start, end - start)
        for section in range(n):
            if section >= len(table):
                unresolved.append(dict(area='AREA%02d' % area, selector=section,
                                       reason='load group exists beyond independently bounded sound selector span; not assumed to be a playable section'))
                continue
            base = table[section]
            candidates = [base]
            conditional = []
            if base in (9, 11):
                candidates.append(base + 1)
                conditional.append('base %d can become %d via saved area flag' % (base, base + 1))
            if area in (1, 7):
                candidates.append(read(0x80077788 + section, 1)[0])
                conditional.append('supplementary effect set; may replace slot 4')
            elif area == 10 and section not in (3, 7):
                candidates.append(read(0x80077790 + section, 1)[0])
                conditional.append('supplementary effect set; may replace slot 4')
            elif area == 12:
                candidates.append(read(0x8007779c + section, 1)[0])
                conditional.append('supplementary effect set; may replace slot 4')
            candidates = sorted(set(candidates))
            require(all(0 <= c < len(sets) for c in candidates), 'sound selector outside sound set table')
            refs = [record for c in candidates for record in sets[c]['resources']]
            rows.append(dict(area='AREA%02d' % area, selector_index=section,
                             base_sound_set=base, candidate_sound_sets=candidates,
                             wvd=sorted({r['path'] for r in refs if r['family'] == 'WVD'}),
                             seq=sorted({r['path'] for r in refs if r['family'] == 'SEQ'}),
                             conditions=conditional, status='statisch gemessen; Kandidaten',
                             simultaneous_resident_bytes=None))
    return dict(status='teilweise gemessen', main0_sha1=REV0_MAIN0_SHA1,
                cd_table_file_offset=cd_offset, sound_set_pointer_table=0x8007cca0,
                area_selector_pointer_table=0x80077738, sound_sets=sets, area_dependencies=rows,
                unresolved=unresolved, limitations=[
                    'Reachability and current saved-game flags are not executed; rows are static loading candidates.',
                    'AREA15 is a shared event-script directory without an independent area loader.',
                    'AREA11 and AREA17 trailing load groups exceed the bounded sound selector tables and remain unmapped.',
                    'BGM continuation, cutscenes, jingles and script-triggered replacement sets may change active audio.',
                    'Candidate sets must not be added as if all were simultaneously resident.',
                ])

def write_csv(path, rows):
    if not rows:
        path.write_text('')
        return
    fields = list(dict.fromkeys(k for row in rows for k in row))
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows({k: json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v for k, v in row.items()} for row in rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=Path('generated/disc/SOUND'))
    parser.add_argument('--output', type=Path, default=Path('reports/audio'))
    parser.add_argument('--manifest', type=Path, default=Path('reports/disc/files.json'))
    args = parser.parse_args()
    summary, files, banks, samples, sequences = analyze(args.input)
    args.output.mkdir(parents=True, exist_ok=True)
    try:
        mapping = area_audio_map(args.input.parent, args.manifest)
    except (OSError, FormatError, ValueError, struct.error) as error:
        mapping = dict(status='unbekannt', error=str(error), sound_sets=[], area_dependencies=[])
    (args.output / 'area_dependencies.json').write_text(json.dumps(mapping, indent=2) + '\n')
    write_csv(args.output / 'area_dependencies.csv', mapping['area_dependencies'])
    write_csv(args.output / 'sound_sets.csv', mapping['sound_sets'])
    summary['area_mapping_status'] = mapping['status']
    summary['area_mapping_unresolved'] = mapping.get('unresolved', [])
    (args.output / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    for name, rows in [('files', files), ('banks', banks), ('samples', samples), ('sequences', sequences)]:
        write_csv(args.output / (name + '.csv'), rows)
    print(json.dumps({k: summary[k] for k in ('wvd_files', 'seq_files', 'parsed_banks', 'sample_occurrences', 'error_count')}, indent=2))
    return 1 if summary['error_count'] else 0


if __name__ == '__main__':
    raise SystemExit(main())

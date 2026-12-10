#!/usr/bin/env python3
"""Validate declared capacities and print estimates; --strict rejects planning overflow."""
import argparse
import csv
import json
from pathlib import Path

CAPACITIES = {'sdram':262144, 'md_work_ram':65536, 'md_vram':65536,
              'cd_program_ram':524288, 'cd_word_ram':262144, 'cd_pcm_ram':65536,
              'z80_ram':8192, 'cartridge_rom':4194304,
              'framebuffer_bank0':131072, 'framebuffer_bank1':131072}

def validate(document):
    rows = document['budgets']
    seen = set()
    result = []
    for row in rows:
        key = (row['architecture'], row['scenario'], row['region'])
        if key in seen:
            raise ValueError(f'duplicate budget: {key}')
        seen.add(key)
        capacity = CAPACITIES[row['region']]
        if row['architecture'] == 'cd_only' and row['region'] == 'cartridge_rom':
            capacity = 0
        if row['capacity_bytes'] != capacity:
            raise ValueError(f'incorrect physical capacity: {key}')
        allocations = row['allocations_bytes']
        if any(not isinstance(n, int) or n < 0 for n in allocations.values()):
            raise ValueError(f'invalid allocation: {key}')
        total = sum(allocations.values())
        reserves = sum(n for k,n in allocations.items() if 'reserve' in k)
        result.append(dict(architecture=key[0], scenario=key[1], region=key[2],
                           capacity_bytes=capacity, payload_bytes=total-reserves,
                           reserve_bytes=reserves, total_bytes=total,
                           overflow_bytes=max(0,total-capacity),
                           unallocated_bytes=max(0,capacity-total), evidence=row['evidence']))
    for architecture in ('hybrid','cd_only'):
        for scenario in ('representative_estimate','stress_estimate'):
            for region in CAPACITIES:
                if (architecture,scenario,region) not in seen:
                    raise ValueError(f'missing physical pool: {architecture}/{scenario}/{region}')
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', nargs='?', default='reports/memory_budget.json')
    parser.add_argument('--csv', default=None)
    parser.add_argument('--strict', action='store_true')
    args=parser.parse_args()
    rows=validate(json.loads(Path(args.input).read_text()))
    if args.csv:
        with open(args.csv,'w',newline='') as stream:
            writer=csv.DictWriter(stream,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    failures=[r for r in rows if r['overflow_bytes']]
    for row in failures:
        print(f"OVERFLOW {row['architecture']} {row['scenario']} {row['region']}: {row['overflow_bytes']} bytes")
    print(f'{len(rows)} separate pool budgets validated; {len(failures)} declared planning overflows; no hardware measurements.')
    return 1 if args.strict and failures else 0

if __name__=='__main__':
    raise SystemExit(main())

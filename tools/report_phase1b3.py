#!/usr/bin/env python3
"""Export only build metadata, maps and hashes; never asset payloads or images."""
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def main():
    out=ROOT/'reports/phase1b3';out.mkdir(parents=True,exist_ok=True)
    memory={};hashes=[]
    for name in ('synthetic','original-private'):
        build=ROOT/'build/phase1b3'/name
        manifest=json.loads((build/'build.json').read_text())
        data=dict(hardware_tested=False,variants=manifest['variants'],
            resources=manifest['assets']['payload_bytes'],sprites=manifest['assets']['sprites'])
        memory[name]=data
        for file in ('TOMBI-P1B3-BASE.32x','TOMBI-P1B3-CARTRAM.32x','TOMBI-P1B3-CDRAM.32x',
                     'TOMBI-P1B3-DATA.CUE','TOMBI-P1B3-DATA.bin'):
            path=build/file;hashes.append(f'{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.relative_to(ROOT)}\n')
        for variant in ('cartram','cdram'):
            for cpu in ('main','sh2'):
                # Exact map bytes; files contain symbols/layout, no resource bytes.
                src=build/variant/(cpu+'.map');dest=out/f'{name}-{variant}-{cpu}.map'
                dest.write_bytes(src.read_bytes())
        (out/(name+'-sub.map')).write_bytes((build/'library/md-cartram-sub.map').read_bytes())
        repro=json.loads((build/'reproducibility.json').read_text())
        (out/(name+'-reproducibility.json')).write_text(json.dumps(repro,indent=2)+'\n')
    (out/'SHA256SUMS').write_text(''.join(hashes))
    (out/'memory_budget.json').write_text(json.dumps(memory,indent=2)+'\n')
    rows=['set,variant,pool,bytes,limit_bytes']
    for name,data in memory.items():
        for variant,record in data['variants'].items():
            if variant=='BASE':
                rows.append(f'{name},{variant},SH2_SDRAM,{record["sh2"]["total_sdram_before_stacks"]+record["sh2"]["stack_reserved"]},262144')
            else:
                total=record['sh2_copy_bytes']+record['sh2_bss_bytes']+record['sh2_stacks_reserved']
                rows.append(f'{name},{variant},SH2_SDRAM,{total},262144')
                rows.append(f'{name},{variant},MAIN68K_code_bss_stack,{record["main_code_bytes"]+record["main_bss_bytes"]+record["main_stack_reserved"]},65536')
                rows.append(f'{name},{variant},CD_WORD_RAM_slots,{record["cd_word_slots_bytes"]},262144')
            rows.append(f'{name},{variant},ROM_padded,{record["rom_bytes"]},4194304')
    (out/'memory_budget.csv').write_text('\n'.join(rows)+'\n')
    emu=ROOT/'build/phase1b3/synthetic/emulator.json'
    if emu.exists():(out/'emulator.json').write_bytes(emu.read_bytes())
    print('P1B3 metadata, maps and SHA-256 exported; no original payloads copied')
if __name__=='__main__':main()

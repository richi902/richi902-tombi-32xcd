#!/usr/bin/env python3
"""Optional PicoDrive smoke: native boot and unsupported V1 rejection, not RAM proof."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import struct
from build_phase1a import symbols
ROOT=Path(__file__).resolve().parents[1]

def check(a):
    out=a.root.resolve();exe=ROOT/'build/phase1b3/smoke'
    subprocess.run(['clang','-O2','-I'+str(a.header.resolve()),str(ROOT/'tools/phase1a_smoke.c'),str(a.core.resolve()),'-o',str(exe)],check=True)
    env=os.environ.copy();env['DYLD_LIBRARY_PATH']=str(a.core.resolve().parent)
    results={}
    for variant in ('BASE','CARTRAM','CDRAM'):
        prefix=out/('emulator-'+variant.lower())
        frames=a.base_frames if variant=='BASE' else a.frames
        rom_sha=hashlib.sha256((out/f'TOMBI-P1B3-{variant}.32x').read_bytes()).hexdigest()
        if variant=='BASE' and a.reuse_base:
            if prefix.with_suffix('.rom.sha256').read_text().strip()!=rom_sha:
                raise RuntimeError('Reused BASE capture belongs to another ROM')
            if f'video_frames={frames}' not in prefix.with_suffix('.log').read_text():
                raise RuntimeError('Reused BASE capture frame count differs')
        else:
            p=subprocess.run([str(exe),str(out/f'TOMBI-P1B3-{variant}.32x'),str(frames),str(prefix)],env=env,capture_output=True,text=True,check=True)
            prefix.with_suffix('.log').write_text(p.stdout+p.stderr)
            prefix.with_suffix('.rom.sha256').write_text(rom_sha+'\n')
        item=dict(rom_sha256=rom_sha,video_frames=frames,evidence=str(prefix.with_suffix('.ppm').relative_to(ROOT)),hardware=False)
        if variant=='BASE':
            syms=symbols(str(Path.home()/'.local/opt/sh-elf/bin/sh-elf-nm'),out/'base/diagnostic.elf')
            ram=prefix.with_suffix('.sdram').read_bytes()
            if ram[:4]==b'\x00\x06\x40\x02':ram=b''.join(ram[i:i+2][::-1] for i in range(0,len(ram),2))
            item['auto_complete']=struct.unpack_from('>I',ram,syms['_tombi_auto_complete']-0x06000000)[0]==1
            if not item['auto_complete']:raise RuntimeError('BASE automatic benchmark has not completed')
        else:
            syms=symbols('m68k-elf-nm',out/variant.lower()/'main.elf')
            ram=prefix.with_suffix('.mdram').read_bytes();off=syms['tombi_p1b3_result']-0xff0000
            # PicoDrive exports native u16 RAM storage, little-endian on this host.
            if ram[0x400:0x404]==b'TCB1':
                ram=b''.join(ram[i:i+2][::-1] for i in range(0,len(ram),2))
            state=struct.unpack_from('>8I',ram,off)
            item.update(terminal=state[0],status=state[1],hold=state[2],phase=state[3],initialized=state[6],failed_mask=state[7])
            item['native_boot_passed']=state[0]==1 and state[3]>=2
            item['unsupported_v1_rejected']=state[1]==5 and state[6]==0 and state[7]==0xfffc
            if not(item['native_boot_passed'] and item['unsupported_v1_rejected']):raise RuntimeError('Unexpected emulator result: '+str(item))
        results[variant]=item
    report=dict(core_commit=subprocess.check_output(['git','-C',str(a.core.parent),'rev-parse','HEAD'],text=True).strip(),
        region='PAL',results=results,limitations=['BASE completion marker is asserted; screenshot is separate visual evidence',
            'Core has no tested Mega EverDrive V1 8MiB RAM model; CARTRAM/CDRAM are expected negative tests',
            'No positive native Cartridge-RAM or Mega-CD render result, no hardware measurements'])
    (out/'emulator.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path)
    p.add_argument('--core',type=Path,default=ROOT/'reference/picodrive-phase1a/picodrive_libretro.dylib')
    p.add_argument('--header',type=Path,default=ROOT/'reference/picodrive-phase1a/platform/libretro/libretro-common/include')
    p.add_argument('--frames',type=int,default=1000);p.add_argument('--base-frames',type=int,default=20000);p.add_argument('--reuse-base',action='store_true');check(p.parse_args())

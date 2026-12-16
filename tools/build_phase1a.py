#!/usr/bin/env python3
"""Reproducible freestanding dual SH2 + m68000 build, maps and <=4 MiB ROM gate."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]


def tool(prefix, name):
    path=shutil.which(prefix+name)
    if not path:
        raise RuntimeError(f'Missing {prefix+name}; set SH_PREFIX / MD_PREFIX (absolute prefixes accepted)')
    return path


def run(args, cwd):
    print('+ '+' '.join(str(x) for x in args),flush=True)
    subprocess.run([str(x) for x in args],cwd=cwd,check=True)


def symbols(nm, elf):
    lines=subprocess.check_output([nm,'-n',str(elf)],text=True).splitlines()
    return {p[2]:int(p[0],16) for line in lines if len(p:=line.split())==3 and p[0].isalnum() and p[1]!='U'}


def finalize(data, syms):
    if len(data)<0x400:raise ValueError('truncated ROM')
    if data[0x100:0x110]!=b'SEGA 32X        ':raise ValueError('32X header absent')
    source,dest,size,master,slave,mv,sv=struct.unpack_from('>7I',data,0x3d4)
    if source!=syms['_stext'] or size!=syms['_sdata'] or dest or source+size>len(data):
        raise ValueError('invalid BIOS copy interval')
    if source<0x400 or source%4 or size%4 or not 0x248<=size<=0x40000:
        raise ValueError('unaligned/undersized/oversized BIOS payload')
    if (master,slave,mv,sv)!=(0x06000240,0x06000244,0x06000000,0x06000120):
        raise ValueError('unexpected SH2 entry/vector offsets')
    # 8 KiB aligned EverDrive image; standard 68000 checksum at 0x18e.
    data=bytearray(data);data.extend(bytes((-len(data))%8192))
    if len(data)>4*1024*1024:raise ValueError('ROM exceeds 4 MiB')
    struct.pack_into('>I',data,0x1a4,len(data)-1)
    struct.pack_into('>H',data,0x18e,sum(struct.unpack('>'+str((len(data)-0x200)//2)+'H',data[0x200:]))&65535)
    return bytes(data)


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--normal-int',action='store_true');ap.add_argument('--auto-bench',action='store_true');ap.add_argument('--original',action='store_true');ap.add_argument('--disc',default='generated/disc');ap.add_argument('--out',type=Path);a=ap.parse_args()
    out=(a.out or ROOT/'build/phase1a'/('original-private' if a.original else 'synthetic')).resolve()
    if not any(out.is_relative_to(ROOT/p) for p in ('build','generated','private')):ap.error('build output must remain in ignored local paths')
    out.mkdir(parents=True,exist_ok=True)
    sh=os.environ.get('SH_PREFIX','sh-elf-');md=os.environ.get('MD_PREFIX','m68k-elf-')
    shcc,shas,shobj,shnm=[tool(sh,n) for n in ('gcc','as','objcopy','nm')]
    mdcc,mdobj,mdnm=[tool(md,n) for n in ('gcc','objcopy','nm')]
    assets=[sys.executable,ROOT/'tools/phase1a_assets.py','--out',out]
    if a.original:assets+=['--disc',Path(a.disc).resolve()]
    run(assets,ROOT)
    common=['-O2','-g0','-ffreestanding','-fno-builtin','-fno-common','-fno-stack-protector','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-Wall','-Wextra','-Werror']
    if a.auto_bench:common.append('-DTOMBI_AUTO_BENCH=1')
    mdabi=['-DTOMBI_NORMAL_INT'] if a.normal_int else ['-mshort']
    mdobjects=[]
    for file in ('md_start.s','font.s','md_main.c'):
        src=ROOT/'src/boot'/file;obj=out/(file+'.o');mdobjects.append(obj)
        args=[mdcc,'-m68000',*mdabi,*common,'-I'+str(ROOT/'src/boot')]
        if file.endswith('.s'):args+=['-x','assembler-with-cpp','-Wa,--register-prefix-optional']
        run([*args,'-c',src,'-o',obj],out)
    mdelf=out/'md.elf'
    run([mdcc,'-m68000',*mdabi,'-nostdlib','-T',ROOT/'src/boot/md.ld','-Wl,-Map='+str(out/'md.map'),*mdobjects,'-lgcc','-o',mdelf],out)
    run([mdobj,'-O','binary',mdelf,'md_start.bin'],out)
    shobjects=[out/'mars_start.o']
    run([shas,'--big','--isa=sh2',ROOT/'src/boot/mars_start.s','-o',shobjects[0]],out)
    for src in [*sorted((ROOT/'src/native').glob('*.c')),out/'assets.c']:
        obj=out/(src.stem+'.o');shobjects.append(obj)
        run([shcc,'-m2','-mb',*common,'-std=c99','-I'+str(ROOT/'src/native'),'-c',src,'-o',obj],out)
    elf=out/'diagnostic.elf'
    run([shcc,'-m2','-mb','-nostdlib','-T',ROOT/'src/boot/sh2.ld','-Wl,-Map='+str(out/'sh2.map'),*shobjects,'-lgcc','-o',elf],out)
    run([shobj,'-O','binary',elf,'raw.32x'],out)
    syms=symbols(shnm,elf);mdsyms=symbols(mdnm,mdelf)
    data=finalize((out/'raw.32x').read_bytes(),syms);rom=out/'tombi-phase1a.32x';rom.write_bytes(data)
    checksums={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (rom,elf,mdelf,out/'sh2.map',out/'md.map',out/'assets.c')}
    (out/'SHA256SUMS').write_text(''.join(f'{v}  {k}\n' for k,v in checksums.items()))
    report=dict(protected=a.original,hardware_verified=False,rom_bytes=len(data),sha256=checksums,
        sh2=dict(code_data_bytes=syms['_sdata'],bss_bytes=syms['__end']-syms['__bss_start'],
                 total_sdram_before_stacks=syms['__end']-0x6000000,stack_reserved=32768,limit_before_guards=229376),
        md=dict(int_bits=32 if a.normal_int else 16,data_bytes=mdsyms['__data_size'],end=mdsyms['__bss_end']),
        compilers={p:subprocess.check_output([p,'--version'],text=True).splitlines()[0] for p in (shcc,mdcc)})
    (out/'build.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()

#!/usr/bin/env python3
"""Pinned native R3 + dual SH2 + CD integration, private reproducible artifacts."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import zlib
from prepare_cartram import prepare
from build_phase1a import tool,symbols
from phase1b3_assets import generate

ROOT=Path(__file__).resolve().parents[1]
SECURITY_SHA='1560453ebb511bfbec67be147c0c067f926c4012659bf8bf65d9478ae2ac7103'
R3_SHA='deec72fe38ae36142eb765e054d04e966a6c3c1e423dc48fc2e3ee41e1d73190'

def sha(data):return hashlib.sha256(data).hexdigest()
def run(args,cwd=None):
    p=subprocess.run(list(map(str,args)),cwd=cwd or ROOT,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    if p.returncode:raise RuntimeError(' '.join(map(str,args))+'\n'+p.stdout)
    return p.stdout

def security_input(path):
    raw=Path(path).read_bytes()
    if len(raw)!=1040:raw=raw[0x3f0:0x800]
    if sha(raw)!=SECURITY_SHA:raise ValueError('local security input SHA-256 mismatch')
    return raw

def build(a):
    dep=prepare();native=dep/'examples/native'
    out=(ROOT/'build/phase1b3'/('original-private' if a.original else 'synthetic')).resolve()
    out.mkdir(parents=True,exist_ok=True)
    md=os.environ.get('MD_PREFIX','m68k-elf-')
    sh=os.environ.get('SH_PREFIX',str(Path.home()/'.local/opt/sh-elf/bin/sh-elf-'))
    os.environ.setdefault('SH_PREFIX',sh)
    for prefix in (md,sh):
        for name in ('gcc','as','objcopy','nm'):tool(prefix,name)
    security=security_input(a.security or ROOT/'build/phase1b2/base/TOMBI-P1B2-BASE.32x')
    lib=out/'library'
    run(['make','-s','-C',dep,'main','sh2','sub',f'BUILD={lib}',f'M68K_PREFIX={md}',f'SH_PREFIX={sh}'])
    resource,assets=generate(out,a.disc if a.original else None)
    rom_mcr=0x20000;rom_bytes=0x100000
    if rom_mcr+len(resource)>rom_bytes:raise ValueError('ROM fixture exceeds 1MiB; increase ROM size and rerun capacity gates')
    common=['-std=c99','-Os','-g0','-Wall','-Wextra','-Werror','-ffreestanding','-fno-builtin',
        '-fno-delete-null-pointer-checks','-fno-jump-tables','-fomit-frame-pointer','-fstack-usage',
        '-I'+str(ROOT/'src/phase1b3'),'-I'+str(ROOT/'src/native'),'-I'+str(ROOT/'src/cartram'),'-I'+str(dep/'include')]
    manifest=dict(dependency=json.loads((ROOT/'config/md-cartram.lock.json').read_text()),
        protected=a.original,hardware_tested=False,emulator_tested=False,variants={},
        source_epoch=1797292800,assets=assets,security_sha256=sha(security))
    for name in ('CARTRAM','CDRAM'):
        target=out/name.lower();target.mkdir(exist_ok=True)
        # Reference copied ONLY into ignored build output; never mutate the pin.
        for p in native.iterdir():
            if p.is_file():shutil.copyfile(p,target/p.name)
        for n in ('main.c','sh2.c','sh2.ld','md.ld','protocol.h'):shutil.copyfile(ROOT/'src/phase1b3'/n,target/n)
        p=target/'boot.h';p.write_text(p.read_text().replace('CT_IMAGE_WORDS 0x400u','CT_IMAGE_WORDS 0x2000u'))
        p=target/'sh2_start.s';p.write_text(p.read_text().replace('0x0603F000','0x0603C000'))
        p=target/'sh2.ld';p.write_text(p.read_text().replace('/DISCARD/', '___bss_start = __bss_start; ___end = __end;\n /DISCARD/'))
        sub=(lib/'md-cartram-sub.bin').read_bytes() if name=='CDRAM' else b''
        (target/'images.h').write_text(f'#define T_ROM_BYTES {rom_bytes}u\n#define T_ROM_MCR {rom_mcr}u\n'
            f'#define T_INDEX_LBA 32u\n#define T_FILE_SECTORS {assets["file_sectors"]}u\n#define T_ROM_SECTORS {len(resource)//2048}u\n'
            f'#define T_RESOURCE_COUNT {assets["resource_count"]}u\n#define T_SCENE_COUNT {assets["scene_count"]}u\n'
            f'#define T_SUB_BYTES {len(sub)}u\n#define T_SUB_CRC 0x{zlib.crc32(sub):08x}u\n'
            'extern const uint8_t tombi_sub_image[];\n')
        run([sys.executable,dep/'tools/gen_font.py',target/'font.c'])
        defs=['-DMC_NATIVE_32X']+(['-DTOMBI_CD'] if sub else [])
        def compile(prefix,src,extra=()):
            src=Path(src);obj=target/(src.stem+'.o')
            if src.suffix=='.s':
                flags=['--small','--big'] if prefix==sh else ['--register-prefix-optional','-m68000']
                run([prefix+'as',*flags,src,'-o',obj],target)
            else:
                flags=['-m2','-mb'] if prefix==sh else ['-m68000']
                run([prefix+'gcc',*flags,*common,*defs,*extra,'-I'+str(target),'-c',src,'-o',obj],target)
            return obj
        def link(prefix,label,script,objects,archive):
            elf=target/(label+'.elf');flags=['-m2','-mb'] if prefix==sh else ['-m68000']
            run([prefix+'gcc',*flags,'-nostdlib','-T',script,'-Wl,-Map,'+str(target/(label+'.map')),
                *objects,lib/archive,'-lgcc','-o',elf],target)
            run([prefix+'objcopy','-O','binary',elf,target/(label+'.bin')])
            return (target/(label+'.bin')).read_bytes(),symbols(prefix+'nm',elf)
        shobjects=[compile(sh,target/f) for f in ('sh2_start.s','sh2.c','sh2_probe.c')]
        shobjects.append(compile(sh,ROOT/'src/phase1b3/scene.c'))
        shobjects += [compile(sh,ROOT/'src/native'/f) for f in ('renderer.c','resource.c')]
        shimage,ss=link(sh,'sh2',target/'sh2.ld',shobjects,'libmd-cartram-sh2.a')
        if len(shimage)!=0x8000 or ss['mstart']!=0x06000240 or ss['sstart']!=0x06000244:raise ValueError('SH2 contract')
        mdobjects=[compile(md,target/f) for f in ('font.c','joypad.c','start.s','c_entry.s','display.c','main.c')]
        mdobjects += [compile(md,target/'text.c',['-Dvdp_init=ct1b_base_vdp_init','-Dvdp_vsync=ct1b_base_vdp_vsync']),
            compile(md,target/'boot.c',['-DCT1B_REFERENCE_R3','-Dmain_32x=ct1b_c_main','-DCT1B_VARIANT=3',f'-DCT1B_SH_CRC=0x{zlib.crc32(shimage):08x}u']),
            compile(md,ROOT/'src/cartram/integration.c'),compile(md,ROOT/'src/phase1b3/fault.s')]
        if sub:
            (target/'sub_image.s').write_text('.section .rodata,"a"\n.balign 2\n.global tombi_sub_image\ntombi_sub_image:\n.incbin "'+str(lib/'md-cartram-sub.bin')+'"\n')
            mdobjects.append(compile(md,target/'sub_image.s'))
        mdimage,ms=link(md,'main',target/'md.ld',mdobjects,'libmd-cartram-m68k.a')
        headerobj=compile(md,target/'header.s');run([md+'objcopy','-O','binary',headerobj,target/'header.bin'])
        header=bytearray((target/'header.bin').read_bytes())
        # Preserve R3 reset, put all later exception/IRQ targets in Work RAM.
        for at in range(0x206,0x3c0,6):
            if header[at:at+2] in (b'\x4e\xb9',b'\x4e\xf9') and len(header[at:at+6])==6:
                header[at:at+6]=struct.pack('>HI',0x4ef9,ms['tombi_native_fault'])
        if len(mdimage)+0x800>=0x10000:raise ValueError('Main ROM load image overlaps SH2')
        image=bytearray(b'\xff'*rom_bytes);image[:0x3f0]=header.ljust(0x3f0,b'\0');image[0x3f0:0x800]=security
        image[0x800:0x800+len(mdimage)]=mdimage;image[0x10000:0x18000]=shimage
        image[rom_mcr:rom_mcr+len(resource)]=resource
        struct.pack_into('>I',image,0x3dc,len(shimage))
        boot=bytearray(image[0x800:0x1000])
        for match in re.finditer(r'^([0-9a-f]{8}) R_68K_32',run([md+'objdump','-r',target/'start.o']),re.M):
            off=int(match[1],16);boot[off:off+4]=bytes(4)
        if sha(boot)!=R3_SHA:raise ValueError('R3 startup changed')
        title=('TOMBI P1B3 '+name).encode().ljust(48)
        image[0x120:0x150]=title;image[0x150:0x180]=title;image[0x1f0:0x200]=b'JUE'.ljust(16)
        struct.pack_into('>I',image,0x1a4,rom_bytes-1)
        struct.pack_into('>H',image,0x18e,sum(struct.unpack_from('>'+str((rom_bytes-512)//2)+'H',image,512))&65535)
        (out/f'TOMBI-P1B3-{name}.32x').write_bytes(image)
        manifest['variants'][name]=dict(rom_bytes=rom_bytes,main_code_bytes=ms['__code_end']-ms['__code_start'],
            main_bss_bytes=ms['__bss_end']-ms['__bss_start'],main_end=ms['__bss_end'],main_stack_reserved=8192,
            sh2_copy_bytes=len(shimage),sh2_bss_bytes=ss['__end']-ss['__bss_start'],sh2_end=ss['__end'],
            sh2_stacks_reserved=32768,sub_bytes=len(sub),staging_bytes=4096,
            cd_word_slots_bytes=5120 if sub else 0,cartram_configured_max=0x700000,
            cartram_initialized='runtime boot_report.capacity.initialized_bytes',normalized_r3_sha256=sha(boot))
    if not a.no_base:
        run([sys.executable,ROOT/'tools/build_phase1a.py','--normal-int','--auto-bench','--out',out/'base'])
        shutil.copyfile(out/'base/tombi-phase1a.32x',out/'TOMBI-P1B3-BASE.32x')
        manifest['variants']['BASE']=json.loads((out/'base/build.json').read_text())
    (out/'build.json').write_text(json.dumps(manifest,indent=2)+'\n')
    paths=sorted(p for p in out.rglob('*') if p.is_file() and (p.suffix in ('.32x','.CUE','.bin','.map','.elf') or p.name in ('build.json','assets.json','RES.MCR','ROM.MCR')))
    # One relative-path checksum manifest verifies ROMs, tracks, maps and ELFs.
    (out/'SHA256SUMS').write_text(''.join(f'{sha(p.read_bytes())}  {p.relative_to(out)}\n' for p in paths))
    print(json.dumps(dict(output=str(out),variants=list(manifest['variants']),protected=a.original),indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--original',action='store_true');p.add_argument('--disc',type=Path,default=ROOT/'generated/disc');p.add_argument('--security',type=Path);p.add_argument('--no-base',action='store_true')
    build(p.parse_args())

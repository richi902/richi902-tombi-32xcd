#!/usr/bin/env python3
"""Build Phase-1B baseline; dependency archives are separate, normal-int ABI."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
from prepare_cartram import prepare
from phase1b_media import pack
from build_phase1a import tool
import os
ROOT=Path(__file__).resolve().parents[1]

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--original',action='store_true');ap.add_argument('--disc',default='generated/disc');a=ap.parse_args()
    dep=prepare()
    subprocess.run(['make','-s','-C',str(dep),'all'],check=True)
    cc=tool(os.environ.get('MD_PREFIX','m68k-elf-'),'gcc')
    adapter=ROOT/'build/phase1b/integration.o';adapter.parent.mkdir(parents=True,exist_ok=True)
    subprocess.run([cc,'-m68000','-std=c99','-Os','-ffreestanding','-Wall','-Wextra','-Werror',
        '-I'+str(dep/'include'),'-c',str(ROOT/'src/cartram/integration.c'),'-o',str(adapter)],check=True)
    out=ROOT/'build/phase1b'/('original-private' if a.original else 'base')
    args=[sys.executable,str(ROOT/'tools/build_phase1a.py'),'--out',str(out)]
    if a.original:args+=['--original','--disc',a.disc]
    subprocess.run(args,check=True)
    # Synthetic transfer fixtures only; no original game assets are embedded here.
    media=ROOT/'build/phase1b/media-synthetic';media.mkdir(parents=True,exist_ok=True)
    sizes=[12*1024,64*1024,256*1024,512*1024,1024*1024,2*1024*1024,4*1024*1024]
    track=pack([dict(id=i+1,type=1,data=(bytes(range(256))*(n//256))) for i,n in enumerate(sizes)])
    files={'TOMBI-P1B-DATA.bin':track,'TOMBI-P1B-DATA.CUE':b'FILE "TOMBI-P1B-DATA.bin" BINARY\n  TRACK 01 MODE1/2048\n    INDEX 01 00:00:00\n'}
    for name,data in files.items():(media/name).write_bytes(data)
    (media/'SHA256SUMS').write_text(''.join(f'{hashlib.sha256(data).hexdigest()}  {name}\n' for name,data in files.items()))
    (media/'manifest.json').write_text(json.dumps(dict(synthetic=True,hardware_verified=False,base_lba=0,
        sectors=len(track)//2048,resource_sizes=sizes),indent=2)+'\n')
    dest=out/'TOMBI-P1B-BASE.32x' ;shutil.copyfile(out/'tombi-phase1a.32x',dest)
    sums=out/'SHA256SUMS'
    with sums.open('a') as f:f.write(hashlib.sha256(dest.read_bytes()).hexdigest()+'  '+dest.name+'\n')
    (out/'phase1b.json').write_text(json.dumps(dict(variant='BASE',cartram_runtime=False,
        dependency=json.loads((ROOT/'config/md-cartram.lock.json').read_text()),
        hardware_verified=False,blocked_variants=['CARTRAM','CDRAM']),indent=2)+'\n')
if __name__=='__main__':main()

#!/usr/bin/env python3
"""Build the real normal-int BASE; never emit inactive RAM/CD variants."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[1]
def main():
    out=ROOT/'build/phase1b2/base'
    subprocess.run([sys.executable,str(ROOT/'tools/build_phase1a.py'),
                    '--normal-int','--out',str(out)],check=True)
    rom=out/'TOMBI-P1B2-BASE.32x'
    rom.write_bytes((out/'tombi-phase1a.32x').read_bytes())
    with (out/'SHA256SUMS').open('a') as f:
        f.write(hashlib.sha256(rom.read_bytes()).hexdigest()+'  '+rom.name+'\n')
    (out/'phase1b2.json').write_text(json.dumps(dict(variant='BASE',int_bits=32,
        hardware_verified=False,cartram_runtime=False,megacd_runtime=False,
        blocked_variants=['CARTRAM','CDRAM']),indent=2)+'\n')
if __name__=='__main__':main()

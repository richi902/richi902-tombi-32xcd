#!/usr/bin/env python3
"""Rebuild real hardware inputs and compare ROM/track hashes byte for byte."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from check_phase1b3 import check
ROOT=Path(__file__).resolve().parents[1]
NAMES=['TOMBI-P1B3-'+v+'.32x' for v in ('BASE','CARTRAM','CDRAM')]+['TOMBI-P1B3-DATA.CUE','TOMBI-P1B3-DATA.bin']
def hashes(out):return {n:hashlib.sha256((out/n).read_bytes()).hexdigest() for n in NAMES}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--original',action='store_true');p.add_argument('--security',type=Path);a=p.parse_args()
    out=ROOT/'build/phase1b3'/('original-private' if a.original else 'synthetic')
    before=hashes(out);args=[sys.executable,str(ROOT/'tools/build_phase1b3.py')]
    if a.original:args.append('--original')
    if a.security:args+=['--security',str(a.security)]
    subprocess.run(args,check=True);after=hashes(out);check(out)
    if before!=after:raise RuntimeError('Rebuild differs; inspect build inputs')
    report=dict(status='PASS',scope='same toolchain/workspace; real ROMs, CUE and data track',sha256=after,hardware_tested=False)
    (out/'reproducibility.json').write_text(json.dumps(report,indent=2)+'\n');print('P1B3 reproducibility PASS '+str(out))
if __name__=='__main__':main()

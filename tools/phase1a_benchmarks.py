#!/usr/bin/env python3
"""Decode native benchmark IDs or create an empty hardware capture sheet.

No emulator or predicted numbers are imported as hardware measurements.
"""
import argparse
import csv
import json
from pathlib import Path
LOADS=(100,250,400,500,750,1000)
PROFILES=('HIGH','MEDIUM','LOW','MINIMUM')
MODES=('single','dual_rows','dual_transform')
WORK=('flat','textured_one','textured_many','sprites','combined')
CASES=4*6*3*2*5*2


def config(n):
    if not 0<=n<CASES:raise ValueError('case outside 0..1439')
    case=n;o=n%2;n//=2;w=n%5;n//=5;s=n%2;n//=2;m=n%3;n//=3;l=n%6;n//=6;p=n%4
    return dict(case=case,profile=PROFILES[p],load=LOADS[l],mode=MODES[m],source=('ROM','SDRAM')[s],work=WORK[w],overdraw=4 if o else 1)


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--case',type=int);ap.add_argument('--sheet',type=Path);a=ap.parse_args()
    if a.case is not None:print(json.dumps(config(a.case),indent=2))
    if a.sheet:
        fields=list(config(0))+['rom_sha256','scene','evidence','photo','frames','vblanks','min_vblanks','max_vblanks',
            'frame_ticks','transform_sort_ticks','raster_ticks','sync_ticks','vertices','polygons','pixels','texture_switches','cache_peak','bus_wait_ticks']
        with a.sheet.open('x',newline='') as f:
            w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
            for n in range(CASES):w.writerow(config(n))
if __name__=='__main__':main()

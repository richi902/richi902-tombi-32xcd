#!/usr/bin/env python3
"""Fail if protected resource candidates can enter Git. No staging or uploads."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
FORBIDDEN_DIRS={'original','reference','generated','private','build','dist'}
FORBIDDEN_SUFFIXES={'.bin','.iso','.cue','.img','.exe','.tim','.xa','.str','.vab','.vb','.vh','.gam','.wmd','.whm','.spr','.wpp','.wss','.apd','.clm','.wfm','.000','.wav','.mp3','.ogg','.png','.jpg','.bmp','.sav','.mcd','.srm','.sectors2352','.g0b'}

def git(*args):
    return subprocess.check_output(['git',*args],cwd=ROOT)

def audit():
    tracked=git('ls-files','-z').decode().split('\0')
    candidates=git('ls-files','--cached','--others','--exclude-standard','-z').decode().split('\0')
    candidates=sorted(set(x for x in candidates if x))
    violations=[]
    for name in candidates:
        p=Path(name)
        if p.parts[0] in FORBIDDEN_DIRS or p.suffix.lower() in FORBIDDEN_SUFFIXES:
            violations.append({'path':name,'reason':'protected resource path/extension'})
            continue
        full=ROOT/p
        if full.is_symlink():
            violations.append({'path':name,'reason':'symlink candidate requires inspection'})
        elif full.is_file():
            prefix=full.read_bytes()[:8192]
            if b'\0' in prefix:
                violations.append({'path':name,'reason':'binary content candidate'})
    probes=['original/TOMBI.BIN','original/TOMBI.CUE','generated/disc/EXE/MAIN0.EXE','reference/Tombi-Decomp/README.md']
    ignored=[]
    for probe in probes:
        result=subprocess.run(['git','check-ignore','--no-index','-q',probe],cwd=ROOT)
        if result.returncode==0: ignored.append(probe)
        else: violations.append({'path':probe,'reason':'required ignore rule absent'})
    # Inspect all reachable objects, including orphaned commits, not only current tree.
    objects=git('rev-list','--objects','--all').decode().splitlines()
    historical=[]
    for line in objects:
        if ' ' not in line: continue
        name=line.split(' ',1)[1]; p=Path(name)
        if p.parts and (p.parts[0] in FORBIDDEN_DIRS or p.suffix.lower() in FORBIDDEN_SUFFIXES): historical.append(name)
    violations.extend({'path':n,'reason':'protected path in reachable Git history'} for n in historical)
    return {'status':'PASS' if not violations else 'FAIL','tracked_files':len([x for x in tracked if x]),'git_eligible_files':len(candidates),'reachable_objects':len(objects),'required_ignores_verified':ignored,'violations':violations,'limitations':['Checks file paths/extensions and NUL prefix; not a legal provenance classifier.', 'Git history check covers refs reachable with --all; no remote contents inspected.', 'No staging, commits or network uploads performed.']}

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--out',type=Path); a=p.parse_args()
    result=audit()
    encoded=json.dumps(result,ensure_ascii=False,indent=2)+'\n'
    if a.out:
        a.out.parent.mkdir(parents=True,exist_ok=True); a.out.write_text(encoded)
    print(encoded,end='')
    return 0 if result['status']=='PASS' else 1
if __name__=='__main__': sys.exit(main())

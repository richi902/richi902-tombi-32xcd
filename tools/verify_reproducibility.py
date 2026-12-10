#!/usr/bin/env python3
"""Re-run metadata tools into ignored generated/verification, byte-compare reports."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
VERIFY=ROOT/'generated'/'verification'

def main():
    VERIFY.mkdir(parents=True,exist_ok=True)
    py=sys.executable
    jobs=[
        ('disc',[py,'tools/analyze_disc.py','original/TOMBI.CUE','--out','generated/verification/disc']),
        ('resources',[py,'tools/analyze_resources.py','generated/disc','--out','generated/verification/resources']),
        ('streams',[py,'tools/analyze_streams.py','generated/disc','--out','generated/verification/streams']),
        ('audio',[py,'tools/analyze_audio.py','--output','generated/verification/audio']),
        ('transitions',[py,'tools/analyze_transitions.py','generated/disc','--out','generated/verification/transitions']),
        ('sources',[py,'tools/audit_sources.py','--output','generated/verification']),
        ('pressure',[py,'tools/summarize_resource_pressure.py','--output','generated/verification/resource_pressure']),
        ('budget',[py,'tools/check_memory_budget.py','--csv','generated/verification/memory_budget.csv']),
    ]
    runs=[]
    for name,cmd in jobs:
        result=subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True)
        runs.append({'tool':name,'command':cmd[1:],'exit_code':result.returncode,'stdout':result.stdout,'stderr':result.stderr})
        if result.returncode:
            print(result.stderr,file=sys.stderr)
            break
    comparisons=[]
    for path in sorted(VERIFY.rglob('*')):
        if not path.is_file():continue
        relative=path.relative_to(VERIFY);expected=ROOT/'reports'/relative
        if not expected.exists():
            comparisons.append({'path':relative.as_posix(),'equal':False,'reason':'expected report absent'})
            continue
        actual_bytes=path.read_bytes();expected_bytes=expected.read_bytes()
        comparisons.append({'path':relative.as_posix(),'equal':actual_bytes==expected_bytes,'sha256':hashlib.sha256(actual_bytes).hexdigest()})
    good=len(runs)==len(jobs) and all(r['exit_code']==0 for r in runs) and bool(comparisons) and all(c['equal'] for c in comparisons)
    report={'status':'PASS' if good else 'FAIL','runs':runs,'byte_comparisons':comparisons,'limitations':['Compares deterministic metadata tools against the current reports, not a second disc dump.', 'No runtime, source matching build, target hardware, or audio/video decode validation.']}
    (ROOT/'reports'/'REPRODUCIBILITY.json').write_text(json.dumps(report,indent=2)+'\n')
    print(f"{report['status']}: {len(runs)} tool runs; {len(comparisons)} byte comparisons; mismatches {[c['path'] for c in comparisons if not c['equal']]}")
    return 0 if good else 1
if __name__=='__main__':raise SystemExit(main())

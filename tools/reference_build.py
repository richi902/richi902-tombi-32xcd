#!/usr/bin/env python3
"""Reproduce/audit the pinned PAL Rev-0 reference without storing game data in Git.

The macOS build wrapper selects multiprocessing fork: upstream module-level OUT
otherwise resets in spawned workers. Toolchain paths stay caller-controlled.
Audit independently compares every configured original and linked output bytewise.
"""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys

PIN='354570dd193441a81a77d1f9b83fe32743942b02'

def sha(path, alg='sha256'):
    return hashlib.new(alg,path.read_bytes()).hexdigest()

def audit(reference, extracted, out, log=None):
    ref=Path(reference).resolve(); original=Path(extracted).resolve(); out=Path(out)
    commit=subprocess.check_output(['git','-C',str(ref),'rev-parse','HEAD'],text=True).strip()
    if commit!=PIN:raise ValueError('reference HEAD does not match pinned commit')
    outputs=ref/'build/sces01331r0/full'
    logtext=Path(log).read_text(errors='replace') if log and Path(log).exists() else ''
    rows=[]
    for config in sorted((ref/'config/sces01331r0').glob('*.yaml')):
        text=config.read_text(); target=re.search(r'target_path:\s*(\S+)',text);expect=re.search(r'(?m)^sha1:\s*([0-9a-f]{40})',text)
        if not target or not expect:continue
        rel=Path(target[1]).relative_to('game_rev0/fs'); p=original/rel;q=outputs/p.name
        row=dict(program=config.stem,original=str(rel),expected_sha1=expect[1],evidence='measured',
                 original_exists=p.exists(), linked_exists=q.exists())
        if p.exists():row.update(original_sha1=sha(p,'sha1'),original_bytes=p.stat().st_size,profile_identity=p.exists() and sha(p,'sha1')==expect[1])
        if q.exists():row.update(linked_sha1=sha(q,'sha1'),linked_bytes=q.stat().st_size,
                                 byte_equal=p.exists() and p.read_bytes()==q.read_bytes())
        else:row.update(linked_sha1=None,linked_bytes=None,byte_equal=None)
        match=re.search(re.escape(p.name)+r'\s+[0-9a-f]{40}\s+\w+\s+\((\d+) of (\d+) src files linked',logtext)
        row.update(c_files_linked=int(match[1]) if match else None,c_files_considered=int(match[2]) if match else None)
        rows.append(row)
    failures=outputs/'compile_failures.txt'
    failed=failures.read_text().splitlines() if failures.exists() else None
    clean=subprocess.check_output(['git','-C',str(ref),'status','--porcelain','--untracked-files=no'],text=True)
    tools={n:shutil.which(n) for n in ('clang','cmake','ninja','mipsel-linux-gnu-as','llvm-link','llvm-dis','llvm-nm','wasm-ld','wasm2c','docker','podman')}
    result=dict(schema_version=1,evidence='measured',reference_commit=commit,reference_path=str(ref),
                checkout_tracked_changes=clean.splitlines(),platform=platform.platform(),python=sys.version,
                programs=rows,original_profile_matches=sum(r.get('profile_identity',False) for r in rows),
                byte_identical_links=sum(r.get('byte_equal',False) for r in rows),
                compile_failure_count=len(failed) if failed is not None else None,compile_failures=failed,
                native_reference_executed=False,tools=tools,
                caveat='A byte-identical link can retain original assembly. C matching is counted separately; this audit does not execute the native port.')
    out.mkdir(parents=True,exist_ok=True);(out/'reference_build.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps({k:result[k] for k in ('original_profile_matches','byte_identical_links','compile_failure_count','native_reference_executed')}))
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('command',choices=['build','audit'])
    p.add_argument('--reference',default='/Volumes/TombiPhase0B/Tombi-Decomp');p.add_argument('--extracted',default='generated/disc');p.add_argument('--out',default='reports/runtime');p.add_argument('--toolchain',default='reference/phase0b-toolchain');p.add_argument('--jobs',type=int,default=6);p.add_argument('--no-split',action='store_true')
    a=p.parse_args();ref=Path(a.reference).resolve();out=Path(a.out);out.mkdir(parents=True,exist_ok=True);log=out/'reference_build_attempt.log'
    if a.command=='build':
        import os
        tc=Path(a.toolchain).resolve();env=dict(os.environ,OLDGCC_ROOT=str(tc),OLDGCC=str(tc/'gcc-2.7.2-psx'),MASPSX=str(tc/'maspsx/maspsx.py'))
        # Keep sys.argv's script path separately before constructing the upstream argv.
        bootstrap='import multiprocessing,runpy,sys; multiprocessing.set_start_method("fork"); script=sys.argv[1]; sys.argv=[script]+sys.argv[2:]; runpy.run_path(script,run_name="__main__")'
        cmd=[sys.executable,'-c',bootstrap,str(ref/'tools/build_full.py'),'--version','sces01331r0','-j',str(a.jobs)]
        if a.no_split:cmd.append('--no-split')
        with log.open('w') as f:r=subprocess.run(cmd,env=env,stdout=f,stderr=subprocess.STDOUT)
        result=audit(ref,a.extracted,out,log)
        if r.returncode:raise SystemExit(r.returncode)
        if result['compile_failure_count']:raise SystemExit('C compilation failures: asm fallback is not a usable native reference')
    else:audit(ref,a.extracted,out,log)
if __name__=='__main__':main()

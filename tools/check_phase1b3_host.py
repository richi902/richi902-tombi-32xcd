#!/usr/bin/env python3
"""Run the host pipeline against a built (optionally original-derived) local disc."""
import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile
from prepare_cartram import prepare
ROOT=Path(__file__).resolve().parents[1]

def check(root):
    root=Path(root).resolve();dep=prepare()
    sources=[ROOT/'tests/native/test_phase1b3.c',ROOT/'src/cartram/integration.c',ROOT/'src/phase1b3/scene.c',
        ROOT/'src/native/renderer.c',ROOT/'src/native/resource.c']
    sources += [dep/'src'/f'{n}.c' for n in ('md_cartram','profiles','arena','boot','loader','resource_crc')]
    with tempfile.TemporaryDirectory() as tmp:
        exe=Path(tmp)/'test'
        subprocess.run([shutil.which('clang') or 'cc','-O1','-g','-std=c99','-Wall','-Wextra','-Werror',
            '-fsanitize=address,undefined','-fno-sanitize-recover=all',
            *['-I'+str(p) for p in (dep/'include',ROOT/'src/cartram',ROOT/'src/native',ROOT/'src/phase1b3')],
            *map(str,sources),'-o',str(exe)],check=True)
        result=subprocess.run([str(exe),str(root/'TOMBI-P1B3-DATA.bin')],check=True,capture_output=True,text=True)
        (root/'host-pipeline.log').write_text(result.stdout+result.stderr);print(result.stdout.strip())
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);check(p.parse_args().root)

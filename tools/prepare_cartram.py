#!/usr/bin/env python3
"""Fetch and verify the exact public dependency; never update the lock implicitly."""
import json
from pathlib import Path
import subprocess
ROOT = Path(__file__).resolve().parents[1]

def prepare():
    lock = json.loads((ROOT/'config/md-cartram.lock.json').read_text())
    dest = ROOT/'reference/md-cartram'
    if not dest.exists():
        subprocess.run(['git','clone','--no-checkout',lock['repository'],str(dest)],check=True)
        subprocess.run(['git','-C',str(dest),'checkout','--detach',lock['commit']],check=True)
    actual = subprocess.check_output(['git','-C',str(dest),'rev-parse','HEAD'],text=True).strip()
    dirty = subprocess.check_output(['git','-C',str(dest),'status','--porcelain','--untracked-files=no'],text=True)
    if actual != lock['commit'] or dirty:
        raise RuntimeError('md-cartram differs from lock; preserve local work and use a clean pinned checkout')
    return dest

if __name__ == '__main__':
    print(prepare())

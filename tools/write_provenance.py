#!/usr/bin/env python3
"""Bind reproducible metadata outputs to tools/configuration and source identity."""
import hashlib
import json
from pathlib import Path
import platform
import sys

ROOT=Path(__file__).resolve().parents[1]

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    outputs=[]
    for path in sorted((ROOT/'reports').rglob('*')):
        if path.is_file() and path.name!='PROVENANCE.json' and not any(part.startswith('.') for part in path.relative_to(ROOT/'reports').parts):
            outputs.append({'path':path.relative_to(ROOT).as_posix(),'bytes':path.stat().st_size,'sha256':sha(path)})
    inputs=[]
    paths=sorted((ROOT/'tools').glob('*.py'))+sorted((ROOT/'tests').glob('*.py'))+sorted((ROOT/'config').glob('*.json'))+[ROOT/'Makefile',ROOT/'.gitignore',ROOT/'.gitattributes']
    for path in paths:inputs.append({'path':path.relative_to(ROOT).as_posix(),'sha256':sha(path)})
    result={'schema_version':1,'python':sys.version,'platform':platform.system(),'machine':platform.machine(),'disc_identity_report':'reports/disc/disc.json','source_snapshots_report':'reports/sources.json','tool_and_config_inputs':inputs,'outputs':outputs,'limitations':['Binds metadata outputs to this checkout and input identities, not runtime/hardware behavior.', 'Originals, extracted bytes and reference source trees are intentionally not embedded.', 'No network upload or staging is performed.']}
    target=ROOT/'reports/PROVENANCE.json';target.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(f'Bound {len(inputs)} tool/config/test inputs and {len(outputs)} report outputs')
if __name__=='__main__':main()

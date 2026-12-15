import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from phase1b_media import pack
from prepare_cartram import prepare

class Phase1B(unittest.TestCase):
    def test_mcr1_crc_and_boundaries(self):
        data=bytes(range(256))*4096
        track=pack([dict(id=2,type=1,data=data),dict(id=1,type=2,data=b'ab')])
        self.assertEqual(track[:4],b'MCR1')
        self.assertEqual(struct.unpack_from('>I',track,20)[0],zlib.crc32(track[32:96]))
        for at,expected in [(32,b'ab'),(64,data)]:
            rid,kind,off,n,logical,align,crc,flags=struct.unpack_from('>8I',track,at)
            self.assertEqual(off%2048,0);self.assertEqual(track[off:off+n],expected)
            self.assertEqual(crc,zlib.crc32(expected));self.assertEqual(n,logical)
        for entries in [[],[dict(id=1,type=1,data=b'a')],[dict(id=0,type=1,data=b'ab')],
                        [dict(id=1,type=1,data=b'ab',alignment=3)]]:
            with self.assertRaises(ValueError):pack(entries)

    def test_upstream_boot_and_adapter(self):
        dep=prepare();cc=shutil.which('clang') or 'cc'
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(['make','-s','-C',str(dep),'check','BUILD='+tmp,'CC='+cc],check=True)
            subprocess.run([cc,'-std=c99','-Wall','-Wextra','-Werror','-I'+str(dep/'include'),'-c',str(ROOT/'src/cartram/integration.c'),'-o',tmp+'/integration.o'],check=True)

    def test_sparse_span_crc_and_reuse(self):
        dep=prepare();cc=shutil.which('clang') or 'cc'
        with tempfile.TemporaryDirectory() as tmp:
            sources=[ROOT/'tests/native/test_cartram.c',ROOT/'src/cartram/integration.c']
            sources += [dep/'src'/f'{name}.c' for name in ('md_cartram','profiles','arena','boot','resource_crc')]
            subprocess.run([cc,'-O1','-g','-fsanitize=address,undefined','-fno-sanitize-recover=all',
                '-I'+str(dep/'include'),'-I'+str(ROOT/'src/cartram'),*map(str,sources),'-o',tmp+'/test'],check=True)
            subprocess.run([tmp+'/test'],check=True)

    def test_compact_source_pairs(self):
        source='''#include <assert.h>
#include "diagnostic.h"
int main(void){unsigned i;assert(BENCH_CASES==40);
for(i=0;i<40;i+=8){unsigned j;for(j=0;j<6;j+=2){
BenchConfig a=bench_compact_config(i+j),b=bench_compact_config(i+j+1);
assert(a.profile==b.profile && a.load==b.load && a.mode==b.mode);
assert(a.source==0 && b.source==1);}}return 0;}'''
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'test.c').write_text(source)
            subprocess.run([shutil.which('clang') or 'cc','-I'+str(ROOT/'src/native'),str(p/'test.c'),str(ROOT/'src/native/diagnostic.c'),'-o',str(p/'test')],check=True)
            subprocess.run([str(p/'test')],check=True)

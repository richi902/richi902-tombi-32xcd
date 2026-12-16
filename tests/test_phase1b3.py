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
from phase1b3_assets import scene_bytes,iso,generate
from phase1a_assets import synthetic
from prepare_cartram import prepare
from phase1b3_sprites import sprites

class Phase1B3(unittest.TestCase):
    def test_tsc3_complete_geometry_and_aligned_banks(self):
        s,_=synthetic();data=scene_bytes(s)
        self.assertEqual(data[:4],b'TSC3')
        total,count,textures,off,stride=struct.unpack_from('>5I',data,8)
        self.assertEqual((total,count,stride),(len(data),1000,32))
        self.assertEqual(off%32,0);self.assertEqual(total-off,count*32)
        actual=[]
        for at in range(off,len(data),32):
            actual.append(tuple(struct.unpack_from('>hhhBB',data,at+k*8) for k in range(3)))
        self.assertCountEqual(actual,[tuple(t['vertices']) for t in s['triangles']])

    def test_host_iso_pipeline_renderer_and_lifetimes(self):
        dep=prepare()
        with tempfile.TemporaryDirectory(dir=ROOT/'build',prefix='p1b3-test-') as tmp:
            out=Path(tmp);_,report=generate(out)
            sources=[ROOT/'tests/native/test_phase1b3.c',ROOT/'src/cartram/integration.c',
                ROOT/'src/phase1b3/scene.c',ROOT/'src/native/renderer.c',ROOT/'src/native/resource.c']
            sources += [dep/'src'/f'{n}.c' for n in ('md_cartram','profiles','arena','boot','loader','resource_crc')]
            exe=out/'test'
            subprocess.run([shutil.which('clang') or 'cc','-O1','-g','-std=c99','-Wall','-Wextra','-Werror',
                '-fsanitize=address,undefined','-fno-sanitize-recover=all',
                *['-I'+str(p) for p in (dep/'include',ROOT/'src/cartram',ROOT/'src/native',ROOT/'src/phase1b3')],
                *map(str,sources),'-o',str(exe)],check=True)
            subprocess.run([str(exe),str(out/'TOMBI-P1B3-DATA.bin')],check=True)
            image=(out/'TOMBI-P1B3-DATA.bin').read_bytes()
            self.assertEqual(image[16*2048:16*2048+7],b'\1CD001\1')
            self.assertEqual(image[32*2048:32*2048+4],b'MCR1')

    def test_spr_static_clut_and_unresolved_frames(self):
        class Fixture:
            def slice(self,b):return b['data']
        source=Fixture()
        base=dict(language_index=0,area='AREA00',group=0)
        palette=struct.pack('<16H',0,31,*([0]*14))
        pixels=struct.pack('<16H',*([0x1111]*16))
        part=struct.pack('<BBHBBHBBBBBBbb',0,0,0,7,0,1,0,7,8,8,7,7,0,0)
        source.blocks=[dict(base,record=0,family='GRPX',vram_x=0,vram_y=0,width_words=16,height=1,data=palette),
            dict(base,record=1,family='GRPX',vram_x=64,vram_y=0,width_words=2,height=8,data=pixels),
            dict(base,record=2,family='SPR',data=struct.pack('<HH',1,4)+part)]
        payload,report=sprites(source,'AREA00')
        self.assertEqual((report['resolved_frames'],report['unresolved_frames']),(1,0))
        self.assertEqual(payload[:4],b'TSP3');self.assertEqual(payload[2048:],bytes([224])*1024)
        source.blocks=source.blocks[1:]
        _,report=sprites(source,'AREA00')
        self.assertEqual((report['resolved_frames'],report['unresolved_frames']),(0,1))

    def test_release_pin(self):
        lock=json.loads((ROOT/'config/md-cartram.lock.json').read_text())
        self.assertEqual(lock['commit'],'f758eb287d0a7156dfca3b956ac02b618419d95f')
        self.assertEqual(lock['tag_baseline'],'v0.2.0-alpha')

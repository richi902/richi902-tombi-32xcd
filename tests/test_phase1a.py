import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from phase1a_assets import synthetic, pack_texture, emit, rgb332
from build_phase1a import finalize


class Phase1A(unittest.TestCase):
    def test_synthetic_native_with_sanitizers(self):
        cc=shutil.which('clang') or shutil.which('cc')
        self.assertIsNotNone(cc,'host C compiler required for renderer validation')
        with tempfile.TemporaryDirectory() as temp:
            tmp=Path(temp);assets=tmp/'assets.c';emit([synthetic()[0]],assets)
            exe=tmp/'test'
            subprocess.run([cc,'-std=c99','-Wall','-Wextra','-Werror','-O1','-g',
                '-fsanitize=address,undefined','-fno-sanitize-recover=all','-I'+str(ROOT/'src/native'),
                str(ROOT/'tests/native/test_renderer.c'),str(ROOT/'src/native/renderer.c'),
                str(ROOT/'src/native/resource.c'),str(ROOT/'src/native/diagnostic.c'),str(assets),'-o',str(exe)],check=True)
            result=subprocess.run([exe],check=True,capture_output=True,text=True)
            self.assertIn('tests PASS',result.stdout)

    def test_palette_and_packing(self):
        self.assertEqual(rgb332(0),0)
        self.assertEqual(rgb332(0x7fff),255)
        p=pack_texture([0,31,31,0],2,2)
        self.assertEqual((p['bpp'],p['data']),(4,b'\x10\x01'))
        p=pack_texture(list(range(256)),16,16,True)
        self.assertEqual((p['bpp'],len(p['data'])),(4,128))
        self.assertLessEqual(len(set(p['palette'])),16)
        marker=synthetic()[0]['textures'][-1]
        self.assertEqual(marker['bpp'],4)
        self.assertIn(0,marker['data'])  # transparent center in actual ROM sprite asset

    def test_rom_gate(self):
        data=bytearray(0x1000);data[0x100:0x110]=b'SEGA 32X        '
        struct.pack_into('>7I',data,0x3d4,0x800,0,0x300,0x6000240,0x6000244,0x6000000,0x6000120)
        syms={'_stext':0x800,'_sdata':0x300}
        result=finalize(data,syms);self.assertEqual(len(result),8192)
        self.assertEqual(struct.unpack_from('>I',result,0x1a4)[0],8191)
        self.assertEqual(struct.unpack_from('>H',result,0x18e)[0],sum(struct.unpack('>'+str((len(result)-512)//2)+'H',result[512:]))&65535)
        with self.assertRaises(ValueError):finalize(data+bytearray(4*1024*1024),syms)
        data[0x100]=0
        with self.assertRaises(ValueError):finalize(data,syms)

    def test_benchmark_ids_unique(self):
        from phase1a_benchmarks import config, CASES
        values=[config(n) for n in range(CASES)]
        self.assertEqual(CASES,1440)
        self.assertEqual(len({tuple(v for k,v in c.items() if k!='case') for c in values}),1440)
        with self.assertRaises(ValueError):config(1440)

    def test_original_output_path_refused(self):
        result=subprocess.run([sys.executable,ROOT/'tools/phase1a_assets.py','--out',ROOT/'reports/unsafe-assets'],capture_output=True)
        self.assertNotEqual(result.returncode,0)
        self.assertFalse((ROOT/'reports/unsafe-assets').exists())

if __name__=='__main__':unittest.main()

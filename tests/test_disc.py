import importlib.util
import json
from pathlib import Path
import struct
import tempfile
import unittest

MODULE = Path(__file__).resolve().parents[1] / 'tools' / 'analyze_disc.py'
spec = importlib.util.spec_from_file_location('analyze_disc', MODULE)
a = importlib.util.module_from_spec(spec); spec.loader.exec_module(a)

def record(lba, size, name, directory=False):
    n = 33 + len(name) + (len(name) % 2 == 0)
    b = bytearray(n); b[0] = n
    struct.pack_into('<I', b, 2, lba); struct.pack_into('>I', b, 6, lba)
    struct.pack_into('<I', b, 10, size); struct.pack_into('>I', b, 14, size)
    b[25] = 2 if directory else 0
    struct.pack_into('<H', b, 28, 1); struct.pack_into('>H', b, 30, 1)
    b[32] = len(name); b[33:33+len(name)] = name
    return b

def iso_image(filename=b'HELLO.TXT;1', payload=b'hello'):
    data = bytearray(24 * 2048)
    p = bytearray(2048); p[0:7] = b'\x01CD001\x01'
    p[8:40] = b'PLAYSTATION'.ljust(32); p[40:72] = b'TEST'.ljust(32)
    struct.pack_into('<I', p, 80, 24); struct.pack_into('>I', p, 84, 24)
    struct.pack_into('<H', p, 128, 2048); struct.pack_into('>H', p, 130, 2048)
    root = record(20, 2048, b'\0', True); p[156:156+len(root)] = root
    data[16*2048:17*2048] = p
    dr = record(20,2048,b'\0',True)+record(20,2048,b'\1',True)+record(21,len(payload),filename)
    data[20*2048:20*2048+len(dr)] = dr
    data[21*2048:21*2048+len(payload)] = payload
    return bytes(data)

def raw_image(iso, mode=2, form2_lba=None):
    result=bytearray()
    for i in range(len(iso)//2048):
        b=bytearray(2352); b[:12]=a.SYNC; b[15]=mode
        if mode==2:
            if i==form2_lba: b[18]=b[22]=0x20
            b[24:2072]=iso[i*2048:(i+1)*2048]
        else: b[16:2064]=iso[i*2048:(i+1)*2048]
        result+=b
    return result

class DiscTests(unittest.TestCase):
    def test_iso_bin_and_cue_have_same_files(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)
            (p/'d.iso').write_bytes(iso_image())
            (p/'d.bin').write_bytes(raw_image(iso_image()))
            (p/'d.cue').write_text('FILE "d.bin" BINARY\n TRACK 01 MODE2/2352\n INDEX 01 00:00:00\n')
            hashes=[]
            for ext in ('iso','bin','cue'):
                report=p/ext
                summary=a.analyze(p/('d.'+ext),report)
                self.assertEqual(summary['file_count'],1)
                hashes.append(json.loads((report/'files.json').read_text())[0]['sha256_logical2048'])
            self.assertEqual(len(set(hashes)),1)
    def test_mode1_raw(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'d.bin'; p.write_bytes(raw_image(iso_image(),1))
            d=a.Disc(p)
            try: self.assertEqual(d.read(d.files()[0])[0],b'hello')
            finally: d.close()
    def test_form2_detected_and_extent_retained(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'d.bin'; p.write_bytes(raw_image(iso_image(),form2_lba=21))
            d=a.Disc(p)
            try:
                r=d.files()[0]; self.assertEqual(d.read(r),(b'hello',1))
                self.assertEqual(len(d.raw(r['lba'])),2352)
            finally: d.close()
    def test_multitrack_offset_excludes_audio(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)
            (p/'d.bin').write_bytes(bytes(2352*2)+raw_image(iso_image())+bytes(2352*4))
            (p/'d.cue').write_text('FILE "d.bin" BINARY\n TRACK 01 MODE2/2352\n INDEX 01 00:00:02\n TRACK 02 AUDIO\n INDEX 01 00:00:26\n')
            d=a.Disc(p/'d.cue')
            try:
                self.assertEqual(d.sectors,24)
                self.assertEqual(d.read(d.files()[0])[0],b'hello')
                self.assertEqual(d.tracks[1]['sectors'],4)
            finally: d.close()
    def test_traversal_rejected(self):
        for name in ('../bad','/abs','A/../B','A\\B','C:bad'):
            with self.assertRaises(a.FormatError): a.safe_relative(name)
    def test_hostile_iso_name(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'d.iso'; p.write_bytes(iso_image(b'../BAD;1'))
            d=a.Disc(p)
            try:
                with self.assertRaises(a.FormatError): d.files()
            finally: d.close()
    def test_truncated_image(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'d.iso'; p.write_bytes(iso_image()[:-1])
            with self.assertRaises(a.FormatError): a.Disc(p)
    def test_extraction_safety(self):
        with self.assertRaises(a.FormatError): a.protected_output(Path('/tmp/assets'))
        self.assertTrue(a.protected_output(a.ROOT/'generated'/'test').is_relative_to(a.ROOT/'generated'))
    def test_extracted_input_unknown_live_ram(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td); (p/'in').mkdir(); (p/'in'/'sample').write_bytes(b'data')
            a.analyze(p/'in',p/'out')
            r=json.loads((p/'out'/'files.json').read_text())[0]
            self.assertIsNone(r['runtime_resident_bytes']); self.assertIsNone(r['decompressed_size_bytes'])
    def test_directory_endian_mismatch(self):
        b=record(20,2048,b'X'); b[6]^=1
        d=object.__new__(a.Disc); d.sectors=100
        with self.assertRaises(a.FormatError): d.record(b)
    def test_unsupported_cue_fails_closed(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'x.cue'; p.write_text('FILE "x.bin" BINARY\n TRACK 01 MODE2/2336\n INDEX 01 00:00:00')
            with self.assertRaises(a.FormatError): a.parse_cue(p)

if __name__=='__main__': unittest.main()

import importlib.util
from pathlib import Path
import struct
import unittest
spec=importlib.util.spec_from_file_location('resources',Path(__file__).resolve().parents[1]/'tools/analyze_resources.py')
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)

class ResourceParsers(unittest.TestCase):
    def test_gam_overlap_and_size(self):
        data=b'GAM\0'+struct.pack('<I',6)+struct.pack('<H',2)+b'A'+bytes([1,5])
        out,info=r.decode_gam(data)
        self.assertEqual(out,b'AAAAAA');self.assertEqual(info['consumed_bytes'],13)
    def test_gam_rejects_bad_reference(self):
        for tokens in (b'\0\1',b'\1\1',b'\1\0'):
            with self.assertRaises(r.ResourceError):r.decode_gam(b'GAM\0'+struct.pack('<I',2)+b'\1\0'+tokens)
    def test_gam_truncated_and_cap(self):
        with self.assertRaises(r.ResourceError):r.decode_gam(b'GAM\0'+struct.pack('<I',1)+b'\0')
        with self.assertRaises(r.ResourceError):r.decode_gam(b'GAM\0'+struct.pack('<I',3),limit=2)
    def test_wpp_frame_dimensions(self):
        # Literal width=1 word, height=1, two pixel bytes.
        frame=b'\0\1\0\1\0\xab\xcd'
        self.assertEqual(r.decode_wpp(frame),(6,4,1))
        bank=struct.pack('<III',1,12,12+len(frame))+frame
        self.assertEqual(r.parse_wpp(bank)['frames'],1)
    def test_wpp_rejects_truncated_run(self):
        with self.assertRaises(r.ResourceError):r.decode_wpp(b'\1\5')
    def test_spr_bounds(self):
        spr=struct.pack('<HH',1,4)+bytes(16)
        self.assertEqual(r.parse_spr(spr),{'frames':1,'parts':1})
        with self.assertRaises(r.ResourceError):r.parse_spr(spr[:-1])
    def test_wmd_empty_model(self):
        model=struct.pack('<II',1,8)+bytes(32)
        self.assertEqual(r.parse_wmd(model)['polygons'],0)
        with self.assertRaises(r.ResourceError):r.parse_wmd(model+b'X')
    def test_whm_shared_columns(self):
        # Two columns reference one boundary list (deduplicate physical records).
        b=bytes([0x11,1])+struct.pack('<HHH',0,16,0)+struct.pack('<H',10)+struct.pack('<HH',4,4)+struct.pack('<H',1)+bytes(8)
        self.assertEqual(r.parse_whm(b)['boundary_records'],1)
    def test_loader_continuation_and_end(self):
        rec=struct.pack('<hBBIIhhI',1,255,0x50,0,20,0,0,3)
        sub=struct.pack('<hBBIIhhI',0,255,0x70,0,8,0,0,0xffffffff)
        end=struct.pack('<hBBIIhhI',-1,0,0,0,0,0,0,0)
        lists,meta=r.read_lists(struct.pack('<I',1)+rec+sub+end,['dummy','AREA00/D001.GAM'])
        self.assertEqual(len(lists),1);self.assertEqual(lists[0][1]['type'],0xffffffff)
    def test_wmd_untextured_quad_stride(self):
        # One G4 record: four colours, four coordinate records, normals, trailer.
        colour=bytes([128,128,128,0x38])+bytes(12)
        vertices=b''.join(struct.pack('<hhhH',x,y,0,0) for x,y in [(0,0),(1,0),(0,1),(1,1)])
        packet=colour+vertices+bytes(36)
        model=struct.pack('<II',1,8)+bytes(28)+struct.pack('<I',1)+packet
        d=r.parse_wmd(model)
        self.assertEqual(d['polygons'],1);self.assertEqual(d['unique_coordinate_vertices'],4)
    def test_tim_bank_embedded_gam(self):
        tim=struct.pack('<II',16,0)+struct.pack('<I4H',14,0,0,1,1)+b'AB'
        packed=b'GAM\0'+struct.pack('<I',len(tim))
        for start in range(0,len(tim),16):packed+=b'\0\0'+tim[start:start+16]
        bank=struct.pack('<II',8,8+len(packed))+packed
        self.assertEqual(r.parse_tim_bank(bank)['embedded_tim_images'],1)
    def test_loader_footer_pointers(self):
        rec=struct.pack('<hBBIIhhI',1,255,0x50,0,20,0,0,3)
        end=struct.pack('<hBBIIhhI',-1,0,0,0,0,0,0,0)
        lists,meta=r.read_lists(struct.pack('<I',1)+rec+end+struct.pack('<I',0x80010004),['dummy','AREA00/D001.GAM'])
        self.assertTrue(meta['footer_validated']);self.assertEqual(meta['trailing_bytes'],4)
    def test_cd_table_recovers_language_anchor_shift(self):
        start=0x6e1dc-24
        b=bytearray(start+103*8)
        manifest=[]
        def bcd(v):return (v//10)*16+v%10
        for i in range(103):
            lba=1000+i;absolute=lba+150
            loc=bytes([bcd(absolute//4500),bcd(absolute//75%60),bcd(absolute%75),0])
            struct.pack_into('<4sI',b,start+i*8,loc,128+i)
            manifest.append({'path':f'AREA00/F{i:03}.GAM','lba':lba,'iso_size_bytes':128+i})
        offset,names=r.resolve_table(bytes(b),manifest)
        self.assertEqual(offset,start);self.assertEqual(len(names),103)
    def test_extracted_file_must_match_manifest(self):
        import tempfile, json
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); fs=root/'fs'; fs.mkdir(); (fs/'asset').write_bytes(b'changed')
            manifest=root/'manifest.json'
            manifest.write_text(json.dumps([{'path':'asset','iso_size_bytes':7,'sha256_logical2048':'wrong'}]))
            with self.assertRaisesRegex(r.ResourceError,'differs from disc manifest'):
                r.analyze(fs,manifest,root/'out')
    def test_bcd_location_validation(self):
        self.assertEqual(r.bcd_lba(bytes([0,2,0,0])),0)
        self.assertIsNone(r.bcd_lba(bytes([0,0x6a,0,0])))

if __name__=='__main__':unittest.main()

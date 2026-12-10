import copy
import importlib.util
import json
from pathlib import Path
import struct
import tempfile
import unittest
import zlib

SPEC=importlib.util.spec_from_file_location('geometry_viewer',Path(__file__).resolve().parents[1]/'tools/geometry_viewer.py')
viewer=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(viewer)


def fixture():
    poly={'object':0,'batch':0,'vertices':[[0,0,0],[100,0,0],[0,100,0]],'colors':[[1,2,3]]*3,'material':0}
    return {'schema_version':1,'area':'SYNTHETIC','group':1,'polygons':[poly],
            'converted_polygons':[copy.deepcopy(poly)],'cells':[{'id':0,'bounds':[0,0,0,100,100,0],'visible':[0],'resident_bytes':300,'prefetch_bytes':200}],
            'camera_path':[{'position':[50,50,0],'cell':0}],'path_kind':'synthetic_test'}


class GeometryViewerTests(unittest.TestCase):
    def test_exact_and_attribute_or_order_change(self):
        data=fixture()
        self.assertTrue(viewer.comparison(data)['exact_coordinate_attribute_order_match'])
        data['converted_polygons'][0]['colors'][0]=[9,9,9]
        self.assertEqual(viewer.comparison(data)['mismatched_polygons'],1)
        data=fixture();data['converted_polygons'][0]['vertices'].reverse()
        self.assertEqual(viewer.comparison(data)['mismatch_indices'],[0])

    def test_raw_attribute_changes_are_compared(self):
        data=fixture()
        for key in ('corner_tail_hex','prefix_hex','trailer_hex'):
            data['polygons'][0][key]='1234'
            data['converted_polygons'][0][key]='1234'
        self.assertTrue(viewer.comparison(data)['exact_coordinate_attribute_order_match'])
        data['converted_polygons'][0]['trailer_hex']='1235'
        self.assertEqual(viewer.comparison(data)['mismatch_indices'],[0])
        data=fixture();data['polygons'][0]['optional']=None
        self.assertEqual(viewer.comparison(data)['mismatch_indices'],[0])

    def test_missing_and_added_polygon(self):
        data=fixture();data['converted_polygons']=[]
        self.assertEqual(viewer.comparison(data)['mismatch_indices'],[0])
        data=fixture();data['converted_polygons'].append(copy.deepcopy(data['polygons'][0]))
        self.assertEqual(viewer.comparison(data)['mismatch_indices'],[1])

    def test_validation_rejects_bad_geometry_and_cell(self):
        data=fixture();data['cells'][0]['visible']=[1]
        with self.assertRaises(ValueError):viewer.validate(data)
        data=fixture();data['polygons'][0]['vertices'][0][0]=float('nan')
        with self.assertRaises(ValueError):viewer.validate(data)
        data=fixture();data['cells'][0]['resident_bytes']=1
        with self.assertRaises(ValueError):viewer.validate(data)
        data=fixture();data['camera_path'][0]['cell']=99
        with self.assertRaises(ValueError):viewer.validate(data)

    def test_png_is_decodable_and_html_escapes_script(self):
        data=fixture();data['area']='</script><script>alert(1)</script>'
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'image.png';viewer.write_png(data,out)
            raw=out.read_bytes();self.assertEqual(raw[:8],b'\x89PNG\r\n\x1a\n')
            self.assertEqual(struct.unpack('>II',raw[16:24]),(1280,620))
            offset=8;compressed=b''
            while offset<len(raw):
                n=struct.unpack_from('>I',raw,offset)[0];kind=raw[offset+4:offset+8];payload=raw[offset+8:offset+8+n]
                self.assertEqual(zlib.crc32(kind+payload)&0xffffffff,struct.unpack_from('>I',raw,offset+8+n)[0])
                if kind==b'IDAT':compressed+=payload
                offset+=12+n
            self.assertEqual(len(zlib.decompress(compressed)),620*(1+1280*3))
            out=Path(tmp)/'viewer.html';viewer.write_html(data,out)
            self.assertNotIn('</script><script>alert(1)</script>',out.read_text())

    def test_export_refuses_repository_artifacts(self):
        with tempfile.TemporaryDirectory() as tmp:
            src=Path(tmp)/'viewer.json';src.write_text(json.dumps(fixture()))
            with self.assertRaises(ValueError):viewer.export_one(src,viewer.ROOT/'generated/viewer-test')
            row=viewer.export_one(src,Path(tmp)/'artifacts')
            self.assertEqual(len(row['artifacts']),2)
            self.assertTrue(row['comparison']['exact_coordinate_attribute_order_match'])
            self.assertNotIn('polygons',row)
            self.assertNotIn('converted_polygons',row)
            self.assertNotIn('cells',row['comparison'])


if __name__=='__main__': unittest.main()

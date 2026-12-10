import importlib.util
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('pressure',ROOT/'tools/summarize_resource_pressure.py')
pressure=importlib.util.module_from_spec(spec);spec.loader.exec_module(pressure)


def row(area,group,language,size,valid='True'):
    return dict(area=area,group=group,language_index=language,all_wmd_valid=valid,
                compressed_source_bytes=size,expanded_source_bytes=size,
                resource_slice_bytes=size,vram_upload_bytes=size,polygons=size,
                vertex_corners=size,unique_coordinates_per_wmd_block_sum=size,
                bytes_by_family='{"WMD":'+str(size)+'}')


class PressureTests(unittest.TestCase):
    def test_population_excludes_system_base_and_duplicate_languages(self):
        rows=[row('AREA00','1','0',10),row('AREA00','2','0',30),
              row('AREA00','0','0',999),row('SYSTEM','1','0',999),
              row('AREA00','1','1',999)]
        areas=[dict(area='AREA00',base_plus_sections='[{"group":1,"base_plus_section_slice_bytes":60,"base_plus_section_vram_upload_bytes":40}]')]
        results=pressure.summarize(rows,areas)
        for item in results[:8]:
            self.assertEqual((item['n'],item['mean'],item['median'],item['maximum']),(2,20,20,30))
        self.assertEqual(results[8]['maximum'],60)
    def test_incomplete_geometry_cannot_be_reported_as_full_distribution(self):
        with self.assertRaisesRegex(ValueError,'incomplete WMD'):
            pressure.summarize([row('AREA00','1','0',10,'False')],[])

if __name__=='__main__':
    unittest.main()

import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import runtime_camera_viewer as camera


def row(frame=1,cls='normal_new_game_input',scenario='new_game',active=True,section=0):
    return {'event':'frame','frame':frame,'trace_class':cls,'scenario':scenario,'area':0,'section':section,
            'gameplay_running':active,'camera_scroll_raw_words':[1,0,65536,0xffffffff,0x80000000,0,0,0]}


def fixture():
    return {'schema_version':1,'area':'AREA00','group':1,'polygons':[],'converted_polygons':[],
            'cells':[{'id':0,'bounds':[0,0,0,512,0,0],'visible':[],'resident_bytes':0,'prefetch_bytes':0}],
            'camera_path':[{'position':[256,0,1024],'cell':0}],'path_kind':'synthetic_test'}


class RuntimeCameraViewerTests(unittest.TestCase):
    def test_signed_fixed_extremes_and_fraction(self):
        self.assertEqual(camera.signed_fixed(0xffffffff),-1/65536)
        self.assertEqual(camera.signed_fixed(0x80000000),-32768)
        self.assertEqual(camera.signed_fixed(-65536),-1)
        self.assertEqual(camera.scroll_position(row()),[1,-1/65536,-32768])
        for bad in (True,1.5,1<<32,-(1<<31)-1):
            with self.assertRaises(ValueError):camera.signed_fixed(bad)

    def test_classes_loader_boundaries_and_snapshot_rewind_stay_separate(self):
        rows=[row(1),row(2),row(3,active=False),row(4),row(1),row(2,cls='artificial_debug_select'),row(3,cls='bootstrap')]
        with tempfile.TemporaryDirectory() as tmp:
            trace=Path(tmp)/'trace.jsonl';trace.write_text(''.join(json.dumps(x)+'\n' for x in rows))
            segments,coverage=camera.read_segments(trace)
            self.assertEqual([len(s['samples']) for s in segments],[2,1,1,1])
            self.assertEqual(segments[-1]['category'],'artificial_debug_select_hle_observed')
            self.assertEqual(coverage['excluded_tables'],{'gameplay_running_not_confirmed':1,'unsupported_trace_class':1})

    def test_raw_only_payload_has_no_world_path_or_cell_assignment(self):
        segment={'samples':[{'frame':1,'position':[1,2,3]}],'trace_class':'normal_new_game_input','category':'normal_input_hle_observed','scenario':'new_game'}
        geometry=fixture();payload=camera.make_payload(geometry,segment)
        self.assertEqual(payload['camera_path'],[])
        self.assertNotIn('cell',payload['observed_scroll_path'][0])
        self.assertEqual(geometry['path_kind'],'synthetic_test')
        self.assertEqual(payload['world_camera_mapping'],'unknown_not_applied')

    def test_export_is_private_and_report_contains_metadata_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);trace=p/'trace.jsonl';trace.write_text(json.dumps(row())+'\n')
            geometry=p/'geometry/AREA00_1';geometry.mkdir(parents=True);(geometry/'viewer.json').write_text(json.dumps(fixture()))
            report=camera.export(trace,p/'geometry',p/'output')
            self.assertEqual(report['segments'][0]['outside_cells_count'],None)
            self.assertFalse(report['segments'][0]['world_overlay_applied'])
            self.assertNotIn('observed_scroll_path',json.dumps(report))
            self.assertTrue((p/'output/index.html').exists())
            with self.assertRaises(ValueError):camera.export(trace,p/'geometry',p/'output')
            with self.assertRaises(ValueError):camera.export(trace,p/'geometry',camera.ROOT/'generated/runtime-viewer')

    def test_observed_scroll_is_exported_even_without_geometry(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);trace=p/'trace.jsonl';trace.write_text(json.dumps(row(section=99))+'\n')
            report=camera.export(trace,p/'missing-geometry',p/'output')
            self.assertEqual(len(report['segments']),1)
            self.assertEqual(len(report['missing_geometry']),1)
            self.assertIsNone(report['segments'][0]['source_geometry_sha256'])
            self.assertFalse(report['segments'][0]['world_overlay_applied'])

    def test_incomplete_json_trace_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'trace.jsonl';p.write_text('{"event":"frame",')
            with self.assertRaisesRegex(ValueError,'incomplete'):camera.read_segments(p)


if __name__=='__main__':unittest.main()

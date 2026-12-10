import importlib.util
from pathlib import Path
import tempfile
import unittest
import json

spec=importlib.util.spec_from_file_location('runtime',Path(__file__).parents[1]/'tools/phase0b_runtime.py')
runtime=importlib.util.module_from_spec(spec);spec.loader.exec_module(runtime)

class RuntimeTests(unittest.TestCase):
    def test_percentiles_empty_singleton(self):
        self.assertIsNone(runtime.stats([])['median'])
        self.assertEqual(runtime.stats([7])['p99'],7)
        self.assertEqual(runtime.stats([0,10])['p95'],9.5)
    def test_trace_classes_and_loading_are_never_combined(self):
        rows=[]
        for kind,running,value in [('normal_new_game_input',True,10),('artificial_debug_select',True,999),('normal_new_game_input',False,0)]:
            rows.append(dict(event='frame',trace_class=kind,scenario='x',area=6,section=0,gameplay_running=running,submitted_polygons=value))
        groups=runtime.summarize(rows)['groups']
        self.assertEqual(len(groups),3)
        self.assertTrue(all(g['visible_polygons'] is None for g in groups))
        self.assertEqual(sorted(g['metrics']['submitted_polygons']['max'] for g in groups),[0,10,999])
        self.assertTrue(all(g['load_group']==1 for g in groups))
    def test_resource_events_are_not_frames(self):
        self.assertEqual(runtime.summarize([{'event':'cd_read'}])['groups'],[])
    def test_coverage_includes_unexamined_and_ignores_system(self):
        groups=[{'area':'AREA13','group':1,'language_index':0},
                {'area':'AREA13','group':2,'language_index':0},
                {'area':'AREA13','group':2,'language_index':1},
                {'area':'SYSTEM','group':1,'language_index':0}]
        observed={'groups':[{'area':13,'section':0,'gameplay_running':True,
                            'trace_class':'artificial_debug_select',
                            'metrics':{'submitted_polygons':{'n':20}}}]}
        result=runtime.coverage_matrix(groups,observed)
        self.assertEqual(result['group_count'],2)
        self.assertEqual(result['observed_groups'],1)
        self.assertEqual(result['groups'][1]['debug_section'],1)
        self.assertEqual(result['groups'][1]['status'],'not_examined')
        self.assertFalse(result['groups'][0]['normal_input_observed'])

    def test_pinned_symbols_are_main_only(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'config/sces01331r0';p.mkdir(parents=True)
            (p/'symbol_addrs_sces01331r0.txt').write_text('drawModel = 0x80023AB8;\nLOADED_AREA = 0x8009CD98;\n')
            (p/'symbol_addrs_x00.txt').write_text('drawModel = 0x80100000;\n')
            self.assertEqual(runtime.read_symbols(Path(d))['drawModel'],0x80023AB8)

if __name__=='__main__':unittest.main()

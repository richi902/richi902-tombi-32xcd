import copy
import importlib.util
import json
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('budget', ROOT/'tools/check_memory_budget.py')
budget=importlib.util.module_from_spec(spec);spec.loader.exec_module(budget)

class MemoryBudgetTests(unittest.TestCase):
    def setUp(self):
        self.document=json.loads((ROOT/'reports/memory_budget.json').read_text())
    def test_declared_stress_overflow_is_exposed(self):
        rows=budget.validate(self.document)
        failures={(r['architecture'],r['scenario'],r['region']):r['overflow_bytes'] for r in rows if r['overflow_bytes']}
        self.assertEqual(failures,{('cd_only','stress_estimate','sdram'):24576,
                                   ('cd_only','stress_estimate','cd_program_ram'):49152})
    def test_physical_capacity_cannot_be_pooled(self):
        self.document['budgets'][0]['capacity_bytes']+=1024
        with self.assertRaisesRegex(ValueError,'physical capacity'):
            budget.validate(self.document)
    def test_missing_pool_rejected(self):
        self.document['budgets'].pop()
        with self.assertRaisesRegex(ValueError,'missing physical pool'):
            budget.validate(self.document)
    def test_negative_allocation_rejected(self):
        self.document['budgets'][0]['allocations_bytes']['heap']=-1
        with self.assertRaisesRegex(ValueError,'invalid allocation'):
            budget.validate(self.document)
    def test_16bpp_frame_does_not_fit(self):
        self.assertGreater(320*224*2+512,131072)
        self.assertEqual(320*204*2+512,131072)
        self.assertLessEqual(320*224+512,131072)

if __name__=='__main__':
    unittest.main()

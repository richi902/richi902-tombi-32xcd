"""Meaningful accounting and lifecycle invariants, using fabricated resources."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools'))
from phase0b_streaming import (ResourceCache, rectangle_union, pool_plan, cell_cost,
                               required_chunks, io_cost, IO_SCENARIOS, CAPACITIES, stat)


class RectangleTests(unittest.TestCase):
    def test_overlap_is_not_residency(self):
        r = rectangle_union([(0, 0, 8, 4), (4, 2, 8, 4)])
        self.assertEqual(r['upload_bytes'], 128)
        self.assertEqual(r['touched_union_bytes'], 112)
        self.assertEqual(r['repeated_write_bytes'], 16)

    def test_palette_boundary_and_duplicate(self):
        r = rectangle_union([(0, 479, 16, 2)]*2)
        self.assertEqual(r['lower_480_rows_bytes'], 32)
        self.assertEqual(r['upper_32_rows_bytes'], 32)
        self.assertEqual(r['upload_bytes'], 128)
        self.assertEqual(r['touched_union_bytes'], 64)

    def test_bad_rectangle_rejected(self):
        for box in ((-1, 0, 2, 2), (1020, 0, 8, 1), (0, 512, 1, 1), (0, 0, 0, 1)):
            with self.assertRaises(ValueError):
                rectangle_union([box])


class OwnershipTests(unittest.TestCase):
    def test_converter_chunk_identity_and_metadata_accounting(self):
        c = {'area': 'AREA99', 'group': '1', 'cell_id': '0',
             'chunk_sizes': '{"0": 100, "1": 200, "2": 300}',
             'active_chunk_ids': '[0, 1]', 'prefetch_chunk_ids': '[1, 2]',
             'dynamic_bank_bytes': '50', 'metadata_bytes': '10',
             'active_bytes': '350', 'prefetch_bytes': '300', 'total_geometry_bytes': '660'}
        req = required_chunks(c)
        self.assertEqual(sum(req.values()), 660)
        self.assertEqual(len(req), 5)
        with self.assertRaises(ValueError):
            required_chunks({**c, 'prefetch_bytes': '500'})

    def test_evict_before_load_and_shared_permanence(self):
        cache = ResourceCache()
        cache.transition({'old': 100, 'shared': 20}, {'rom_proxy': 4})
        r = cache.transition({'new': 200, 'shared': 20}, {'rom_proxy': 4})
        self.assertEqual(r['evicted'], ['old'])
        self.assertEqual(r['loaded'], ['new'])
        self.assertEqual(r['after_evict_bytes'], 24)
        self.assertEqual(r['resident_bytes'], 224)
        self.assertEqual(r['transfer_bytes'], 200)
        self.assertEqual(cache.transition({})['resident_bytes'], 0)

    def test_changed_identity_and_negative_size_rejected(self):
        cache = ResourceCache()
        cache.transition({'a': 12})
        with self.assertRaises(ValueError):
            cache.transition({'a': 13})
        with self.assertRaises(ValueError):
            cache.transition({'b': -1})
        with self.assertRaises(ValueError):
            cache.transition({'b': 1}, {'b': 2})


class BudgetTests(unittest.TestCase):
    def setUp(self):
        self.base = json.loads((Path(__file__).resolve().parents[1]/'reports/memory_budget.json').read_text())['budgets']

    def test_complete_pools_and_rom_cap(self):
        plan = pool_plan(self.base, 'hybrid', 40*1024, 320)
        self.assertEqual({p['region'] for p in plan}, set(CAPACITIES))
        self.assertTrue(all(p['fits_reservation'] for p in plan))
        rom = next(p for p in plan if p['region']=='cartridge_rom')
        self.assertEqual(rom['reserved_bytes'], 4194304)
        cdrom = next(p for p in pool_plan(self.base, 'cd_only', 40*1024, 320) if p['region']=='cartridge_rom')
        self.assertEqual(cdrom['capacity_bytes'], 0)
        self.assertEqual(cdrom['reserved_bytes'], 0)

    def test_large_geometry_does_not_borrow_framebuffer_slack(self):
        a = pool_plan(self.base, 'hybrid', 64*1024, 320)
        b = pool_plan(self.base, 'hybrid', 64*1024, 256)
        for plan in (a, b):
            sdram = next(p for p in plan if p['region']=='sdram')
            self.assertEqual(sdram['overflow_bytes'], 24*1024)
        fb = next(p for p in b if p['region']=='framebuffer_bank0')
        self.assertEqual(fb['allocations_bytes']['pixels_8bpp'], 256*224)
        self.assertEqual(fb['reserved_bytes'], 128*1024)

    def test_small_payload_can_fail_after_prefetch_and_metadata(self):
        c = {'active_bytes': 20*1024, 'prefetch_bytes': 10*1024,
             'total_geometry_bytes': 31*1024}
        cost = cell_cost(c, 32, 32*1024)
        self.assertTrue(cost['fits_geometry_slot'])
        self.assertFalse(cell_cost(c, 64, 32*1024)['fits_geometry_slot'])
        self.assertEqual(cost['complete_geometry_bytes'], 31*1024+64+16*32)
        self.assertTrue(cell_cost(c, 32, 40*1024)['fits_geometry_slot'])

    def test_transform_and_sort_workspace_is_counted_independently(self):
        c = {'active_bytes': 100, 'prefetch_bytes': 0, 'total_geometry_bytes': 120,
             'active_polygons': 1000, 'active_vertices': 1000}
        cost = cell_cost(c, 2, 32*1024)
        self.assertTrue(cost['fits_geometry_slot'])
        self.assertEqual(cost['render_work_required_bytes'], 20000)
        self.assertFalse(cost['fits_render_work_arrays'])

    def test_invalid_cell_accounting_rejected(self):
        with self.assertRaises(ValueError):
            cell_cost({'active_bytes': 12, 'prefetch_bytes': 5, 'total_geometry_bytes': 16}, 1, 32)


class IoTests(unittest.TestCase):
    def test_audio_consumes_bandwidth_and_scattering_adds_seek(self):
        s = IO_SCENARIOS[0]
        one = io_cost(76*1024, s)
        many = io_cost(76*1024, s, 3)
        self.assertEqual(one['load_ms'], 1500)
        self.assertEqual(many['load_ms'], 2500)
        self.assertEqual(io_cost(0, s)['load_ms'], 0)
        bad = {**s, 'audio_bytes_s': s['gross_bytes_s']}
        self.assertFalse(io_cost(1, bad)['bandwidth_sufficient'])

    def test_cdda_pause_and_resume_explicit(self):
        s = IO_SCENARIOS[2]
        self.assertEqual(io_cost(100*1024, s)['load_ms'], 2000)
        self.assertTrue(s['cdda'])

    def test_disc_scenarios_respect_single_speed_mode1_ceiling(self):
        self.assertTrue(all(s['gross_bytes_s'] <= 75*2048 for s in IO_SCENARIOS))

    def test_population_statistics(self):
        self.assertEqual(stat([1, 2, 3, 4])['median'], 2.5)
        self.assertIsNone(stat([])['maximum'])


if __name__ == '__main__':
    unittest.main()

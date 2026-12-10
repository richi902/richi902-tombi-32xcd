"""Synthetic format fixtures; never requires or embeds game data."""
import copy
from pathlib import Path
import struct
import sys
import unittest
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools'))
import phase0b_geometry as g


def fixture():
    polygons = []
    for batch in range(8):
        nv = 3 + batch % 2
        textured = batch < 4
        gouraud = batch in (2, 3, 6, 7)
        cmd = (0x24, 0x2c, 0x34, 0x3c, 0x20, 0x28, 0x30, 0x38)[batch] | 2
        color_words = bytes((128, 32, 255, cmd)) + (bytes((64, 128, 0, 0))*(nv-1) if gouraud else b'')
        prefix = (struct.pack('<HH', 42, 259) if textured else b'') + color_words
        # Preserve nonzero padding and normal words even if they look redundant.
        trailer_len = g.SIZES[batch] - len(prefix) - nv*8
        polygons.append({'object': 1, 'batch': batch,
                         'vertices': [(0, -32768, 32767), (511, 1, -3), (0, -32768, 32767)] + ([(3, 4, 5)] if nv == 4 else []),
                         'tails': [bytes((k*17, 255-k)) for k in range(nv)],
                         'prefix': prefix, 'trailer': bytes(range(trailer_len))})
    return {'objects': 3, 'batches': 8, 'polygons': polygons}


class GeometryTest(unittest.TestCase):
    def test_all_layouts_preserve_every_source_byte_and_empty_objects(self):
        mesh = fixture()
        source = g.wmd_bytes(mesh)
        parsed = g.parse_mesh(source)
        self.assertEqual(mesh, parsed)
        for layout in g.LAYOUTS:
            with self.subTest(layout=layout):
                encoded = g.encode_mesh(parsed, layout)
                restored = g.decode_mesh(encoded)
                self.assertEqual(g.wmd_bytes(restored), source)
                self.assertEqual(restored, mesh)

    def test_uv_seams_survive_coordinate_dedup(self):
        mesh = fixture()
        source = mesh['polygons'][0]
        self.assertEqual(source['vertices'][0], source['vertices'][2])
        self.assertNotEqual(source['tails'][0], source['tails'][2])
        for layout in g.LAYOUTS:
            self.assertEqual(g.decode_mesh(g.encode_mesh(mesh, layout))['polygons'][0]['tails'], source['tails'])

    def test_compact_four_and_empty_mesh(self):
        mesh = fixture()
        mesh['batches'] = 4
        mesh['polygons'] = mesh['polygons'][:4]
        raw = g.wmd_bytes(mesh)
        self.assertEqual(g.parse_mesh(raw)['batches'], 4)
        self.assertEqual(g.wmd_bytes(g.decode_mesh(g.encode_mesh(mesh))), raw)
        mesh['polygons'] = []
        self.assertEqual(g.wmd_bytes(g.decode_mesh(g.encode_mesh(mesh))), g.wmd_bytes(mesh))

    def test_packed_coordinates_exact_at_signed_endpoints(self):
        values = [(0, 1), (65535, 16), (3, 2), (1023, 10), (7, 3)]
        data = g.pack_bits(values)
        self.assertEqual(g.unpack_bits(data, [x[1] for x in values], 1)[0], tuple(x[0] for x in values))
        with self.assertRaises(g.ResourceError):
            g.pack_bits([(256, 8)])
        with self.assertRaises(g.ResourceError):
            g.unpack_bits(b'\xff', [1], 1)

    def test_truncation_crc_and_reference_rejected(self):
        data = g.encode_mesh(fixture())
        for n in (0, 63, len(data)-1):
            with self.assertRaises(g.ResourceError):
                g.decode_mesh(data[:n])
        bad = bytearray(data)
        bad[-1] ^= 128
        with self.assertRaises(g.ResourceError):
            g.decode_mesh(bytes(bad))
        # A corrupt reference with valid CRC must also be rejected.
        h = list(g.HEADER.unpack_from(data))
        bad = bytearray(data[g.HEADER.size:])
        poly = h[14] + h[15]
        struct.pack_into('<H', bad, poly+6, 65535)
        h[-2] = zlib.crc32(bad)
        with self.assertRaises(g.ResourceError):
            g.decode_mesh(g.HEADER.pack(*h)+bad)

    def test_coordinate_overflow_and_object_index_limit(self):
        mesh = fixture()
        mesh['polygons'][0]['vertices'][0] = (32768, 0, 0)
        with self.assertRaises(g.ResourceError):
            g.encode_mesh(mesh)
        mesh['objects'] = 65536
        with self.assertRaises(g.ResourceError):
            g.encode_mesh(mesh)

    def test_slab_preserves_cross_boundary_polygons_and_counts_prefetch(self):
        mesh = fixture()
        # Wide triangle crosses every camera slab despite centroid elsewhere.
        mesh['polygons'] = mesh['polygons'][:1]
        mesh['polygons'][0]['vertices'] = [(-1000, 0, 0), (1000, 0, 0), (999, 3, 9)]
        cells, chunks = g.make_cells(mesh, dynamic_bytes=700, step=256, window=128)
        self.assertGreater(len(cells), 3)
        for c in cells:
            self.assertEqual(c['missing_polygons'], 0)
            self.assertEqual(c['visible'], [0])
            self.assertEqual(c['active_bytes'], chunks[0]['bytes']+700)
            self.assertEqual(c['total_geometry_bytes'], c['active_bytes']+c['prefetch_bytes']+c['metadata_bytes'])

    def test_chunk_roundtrip_preserves_source_polygon_order(self):
        mesh = fixture()
        for i,p in enumerate(mesh['polygons']):
            p['vertices'] = [(v[0]+i*100, v[1], v[2]) for v in p['vertices']]
        cells, chunks = g.make_cells(mesh, step=128, window=128)
        restored = {}
        for c in chunks:
            for idx, p in zip(c['polygon_ids'], g.decode_mesh(c['encoded'])['polygons']):
                restored[idx] = p
        self.assertEqual([g.raw_polygon(restored[i]) for i in range(len(restored))], [g.raw_polygon(p) for p in mesh['polygons']])
        for c in cells:
            self.assertFalse(set(c['active_chunk_ids']) & set(c['prefetch_chunk_ids']))


if __name__ == '__main__':
    unittest.main()

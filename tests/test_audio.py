"""Synthetic format/validation tests; no protected game fixture data."""
import importlib.util
from pathlib import Path
import struct
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('audio', Path(__file__).resolve().parents[1] / 'tools/analyze_audio.py')
audio = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audio)


def vab(body=bytes([0, 7]) + bytes(14)):
    header = bytearray(3104)  # 32 + 128*16 + 1*16*32 + 256*2
    header[:4] = b'pBAV'
    struct.pack_into('<IIIHHHH', header, 4, 7, 0, len(header) + len(body), 0, 1, 1, 1)
    header[32] = 1
    struct.pack_into('<H', header, 2592 + 2, len(body) // 8)
    return bytes(header), body


def wvd(swapped=False):
    header, body = vab()
    body_region = struct.pack('<II', 8, 8 + len(body)) + body
    header_region = struct.pack('<II', 8, 8 + len(header)) + header
    first, second = (header_region, body_region) if swapped else (body_region, header_region)
    first_start, second_start = 12, 12 + len(first)
    a, b = (second_start, first_start) if swapped else (first_start, second_start)
    return struct.pack('<III', a, b, 12 + len(first) + len(second)) + first + second


def seq():
    return b'pQES' + struct.pack('>IH', 1, 480) + (500000).to_bytes(3, 'big') + bytes([4, 2]) + b'\0\xff\x2f\0'


class AudioMetadata(unittest.TestCase):
    def test_wvd_sample_allocation_not_duration(self):
        bank = audio.parse_wvd(wvd())['banks'][0]
        self.assertEqual(bank['allocated_adpcm_bytes'], 16)
        self.assertEqual(bank['pcm16_mono_capacity_bytes'], 56)
        self.assertEqual(bank['samples'][0]['pcm_capacity_samples'], 28)
        self.assertIsNone(bank['samples'][0]['original_rate_hz'])
        self.assertIsNone(bank['samples'][0]['playback_duration_seconds'])
        self.assertEqual(bank['samples'][0]['first_end_flag_block'], 0)

    def test_header_table_may_precede_body(self):
        self.assertEqual(audio.parse_wvd(wvd(True))['banks'][0]['declared_samples'], 1)

    def test_rejects_bad_outer_size_and_short_header(self):
        for raw in (wvd()[:-1], b'\0' * 11):
            with self.assertRaises(audio.FormatError):
                audio.parse_wvd(raw)

    def test_rejects_outside_and_nonmonotonic_offsets(self):
        for offsets in ((8, 999999), (12, 24, 16)):
            raw = b'\0' * 12 + struct.pack('<%dI' % len(offsets), *offsets) + bytes(32)
            with self.assertRaises(audio.FormatError):
                audio.offset_table(raw, 12, len(raw))

    def test_rejects_truncated_vab_tables(self):
        header, body = vab()
        for h in (header[:20], header[:100]):
            with self.assertRaises(audio.FormatError):
                audio.parse_vab(h, body)

    def test_rejects_oversized_sample_and_misaligned_blocks(self):
        header, body = vab()
        for value in (1, 4):  # 8-byte invalid block, 32 bytes exceeds 16-byte body
            h = bytearray(header)
            struct.pack_into('<H', h, 2594, value)
            with self.assertRaises(audio.FormatError):
                audio.parse_vab(h, body)

    def test_seq_header_big_endian(self):
        info = audio.parse_seq(seq())
        self.assertEqual(info['ppqn'], 480)
        self.assertEqual(info['initial_tempo_us_per_quarter'], 500000)
        self.assertEqual(info['initial_bpm'], 120)
        self.assertEqual(info['time_signature_denominator'], 4)
        self.assertIsNone(info['duration_seconds'])

    def test_rejects_bad_seq_header(self):
        raw = bytearray(seq())
        raw[8:10] = b'\0\0'
        for malformed in (b'pQES', bytes(raw), b'bad!' + seq()[4:]):
            with self.assertRaises(audio.FormatError):
                audio.parse_seq(malformed)

    def test_inventory_records_errors_and_deduplicates_metadata(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / 'bank.WVD').write_bytes(wvd())
            (root / 'bank2.WVD').write_bytes(wvd())
            (root / 'song.SEQ').write_bytes(seq())
            (root / 'broken.WVD').write_bytes(b'broken')
            summary, files, banks, samples, sequences = audio.analyze(root)
            self.assertEqual(summary['error_count'], 1)
            self.assertEqual(summary['parsed_banks'], 2)
            self.assertEqual(summary['sample_occurrences'], 2)
            self.assertEqual(summary['unique_nonempty_sample_hashes'], 1)
            self.assertEqual(len(sequences), 1)

    def test_sound_set_file_id_and_family(self):
        data = struct.pack('<hBBIIhhI', 0, 255, 0x93, 0, 16, 0, 0, 2) + struct.pack('<hBBIIhhI', -1, 0, 0, 0, 0, 0, 0, 0)
        read = lambda address, size: data[address:address + size]
        records = audio.parse_sound_set_records(read, 0, ['SOUND/BANK.WVD'])
        self.assertEqual(records[0]['slot'], 3)
        self.assertEqual(records[0]['path'], 'SOUND/BANK.WVD')
        with self.assertRaises(audio.FormatError):
            audio.parse_sound_set_records(read, 0, ['AREA00/BANK.WVD'])

    def test_unterminated_sound_set(self):
        record = struct.pack('<hBBIIhhI', 0, 255, 0xb0, 0, 16, 0, 0, 2)
        read = lambda address, size: (record * 16)[address:address + size]
        with self.assertRaises(audio.FormatError):
            audio.parse_sound_set_records(read, 0, ['SOUND/SONG.SEQ'])

    def test_area_audio_refuses_unverified_revision(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / 'EXE').mkdir()
            (root / 'EXE/MAIN0.EXE').write_bytes(b'PS-X EXE' + bytes(2040))
            with self.assertRaisesRegex(audio.FormatError, 'verified PAL Rev-0'):
                audio.area_audio_map(root, root / 'nonexistent.json')

    def test_missing_input_fails(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(audio.FormatError):
                audio.analyze(Path(d) / 'absent')


if __name__ == '__main__':
    unittest.main()

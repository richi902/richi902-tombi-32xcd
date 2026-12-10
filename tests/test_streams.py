import sys
from pathlib import Path
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from analyze_disc import FormatError, SYNC
from analyze_streams import inspect_stream

class StreamTests(unittest.TestCase):
    def test_audio_metadata_and_sample_capacity(self):
        b=bytearray(2352); b[:12]=SYNC; b[15]=2
        b[16:20]=b[20:24]=bytes([1,3,0x24,0x01])
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'s'; p.write_bytes(b)
            result=inspect_stream(p); c=result['channels'][0]
            self.assertEqual(result['form2_sector_count'],1)
            self.assertEqual(c['sample_rate_hz'],37800)
            self.assertEqual(c['channels'],2)
            self.assertEqual(c['audio_sampleframe_capacity'],2016)
            self.assertIsNone(c['duration_seconds'])
    def test_truncation_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'s'; p.write_bytes(b'bad')
            with self.assertRaises(FormatError): inspect_stream(p)
    def test_subheader_mismatch_rejected(self):
        b=bytearray(2352); b[:12]=SYNC; b[15]=2; b[16]=1
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'s'; p.write_bytes(b)
            with self.assertRaises(FormatError): inspect_stream(p)
if __name__=='__main__': unittest.main()

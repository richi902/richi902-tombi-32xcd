import sys
from pathlib import Path
import struct
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from analyze_disc import FormatError
from analyze_transitions import parse_entries

class TransitionTests(unittest.TestCase):
    def test_signed_coordinate_and_destination_fields(self):
        rows=parse_entries(struct.pack('<hh4B',-200,300,2,19,2,3))
        self.assertEqual(rows[0]['x'],-200)
        self.assertEqual(rows[0]['destination_area'],'AREA19')
        self.assertEqual(rows[0]['destination_spawn'],3)
    def test_unknown_type_and_truncation_rejected(self):
        for b in (b'bad',struct.pack('<hh4B',0,0,9,0,0,0),struct.pack('<hh4B',0,0,2,22,0,0)):
            with self.assertRaises(FormatError):parse_entries(b)
if __name__=='__main__':unittest.main()

"""Historical BASE ABI milestone; shared handshake now comes from upstream."""
import pathlib
import shutil
import subprocess
import tempfile
import unittest
import sys
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from prepare_cartram import prepare
class Phase1B2(unittest.TestCase):
    def test_upstream_handshake_fail_closed(self):
        dep=prepare()
        with tempfile.TemporaryDirectory() as tmp:
            exe=str(pathlib.Path(tmp)/'handshake')
            subprocess.run([shutil.which('clang') or 'cc','-std=c99','-Wall','-Wextra','-Werror',
                '-fsanitize=address,undefined','-fno-sanitize-recover=all',
                '-I'+str(dep/'include'),str(dep/'src/comm.c'),
                str(dep/'tests/test_comm.c'),'-o',exe],check=True)
            subprocess.run([exe],check=True)

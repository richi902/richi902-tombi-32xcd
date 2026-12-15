import pathlib
import shutil
import subprocess
import tempfile
import unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
class Phase1B2(unittest.TestCase):
    def test_handshake_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe=str(pathlib.Path(tmp)/'handshake')
            subprocess.run([shutil.which('clang') or 'cc','-std=c99','-Wall','-Wextra','-Werror',
                '-fsanitize=address,undefined','-fno-sanitize-recover=all',
                '-I'+str(ROOT/'src/cartram'),str(ROOT/'src/cartram/handshake.c'),
                str(ROOT/'tests/native/test_handshake.c'),'-o',exe],check=True)
            subprocess.run([exe],check=True)

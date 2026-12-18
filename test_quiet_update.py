from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from updater import install

class UpdateTests(unittest.TestCase):
    def test_quiet_restart(self):
        with tempfile.TemporaryDirectory() as d,patch('updater.subprocess.Popen') as launch:
            exe=Path(d)/'folder with spaces'/'setup.exe'
            install(exe)
            args=launch.call_args.args[0]
            self.assertEqual(args[0],str(exe))
            for option in ('/VERYSILENT','/SUPPRESSMSGBOXES','/SP-','/NORESTART','/VAULTUPDATE=1'):
                self.assertIn(option,args)
            self.assertIn('/LOG='+str(exe.with_name('install.log')),args)

import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from proyo import __main__ as cli


class OverrideTests(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        self.home = Path(tmp.name)
        self.local = self.home / '.local' / 'proyo'
        self.package = self.home / 'package'
        self.output = self.home / 'output'
        templates = self.package / 'templates'
        templates.mkdir(parents=True)
        (templates / 'README.md').write_text('default')
        (templates / 'name.txt').write_text('{{name}}')
        (templates / '_._').touch()
        (self.package / 'macros').mkdir()
        (self.package / 'macros' / '_._').write_text('# ~~~\nname = "default"\n... = name')

    def generate(self):
        with patch.object(cli, 'root_dir', str(self.package)), \
                patch.dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home)), \
                patch.object(sys, 'argv', ['proyo', str(self.output)]), \
                patch.object(cli, 'check_output', return_value=b''):
            cli.main()

    def test_no_overrides(self):
        self.generate()
        self.assertEqual((self.output / 'name.txt').read_text().strip(), 'default')
        self.assertFalse(self.local.exists())

    def test_template_overlay(self):
        templates = self.local / 'templates'
        (templates / 'docs').mkdir(parents=True)
        (templates / 'README.md').write_text('local')
        (templates / 'docs' / 'extra.txt').write_text('extra')
        self.generate()
        self.assertEqual((self.output / 'README.md').read_text().strip(), 'local')
        self.assertTrue((self.output / 'docs' / 'extra.txt').exists())
        self.assertTrue((self.output / 'name.txt').exists())
        self.assertEqual((self.package / 'templates' / 'README.md').read_text(), 'default')

    def test_macro_override(self):
        macros = self.local / 'macros'
        macros.mkdir(parents=True)
        (macros / '_._').write_text('# ~~~\nname = "local"\n... = name')
        self.generate()
        self.assertEqual((self.output / 'name.txt').read_text().strip(), 'local')

    def test_local_template_uses_local_macro(self):
        (self.local / 'templates').mkdir(parents=True)
        (self.local / 'templates' / 'README.md').write_text('Hello {{name}}')
        (self.local / 'macros').mkdir()
        (self.local / 'macros' / '_._').write_text('# ~~~\nname = "world"\n... = name')
        self.generate()
        self.assertEqual((self.output / 'README.md').read_text().strip(), 'Hello world')

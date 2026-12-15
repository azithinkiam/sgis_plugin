import importlib.util
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch


ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'scripts'
sys.path.insert(0, str(SCRIPTS))
import build_zip

spec = importlib.util.spec_from_file_location('install_from_repo_test', SCRIPTS / 'install_from_repo.py')
installer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(installer)


class InstallerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / 'repository' / 'sgis_plugin'
        self.source.mkdir(parents=True)
        for name in installer.REQUIRED_FILES:
            path = self.source / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('repository ' + name, encoding='utf-8')
        (self.source / 'config.json').write_text('repository config', encoding='utf-8')
        (self.source / 'core').mkdir()
        (self.source / 'core' / 'new.py').write_text('new content', encoding='utf-8')
        (self.source / 'core' / '__pycache__').mkdir()
        (self.source / 'core' / '__pycache__' / 'old.pyc').write_text('cache', encoding='utf-8')
        self.profile = self.root / 'profile'
        self.profile.mkdir()
        self.source_patch = patch.object(installer, 'PACKAGE_ROOT', self.source)
        self.include_patch = patch.object(build_zip, 'PACKAGE_ROOT', self.source)
        self.source_patch.start()
        self.include_patch.start()
        self.addCleanup(self.source_patch.stop)
        self.addCleanup(self.include_patch.stop)

    def old_plugin(self):
        destination = self.profile / 'python' / 'plugins' / 'sgis_plugin'
        destination.mkdir(parents=True)
        (destination / '__init__.py').write_text('old plugin', encoding='utf-8')
        (destination / 'metadata.txt').write_text('old metadata', encoding='utf-8')
        (destination / 'config.json').write_text('profile config', encoding='utf-8')
        (destination / 'local-data.txt').write_text('keep in backup', encoding='utf-8')
        return destination

    def test_existing_install_preserves_profile_config_and_complete_backup(self):
        old = self.old_plugin()
        destination, backup = installer.install(self.profile)
        self.assertEqual(destination, old)
        self.assertEqual((destination / 'config.json').read_text(encoding='utf-8'), 'profile config')
        self.assertEqual((destination / 'core' / 'new.py').read_text(encoding='utf-8'), 'new content')
        self.assertFalse((destination / 'core' / '__pycache__').exists())
        self.assertEqual((backup / 'local-data.txt').read_text(encoding='utf-8'), 'keep in backup')
        self.assertEqual((backup / '__init__.py').read_text(encoding='utf-8'), 'old plugin')
        self.assertEqual(backup.parent, self.profile / 'sgis_plugin_backups')

    def test_fresh_install_does_not_copy_repository_config(self):
        destination, backup = installer.install(self.profile)
        self.assertIsNone(backup)
        self.assertFalse((destination / 'config.json').exists())
        self.assertTrue((destination / 'config.example.json').is_file())

    def test_missing_source_resource_does_not_touch_installed_plugin(self):
        old = self.old_plugin()
        (self.source / 'gui' / 'forms' / 'jobs_custom.ui').unlink()
        with self.assertRaisesRegex(RuntimeError, 'missing required files'):
            installer.install(self.profile)
        self.assertEqual((old / '__init__.py').read_text(encoding='utf-8'), 'old plugin')

    def test_unrecognized_destination_is_not_replaced(self):
        destination = self.profile / 'python' / 'plugins' / 'sgis_plugin'
        destination.mkdir(parents=True)
        (destination / 'valuable.txt').write_text('untouched', encoding='utf-8')
        with self.assertRaisesRegex(RuntimeError, 'not a recognizable plugin'):
            installer.install(self.profile)
        self.assertTrue((destination / 'valuable.txt').exists())

    def test_failed_swap_restores_previous_installation(self):
        destination = self.old_plugin()
        original = Path.rename
        def fail_staged_rename(path, target):
            if path.name == 'sgis_plugin' and path.parent.name.startswith('.sgis-install-'):
                raise OSError('simulated failure')
            return original(path, target)
        with patch.object(Path, 'rename', fail_staged_rename):
            with self.assertRaisesRegex(RuntimeError, 'previous plugin was restored'):
                installer.install(self.profile)
        self.assertEqual((destination / '__init__.py').read_text(encoding='utf-8'), 'old plugin')
        self.assertEqual((destination / 'config.json').read_text(encoding='utf-8'), 'profile config')

    def test_destination_cannot_overlap_repository(self):
        profile = self.source / 'profile'
        profile.mkdir()
        with self.assertRaisesRegex(RuntimeError, 'must not overlap'):
            installer.install(profile)

    def test_running_qgis_and_detection_errors_are_reported(self):
        with patch.object(installer.sys, 'platform', 'win32'), patch.object(installer.subprocess, 'run') as run:
            run.return_value = Mock(returncode=0, stdout='qgis-bin\n', stderr='')
            with self.assertRaisesRegex(RuntimeError, 'Close all QGIS instances'):
                installer.ensure_qgis_closed()
            run.return_value = Mock(returncode=1, stdout='', stderr='access denied')
            with self.assertRaisesRegex(RuntimeError, 'access denied'):
                installer.ensure_qgis_closed()
            run.return_value = Mock(returncode=0, stdout='', stderr='')
            installer.ensure_qgis_closed()


if __name__ == '__main__':
    unittest.main()

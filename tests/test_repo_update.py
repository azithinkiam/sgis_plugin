import importlib.util
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import Mock, patch


ROOT = Path(__file__).resolve().parents[1]


def load_updater():
    modules = {}
    for name in ('qgis', 'qgis.PyQt', 'qgis.PyQt.QtCore', 'qgis.PyQt.QtWidgets', 'qgis.core',
                 'test_sgis', 'test_sgis.gui', 'test_sgis.tools'):
        modules[name] = types.ModuleType(name)
        modules[name].__path__ = []
    settings = Mock()
    settings.Status.NoError = 0
    modules['qgis.PyQt.QtCore'].QSettings = settings
    widgets = modules['qgis.PyQt.QtWidgets']
    widgets.QFileDialog = Mock()
    widgets.QMessageBox = Mock()
    widgets.QMessageBox.StandardButton.Yes = 1
    widgets.QMessageBox.StandardButton.No = 2
    core = modules['qgis.core']
    core.Qgis = Mock()
    core.QgsApplication = Mock()
    core.QgsMessageLog = Mock()
    spec = importlib.util.spec_from_file_location('test_sgis.tools.sgis_repo_install', ROOT / 'sgis_plugin' / 'tools' / 'sgis_repo_install.py')
    installer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(installer)
    modules[spec.name] = installer
    with patch.dict(sys.modules, modules):
        spec = importlib.util.spec_from_file_location('test_sgis.gui.sgis_repo_update', ROOT / 'sgis_plugin' / 'gui' / 'sgis_repo_update.py')
        updater = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(updater)
    return updater, installer


class RepositoryUpdateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repository = self.root / 'repository'
        self.source = self.repository / 'sgis_plugin'
        self.profile = self.root / 'active-profile'
        self.profile.mkdir()
        self.updater, self.installer = load_updater()
        for name in self.installer.REQUIRED_FILES:
            path = self.source / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('new ' + name, encoding='utf-8')
        self.destination = self.profile / 'python' / 'plugins' / 'sgis_plugin'
        self.destination.mkdir(parents=True)
        for name, contents in (('__init__.py', 'old'), ('metadata.txt', 'old'), ('config.json', 'profile config')):
            (self.destination / name).write_text(contents, encoding='utf-8')
        self.settings = self.updater.QSettings.return_value
        self.settings.value.return_value = ''
        self.settings.status.return_value = 0
        self.updater.QFileDialog.getExistingDirectory.return_value = str(self.repository)
        self.updater.QMessageBox.question.return_value = 1
        self.updater.QgsApplication.qgisSettingsDirPath.return_value = str(self.profile)
        self.iface = Mock()

    def test_installs_into_active_profile_and_preserves_backup(self):
        (self.source / 'config.json').write_text('repository config', encoding='utf-8')
        self.updater.update_from_repository(self.iface)
        self.assertEqual((self.destination / '__init__.py').read_text(encoding='utf-8'), 'new __init__.py')
        self.assertEqual((self.destination / 'config.json').read_text(encoding='utf-8'), 'profile config')
        backups = list((self.profile / 'sgis_plugin_backups').iterdir())
        self.assertEqual(len(backups), 1)
        self.assertEqual((backups[0] / '__init__.py').read_text(encoding='utf-8'), 'old')
        self.settings.setValue.assert_called_once_with(self.updater.REPOSITORY_SETTING, str(self.repository))
        self.updater.QMessageBox.information.assert_called_once()
        self.assertIn('Reload the plugin', self.updater.QMessageBox.information.call_args.args[2])

    def test_cancel_selection_and_confirmation_do_not_install(self):
        self.updater.QFileDialog.getExistingDirectory.return_value = ''
        self.updater.update_from_repository(self.iface)
        self.updater.QMessageBox.question.assert_not_called()
        self.updater.QFileDialog.getExistingDirectory.return_value = str(self.repository)
        self.updater.QMessageBox.question.return_value = 2
        self.updater.update_from_repository(self.iface)
        self.assertEqual((self.destination / '__init__.py').read_text(encoding='utf-8'), 'old')
        self.assertFalse((self.profile / 'sgis_plugin_backups').exists())

    def test_invalid_repository_reports_error_without_changes(self):
        self.updater.QFileDialog.getExistingDirectory.return_value = str(self.root / 'missing')
        self.updater.update_from_repository(self.iface)
        self.iface.messageBar().pushWarning.assert_called_once()
        self.assertIn('missing required files', self.iface.messageBar().pushWarning.call_args.args[1])
        self.updater.QMessageBox.warning.assert_not_called()
        self.updater.QMessageBox.question.assert_not_called()
        self.assertEqual((self.destination / '__init__.py').read_text(encoding='utf-8'), 'old')
        self.settings.setValue.assert_not_called()

    def test_missing_active_profile_is_reported(self):
        self.updater.QgsApplication.qgisSettingsDirPath.return_value = ''
        with patch.object(self.updater, 'install') as install:
            self.updater.update_from_repository(self.iface)
        install.assert_not_called()
        self.updater.QMessageBox.question.assert_not_called()
        self.assertIn('active profile path', self.iface.messageBar().pushWarning.call_args.args[1])
        self.updater.QMessageBox.warning.assert_not_called()

    def test_install_failure_is_shown(self):
        with patch.object(self.updater, 'install', side_effect=OSError('locked files')):
            self.updater.update_from_repository(self.iface)
        self.assertIn('locked files', self.iface.messageBar().pushWarning.call_args.args[1])
        self.updater.QMessageBox.warning.assert_not_called()
        self.updater.QMessageBox.information.assert_not_called()

    def test_plugin_folder_can_be_selected_directly(self):
        self.updater.QFileDialog.getExistingDirectory.return_value = str(self.source)
        self.updater.update_from_repository(self.iface)
        self.assertEqual((self.destination / '__init__.py').read_text(encoding='utf-8'), 'new __init__.py')
        self.updater.QMessageBox.information.assert_called_once()
        self.iface.messageBar().pushWarning.assert_not_called()

    def test_incomplete_plugin_reports_path_and_files_without_modal_dialog(self):
        missing = self.source / 'gui' / 'forms' / 'jobs_custom.ui'
        missing.unlink()
        self.updater.QFileDialog.getExistingDirectory.return_value = str(self.source)
        self.updater.update_from_repository(self.iface)
        self.assertIn(str(self.source), self.iface.messageBar().pushWarning.call_args.args[1])
        self.assertIn('gui/forms/jobs_custom.ui', self.updater.QgsMessageLog.logMessage.call_args.args[0])
        self.updater.QMessageBox.warning.assert_not_called()
        self.updater.QMessageBox.question.assert_not_called()
        self.assertEqual((self.destination / '__init__.py').read_text(encoding='utf-8'), 'old')


if __name__ == '__main__':
    unittest.main()

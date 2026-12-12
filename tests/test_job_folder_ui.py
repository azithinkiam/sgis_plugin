import importlib.util
import os
import sys
import tempfile
import types
import unittest
from unittest.mock import Mock, patch


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class FakeSettings:
    values = {}
    result = 0
    Status = types.SimpleNamespace(NoError=0)

    def value(self, key, default='', type=str):
        return self.values.get(key, default)

    def setValue(self, key, value):
        self.values[key] = value

    def remove(self, key):
        self.values.pop(key, None)

    def sync(self):
        pass

    def status(self):
        return self.result


class JobFolderUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        package = types.ModuleType('_folder_test_package')
        package.__path__ = [ROOT]
        qgis = types.ModuleType('qgis')
        pyqt = types.ModuleType('qgis.PyQt')
        core = types.ModuleType('qgis.PyQt.QtCore')
        widgets = types.ModuleType('qgis.PyQt.QtWidgets')
        qgis_core = types.ModuleType('qgis.core')
        core.QSettings = FakeSettings
        widgets.QFileDialog = Mock()
        widgets.QMessageBox = Mock()
        qgis_core.Qgis = types.SimpleNamespace(Info=0, Critical=1)
        qgis_core.QgsMessageLog = Mock()
        modules = {'_folder_test_package': package, 'qgis': qgis, 'qgis.PyQt': pyqt,
                   'qgis.PyQt.QtCore': core, 'qgis.PyQt.QtWidgets': widgets,
                   'qgis.core': qgis_core}
        with patch.dict(sys.modules, modules):
            spec = importlib.util.spec_from_file_location(
                '_folder_test_package.sgis_job_folder_ui', os.path.join(ROOT, 'sgis_job_folder_ui.py'))
            cls.ui = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(cls.ui)

    def setUp(self):
        FakeSettings.values = {}
        FakeSettings.result = 0
        self.ui.QFileDialog.reset_mock()
        self.ui.QMessageBox.reset_mock()
        self.iface = Mock()

    def test_selected_root_is_remembered_and_reused(self):
        with tempfile.TemporaryDirectory() as root:
            self.ui.QFileDialog.getExistingDirectory.return_value = root
            first = self.ui.jobFolders('26-001', self.iface)
            second = self.ui.jobFolders('25-002', self.iface)
            self.assertEqual(first, os.path.join(root, '2026', '26-001'))
            self.assertEqual(second, os.path.join(root, '2025', '25-002'))
            self.assertEqual(FakeSettings.values[self.ui.JOBS_ROOT_SETTING], root)
            self.ui.QFileDialog.getExistingDirectory.assert_called_once()

    def test_cancel_does_not_store_root_or_create_folders(self):
        self.ui.QFileDialog.getExistingDirectory.return_value = ''
        self.assertIsNone(self.ui.jobFolders('26-001', self.iface))
        self.assertEqual(FakeSettings.values, {})
        self.ui.QMessageBox.critical.assert_not_called()

    def test_unavailable_root_prompts_without_creating_old_root(self):
        with tempfile.TemporaryDirectory() as root:
            missing = os.path.join(root, 'missing')
            FakeSettings.values[self.ui.JOBS_ROOT_SETTING] = missing
            self.ui.QFileDialog.getExistingDirectory.return_value = ''
            self.assertIsNone(self.ui.jobFolders('26-001', self.iface))
            self.assertFalse(os.path.exists(missing))
            self.assertEqual(FakeSettings.values[self.ui.JOBS_ROOT_SETTING], missing)
            self.ui.QMessageBox.warning.assert_called_once()

    def test_change_root_and_failed_settings_save(self):
        with tempfile.TemporaryDirectory() as old, tempfile.TemporaryDirectory() as new:
            FakeSettings.values[self.ui.JOBS_ROOT_SETTING] = old
            self.ui.QFileDialog.getExistingDirectory.return_value = new
            FakeSettings.result = 1
            self.assertIsNone(self.ui.select_jobs_root(self.iface))
            self.assertEqual(FakeSettings.values[self.ui.JOBS_ROOT_SETTING], old)
            self.ui.QMessageBox.critical.assert_called_once()
            FakeSettings.result = 0
            self.assertEqual(self.ui.select_jobs_root(self.iface), new)
            self.assertEqual(self.ui.jobFolders('26-001', self.iface), os.path.join(new, '2026', '26-001'))

    def test_folder_creation_failure_is_reported(self):
        with tempfile.TemporaryDirectory() as root:
            FakeSettings.values[self.ui.JOBS_ROOT_SETTING] = root
            with patch.object(self.ui, 'create_job_folders', side_effect=PermissionError('denied')):
                self.assertIsNone(self.ui.jobFolders('26-001', self.iface))
            self.ui.QMessageBox.critical.assert_called_once()


if __name__ == '__main__':
    unittest.main()

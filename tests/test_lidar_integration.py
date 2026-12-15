import importlib.util
import os
import sys
import tempfile
import types
import unittest
import zipfile
from unittest.mock import Mock, patch
from pathlib import Path


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class FakeLayer:
    def __init__(self, selected):
        self.selected = selected

    def isValid(self):
        return True

    def selectedFeatures(self):
        return self.selected

    def fields(self):
        return types.SimpleNamespace(lookupField=lambda name: 0)


class LidarIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.layers = []
        self.iface = Mock()
        self.warning = Mock()
        project = types.SimpleNamespace(mapLayersByName=lambda name: self.layers)
        core = types.ModuleType('qgis.core')
        core.Qgis = types.SimpleNamespace(Warning=1)
        core.QgsMessageLog = Mock()
        core.QgsProject = types.SimpleNamespace(instance=lambda: project)
        core.QgsVariantUtils = types.SimpleNamespace(isNull=lambda value: value is None)
        core.QgsVectorLayer = FakeLayer
        widgets = types.ModuleType('qgis.PyQt.QtWidgets')
        widgets.QMessageBox = types.SimpleNamespace(warning=self.warning)
        self.dialog = Mock()
        self.dialog.task = None
        dialog_module = types.ModuleType('sgis_test_tools.lidar.dialog')
        dialog_module.BrsLidarDialog = Mock(return_value=self.dialog)
        self.dialog_factory = dialog_module.BrsLidarDialog
        modules = {'qgis': types.ModuleType('qgis'), 'qgis.core': core,
                   'qgis.PyQt': types.ModuleType('qgis.PyQt'), 'qgis.PyQt.QtWidgets': widgets,
                   'sgis_test_tools': types.ModuleType('sgis_test_tools'),
                   'sgis_test_tools.lidar': types.ModuleType('sgis_test_tools.lidar'),
                   'sgis_test_tools.lidar.dialog': dialog_module}
        self.modules = patch.dict(sys.modules, modules)
        self.modules.start()
        self.addCleanup(self.modules.stop)
        spec = importlib.util.spec_from_file_location('sgis_test_tools.sgis_lidar',
            os.path.join(ROOT, 'sgis_plugin', 'tools', 'sgis_lidar.py'))
        self.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.module)
        self.launcher = self.module.LidarLauncher(self.iface)

    def test_single_job_prefilled_and_dialog_reused(self):
        self.layers = [FakeLayer([{'job_number': '26-1042'}])]
        self.launcher.open()
        self.launcher.open()
        self.dialog_factory.assert_called_once()
        self.dialog.ed_job_no.setText.assert_called_with('26-1042')
        self.assertEqual(self.dialog.show.call_count, 2)
        self.warning.assert_not_called()

    def test_no_single_selection_opens_without_prefilling(self):
        self.layers = [FakeLayer([{'job_number': '1'}, {'job_number': '2'}])]
        self.launcher.open()
        self.dialog.ed_job_no.setText.assert_not_called()
        self.dialog.show.assert_called_once()

    def test_running_other_job_is_not_replaced(self):
        self.layers = [FakeLayer([{'job_number': '26-1042'}])]
        self.dialog.task = Mock()
        self.dialog.ed_job_no.text.return_value = '26-0001'
        self.launcher.open()
        self.assertIn('another job', self.warning.call_args.args[2])
        self.dialog.ed_job_no.setText.assert_not_called()
        self.dialog.show.assert_not_called()

    def test_unload_cancels_running_task_and_defers_dialog_deletion(self):
        self.launcher.open()
        task = self.dialog.task = Mock()
        self.launcher.unload()
        task.cancel.assert_called_once()
        self.dialog.hide.assert_called_once()
        self.dialog.deleteLater.assert_not_called()
        task.taskCompleted.connect.assert_called_once_with(self.dialog.deleteLater)
        task.taskTerminated.connect.assert_called_once_with(self.dialog.deleteLater)
        self.assertIsNone(self.launcher.dialog)

    def test_unload_closes_idle_dialog(self):
        self.launcher.open()
        self.launcher.unload()
        self.dialog.close.assert_called_once()
        self.dialog.deleteLater.assert_called_once()


class LidarPackageTests(unittest.TestCase):
    def test_release_archive_contains_bundled_lidar(self):
        spec = importlib.util.spec_from_file_location('build_zip_test',
            os.path.join(ROOT, 'scripts', 'build_zip.py'))
        builder = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(builder)
        with tempfile.TemporaryDirectory() as dist, patch.object(builder, 'DIST_ROOT', Path(dist)):
            archive_path = builder.build_zip()
            with zipfile.ZipFile(archive_path) as archive:
                names = set(archive.namelist())
        self.assertIn('sgis_plugin/tools/lidar/__init__.py', names)
        self.assertIn('sgis_plugin/tools/lidar/dialog.py', names)
        self.assertIn('sgis_plugin/tools/lidar/worker.py', names)
        self.assertIn('sgis_plugin/gui/forms/plans.ui', names)
        self.assertIn('sgis_plugin/gui/forms/images/haystack-rock-surf.jpg', names)
        self.assertFalse(any(name.startswith('sgis_plugin/gui/UI/') for name in names))
        self.assertNotIn('sgis_plugin/config.json', names)


if __name__ == '__main__':
    unittest.main()

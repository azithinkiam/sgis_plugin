import importlib.util
import os
import sys
import tempfile
import types
import unittest
from unittest.mock import Mock, patch


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class FakeTask:
    Flag = types.SimpleNamespace(CanCancel=1)

    def __init__(self, *args):
        pass

    def isCanceled(self):
        return False


class WorkspaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        core = types.ModuleType('qgis.core')
        core.QgsTask = FakeTask
        core.QgsMessageLog = Mock()
        core.Qgis = types.SimpleNamespace(Info=0)
        qtcore = types.ModuleType('qgis.PyQt.QtCore')
        qtcore.pyqtSignal = lambda *args: Mock()
        modules = {'qgis': types.ModuleType('qgis'), 'qgis.core': core,
                   'qgis.PyQt': types.ModuleType('qgis.PyQt'), 'qgis.PyQt.QtCore': qtcore}
        spec = importlib.util.spec_from_file_location('lidar_worker_test',
            os.path.join(ROOT, 'sgis_plugin', 'tools', 'lidar', 'worker.py'))
        cls.worker = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, dict(modules, lidar_worker_test=cls.worker)):
            spec.loader.exec_module(cls.worker)

    def make_task(self, root, job='26-1042'):
        config = self.worker.PipelineConfig(work_dir=root, job_no=job,
                                            infile_base='source', infile_ext='.laz')
        task = self.worker.BrsLidarTask(config)
        task._emit = Mock()
        return task

    def test_isolated_workspace_preserves_existing_directories_and_source(self):
        with tempfile.TemporaryDirectory() as root:
            source = os.path.join(root, 'source.laz')
            with open(source, 'wb') as stream:
                stream.write(b'point cloud')
            existing = os.path.join(root, '1_survey')
            os.mkdir(existing)
            marker = os.path.join(existing, 'keep.txt')
            with open(marker, 'w') as stream:
                stream.write('keep')
            task = self.make_task(root)

            def execute():
                task._prepare_workspace()
                staged = os.path.join(task.cfg.work_dir, task.cfg.infile_base + task.cfg.infile_ext)
                with open(staged, 'rb') as stream:
                    self.assertEqual(stream.read(), b'point cloud')
                with open(os.path.join(task.cfg.work_dir, 'result.laz'), 'wb') as stream:
                    stream.write(b'result')
                return True

            task._execute_pipeline = execute
            self.assertTrue(task.run())
            self.assertTrue(os.path.isfile(marker))
            with open(source, 'rb') as stream:
                self.assertEqual(stream.read(), b'point cloud')
            self.assertTrue(os.path.isfile(os.path.join(task.cfg.work_dir, 'result.laz')))
            self.assertFalse(os.path.exists(os.path.join(task.cfg.work_dir, 'input')))

    def test_failed_pipeline_removes_staged_input_and_preserves_source(self):
        with tempfile.TemporaryDirectory() as root:
            source = os.path.join(root, 'source.laz')
            with open(source, 'wb') as stream:
                stream.write(b'point cloud')
            task = self.make_task(root)
            task._execute_pipeline = Mock(side_effect=RuntimeError('processing failed'))
            self.assertFalse(task.run())
            self.assertIn('processing failed', task.error_message)
            self.assertTrue(os.path.isfile(source))
            self.assertFalse(os.path.exists(os.path.join(task.cfg.work_dir, 'input')))

    def test_cancel_during_staging_does_not_run_pipeline(self):
        with tempfile.TemporaryDirectory() as root:
            with open(os.path.join(root, 'source.laz'), 'wb') as stream:
                stream.write(b'point cloud')
            task = self.make_task(root)
            task._cancel_event.set()
            task._execute_pipeline = Mock()
            self.assertFalse(task.run())
            task._execute_pipeline.assert_not_called()
            self.assertEqual(task.error_message, 'Canceled by user.')
            workspace = os.path.join(root, next(name for name in os.listdir(root) if name.startswith('BRS_LiDAR_')))
            self.assertFalse(os.path.exists(os.path.join(workspace, 'input')))

    def test_rejects_job_number_that_escapes_workspace(self):
        with tempfile.TemporaryDirectory() as root:
            task = self.make_task(root, '..\\outside')
            self.assertFalse(task.run())
            self.assertIn('valid file name', task.error_message)
            self.assertEqual(os.listdir(root), [])


if __name__ == '__main__':
    unittest.main()

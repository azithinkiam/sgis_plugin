import ast
import importlib.util
import os
import sys
import tokenize
import types
import unittest
from unittest.mock import MagicMock, Mock, patch


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_status_session(project):
    core = types.ModuleType('qgis.core')
    core.Qgis = types.SimpleNamespace(TransactionMode=types.SimpleNamespace(Disabled=0, AutomaticGroups=1))
    core.QgsProject = types.SimpleNamespace(instance=lambda: project)
    core.QgsVectorLayer = Mock
    spec = importlib.util.spec_from_file_location('_job_status_edit_test', os.path.join(
        ROOT, 'sgis_plugin', 'core', 'sgis_job_status_edit.py'))
    module = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, {'qgis': types.ModuleType('qgis'), 'qgis.core': core}):
        spec.loader.exec_module(module)
    return module.JobStatusEditSession


def load_edit_job(session_class, project, message):
    path = os.path.join(ROOT, 'sgis_plugin', 'core', 'sgis_jobs.py')
    with tokenize.open(path) as source:
        tree = ast.parse(source.read(), filename=path)
    job_class = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == 'sgis_editJob')
    namespace = {'JobStatusEditSession': session_class,
                 'QgsProject': types.SimpleNamespace(instance=lambda: project),
                 'QgsMessageLog': Mock(), 'Qgis': types.SimpleNamespace(Info=0, Warning=1),
                 'QMessageBox': Mock(return_value=message),
                 'QGuiApplication': Mock(), 'Qt': Mock(), 'resetLegend': Mock()}
    exec(compile(ast.Module(body=[job_class], type_ignores=[]), path, 'exec'), namespace)
    return namespace['sgis_editJob'], namespace


def load_edit_supplemental(project):
    path = os.path.join(ROOT, 'sgis_plugin', 'core', 'sgis_supps.py')
    with tokenize.open(path) as source:
        tree = ast.parse(source.read(), filename=path)
    supp_class = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == 'sgis_editSupp')
    namespace = {'QgsProject': types.SimpleNamespace(instance=lambda: project),
                 'QGuiApplication': Mock(), 'Qt': Mock(), 'QgsMessageLog': Mock(),
                 'Qgis': types.SimpleNamespace(Info=0)}
    exec(compile(ast.Module(body=[supp_class], type_ignores=[]), path, 'exec'), namespace)
    return namespace['sgis_editSupp']


class EditJobStatusTests(unittest.TestCase):
    def setUp(self):
        self.status = Mock()
        self.status.isValid.return_value = True
        self.status.isEditable.return_value = False
        self.status.isModified.return_value = False
        self.status.commitChanges.return_value = True
        self.status.rollBack.return_value = True
        self.project = Mock()
        self.project.transactionMode.return_value = 0
        self.project.mapLayersByName.side_effect = lambda name: {'job_status': [self.status], 'contacts': [self.contacts]}[name]
        self.project.mapLayers.return_value = {'status': self.status}
        self.status.providerType.return_value = 'postgres'
        self.contacts = Mock()
        self.contacts.isEditable.return_value = True
        self.contacts.commitChanges.return_value = True
        self.session = load_status_session(self.project)

    def test_existing_edit_session_is_not_committed(self):
        self.status.isEditable.return_value = True
        with self.assertRaisesRegex(RuntimeError, 'existing job_status edits'):
            self.session()
        self.status.commitChanges.assert_not_called()
        self.status.rollBack.assert_not_called()

    def test_automatic_groups_allow_clean_sessions(self):
        self.project.transactionMode.return_value = 1
        session = self.session()
        self.status.isEditable.return_value = True
        session.finish(False)
        self.status.rollBack.assert_called_once()
        self.status.commitChanges.assert_not_called()

    def test_automatic_groups_reject_existing_postgres_edits(self):
        self.project.transactionMode.return_value = 1
        other = Mock()
        other.providerType.return_value = 'postgres'
        other.isEditable.return_value = True
        other.isModified.return_value = True
        other.name.return_value = 'parcels'
        self.project.mapLayers.return_value['other'] = other
        with self.assertRaisesRegex(RuntimeError, 'PostgreSQL edits.*parcels'):
            self.session()
        other.commitChanges.assert_not_called()
        other.rollBack.assert_not_called()

    def test_automatic_groups_allow_open_unmodified_postgres_layers(self):
        self.project.transactionMode.return_value = 1
        self.status.isEditable.return_value = True
        for name in ('abutters', 'job_lines', 'job_parcels', 'supplemental_lines', 'supplemental_parcels'):
            layer = Mock()
            layer.providerType.return_value = 'postgres'
            layer.isEditable.return_value = True
            layer.isModified.return_value = False
            layer.name.return_value = name
            self.project.mapLayers.return_value[name] = layer
        self.session()
        for layer in self.project.mapLayers.return_value.values():
            layer.commitChanges.assert_not_called()
            layer.rollBack.assert_not_called()
        self.status.isModified.return_value = True
        self.status.name.return_value = 'job_status'
        with self.assertRaisesRegex(RuntimeError, 'PostgreSQL edits.*job_status'):
            self.session()

    def test_buffered_groups_are_rejected(self):
        self.project.transactionMode.return_value = 2
        with self.assertRaisesRegex(RuntimeError, 'buffered transaction groups'):
            self.session()
        self.status.commitChanges.assert_not_called()

    def test_missing_status_layer_is_reported(self):
        self.project.mapLayersByName.side_effect = None
        self.project.mapLayersByName.return_value = []
        with self.assertRaisesRegex(RuntimeError, 'Exactly one valid job_status'):
            self.session()

    def test_commit_failure_leaves_status_edits_for_review(self):
        session = self.session()
        self.status.isEditable.return_value = True
        self.status.commitChanges.return_value = False
        self.status.commitErrors.return_value = ['database rejected update']
        with self.assertRaisesRegex(RuntimeError, 'job was saved.*database rejected update'):
            session.finish(True)
        self.status.rollBack.assert_not_called()

    def test_failed_rollback_is_reported(self):
        session = self.session()
        self.status.isEditable.return_value = True
        self.status.rollBack.return_value = False
        with self.assertRaisesRegex(RuntimeError, 'Could not discard'):
            session.finish(False)

    def test_edit_supplemental_acceptance_commits_and_stops_editing(self):
        for accepted in (True, False):
            with self.subTest(accepted=accepted):
                layer = Mock()
                layer.selectedFeatures.return_value = [Mock()]
                layer.isEditable.return_value = True
                layer.commitChanges.return_value = True
                project = Mock()
                project.mapLayersByName.return_value = [layer]
                iface = Mock()
                iface.openFeatureForm.return_value = accepted
                editor = load_edit_supplemental(project)(iface)

                self.assertEqual(editor.active_edit(), accepted)
                if accepted:
                    layer.commitChanges.assert_called_once_with(True)
                else:
                    layer.commitChanges.assert_not_called()

    def test_edit_job_accepts_commits_cancel_rolls_back_and_failure_preserves_status(self):
        for accepted in (True, False, None):
            with self.subTest(accepted=accepted):
                self.status.reset_mock()
                self.status.isEditable.return_value = False
                message = Mock()
                button = object()
                message.addButton.side_effect = [button, object()]
                message.clickedButton.return_value = button
                cls, namespace = load_edit_job(self.session, self.project, message)
                iface = Mock()
                job = cls(iface)
                job.vl = Mock()
                job.vl.isEditable.return_value = True
                iface.activeLayer.return_value = job.vl
                feature = MagicMock()
                feature.__getitem__.return_value = 'J-1'
                feature.id.return_value = 42
                job.vl.selectedFeatures.return_value = [feature]
                job.stop_selection = Mock()
                def open_form(_):
                    self.status.isEditable.return_value = True
                    return accepted
                job.active_edit = Mock(side_effect=open_form)
                job.select_changed()
                job.active_edit.assert_called_once_with(42)
                if accepted is None:
                    self.assertIn('remain open for review', namespace['QMessageBox'].critical.call_args.args[2])
                else:
                    namespace['QMessageBox'].critical.assert_not_called()
                self.assertEqual(self.status.commitChanges.call_count, int(accepted is True))
                if accepted is True:
                    self.status.commitChanges.assert_called_once_with(True)
                self.assertEqual(self.status.rollBack.call_count, int(accepted is False))

    def test_automatic_group_saves_or_discards_with_job(self):
        for accepted in (True, False):
            with self.subTest(accepted=accepted):
                self.setUp()
                self.project.transactionMode.return_value = 1
                message = Mock()
                button = object()
                message.addButton.side_effect = [button, object()]
                message.clickedButton.return_value = button
                cls, namespace = load_edit_job(self.session, self.project, message)
                iface = Mock()
                job = cls(iface)
                job.vl = Mock()
                job.vl.providerType.return_value = 'postgres'
                job.vl.isEditable.return_value = False
                job.vl.commitChanges.return_value = True
                self.contacts.isEditable.return_value = False
                self.project.mapLayers.return_value.update({'jobs': job.vl, 'contacts': self.contacts})
                iface.activeLayer.return_value = job.vl
                feature = MagicMock()
                feature.__getitem__.side_effect = lambda name: {'job_number': 'J-1', 'lat_lon': ''}[name]
                feature.id.return_value = 42
                feature.isValid.return_value = True
                job.vl.selectedFeatures.return_value = [feature]
                job.vl.getFeature.return_value = feature
                job.stop_selection = Mock()
                def start_group():
                    for layer in (job.vl, self.contacts, self.status):
                        layer.isEditable.return_value = True
                    return True
                def commit_group(*args):
                    for layer in (job.vl, self.contacts, self.status):
                        layer.isEditable.return_value = False
                    return True
                job.vl.startEditing.side_effect = start_group
                job.vl.commitChanges.side_effect = commit_group
                iface.openFeatureForm.return_value = accepted
                job.select_changed()
                namespace['QMessageBox'].critical.assert_not_called()
                self.assertEqual(job.vl.commitChanges.call_count, int(accepted))
                self.assertEqual(self.status.rollBack.call_count, int(not accepted))
                self.status.commitChanges.assert_not_called()


if __name__ == '__main__':
    unittest.main()

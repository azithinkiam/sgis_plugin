import importlib.util
import os
import sys
import types
import unittest
from unittest.mock import Mock, patch


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FORMS = os.path.join(ROOT, 'sgis_plugin', 'gui', 'forms')
INITIALIZERS = os.path.join(ROOT, 'sgis_plugin', 'gui', 'form_initializers')


class FormMigrationTests(unittest.TestCase):
    def setUp(self):
        self.layers = {}
        self.iface = Mock()
        self.project = Mock()
        self.project.mapLayersByName.side_effect = lambda name: self.layers.get(name, [])
        self.project.pathResolver.return_value.readPath.side_effect = lambda path: path
        core = types.ModuleType('qgis.core')
        core.Qgis = types.SimpleNamespace(Warning=1, Info=0)
        core.QgsMessageLog = Mock()
        core.QgsProject = types.SimpleNamespace(instance=lambda: self.project)
        paths = types.ModuleType('migration_test.resource_paths')
        paths.FORMS_ROOT = FORMS
        paths.INITIALIZERS_ROOT = INITIALIZERS
        modules = {'qgis': types.ModuleType('qgis'), 'qgis.core': core,
                   'migration_test': types.ModuleType('migration_test'),
                   'migration_test.gui': types.ModuleType('migration_test.gui'),
                   'migration_test.gui.form_initializers': types.ModuleType('migration_test.gui.form_initializers'),
                   'migration_test.resource_paths': paths}
        self.configure = {}
        for name in ('contact', 'job', 'parcel', 'supplemental'):
            module_name = 'migration_test.gui.form_initializers.sgis_{}_form'.format(name)
            module = types.ModuleType(module_name)
            self.configure[name] = Mock()
            setattr(module, 'configure_{}_form'.format(name), self.configure[name])
            modules[module_name] = module
        self.modules = patch.dict(sys.modules, modules)
        self.modules.start()
        self.addCleanup(self.modules.stop)
        spec = importlib.util.spec_from_file_location('migration_test.gui.sgis_form_migration',
            os.path.join(ROOT, 'sgis_plugin', 'gui', 'sgis_form_migration.py'))
        self.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.module)

    def layer(self, name, ui, initializer='', editable=False):
        config = Mock()
        config.uiForm.return_value = ui
        config.initFilePath.return_value = initializer
        layer = Mock()
        layer.editFormConfig.return_value = config
        layer.isEditable.return_value = editable
        self.layers[name] = [layer]
        return layer, config

    def test_old_job_contact_and_supplemental_forms_are_migrated(self):
        for name, ui in (('jobs', 'jobs_custom.ui'), ('contacts', 'contacts.ui'),
                         ('supplementals', 'supplemental_custom.ui')):
            self.layer(name, os.path.join('old', 'UI', ui))
        self.module.migrate_form_paths(self.iface)
        for name in ('job', 'contact', 'supplemental'):
            self.configure[name].assert_called_once()

    def test_only_previously_configured_parcel_forms_are_migrated(self):
        layer, config = self.layer('parcels', os.path.join('old', 'forms', 'parcels_custom.ui'))
        self.module.migrate_form_paths(self.iface)
        self.configure['parcel'].assert_called_once_with(layer)
        self.configure['parcel'].reset_mock()
        config.uiForm.return_value = ''
        self.module.migrate_form_paths(self.iface)
        self.configure['parcel'].assert_not_called()

    def test_matching_paths_do_not_reconfigure(self):
        self.layer('jobs', os.path.join(FORMS, 'jobs_custom.ui'),
                   os.path.join(INITIALIZERS, 'sgis_job_form.py'))
        self.module.migrate_form_paths(self.iface)
        self.configure['job'].assert_not_called()

    def test_legacy_plan_moves_path_without_changing_initializer(self):
        layer, config = self.layer('plans', os.path.join('old', 'UI', 'plans.ui'), 'custom.py')
        self.module.migrate_form_paths(self.iface)
        config.setUiForm.assert_called_once_with(os.path.join(FORMS, 'plans.ui'))
        config.setInitFilePath.assert_not_called()
        layer.setEditFormConfig.assert_called_once_with(config)

    def test_editable_plan_is_not_modified(self):
        layer, config = self.layer('plans', os.path.join('old', 'UI', 'plans.ui'), editable=True)
        self.module.migrate_form_paths(self.iface)
        config.setUiForm.assert_not_called()
        layer.setEditFormConfig.assert_not_called()
        self.assertIn('deferred', self.iface.messageBar.return_value.pushWarning.call_args.args[1])

    def test_editable_and_failed_migrations_warn(self):
        self.layer('jobs', os.path.join('old', 'UI', 'jobs_custom.ui'), editable=True)
        self.layer('contacts', os.path.join('old', 'UI', 'contacts.ui'))
        self.configure['contact'].side_effect = RuntimeError('missing fields')
        self.module.migrate_form_paths(self.iface)
        self.configure['job'].assert_not_called()
        messages = [call.args[1] for call in self.iface.messageBar.return_value.pushWarning.call_args_list]
        self.assertTrue(any('deferred' in message for message in messages))
        self.assertTrue(any('missing fields' in message for message in messages))

    def test_plan_resources_present_and_old_ui_outside_package(self):
        self.assertTrue(os.path.isfile(os.path.join(FORMS, 'plans.ui')))
        self.assertTrue(os.path.isfile(os.path.join(FORMS, 'images', 'haystack-rock-surf.jpg')))
        self.assertFalse(os.path.exists(os.path.join(ROOT, 'sgis_plugin', 'gui', 'UI')))
        self.assertTrue(os.path.isfile(os.path.join(ROOT, 'legacy', 'UI', 'plans.ui')))


if __name__ == '__main__':
    unittest.main()

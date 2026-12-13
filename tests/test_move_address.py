import importlib.util
import os
import sys
import types
import unittest
from unittest.mock import Mock, patch


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_move_module():
    package = types.ModuleType('_move_test')
    package.__path__ = []
    core = types.ModuleType('qgis.core')
    for name in ('Qgis', 'QgsCoordinateTransform', 'QgsCsException', 'QgsDataSourceUri',
                 'QgsFeature', 'QgsGeometry', 'QgsMessageLog', 'QgsProject',
                 'QgsProviderConnectionException', 'QgsVectorLayer', 'QgsWkbTypes'):
        setattr(core, name, Mock())
    core.QgsVariantUtils = types.SimpleNamespace(isNull=lambda value: value is None)
    widgets = types.ModuleType('qgis.PyQt.QtWidgets')
    widgets.QInputDialog = Mock()
    widgets.QMessageBox = Mock()
    abutters = types.ModuleType('_move_test.sgis_abutters')
    for name in ('ensure_abutters_relation', 'generate_parcel_abutters', 'job_parcels_layer',
                 'parcel_gids', 'require_clean_postgres_edits', 'save_job_parcels',
                 'verified_job_parcel_features'):
        setattr(abutters, name, Mock())
    links = types.ModuleType('_move_test.sgis_supplemental_links')
    for name in ('save_supplemental_links', 'supplemental_link_connection', 'validate_supplemental_source'):
        setattr(links, name, Mock())
    jobs = types.ModuleType('_move_test.sgis_jobs')
    jobs.job_measurements = Mock(return_value={'area': '1.00', 'perimeter': '2.00'})
    jobs.job_centroid_lat_lon = Mock(return_value='centroid')
    jobs.job_boundary_names = Mock(side_effect=lambda moved, layer, source, field, target, **kwargs: target)
    modules = {'_move_test': package, '_move_test.sgis_abutters': abutters,
               '_move_test.sgis_supplemental_links': links, '_move_test.sgis_jobs': jobs,
               'qgis': types.ModuleType('qgis'), 'qgis.core': core,
               'qgis.PyQt': types.ModuleType('qgis.PyQt'), 'qgis.PyQt.QtWidgets': widgets}
    spec = importlib.util.spec_from_file_location(
        '_move_test.sgis_move', os.path.join(ROOT, 'sgis_plugin', 'core', 'sgis_move.py'))
    module = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, modules):
        spec.loader.exec_module(module)
    return module, modules


class Parcel(dict):
    def fields(self):
        fields = Mock()
        fields.lookupField.side_effect = lambda name: 0 if name in self else -1
        return fields

    def id(self):
        return self['gid']


class MoveAddressTests(unittest.TestCase):
    def setUp(self):
        self.move, self.modules = load_move_module()
        self.layer = Mock()
        self.layer.name.return_value = 'jobs'
        self.field = Mock()
        self.field.length.return_value = 30
        self.field.convertCompatible.side_effect = lambda value: value
        other_field = Mock()
        other_field.length.return_value = 0
        other_field.convertCompatible.side_effect = lambda value: value
        self.layer.fields.return_value.lookupField.side_effect = lambda name: 0 if name == 'locus_addr' else 1
        self.layer.fields.return_value.at.side_effect = lambda index: self.field if index == 0 else other_field
        self.iface = Mock()

    def values(self, parcels):
        with patch.dict(sys.modules, self.modules):
            return self.move._move_location_values(self.layer, Mock(), parcels, self.iface)

    def test_available_addresses_are_combined_without_prompt(self):
        parcels = [Parcel(gid=1, map_bk_lot='A', locus_address=' 3 Main '),
                   Parcel(gid=2, map_bk_lot='B', locus_address=None),
                   Parcel(gid=3, map_bk_lot='C', locus_address='2 Main'),
                   Parcel(gid=4, map_bk_lot='D', locus_address='3 Main')]
        for name in ('jobs', 'supplementals'):
            with self.subTest(name=name):
                self.layer.name.return_value = name
                self.assertEqual(self.values(parcels)['locus_addr'], '2 Main, 3 Main')
        self.move.QInputDialog.getText.assert_not_called()

    def test_missing_address_or_field_prompts_and_trims(self):
        self.move.QInputDialog.getText.return_value = ('  9 Main St  ', True)
        for parcel in (Parcel(gid=1, map_bk_lot='A', locus_address='   '),
                       Parcel(gid=1, map_bk_lot='A')):
            with self.subTest(parcel=parcel):
                self.assertEqual(self.values([parcel])['locus_addr'], '9 Main St')
        self.assertEqual(self.move.QInputDialog.getText.call_count, 2)

    def test_invalid_manual_input_is_reprompted(self):
        self.field.length.return_value = 5
        self.move.QInputDialog.getText.side_effect = [(' ', True), ('too long', True), (' 123 ', True)]
        self.assertEqual(self.values([Parcel(gid=1, map_bk_lot='A')])['locus_addr'], '123')
        self.assertEqual(self.move.QMessageBox.warning.call_count, 2)

    def test_cancel_returns_no_values(self):
        self.move.QInputDialog.getText.return_value = ('', False)
        self.assertIsNone(self.values([Parcel(gid=1, map_bk_lot='A')]))

    def test_available_address_field_length_is_validated(self):
        self.field.length.return_value = 5
        with self.assertRaisesRegex(RuntimeError, 'locus_addr exceeds'):
            self.values([Parcel(gid=1, map_bk_lot='A', locus_address='123456')])


if __name__ == '__main__':
    unittest.main()

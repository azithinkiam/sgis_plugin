import os
import sys
import unittest
from unittest.mock import Mock, patch

from qgis.core import QgsApplication, QgsFeature, QgsGeometry, QgsProject, QgsVectorLayer
from qgis.PyQt.QtWidgets import QMessageBox

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from sgis_plugin.core import sgis_jobs, sgis_move, sgis_supplemental_links as links


class SupplementalLinksTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QgsApplication.instance() or QgsApplication([], False)
        cls.app.initQgis()

    def setUp(self):
        self.layer = QgsVectorLayer('None?field=sid:integer', 'supplementals', 'memory')
        feature = QgsFeature(self.layer.fields())
        feature['sid'] = 7
        self.layer.dataProvider().addFeatures([feature])
        self.feature = next(self.layer.getFeatures())
        self.connection = Mock()

    def test_insert_selected_parcels_and_lines(self):
        for kind, table, column in (('parcels', 'supplemental_parcels', 'parcel_id'),
                                    ('lines', 'supplemental_lines', 'line_id')):
            with self.subTest(kind=kind):
                self.connection.reset_mock()
                self.connection.executeSql.side_effect = [[], [[2], [5]]]
                with patch.object(links, 'supplemental_link_connection', return_value=self.connection):
                    links.save_supplemental_links(self.layer, self.feature, kind, {5, 2})
                statements = [call.args[0] for call in self.connection.executeSql.call_args_list]
                self.assertEqual(statements[0], 'INSERT INTO public.{} (supplemental_id, {}) VALUES (7, 2), (7, 5)'.format(table, column))
                self.assertEqual(statements[1], 'SELECT {} FROM public.{} WHERE supplemental_id = 7'.format(column, table))

    def test_replacement_retains_common_ids_and_removes_only_stale_ids(self):
        self.connection.executeSql.side_effect = [[], [[2], [5]]]
        with patch.object(links, 'supplemental_link_connection', return_value=self.connection):
            links.save_supplemental_links(self.layer, self.feature, 'parcels', {2, 5}, replace=True)
        sql = self.connection.executeSql.call_args_list[0].args[0]
        self.assertIn('DELETE FROM public.supplemental_parcels WHERE supplemental_id = 7 AND parcel_id NOT IN (2, 5)', sql)
        self.assertIn('ON CONFLICT (supplemental_id, parcel_id) DO NOTHING', sql)

    def test_verification_failure_and_empty_selection_are_reported(self):
        self.connection.executeSql.side_effect = [[], [[2]]]
        with patch.object(links, 'supplemental_link_connection', return_value=self.connection):
            with self.assertRaisesRegex(RuntimeError, 'could not be verified'):
                links.save_supplemental_links(self.layer, self.feature, 'lines', {2, 5})
            with self.assertRaisesRegex(RuntimeError, 'At least one'):
                links.save_supplemental_links(self.layer, self.feature, 'lines', set())


class SupplementalFormLinkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QgsApplication.instance() or QgsApplication([], False)
        cls.app.initQgis()

    def setUp(self):
        self.layer = QgsVectorLayer('None?field=sid:integer', 'supplementals', 'memory')
        feature = QgsFeature(self.layer.fields())
        feature['sid'] = 7
        self.layer.dataProvider().addFeatures([feature])
        self.feature = next(self.layer.getFeatures())
        QgsProject.instance().addMapLayer(self.layer)
        self.layer.selectByIds([self.feature.id()])
        self.iface = Mock()
        self.iface.activeLayer.return_value = self.layer
        self.creator = sgis_jobs.sgis_newLPJob(self.iface, 'existing', 'P')
        self.creator.supp_type = 'D'
        self.creator.objectType = 'polygon'
        self.creator.created_job_id = self.feature.id()
        self.creator.created_layer_id = self.layer.id()
        self.creator.supplemental_source_links = ('parcels', {2, 5})

    def tearDown(self):
        QgsProject.instance().removeMapLayer(self.layer.id())

    def test_acceptance_saves_links_and_cancellation_does_not(self):
        for accepted in (False, True):
            with self.subTest(accepted=accepted), \
                    patch.object(sgis_jobs, '_open_job_form', return_value=accepted), \
                    patch.object(sgis_jobs, 'save_supplemental_links') as save:
                self.assertEqual(self.creator.active_edit(), int(accepted))
                if accepted:
                    self.assertEqual(save.call_args.args[2:], ('parcels', {2, 5}))
                    self.assertEqual(save.call_args.args[1]['sid'], 7)
                else:
                    save.assert_not_called()

    def test_link_failure_reports_saved_supplemental(self):
        with patch.object(sgis_jobs, '_open_job_form', return_value=True), \
                patch.object(sgis_jobs, 'save_supplemental_links', side_effect=RuntimeError('denied')):
            with self.assertRaisesRegex(RuntimeError, 'Supplemental 7 remains saved.*denied'):
                self.creator.active_edit()

    def test_creation_captures_selected_source_ids_before_copy(self):
        for kind, field, poly in (('parcels', 'gid', 2), ('lines', 'id', 0)):
            with self.subTest(kind=kind):
                geometry = 'Polygon' if kind == 'parcels' else 'LineString'
                source = QgsVectorLayer('{}?crs=EPSG:26919&field={}:integer'.format(geometry, field), kind, 'memory')
                for value in (2, 5):
                    feature = QgsFeature(source.fields())
                    feature[field] = value
                    source.dataProvider().addFeatures([feature])
                source.selectByIds([feature.id() for feature in source.getFeatures()])
                self.iface.activeLayer.return_value = source
                self.iface.actionCopyFeatures.return_value.trigger.side_effect = RuntimeError('stop after capture')
                self.creator.poly = poly
                self.creator.shared_line_type = 'utility' if kind == 'lines' else None
                self.creator.objectType = 'line' if kind == 'lines' else 'polygon'
                with patch.object(sgis_jobs, 'validate_supplemental_source') as validate, \
                        patch.object(sgis_jobs, 'supplemental_link_connection') as connection:
                    with self.assertRaisesRegex(RuntimeError, 'stop after capture'):
                        self.creator.genJobFromLine()
                validate.assert_called_once_with(self.layer, source, kind)
                connection.assert_called_once_with(self.layer, kind)
                self.assertEqual(self.creator.supplemental_source_links, (kind, {2, 5}))


class SupplementalMoveLinkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QgsApplication.instance() or QgsApplication([], False)
        cls.app.initQgis()

    def setUp(self):
        self.source = QgsVectorLayer('MultiPolygon?crs=EPSG:26919&field=sid:integer&field=supp_number:string&field=supp_type:string',
                                     'supplementals', 'memory')
        self.destination = QgsVectorLayer('MultiPolygon?crs=EPSG:26919&field=gid:integer', 'parcels', 'memory')
        supplemental = QgsFeature(self.source.fields())
        supplemental.setAttributes([7, 'D-7', 'D'])
        supplemental.setGeometry(QgsGeometry.fromWkt('MultiPolygon (((0 0, 0 1, 1 1, 1 0, 0 0)))'))
        self.source.dataProvider().addFeatures([supplemental])
        parcel = QgsFeature(self.destination.fields())
        parcel['gid'] = 5
        parcel.setGeometry(QgsGeometry.fromWkt('MultiPolygon (((2 2, 2 3, 3 3, 3 2, 2 2)))'))
        self.destination.dataProvider().addFeatures([parcel])
        self.source_id = next(self.source.getFeatures()).id()
        self.destination.selectByIds([next(self.destination.getFeatures()).id()])
        QgsProject.instance().addMapLayers([self.source, self.destination])
        self.iface = Mock()

    def tearDown(self):
        QgsProject.instance().removeMapLayer(self.source.id())
        QgsProject.instance().removeMapLayer(self.destination.id())

    def test_move_replaces_links_only_after_confirmation(self):
        for confirmed in (False, True):
            answer = QMessageBox.StandardButton.Yes if confirmed else QMessageBox.StandardButton.Cancel
            with self.subTest(confirmed=confirmed), \
                    patch.object(sgis_move.QMessageBox, 'question', return_value=answer), \
                    patch.object(sgis_move, 'require_clean_postgres_edits'), \
                    patch.object(sgis_move, 'validate_supplemental_source'), \
                    patch.object(sgis_move, 'supplemental_link_connection'), \
                    patch.object(sgis_move, '_move_location_values', return_value={}), \
                    patch.object(sgis_move, 'save_supplemental_links') as save:
                sgis_move.move_selected_geometry(self.iface, self.source, self.source_id, self.destination)
                if confirmed:
                    self.assertEqual(save.call_args.args[1]['sid'], 7)
                    self.assertEqual(save.call_args.args[2:], ('parcels', {5}))
                    self.assertEqual(save.call_args.kwargs, {'replace': True})
                else:
                    save.assert_not_called()

    def test_cancelled_address_prompt_does_not_save_move_or_links(self):
        original_geometry = self.source.getFeature(self.source_id).geometry()
        with patch.object(sgis_move.QMessageBox, 'question', return_value=QMessageBox.StandardButton.Yes), \
                patch.object(sgis_move, 'require_clean_postgres_edits'), \
                patch.object(sgis_move, 'validate_supplemental_source'), \
                patch.object(sgis_move, 'supplemental_link_connection'), \
                patch.object(sgis_move, '_move_location_values', return_value=None), \
                patch.object(sgis_move, 'save_supplemental_links') as save:
            sgis_move.move_selected_geometry(self.iface, self.source, self.source_id, self.destination)
        self.assertTrue(self.source.getFeature(self.source_id).geometry().equals(original_geometry))
        self.assertFalse(self.source.isEditable())
        save.assert_not_called()
        self.iface.messageBar.return_value.pushSuccess.assert_not_called()
        self.iface.messageBar.return_value.pushInfo.assert_called_once()

    def test_move_reports_saved_geometry_when_link_update_fails(self):
        with patch.object(sgis_move.QMessageBox, 'question', return_value=QMessageBox.StandardButton.Yes), \
                patch.object(sgis_move.QMessageBox, 'critical') as critical, \
                patch.object(sgis_move, 'require_clean_postgres_edits'), \
                patch.object(sgis_move, 'validate_supplemental_source'), \
                patch.object(sgis_move, 'supplemental_link_connection'), \
                patch.object(sgis_move, '_move_location_values', return_value={}), \
                patch.object(sgis_move, 'save_supplemental_links', side_effect=RuntimeError('denied')):
            sgis_move.move_selected_geometry(self.iface, self.source, self.source_id, self.destination)
        self.assertIn('Geometry and location saved', critical.call_args.args[2])
        self.assertIn('denied', critical.call_args.args[2])
        self.iface.messageBar.return_value.pushSuccess.assert_not_called()


if __name__ == '__main__':
    unittest.main()

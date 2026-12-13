import os
import sys
import unittest
from unittest.mock import Mock, patch

from qgis.core import QgsApplication, QgsEditFormConfig, QgsFeature, QgsProject, QgsVectorLayer
from qgis.PyQt.QtCore import QCoreApplication

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from sgis_plugin.core import sgis_jobs


class NewFreehandJobTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QgsApplication.instance() or QgsApplication([], False)
        cls.app.initQgis()

    def setUp(self):
        self.jobs = QgsVectorLayer('Polygon?field=supp_type:string&field=job_no:string', 'jobs', 'memory')
        self.contacts = QgsVectorLayer('Point', 'contacts', 'memory')
        QgsProject.instance().addMapLayers([self.jobs, self.contacts])
        self.canvas = Mock()
        self.canvas.mapToolSet = Mock()
        self.iface = Mock()
        self.iface.activeLayer.return_value = self.jobs
        self.iface.mapCanvas.return_value = self.canvas
        self.creator = sgis_jobs.sgis_newLPJob(self.iface, 'new', 'LP')
        self.creator.poly = 1
        self.creator.supp_type = 'X'
        self.creator.vl = self.jobs
        self.creator.draw_layer = self.jobs
        self.creator.original_form_suppression = self.jobs.editFormConfig().suppress()

    def tearDown(self):
        QgsProject.instance().removeMapLayer(self.jobs.id())
        QgsProject.instance().removeMapLayer(self.contacts.id())

    def prepare_drawing(self):
        config = self.jobs.editFormConfig()
        config.setSuppress(QgsEditFormConfig.SuppressOn)
        self.jobs.setEditFormConfig(config)
        self.jobs.featureAdded.connect(self.creator.feature_added)

    def test_feature_added_restores_form_and_defers_processing(self):
        self.prepare_drawing()
        self.jobs.startEditing()
        self.creator.select_changed = Mock()
        feature = QgsFeature(self.jobs.fields())
        self.jobs.addFeature(feature)

        self.assertEqual(self.jobs.editFormConfig().suppress(), self.creator.original_form_suppression)
        self.assertEqual(self.jobs.selectedFeatureIds(), [feature.id()])
        self.creator.select_changed.assert_not_called()
        QCoreApplication.processEvents()
        self.iface.setActiveLayer.assert_called_once_with(self.jobs)
        self.creator.select_changed.assert_called_once_with('new', 1, 'X')
        self.canvas.mapToolSet.disconnect.assert_called_once_with(self.creator.cancel_job_drawing)

    def test_switching_tools_restores_form_and_disconnects_own_handler(self):
        self.prepare_drawing()
        other_handler = Mock()
        self.jobs.featureAdded.connect(other_handler)
        self.creator.cancel_job_drawing(None, None)
        self.assertEqual(self.jobs.editFormConfig().suppress(), self.creator.original_form_suppression)
        self.jobs.startEditing()
        self.jobs.addFeature(QgsFeature(self.jobs.fields()))
        other_handler.assert_called_once()

    def test_saved_job_is_selected_and_reopened_with_generated_number(self):
        self.jobs.startEditing()
        feature = QgsFeature(self.jobs.fields())
        self.jobs.addFeature(feature)
        self.jobs.selectByIds([feature.id()])
        job_number_index = self.jobs.fields().indexFromName('job_no')

        def simulate_trigger():
            self.jobs.afterCommitChanges.disconnect(simulate_trigger)
            saved = next(self.jobs.getFeatures())
            self.jobs.dataProvider().changeAttributeValues({saved.id(): {job_number_index: 'J-123'}})
            other = QgsFeature(self.jobs.fields())
            other.setAttributes(['X', 'J-OTHER'])
            self.jobs.dataProvider().addFeatures([other])

        self.jobs.afterCommitChanges.connect(simulate_trigger)
        self.creator.genJobFromLine = Mock()
        self.creator.updateJobGL = Mock()
        self.creator.launchForm = Mock(side_effect=self.jobs.startEditing)
        opened = []
        self.creator.active_edit = Mock(side_effect=lambda: opened.append(self.jobs.selectedFeatures()[0]['job_no']) or 1)

        with patch.object(sgis_jobs, 'resetLegend'):
            self.creator.select_changed('new', 1, 'X')

        self.assertEqual(opened, ['J-123'])
        self.assertGreater(max(f.id() for f in self.jobs.getFeatures()), self.creator.created_job_id)
        self.creator.selectLastFeature(self.jobs)
        self.assertEqual(self.jobs.selectedFeatures()[0]['job_no'], 'J-123')

    def test_edit_form_receives_saved_feature(self):
        feature = QgsFeature(self.jobs.fields())
        feature.setAttributes(['X', 'J-123'])
        self.jobs.dataProvider().addFeatures([feature])
        saved = next(self.jobs.getFeatures())
        self.creator.created_job_id = saved.id()
        self.jobs.startEditing()
        self.iface.openFeatureForm.return_value = True

        with patch.object(sgis_jobs.QGuiApplication, 'setOverrideCursor'), \
                patch.object(sgis_jobs.QGuiApplication, 'restoreOverrideCursor'), \
                patch.object(sgis_jobs, 'sgis_abutters') as abutters:
            self.assertEqual(self.creator.active_edit(), 1)

        args = self.iface.openFeatureForm.call_args.args
        self.assertIs(args[0], self.jobs)
        self.assertEqual(args[1].id(), saved.id())
        self.assertEqual(args[1]['job_no'], 'J-123')
        abutters.return_value.run.assert_called_once()

    def test_missing_trigger_value_reports_error_without_opening_form(self):
        self.jobs.startEditing()
        feature = QgsFeature(self.jobs.fields())
        self.jobs.addFeature(feature)
        self.jobs.selectByIds([feature.id()])
        self.creator.launchForm = Mock()

        with patch.object(sgis_jobs.QMessageBox, 'critical') as error:
            self.creator.select_changed('new', 1, 'X')

        error.assert_called_once()
        self.assertIn('database did not assign a job number', error.call_args.args[2])
        self.creator.launchForm.assert_not_called()
        self.assertEqual(self.jobs.featureCount(), 1)

    def test_commit_failure_reports_error_without_opening_form(self):
        self.jobs.startEditing()
        feature = QgsFeature(self.jobs.fields())
        self.jobs.addFeature(feature)
        self.jobs.selectByIds([feature.id()])
        self.creator.launchForm = Mock()

        with patch.object(self.jobs, 'commitChanges', return_value=False), \
                patch.object(sgis_jobs.QMessageBox, 'critical') as error:
            self.creator.select_changed('new', 1, 'X')

        error.assert_called_once()
        self.assertIn('Could not save the new job', error.call_args.args[2])
        self.creator.launchForm.assert_not_called()
        self.assertTrue(self.jobs.isEditable())

    def test_cancelling_form_deletes_only_created_job(self):
        other = QgsFeature(self.jobs.fields())
        other.setAttributes(['X', 'J-OTHER'])
        self.jobs.dataProvider().addFeatures([other])
        self.jobs.startEditing()
        feature = QgsFeature(self.jobs.fields())
        feature.setAttributes(['X', 'J-123'])
        self.jobs.addFeature(feature)
        self.jobs.selectByIds([feature.id()])
        self.creator.genJobFromLine = Mock()
        self.creator.updateJobGL = Mock()
        self.creator.launchForm = Mock(side_effect=self.jobs.startEditing)
        self.creator.active_edit = Mock(return_value=0)

        with patch.object(sgis_jobs, 'resetLegend'):
            self.creator.select_changed('new', 1, 'X')

        self.assertEqual([f['job_no'] for f in self.jobs.getFeatures()], ['J-OTHER'])


class NewParcelJobTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QgsApplication.instance() or QgsApplication([], False)
        cls.app.initQgis()

    def setUp(self):
        NewFreehandJobTests.setUp(self)
        self.creator = sgis_jobs.sgis_newJob_ORIGINAL(self.iface)
        self.creator.vl = self.jobs

    def tearDown(self):
        NewFreehandJobTests.tearDown(self)

    def test_parcel_form_acceptance_and_cancellation(self):
        for accepted in (False, True):
            with self.subTest(accepted=accepted):
                parcel_layer = Mock()
                parcel_layer.selectedFeatures.return_value = [{'map_bk_lot': '001-002'}]
                self.iface.activeLayer.return_value = parcel_layer
                self.creator.newJob = 1
                self.iface.actionPasteFeatures.return_value.trigger.side_effect = lambda: self.jobs.addFeature(
                    QgsFeature(self.jobs.fields()))
                create_button = object()
                message = Mock()
                message.addButton.side_effect = [create_button, object(), object()]
                message.clickedButton.return_value = create_button
                self.iface.openFeatureForm.reset_mock()

                with patch.object(sgis_jobs, 'QMessageBox') as message_box, \
                        patch.object(sgis_jobs.QGuiApplication, 'setOverrideCursor') as set_cursor, \
                        patch.object(sgis_jobs.QGuiApplication, 'restoreOverrideCursor') as restore_cursor, \
                        patch.object(sgis_jobs, 'sgis_abutters') as abutters, \
                        patch.object(sgis_jobs, 'resetLegend') as reset:
                    message_box.return_value = message

                    def open_form(layer, feature, update_only, modal):
                        self.assertIs(layer, self.jobs)
                        self.assertTrue(layer.isEditable())
                        self.assertTrue(feature.isValid())
                        self.assertFalse(update_only)
                        self.assertTrue(modal)
                        self.assertEqual(set_cursor.call_count, 2)
                        self.assertEqual(restore_cursor.call_count, 1)
                        self.assertTrue(layer.changeAttributeValue(
                            feature.id(), layer.fields().indexFromName('supp_type'), 'edited'))
                        return accepted

                    self.iface.openFeatureForm.side_effect = open_form
                    self.creator.select_changed()
                    message_box.critical.assert_not_called()
                    self.iface.openFeatureForm.assert_called_once()
                    self.assertFalse(self.jobs.isEditable())
                    self.assertEqual(restore_cursor.call_count, 2)
                    self.iface.actionRollbackAllEdits.assert_not_called()
                    abutters.assert_not_called()
                    reset.assert_not_called()
                self.assertEqual(self.jobs.featureCount(), 1 if not accepted else 2)
                saved = self.jobs.getFeature(self.jobs.selectedFeatureIds()[0])
                self.assertEqual(saved['supp_type'] == 'edited', accepted)

    def test_parcel_save_tracks_feature_without_using_maximum_sid(self):
        self.jobs.startEditing()
        feature = QgsFeature(self.jobs.fields())
        self.jobs.addFeature(feature)
        job_number_index = self.jobs.fields().indexFromName('job_no')

        def simulate_trigger():
            self.jobs.afterCommitChanges.disconnect(simulate_trigger)
            saved = next(self.jobs.getFeatures())
            self.jobs.dataProvider().changeAttributeValues({saved.id(): {job_number_index: 'J-123'}})
            other = QgsFeature(self.jobs.fields())
            other.setAttributes(['X', 'J-OTHER'])
            self.jobs.dataProvider().addFeatures([other])

        self.jobs.afterCommitChanges.connect(simulate_trigger)
        saved = self.creator.save_new_job()
        self.assertEqual(saved['job_no'], 'J-123')
        self.assertEqual(self.jobs.selectedFeatureIds(), [saved.id()])
        self.assertGreater(max(f.id() for f in self.jobs.getFeatures()), saved.id())

    def test_parcel_save_reports_no_or_multiple_added_features(self):
        self.jobs.startEditing()
        with self.assertRaisesRegex(RuntimeError, 'found 0'):
            self.creator.save_new_job()
        self.jobs.addFeature(QgsFeature(self.jobs.fields()))
        self.jobs.addFeature(QgsFeature(self.jobs.fields()))
        with self.assertRaisesRegex(RuntimeError, 'found 2'):
            self.creator.save_new_job()
        self.assertTrue(self.jobs.isEditable())

    def test_parcel_save_reports_commit_failure(self):
        self.jobs.startEditing()
        self.jobs.addFeature(QgsFeature(self.jobs.fields()))
        with patch.object(self.jobs, 'commitChanges', return_value=False):
            with self.assertRaisesRegex(RuntimeError, 'Could not save the new job'):
                self.creator.save_new_job()
        self.assertTrue(self.jobs.isEditable())


if __name__ == '__main__':
    unittest.main()

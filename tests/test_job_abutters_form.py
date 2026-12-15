import unittest
from unittest.mock import Mock

from test_job_status_form import Fields, Field, Row, load_form


class JobAbuttersTests(unittest.TestCase):
    def setUp(self):
        self.module = load_form()
        self.module.sip.isdeleted.return_value = False
        self.controller = object.__new__(self.module.JobFormController)
        self.controller.form = Mock()
        self.controller.layer = Mock()
        self.controller.layer.providerType.return_value = 'memory'
        self.controller.abutters_table = Mock()
        self.controller.abutters_summary = Mock()
        self.controller.pages = Mock()
        self.controller.abutters_page = Mock()
        self.controller._abutter_geoms = {}
        self.controller._abutter_labels = {}
        self.controller._subject_band = self.controller._abutter_band = None
        self.controller._subject_label = self.controller._abutter_label = None
        self.controller.setup_abutter_preview_canvas = Mock()
        self.module.QgsProject.instance.return_value.mapLayersByName.return_value = []
        feature = type('Feature', (), {
            'isValid': lambda self: True, 'id': lambda self: 42,
            'fields': lambda self: Fields([Field('job_id')]),
            '__getitem__': lambda self, key: 99})()
        self.controller.form.currentFormFeature.return_value = feature
        self.layer = Mock()
        self.controller.get_layer = Mock(return_value=self.layer)

    def row(self, owner, mailing=None):
        values = dict.fromkeys(('map_bk_lot', 'owner1', 'addressee', 'locusaddress',
                                'mailingaddress', 'bookpage', 'own_street1',
                                'own_street2', 'own_city', 'own_state', 'own_zip'))
        values.update(map_bk_lot='Map 42 Lot 15', owner1=owner, mailingaddress=mailing, own_street1='10 Main St', own_city='Example', own_state='ME')
        class AbutterRow(Row):
            def hasGeometry(self):
                return False
        return AbutterRow(values)

    def test_rows_are_filtered_sorted_and_include_mailing_fallback(self):
        self.layer.getFeatures.return_value = [self.row('Z Owner', 'PO Box 4'), self.row('A Owner')]
        self.controller.refresh_abutters()
        request = self.module.QgsFeatureRequest.return_value.setFilterExpression
        request.assert_called_once_with('"job_id" = 99')
        request.return_value.setFlags.assert_not_called()
        request.return_value.setSubsetOfAttributes.assert_called_once()
        self.assertEqual(self.controller.abutters_table.setItem.call_count, 12)
        requested = request.return_value.setSubsetOfAttributes.call_args.args[0]
        self.assertTrue({'parcel_id', 'town', 'county'}.isdisjoint(requested))
        required = self.controller.get_layer.call_args.args[1]
        self.assertTrue({'parcel_id', 'town', 'county'}.isdisjoint(required))
        texts = [call.args[0] for call in self.module.QTableWidgetItem.call_args_list]
        self.assertEqual(texts[0], 'Map 42 Lot 15')
        self.assertEqual(texts[1], 'A Owner')
        self.assertEqual(texts[4], '10 Main St, Example, ME')
        self.assertEqual(texts[10], 'PO Box 4')
        self.assertEqual(self.controller._abutter_labels[17], 'SELECTED ABUTTER\nZ Owner')
        self.assertIn('2 abutter(s)', self.controller.abutters_summary.setText.call_args.args[0])

    def test_empty_job_shows_zero_abutters(self):
        self.layer.getFeatures.return_value = []
        self.controller.refresh_abutters()
        self.assertIn('0 abutter(s)', self.controller.abutters_summary.setText.call_args.args[0])

    def test_missing_layer_is_reported_without_rows(self):
        self.controller.get_layer.side_effect = RuntimeError('Exactly one valid abutters layer is required.')
        self.controller._subject_band = Mock()
        self.controller._abutter_band = Mock()
        self.controller._subject_label = Mock()
        self.controller._abutter_label = Mock()
        self.controller.refresh_abutters()
        self.assertIn('abutters layer', self.controller.abutters_summary.setText.call_args.args[0])
        self.module.QgsMessageLog.logMessage.assert_called_once()
        self.controller.abutters_table.setItem.assert_not_called()
        self.controller._subject_band.reset.assert_called_once()
        self.controller._abutter_band.reset.assert_called_once()
        self.controller._subject_label.set_content.assert_called_once_with(None, '')
        self.controller._abutter_label.set_content.assert_called_once_with(None, '')

    def test_unsaved_job_does_not_query_layer(self):
        feature = Mock()
        feature.id.return_value = -1
        self.controller.form.currentFormFeature.return_value = feature
        self.controller.refresh_abutters()
        self.controller.get_layer.assert_not_called()
        self.assertIn('Save the job', self.controller.abutters_summary.setText.call_args.args[0])

    def test_only_abutters_tab_triggers_loading(self):
        self.controller.pages = Mock()
        self.controller.refresh_abutters = Mock()
        self.controller.pages.widget.return_value.objectName.return_value = 'jobPage'
        self.controller.abutters_tab_changed(0)
        self.controller.refresh_abutters.assert_not_called()
        self.controller.pages.widget.return_value.objectName.return_value = 'abuttersPage'
        self.controller.abutters_tab_changed(1)
        self.controller.refresh_abutters.assert_called_once()


if __name__ == '__main__':
    unittest.main()

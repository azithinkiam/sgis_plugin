import importlib.util
import os
import sys
import types
import unittest
import xml.etree.ElementTree as ET
from unittest.mock import Mock, patch


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_parcel_form():
    core = types.ModuleType('qgis.core')
    for name in ('Qgis', 'QgsEditorWidgetSetup', 'QgsFeatureRequest', 'QgsMessageLog', 'QgsProject'):
        setattr(core, name, Mock())
    core.QgsVariantUtils = types.SimpleNamespace(isNull=lambda value: value is None)
    widgets = types.ModuleType('qgis.PyQt.QtWidgets')
    for name in ('QApplication', 'QDialog', 'QGridLayout', 'QHeaderView', 'QLabel', 'QLineEdit',
                 'QMessageBox', 'QPushButton', 'QTableWidget', 'QTableWidgetItem', 'QTabWidget', 'QWidget'):
        setattr(widgets, name, Mock())
    qtcore = types.ModuleType('qgis.PyQt.QtCore')
    qtcore.Qt = Mock()
    qtcore.QTimer = Mock()
    pyqt = types.ModuleType('qgis.PyQt')
    pyqt.sip = Mock()
    gui = types.ModuleType('qgis.gui')
    gui.QgsAttributeForm = type('QgsAttributeForm', (), {})
    utils = types.ModuleType('qgis.utils')
    utils.iface = Mock()
    modules = {'qgis': types.ModuleType('qgis'), 'qgis.core': core, 'qgis.PyQt': pyqt,
               'qgis.PyQt.QtCore': qtcore, 'qgis.PyQt.QtWidgets': widgets,
               'qgis.gui': gui, 'qgis.utils': utils}
    path = os.path.join(ROOT, 'sgis_plugin', 'gui', 'form_initializers', 'sgis_parcel_form.py')
    spec = importlib.util.spec_from_file_location('_parcel_form_test', path)
    module = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, modules):
        spec.loader.exec_module(module)
    return module


class Field:
    def __init__(self, name):
        self._name = name

    def name(self):
        return self._name


class Fields(list):
    def lookupField(self, name):
        return next((index for index, field in enumerate(self) if field.name() == name), -1)


class Feature:
    def __init__(self, values):
        self.values = values

    def isValid(self):
        return True

    def id(self):
        return 12

    def fields(self):
        return Fields(Field(name) for name in self.values)

    def __getitem__(self, name):
        return self.values[name]


class ParcelFormTests(unittest.TestCase):
    def test_ui_keeps_related_tabs_and_adds_scrollable_details(self):
        path = os.path.join(ROOT, 'sgis_plugin', 'gui', 'forms', 'parcels_custom.ui')
        root = ET.parse(path).getroot()
        widgets = {widget.get('name'): widget for widget in root.iter('widget')}
        self.assertEqual(widgets['parcelDetailsScroll'].get('class'), 'QScrollArea')
        self.assertIsNotNone(root.find(".//layout[@name='parcelDetailsGrid']"))
        self.assertIn('related_jobs_table', widgets)
        self.assertIn('related_supps_table', widgets)
        self.assertEqual(widgets['town'].get('class'), 'QLineEdit')
        self.assertEqual(widgets['map_bk_lot'].get('class'), 'QLineEdit')
        tabs = widgets['relationsTabWidget'].findall('widget')
        self.assertEqual([tab.get('name') for tab in tabs],
                         ['tab_parcel_details', 'tab_jobs', 'tab_supplementals'])
        self.assertEqual([tab.find("attribute[@name='title']/string").text for tab in tabs],
                         ['Parcel Details', 'Related Jobs', 'Related Supplementals'])
        self.assertIsNotNone(tabs[0].find(".//widget[@name='town']"))
        self.assertIsNotNone(tabs[0].find(".//widget[@name='map_bk_lot']"))
        self.assertIsNotNone(tabs[0].find(".//layout[@name='parcelDetailsGrid']"))
        self.assertIsNotNone(tabs[1].find(".//widget[@name='related_jobs_table']"))
        self.assertIsNotNone(tabs[2].find(".//widget[@name='related_supps_table']"))

    def test_details_show_all_non_summary_fields_read_only(self):
        form = load_parcel_form()
        controller = object.__new__(form.ParcelFormController)
        controller.dialog = Mock()
        grid = controller.dialog.findChild.return_value
        controller.layer = Mock()
        controller.layer.fields.return_value = Fields(Field(name) for name in
                                                      ('town', 'map_bk_lot', 'gid', 'owner1', 'Layer', 'new_field'))
        controller.layer.attributeDisplayName.side_effect = lambda index: 'Alias {}'.format(index)
        controller.feature = Feature({'gid': 12})
        controller.layer.getFeature.return_value = Feature(
            {'gid': 12, 'owner1': 'Owner', 'Layer': None, 'new_field': 'Custom'})
        edits = []
        form.QLineEdit.side_effect = lambda *args: edits.append(Mock()) or edits[-1]
        controller.populate_parcel_details()
        self.assertEqual([edit.setText.call_args.args[0] for edit in edits], ['12', 'Owner', '', 'Custom'])
        for edit in edits:
            edit.setReadOnly.assert_called_once_with(True)
        self.assertEqual(grid.addWidget.call_count, 8)
        self.assertEqual(form.QLabel.call_args_list[0].args[0], 'Alias 2')
        grid.setColumnStretch.assert_any_call(1, 1)
        grid.setColumnStretch.assert_any_call(3, 1)

    def test_missing_grid_is_reported(self):
        form = load_parcel_form()
        controller = object.__new__(form.ParcelFormController)
        controller.dialog = Mock()
        controller.dialog.findChild.return_value = None
        controller.populate_parcel_details()
        form.QgsMessageLog.logMessage.assert_called_once()

    def test_relationships_use_linked_ids_and_update_the_correct_tabs(self):
        form = load_parcel_form()
        form.sip.isdeleted.return_value = False
        controller = object.__new__(form.ParcelFormController)
        controller.parcel_gid = 42
        controller.tabs = Mock()
        job_page, supp_page = object(), object()
        pages = {'tab_jobs': job_page, 'tab_supplementals': supp_page}
        controller.tabs.findChild.side_effect = lambda cls, name: pages[name]
        controller.tabs.indexOf.side_effect = lambda page: {job_page: 1, supp_page: 2}[page]
        controller.jobs_table, controller.supps_table = Mock(), Mock()
        controller.jobs_status, controller.supps_status = Mock(), Mock()
        controller.open_job_btn, controller.open_supp_btn = Mock(), Mock()
        links, jobs, supp_links, supps = Mock(), Mock(), Mock(), Mock()
        links.getFeatures.return_value = [{'job_id': 9}, {'job_id': 9}]
        supp_links.getFeatures.return_value = [{'supplemental_id': 7}]
        jobs.getFeatures.return_value = [Feature({'job_number': 'J9', 'status': 'Open', 'job_type': 'Survey',
                                                 'locus_addr': 'Main', 'date_due': None})]
        supps.getFeatures.return_value = [Feature({'supp_number': 'S7', 'supp_type': 'D', 'job_type': 'Survey',
                                                  'title': 'Title', 'job_desc': '', 'date_recorded': None})]
        controller._get_layer = lambda name: {'job_parcels': links, 'jobs': jobs,
                                              'supplemental_parcels': supp_links, 'supplementals': supps}[name]
        controller.populate_jobs()
        controller.populate_supplementals()
        expressions = [call.args[0] for call in form.QgsFeatureRequest.return_value.setFilterExpression.call_args_list]
        self.assertEqual(expressions, ['"parcel_id" = 42', '"job_id" IN (9)',
                                       '"parcel_id" = 42', '"sid" IN (7)'])
        self.assertEqual(controller.tabs.setTabText.call_args_list[0].args, (1, 'Related Jobs (1)'))
        self.assertEqual(controller.tabs.setTabText.call_args_list[1].args, (2, 'Related Supplementals (1)'))
        self.assertEqual(controller.jobs_table.insertRow.call_count, 1)
        self.assertEqual(controller.supps_table.insertRow.call_count, 1)

    def test_empty_relationships_preserve_details_tab(self):
        form = load_parcel_form()
        form.sip.isdeleted.return_value = False
        controller = object.__new__(form.ParcelFormController)
        controller.parcel_gid = 42
        controller.tabs = Mock()
        job_page, supp_page = object(), object()
        controller.tabs.findChild.side_effect = lambda cls, name: {'tab_jobs': job_page,
                                                                   'tab_supplementals': supp_page}[name]
        controller.tabs.indexOf.side_effect = lambda page: {job_page: 1, supp_page: 2}[page]
        controller.jobs_table, controller.supps_table = Mock(), Mock()
        controller.jobs_status, controller.supps_status = Mock(), Mock()
        controller.open_job_btn, controller.open_supp_btn = Mock(), Mock()
        layer = Mock()
        layer.getFeatures.return_value = []
        controller._get_layer = lambda name: layer
        controller.populate_jobs()
        controller.populate_supplementals()
        self.assertEqual([call.args for call in controller.tabs.setTabText.call_args_list],
                         [(1, 'Related Jobs (0)'), (2, 'Related Supplementals (0)')])
        controller.open_job_btn.setEnabled.assert_called_once_with(False)
        controller.open_supp_btn.setEnabled.assert_called_once_with(False)

    def test_dialog_is_sized_and_moved_inside_available_screen(self):
        form = load_parcel_form()
        form.sip.isdeleted.return_value = False
        window = Mock()
        window.width.return_value = 820
        window.height.return_value = 620
        available = window.windowHandle.return_value.screen.return_value.availableGeometry.return_value
        available.width.return_value = 1024
        available.height.return_value = 768
        available.left.return_value = 100
        available.top.return_value = 40
        available.right.return_value = 1123
        available.bottom.return_value = 807
        before = Mock()
        before.width.return_value = 836
        before.height.return_value = 659
        after = Mock()
        after.width.return_value = 923
        after.height.return_value = 695
        after.left.return_value = 900
        after.top.return_value = 500
        window.frameGeometry.side_effect = [before, after]
        form.fit_parcel_dialog_to_screen(window)
        window.setMaximumSize.assert_called_once_with(1008, 729)
        window.resize.assert_called_once_with(907, 656)
        window.move.assert_called_once_with(201, 113)


if __name__ == '__main__':
    unittest.main()

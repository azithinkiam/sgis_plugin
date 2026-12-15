import importlib.util
import os
import sys
import types
import unittest
import xml.etree.ElementTree as ET
from unittest.mock import MagicMock, Mock, patch


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_form():
    core = types.ModuleType('qgis.core')
    for name in ('Qgis', 'QgsCoordinateReferenceSystem', 'QgsCoordinateTransform', 'QgsDataSourceUri',
                 'QgsEditorWidgetSetup', 'QgsExpression', 'QgsFeatureRequest', 'QgsFieldConstraints',
                 'QgsFillSymbol', 'QgsGeometry', 'QgsLineSymbol', 'QgsMessageLog', 'QgsPalLayerSettings',
                 'QgsProject', 'QgsProviderRegistry', 'QgsSingleSymbolRenderer', 'QgsTextFormat', 'QgsUnitTypes',
                 'QgsVectorLayer', 'QgsVectorLayerSimpleLabeling', 'QgsVectorLayerUtils'):
        setattr(core, name, Mock())
    core.QgsVariantUtils = types.SimpleNamespace(isNull=lambda value: value is None)
    core.QgsExpression.quotedValue.side_effect = lambda value: str(value)
    widgets = types.ModuleType('qgis.PyQt.QtWidgets')
    for name in ('QComboBox', 'QDialog', 'QDialogButtonBox', 'QFormLayout', 'QGroupBox', 'QHeaderView',
                 'QLabel', 'QLineEdit', 'QMessageBox', 'QPushButton', 'QShortcut', 'QSizePolicy',
                 'QTableWidget', 'QTableWidgetItem', 'QTabWidget', 'QVBoxLayout', 'QWidget'):
        setattr(widgets, name, Mock())
    qtcore = types.ModuleType('qgis.PyQt.QtCore')
    widgets.QGraphicsOpacityEffect = Mock()
    widgets.QWidget = type('QWidget', (), {})
    qtcore.QEvent = Mock()
    qtcore.QPointF = Mock()
    qtcore.QPropertyAnimation = Mock()
    qtcore.QRectF = Mock()
    qtcore.QSignalBlocker = Mock()
    qtcore.Qt = Mock()
    qtcore.QTimer = Mock()
    qtgui = types.ModuleType('qgis.PyQt.QtGui')
    qtgui.QBrush = Mock()
    qtgui.QColor = Mock()
    qtgui.QFont = Mock()
    qtgui.QKeySequence = Mock()
    qtgui.QIcon = Mock()
    qtgui.QPainter = Mock()
    qtgui.QPixmap = Mock()
    qtgui.QPolygonF = Mock()
    pyqt = types.ModuleType('qgis.PyQt')
    pyqt.sip = Mock()
    gui = types.ModuleType('qgis.gui')
    gui.QgsAttributeForm = Mock()
    gui.QgsDateTimeEdit = Mock()
    gui.QgsMapCanvas = Mock()
    gui.QgsMapCanvasItem = type('QgsMapCanvasItem', (), {})
    gui.QgsRubberBand = Mock()
    utils = types.ModuleType('qgis.utils')
    utils.iface = Mock()
    exports = types.ModuleType('sgis_plugin.exporters.sgis_outputs')
    exports.folder_face_details = Mock()
    contacts = types.ModuleType('sgis_plugin.gui.form_initializers.sgis_contact_form')
    contacts.CONTACT_DETAIL_FIELDS = ()
    modules = {'qgis': types.ModuleType('qgis'), 'qgis.core': core, 'qgis.PyQt': pyqt,
               'qgis.PyQt.QtCore': qtcore, 'qgis.PyQt.QtGui': qtgui, 'qgis.PyQt.QtWidgets': widgets,
               'qgis.gui': gui, 'qgis.utils': utils, 'sgis_plugin.exporters.sgis_outputs': exports,
               'sgis_plugin.gui.form_initializers.sgis_contact_form': contacts}
    path = os.path.join(ROOT, 'sgis_plugin', 'gui', 'form_initializers', 'sgis_job_form.py')
    spec = importlib.util.spec_from_file_location('_job_status_form_test', path)
    module = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, modules):
        spec.loader.exec_module(module)
    return module


class Field:
    def __init__(self, name, type_name=None):
        self.value = name
        self.type_name = type_name or ('boolean' if name in ('active', 'drone', 'field_work') else 'text')

    def name(self):
        return self.value

    def typeName(self):
        return self.type_name


class Fields(list):
    def lookupField(self, name):
        return next((i for i, field in enumerate(self) if field.name() == name), -1)


class Row(dict):
    def id(self):
        return 17


class Selector:
    def __init__(self):
        self.items = []
        self.enabled = False
        self.current = -1
        self.item_model = Mock()
        self.item_roles = {}
        self.properties = {}
        self.widget_style = Mock()

    def setItemData(self, index, value, role):
        self.item_roles[(index, role)] = value

    def setProperty(self, name, value):
        self.properties[name] = value

    def property(self, name):
        return self.properties.get(name)

    def style(self):
        return self.widget_style

    def update(self):
        pass

    def setToolTip(self, text):
        self.tooltip = text

    def model(self):
        return self.item_model

    def setEnabled(self, enabled):
        self.enabled = enabled

    def clear(self):
        self.items.clear()

    def addItem(self, *args):
        if len(args) == 3:
            icon, label, value = args
        else:
            label, value = args
            icon = None
        self.items.append((label, value))
        if not hasattr(self, 'icons'):
            self.icons = {}
        self.icons[len(self.items) - 1] = icon

    def count(self):
        return len(self.items)

    def itemData(self, index):
        return self.items[index][1] if 0 <= index < len(self.items) else None

    def findData(self, value):
        return next((i for i, item in enumerate(self.items) if item[1] == value), -1)

    def setCurrentIndex(self, index):
        self.current = index


class JobStatusFormTests(unittest.TestCase):
    def setUp(self):
        self.module = load_form()
        self.controller = object.__new__(self.module.JobFormController)
        self.controller._widgets_alive = lambda: True
        self.controller.form = Mock()
        self.controller.form.editable.return_value = True
        self.controller.initial_feature = Mock()
        self.controller.initial_feature.id.return_value = 7
        self.controller.job_id = 42
        current = MagicMock()
        current.isValid.return_value = True
        current.id.return_value = 7
        current.fields.return_value = Fields([Field('job_id')])
        current.__getitem__ = Mock(return_value=42)
        self.controller.form.currentFormFeature.return_value = current
        self.controller.status_selector = Selector()
        self.controller.status_hint = Mock()
        self.controller.dialog = Mock()
        self.status = Mock()
        self.status.fields.return_value = Fields(Field(name) for name in
            ('job_id', 'start_date', 'active', 'drone', 'field_work', 'highlighted_col', 'created_at', 'updated_at'))
        self.status.isEditable.return_value = True
        self.status.changeAttributeValue.return_value = True
        self.status.addFeature.return_value = True
        self.rows = [Row(job_id=42, highlighted_col='field_work')]
        self.controller.status_layer = Mock(return_value=self.status)
        self.controller.status_rows = Mock(side_effect=lambda layer: self.rows)

    def test_ui_uses_unbound_selector(self):
        root = ET.parse(os.path.join(ROOT, 'sgis_plugin', 'gui', 'forms', 'jobs_custom.ui')).getroot()
        self.assertEqual(root.find(".//widget[@name='job_status_selector']").get('class'), 'QComboBox')
        self.assertIsNone(root.find(".//widget[@name='status']"))

    def test_initial_data_load_runs_once_after_form_initialization(self):
        form = Mock()
        widgets = {}
        form.findChild.side_effect = lambda cls, name: widgets.setdefault(name, Mock())
        feature = MagicMock()
        feature.isValid.return_value = True
        feature.fields.return_value = Fields([Field('job_id')])
        feature.__getitem__.return_value = 42
        self.module.sip.isdeleted.return_value = False
        with patch.object(self.module.JobFormController, 'refresh') as refresh, \
                patch.object(self.module.JobFormController, 'refresh_status') as refresh_status, \
                patch.object(self.module.JobFormController, 'format_measurement'):
            controller = self.module.JobFormController(form, Mock(), feature)
            refresh.assert_not_called()
            refresh_status.assert_not_called()
            widgets['job_status_selector'].setEnabled.assert_called_once_with(False)
            form.findChild.side_effect = None
            form.findChild.return_value = None
            controller.install_validation(form)
            refresh.assert_called_once_with()
            refresh_status.assert_called_once_with()
            form.editableChanged.connect.assert_called_once()

    def test_deferred_folder_validation_still_blocks_invalid_save(self):
        form = self.controller.form
        self.controller.refresh = Mock()
        self.controller.refresh_status = Mock()
        self.controller.show_error = Mock()
        self.module.sip.isdeleted.return_value = False
        self.module.QDialog = type('Dialog', (), {})
        buttons = Mock()
        form.findChild.return_value = buttons
        form.window.return_value = Mock()
        self.controller.install_validation(form)
        accept = buttons.accepted.connect.call_args.args[0]
        exports = types.ModuleType('sgis_plugin.exporters.sgis_outputs')
        exports.folder_face_details = Mock(side_effect=RuntimeError('Invalid folder'))
        with patch.dict(sys.modules, {'sgis_plugin.exporters.sgis_outputs': exports}):
            accept()
            self.controller.show_error.assert_called_once()
            form.save.assert_not_called()
            exports.folder_face_details.side_effect = None
            accept()
        form.save.assert_called_once_with()

    def test_linked_contact_query_is_filtered_and_bounded(self):
        contacts = Mock()
        contacts.getFeatures.return_value = [{'contact_id': 3}, {'contact_id': 9}]
        rows = [Row(contact_id=3), Row(contact_id=9), Row(contact_id=3)]
        result = self.controller.linked_contacts(contacts, rows)
        self.assertEqual(set(result), {3, 9})
        request = self.module.QgsFeatureRequest.return_value
        expression = request.setFilterExpression.call_args.args[0]
        self.assertEqual(set(expression.removeprefix('"contact_id" IN (').removesuffix(')').split(', ')), {'3', '9'})
        filtered = request.setFilterExpression.return_value
        filtered.setFlags.assert_called_once_with(self.module.Qgis.FeatureRequestFlag.NoGeometry)
        filtered.setSubsetOfAttributes.assert_called_once_with(
            ['contact_id', 'contact_name', 'contact_role', 'email', 'phone'], contacts.fields())
        contacts.getFeatures.assert_called_once_with(filtered)

    def test_no_contact_query_without_linked_ids(self):
        contacts = Mock()
        self.assertEqual(self.controller.linked_contacts(contacts, []), {})
        self.assertEqual(self.controller.linked_contacts(contacts, [Row(contact_id=None)]), {})
        contacts.getFeatures.assert_not_called()

    def test_refresh_displays_client_and_missing_linked_contacts(self):
        class Link(dict):
            def id(self):
                return self['contact_id']

        links = [Link(contact_id=2, is_client=False, contact_role=''),
                 Link(contact_id=1, is_client=True, contact_role='Owner')]
        client = {'contact_id': 1, 'contact_name': 'Client', 'contact_role': 'Default',
                  'email': 'client@example.test', 'phone': '123'}
        contacts, link_layer = Mock(), Mock()
        contacts.getFeatures.return_value = [client]
        link_layer.getFeatures.return_value = links
        self.controller.layers = Mock(return_value=(contacts, link_layer))
        self.controller.table = Mock()
        self.controller.summary = Mock()
        self.controller.buttons = {'refresh': Mock()}
        self.controller.refresh_folder_contacts = Mock()
        self.controller.refresh()
        self.controller.refresh_folder_contacts.assert_called_once()
        shown_contacts, shown_links = self.controller.refresh_folder_contacts.call_args.args
        self.assertEqual(shown_contacts, {1: client})
        self.assertEqual([link['contact_id'] for link in shown_links], [1, 2])
        labels = [call.args[0] for call in self.module.QTableWidgetItem.call_args_list]
        self.assertEqual(labels, ['CLIENT', 'Client', 'Owner', 'client@example.test', '123',
                                  'CONTACT', 'Missing contact 2', '', '', ''])
        self.assertIn('CLIENT  |  Client', self.controller.summary.setText.call_args.args[0])
        contacts.getFeatures.assert_called_once()
        link_layer.getFeatures.assert_called_once()

    def test_existing_value_and_dynamic_columns(self):
        self.controller.refresh_status()
        selector = self.controller.status_selector
        self.assertEqual([item[1] for item in selector.items], ['active', 'drone', 'field_work'])
        self.assertEqual([item[0] for item in selector.items], ['ACTIVE', 'DRONE', 'FIELD WORK'])
        self.assertEqual(selector.itemData(selector.current), 'field_work')
        self.assertTrue(selector.enabled)
        self.assertEqual(selector.property('statusCategory'), 'green')
        self.assertIn(2, selector.icons)

    def test_refresh_reloads_only_clean_status_provider(self):
        provider = self.status.dataProvider.return_value
        self.controller.refresh_status()
        provider.reloadData.assert_not_called()
        self.status.isEditable.return_value = False
        self.controller.refresh_status()
        provider.reloadData.assert_called_once_with()

    def test_status_colors_match_tracker_column_palette_including_pink(self):
        expected = {
            'schedule_chris': 'green', 'field_work': 'green', 'chris_2nd_visit': 'green',
            'res_dept': 'blue', 'res_dept_2': 'blue', 'cad': 'pink', 'cad_changes': 'pink',
            'review_by_nick': 'orange', 'nicholas_review_2': 'orange', 'invoicing': 'yellow',
            'active': 'blue', 'drone': 'blue', 'wetlands': 'blue', 'back_to_cad_or_research': 'blue',
            'prelim_to_client': 'blue', 'response_client': 'blue', 'remove_prelim': 'blue',
            'finalize_plan': 'blue', 'close_case_gis': 'blue', 'three_copies': 'blue',
            'file_w_registry': 'blue', 'new_checkbox': 'blue',
        }
        for name, category in expected.items():
            with self.subTest(status=name):
                self.assertEqual(self.module.JobFormController._status_category(name), category)
                self.assertIn(category, self.module.STATUS_CATEGORY_COLORS)
        self.assertEqual(self.module.JobFormController._status_category(None), '')

        self.module.QColor.side_effect = lambda value: value
        existing = {field.name() for field in self.status.fields.return_value}
        self.status.fields.return_value.extend(Field(name, 'boolean') for name in expected if name not in existing)
        self.controller.refresh_status()
        selector = self.controller.status_selector
        for name, category in expected.items():
            index = selector.findData(name)
            self.assertGreaterEqual(index, 0, name)
            self.assertIsNotNone(selector.icons[index], name)
            self.assertEqual(selector.item_roles[(index, self.module.Qt.ItemDataRole.BackgroundRole)],
                             self.module.STATUS_CATEGORY_COLORS[category][1])
            self.assertEqual(selector.item_roles[(index, self.module.Qt.ItemDataRole.ForegroundRole)],
                             self.module.STATUS_TEXT_COLOR)
        cad_index = selector.findData('cad')
        self.assertEqual(selector.item_roles[(cad_index, self.module.Qt.ItemDataRole.BackgroundRole)], '#2d1629')

    def test_selected_status_colors_and_default_blue(self):
        self.status.fields.return_value.extend(Field(name, 'boolean') for name in ('cad', 'review_by_nick', 'invoicing', 'close_case_gis'))
        for value, category in (('cad', 'pink'), ('review_by_nick', 'orange'),
                                ('invoicing', 'yellow'), ('close_case_gis', 'blue'), (None, '')):
            with self.subTest(value=value):
                self.rows[0]['highlighted_col'] = value
                self.controller.refresh_status()
                self.assertEqual(self.controller.status_selector.property('statusCategory'), category)
                self.assertEqual(self.controller.status_selector.itemData(self.controller.status_selector.current), value)
        self.status.changeAttributeValue.assert_not_called()

    def test_status_styles_match_category_palette(self):
        root = ET.parse(os.path.join(ROOT, 'sgis_plugin', 'gui', 'forms', 'jobs_custom.ui')).getroot()
        stylesheet = root.find(".//widget[@name='JobForm']/property[@name='styleSheet']/string").text
        for category, (accent, background) in self.module.STATUS_CATEGORY_COLORS.items():
            rule = 'QComboBox#job_status_selector[statusCategory="{}"] {{ background: {}; border: 1px solid {}; }}'.format(
                category, background, accent)
            self.assertIn(rule, stylesheet)

    def test_status_colors_in_real_qt_combo(self):
        try:
            from PySide6 import QtCore, QtGui, QtWidgets
        except ImportError:
            self.skipTest('PySide6 is unavailable for offscreen Qt verification')
        with patch.dict(os.environ, {'QT_QPA_PLATFORM': 'offscreen'}):
            app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
            self.module.Qt = QtCore.Qt
            self.module.QSignalBlocker = QtCore.QSignalBlocker
            for name in ('QColor', 'QIcon', 'QPainter', 'QPixmap'):
                setattr(self.module, name, getattr(QtGui, name))
            selector = QtWidgets.QComboBox()
            self.addCleanup(selector.close)
            selector.setObjectName('job_status_selector')
            root = ET.parse(os.path.join(ROOT, 'sgis_plugin', 'gui', 'forms', 'jobs_custom.ui')).getroot()
            selector.setStyleSheet(root.find(".//widget[@name='JobForm']/property[@name='styleSheet']/string").text)
            self.controller.status_selector = selector
            self.status.fields.return_value.extend(Field(name, 'boolean') for name in ('cad', 'review_by_nick', 'invoicing', 'prelim_to_client'))
            selector.show()
            for name, category in (('active', 'blue'), ('field_work', 'green'), ('cad', 'pink'),
                                   ('review_by_nick', 'orange'), ('invoicing', 'yellow'), ('prelim_to_client', 'blue')):
                with self.subTest(name=name):
                    self.rows[0]['highlighted_col'] = name
                    self.controller.refresh_status()
                    app.processEvents()
                    index = selector.findData(name)
                    accent, background = self.module.STATUS_CATEGORY_COLORS[category]
                    icon = selector.itemIcon(index)
                    self.assertFalse(icon.isNull())
                    self.assertEqual(icon.pixmap(10, 10).toImage().pixelColor(5, 5).name(), accent)
                    self.assertEqual(selector.itemData(index, QtCore.Qt.ItemDataRole.BackgroundRole).name(), background)
                    self.assertEqual(selector.itemData(index, QtCore.Qt.ItemDataRole.ForegroundRole).name(), self.module.STATUS_TEXT_COLOR)
                    self.assertEqual(selector.palette().color(QtGui.QPalette.ColorRole.Button).name(), background)
                    selector.setCurrentIndex(0)
                    selector.showPopup()
                    app.processEvents()
                    view = selector.view()
                    rect = view.visualRect(view.model().index(index, 0))
                    image = view.viewport().grab().toImage()
                    pixel = image.pixelColor(min(rect.right() - 3, image.width() - 5), rect.center().y())
                    self.assertEqual(pixel.name(), background)
                    selector.hidePopup()

    def test_unknown_value_is_preserved_and_explained(self):
        self.rows[0]['highlighted_col'] = 'old_column'
        self.controller.refresh_status()
        selector = self.controller.status_selector
        self.assertEqual(selector.itemData(selector.current), 'old_column')
        self.assertEqual(selector.items[selector.current][0], 'OLD_COLUMN (NOT AN AVAILABLE COLUMN)')
        self.assertIsNotNone(selector.icons[selector.current])
        self.assertEqual(selector.property('statusCategory'), 'blue')
        self.assertIn('not available', self.controller.status_hint.setText.call_args.args[0])
        selector.item_model.item.assert_called_once_with(selector.current)
        selector.item_model.item.return_value.setEnabled.assert_called_once_with(False)

    def test_dates_are_excluded_and_cannot_be_saved(self):
        self.status.fields.return_value.extend([
            Field('is_there_a_deadline', 'date'), Field('date_file_closed', 'date'),
            Field('new_checkbox', 'bool')])
        self.controller.refresh_status()
        values = [value for label, value in self.controller.status_selector.items]
        self.assertNotIn('start_date', values)
        self.assertNotIn('is_there_a_deadline', values)
        self.assertNotIn('date_file_closed', values)
        self.assertIn('new_checkbox', values)
        self.controller.status_selector.addItem('START DATE', 'start_date')
        self.controller.status_changed(len(self.controller.status_selector.items) - 1)
        self.status.changeAttributeValue.assert_not_called()
        self.module.QMessageBox.warning.assert_called_once()

    def test_saved_date_is_displayed_disabled_without_changing_data(self):
        self.rows[0]['highlighted_col'] = 'start_date'
        self.controller.refresh_status()
        selector = self.controller.status_selector
        self.assertEqual(selector.itemData(selector.current), 'start_date')
        selector.item_model.item.return_value.setEnabled.assert_called_once_with(False)
        self.status.changeAttributeValue.assert_not_called()

    def test_change_existing_row(self):
        self.controller.refresh_status()
        self.controller.status_changed(1)
        self.status.changeAttributeValue.assert_called_once_with(17, 5, 'drone')
        self.status.endEditCommand.assert_called_once()
        self.status.changeAttributeValue.reset_mock()
        self.controller.status_changed(0)
        self.status.changeAttributeValue.assert_called_once_with(17, 5, 'active')

    def test_null_status_has_no_selection_and_is_not_changed_on_load(self):
        self.rows[0]['highlighted_col'] = None
        self.controller.refresh_status()
        selector = self.controller.status_selector
        self.assertEqual(selector.current, -1)
        self.assertNotIn(None, [value for label, value in selector.items])
        self.status.changeAttributeValue.assert_not_called()

    def test_invalid_selection_does_not_clear_existing_status(self):
        self.controller.refresh_status()
        self.controller.status_changed(-1)
        self.status.changeAttributeValue.assert_not_called()
        self.module.QMessageBox.warning.assert_called_once()

    def test_missing_row_created_using_provider_defaults(self):
        self.rows = []
        feature = {}
        self.module.QgsVectorLayerUtils.createFeature.return_value = feature
        self.controller.refresh_status()
        self.assertEqual(self.controller.status_selector.current, -1)
        self.controller.status_changed(1)
        self.assertEqual(feature, {'job_id': 42, 'highlighted_col': 'drone'})
        self.status.addFeature.assert_called_once_with(feature)

    def test_failure_is_reported_and_edit_command_rolled_back(self):
        self.status.changeAttributeValue.return_value = False
        self.controller.refresh_status()
        self.controller.status_changed(1)
        self.status.destroyEditCommand.assert_called_once()
        self.status.endEditCommand.assert_not_called()
        self.module.QMessageBox.warning.assert_called_once()
        self.assertEqual(self.controller.status_selector.itemData(self.controller.status_selector.current), 'field_work')

    def test_missing_layer_and_unsaved_job_disable_selector(self):
        self.controller.status_layer.side_effect = RuntimeError('Load job_status')
        self.controller.refresh_status()
        self.assertFalse(self.controller.status_selector.enabled)
        self.assertEqual(self.controller.status_hint.setText.call_args.args[0], 'Load job_status')
        self.controller.initial_feature.id.return_value = -1
        self.controller.refresh_status()
        self.assertIn('Save the job', self.controller.status_hint.setText.call_args.args[0])

    def test_read_only_form_disables_selector(self):
        self.controller.form.editable.return_value = False
        self.controller.refresh_status()
        self.assertFalse(self.controller.status_selector.enabled)
        self.controller.status_changed(3)
        self.status.changeAttributeValue.assert_not_called()

    def test_reused_form_cannot_edit_the_original_job(self):
        self.controller.refresh_status()
        self.controller.form.currentFormFeature.return_value.id.return_value = 8
        self.controller.status_changed(3)
        self.status.changeAttributeValue.assert_not_called()
        self.module.QMessageBox.warning.assert_called_once()
        self.assertFalse(self.controller.status_selector.enabled)
        self.assertIn('displayed job has changed', self.controller.status_hint.setText.call_args.args[0])

    def test_duplicate_status_rows_are_rejected(self):
        self.status.getFeatures.return_value = [Row(job_id=42), Row(job_id=42)]
        with self.assertRaisesRegex(RuntimeError, 'Multiple job_status'):
            self.module.JobFormController.status_rows(self.controller, self.status)
        request = self.module.QgsFeatureRequest.return_value
        expression = request.setFilterExpression.call_args.args[0]
        self.assertEqual(expression, '"job_id" = 42')
        filtered = request.setFilterExpression.return_value
        filtered.setFlags.assert_called_once_with(self.module.Qgis.FeatureRequestFlag.NoGeometry)
        filtered.setSubsetOfAttributes.assert_called_once_with(['job_id', 'highlighted_col'], self.status.fields())

    def test_status_layer_rejects_another_database(self):
        self.controller.layer = Mock()
        self.controller.layer.providerType.return_value = 'postgres'
        self.status.providerType.return_value = 'postgres'
        self.controller.get_layer = Mock(return_value=self.status)
        jobs_uri, status_uri = Mock(), Mock()
        for uri, table in ((jobs_uri, 'jobs'), (status_uri, 'job_status')):
            uri.host.return_value = 'localhost'
            uri.port.return_value = '5432'
            uri.database.return_value = 'survey'
            uri.service.return_value = ''
            uri.schema.return_value = 'public'
            uri.table.return_value = table
        self.module.QgsDataSourceUri.side_effect = [jobs_uri, status_uri, jobs_uri, status_uri]
        self.assertIs(self.module.JobFormController.status_layer(self.controller), self.status)
        status_uri.database.return_value = 'other'
        with self.assertRaisesRegex(RuntimeError, 'same PostgreSQL schema and database'):
            self.module.JobFormController.status_layer(self.controller)


if __name__ == '__main__':
    unittest.main()

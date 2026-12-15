import os
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET


UI_PATH = Path(__file__).resolve().parents[1] / 'sgis_plugin' / 'gui' / 'forms' / 'jobs_custom.ui'


class JobFormLayoutTests(unittest.TestCase):
    def setUp(self):
        self.root = ET.parse(UI_PATH).getroot()

    def test_all_sections_share_the_job_details_tab(self):
        pages = self.root.find(".//widget[@name='pages']")
        tabs = pages.findall('widget')
        self.assertEqual(len(tabs), 2)
        self.assertEqual(tabs[0].find('attribute/string').text, 'Job Details')
        self.assertEqual(tabs[1].find('attribute/string').text, 'Abutters')
        self.assertIsNotNone(tabs[1].find(".//widget[@name='job_abutters_table']"))
        grid = tabs[0].find(".//layout[@name='middleGrid']")
        self.assertEqual(grid.get('class'), 'QGridLayout')
        positions = {item.find('widget').get('name'): (item.get('row'), item.get('column'))
                     for item in grid.findall('item')}
        self.assertEqual(positions, {'jobGroup': ('0', '0'), 'locationGroup': ('0', '1')})
        self.assertIsNotNone(tabs[0].find(".//widget[@name='folder_name_contact']"))
        self.assertIsNotNone(tabs[0].find(".//widget[@name='yellowSheetGroup']"))
        self.assertIsNotNone(tabs[0].find(".//widget[@name='contactsGroup']"))
        self.assertIsNone(tabs[0].find(".//widget[@name='status']"))
        content = tabs[0].find(".//layout[@name='jobContentLayout']")
        self.assertEqual([item.find('widget').get('name') for item in content.findall('item')],
                         ['middleSection', 'contactsGroup', 'yellowSheetGroup'])

    def test_field_bindings_and_contact_controls_are_preserved(self):
        names = [widget.get('name') for widget in self.root.iter('widget')]
        self.assertEqual(len(names), len(set(names)))
        required = {'job_number', 'job_status_selector', 'job_status_hint', 'locus_addr', 'map_bk_lot', 'notes',
                    'town', 'county', 'state', 'zip', 'lat_lon', 'area', 'perimeter', 'folder_contact_id',
                    'folder_name_contact', 'folder_type', 'job_type', 'job_subtype', 'date_due', 'rev_no',
                    'lowtide', 'lowtide_hrs', 'zdistrict', 'date_recorded', 'recorded_by', 'planbook_page',
                    'job_desc', 'job_contacts_table', 'contact_summary', 'contact_hint', 'link_contact',
                    'create_contact', 'primary_contact', 'contact_role_button', 'unlink_contact',
                    'manage_contacts', 'refresh_contacts'}
        self.assertTrue(required.issubset(names), required.difference(names))
        for name in ('notes', 'job_desc'):
            widget = self.root.find(".//widget[@name='{}']".format(name))
            self.assertLessEqual(int(widget.find("property[@name='maximumHeight']/number").text), 48)
            self.assertIsNone(widget.find("property[@name='maximumBlockCount']"))
        self.assertNotIn('Contacts and Job tab', UI_PATH.read_text(encoding='utf-8'))
        self.assertNotIn('Folder Face Label tab', UI_PATH.read_text(encoding='utf-8'))

    def test_wide_layout_fits_without_page_scrolling(self):
        try:
            from PySide6.QtCore import QFile, QIODevice
            from PySide6.QtUiTools import QUiLoader
            from PySide6.QtGui import QFontDatabase
            from PySide6.QtWidgets import QApplication, QComboBox, QDateTimeEdit, QLabel, QScrollArea, QTableWidget
        except ImportError:
            self.skipTest('PySide6 is unavailable for offscreen layout measurement')
        previous = os.environ.get('QT_QPA_PLATFORM')
        os.environ['QT_QPA_PLATFORM'] = 'offscreen'
        self.addCleanup(lambda: os.environ.pop('QT_QPA_PLATFORM', None) if previous is None
                        else os.environ.__setitem__('QT_QPA_PLATFORM', previous))
        app = QApplication.instance() or QApplication([])
        if os.name == 'nt':
            fonts = Path(os.environ.get('WINDIR', r'C:\Windows')) / 'Fonts'
            for name in ('segoeui.ttf', 'seguisb.ttf', 'segoeuib.ttf'):
                font_id = QFontDatabase.addApplicationFont(str(fonts / name))
                self.assertGreaterEqual(font_id, 0)
                self.addCleanup(QFontDatabase.removeApplicationFont, font_id)

        class QgsDateTimeEdit(QDateTimeEdit):
            pass

        loader = QUiLoader()
        loader.registerCustomWidget(QgsDateTimeEdit)
        file = QFile(str(UI_PATH))
        self.assertTrue(file.open(QIODevice.OpenModeFlag.ReadOnly))
        try:
            form = loader.load(file)
        finally:
            file.close()
        self.assertIsNotNone(form, loader.errorString())
        self.addCleanup(form.close)
        from test_job_status_form import load_form
        from unittest.mock import Mock
        from PySide6 import QtWidgets
        module = load_form()
        module.sip.isdeleted.return_value = False
        for name in ('QComboBox', 'QLabel', 'QLineEdit', 'QPushButton', 'QTableWidget', 'QTabWidget', 'QHeaderView'):
            setattr(module, name, getattr(QtWidgets, name))
        from PySide6 import QtCore
        module.Qt = QtCore.Qt
        module.QgsDateTimeEdit = QgsDateTimeEdit
        form.editable = lambda: False
        controller = module.JobFormController(form, Mock(), None)
        self.assertIsNotNone(controller.status_selector)
        self.assertIsNotNone(controller.status_hint)
        self.assertIsNotNone(controller.abutters_table)
        self.assertFalse(controller.folder_required_label.property('requiredMissing'))
        self.assertFalse(controller.buttons['primary_contact'].property('requiredMissing'))
        form.findChild(QComboBox, 'job_status_selector').addItem('BACK TO CAD OR RESEARCH')
        form.findChild(QComboBox, 'folder_name_contact').addItem('A long client organization name for the folder label')
        form.findChild(QLabel, 'contact_summary').setText('CLIENT: Example Client | Folder Name: Example Client | 4 linked contacts')
        table = form.findChild(QTableWidget, 'job_contacts_table')
        table.setColumnCount(5)
        table.setRowCount(4)
        table.setHorizontalHeaderLabels(['Designation', 'Contact', 'Job Role', 'Email', 'Phone'])
        table.verticalHeader().setVisible(False)
        table.verticalHeader().setDefaultSectionSize(30)
        form.resize(1180, 740)
        form.show()
        app.processEvents()
        scroll = form.findChild(QScrollArea, 'jobScroll')
        self.assertEqual(scroll.horizontalScrollBar().maximum(), 0)
        self.assertEqual(scroll.verticalScrollBar().maximum(), 0)
        self.assertLessEqual(form.width(), 1180)
        self.assertLessEqual(form.height(), 740)
        from PySide6.QtWidgets import QLineEdit
        for date_name, text_name in (('date_due', 'job_subtype'), ('date_recorded', 'recorded_by')):
            date = form.findChild(QDateTimeEdit, date_name)
            text = form.findChild(QLineEdit, text_name)
            self.assertEqual(date.height(), text.height())
            editor = date.findChild(QLineEdit)
            self.assertGreaterEqual(editor.height(), editor.fontMetrics().height())
        for name in ('jobGroup', 'locationGroup', 'yellowSheetGroup', 'contactsGroup'):
            group = scroll.widget().findChild(type(form), name)
            self.assertIsNotNone(group)
            self.assertTrue(group.isVisible())
        for name in ('job_number', 'folder_type', 'job_type', 'job_subtype'):
            editor = form.findChild(QLineEdit, name)
            label = form.findChild(QLabel, 'label_' + name)
            self.assertTrue(editor.property('requiredMissing'))
            self.assertFalse(label.property('requiredMissing'))
            editor.setText('Completed')
            self.assertFalse(editor.property('requiredMissing'))
            editor.setText('   ')
            self.assertTrue(editor.property('requiredMissing'))
        folder_label = form.findChild(QLabel, 'label_folder_contact_id')
        controller.folder_contacts_loaded = True
        controller.refresh_required_highlights()
        self.assertTrue(controller.folder_contact.property('requiredMissing'))
        self.assertFalse(folder_label.property('requiredMissing'))
        controller.folder_contact.addItem('Valid contact', 3)
        controller.folder_contact.setCurrentIndex(controller.folder_contact.count() - 1)
        self.assertFalse(controller.folder_contact.property('requiredMissing'))
        controller.folder_contact.setCurrentIndex(-1)
        self.assertTrue(controller.folder_contact.property('requiredMissing'))


if __name__ == '__main__':
    unittest.main()

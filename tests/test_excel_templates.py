import hashlib
import os
import sys
import tempfile
import unittest
from io import BytesIO
from unittest.mock import patch
from zipfile import ZipFile

from openpyxl import load_workbook

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sgis_plugin.exporters import sgis_excel_templates


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class FolderFaceTemplateTests(unittest.TestCase):
    def test_folder_face_matches_original_workbook_output(self):
        original = load_workbook(os.path.join(ROOT, 'sgis_plugin', 'resources', 'GIS_templates.xlsx'))
        for name in original.sheetnames:
            if name != 'face':
                original.remove(original[name])
        original.active = 0
        template, face = sgis_excel_templates.load_output_template('folder_face.xlsx', 'face')
        values = {
            'A1': 'Example client', 'B1': 'Owner', 'A2': 'Client name',
            'A3': 'c/o: Contact', 'A6': '123 Main Street', 'A7': 'TOWN',
            'A10': 'Map 1, Lot 2', 'A12': 'Survey', 'A15': '26-001',
            'A20': '2026-12-12',
        }
        for cell, value in values.items():
            original['face'][cell] = value
            face[cell] = value

        expected, actual = BytesIO(), BytesIO()
        original.save(expected)
        template.save(actual)
        with ZipFile(expected) as expected_zip, ZipFile(actual) as actual_zip:
            self.assertEqual(set(expected_zip.namelist()), set(actual_zip.namelist()))
            for name in expected_zip.namelist():
                if name == 'docProps/core.xml':
                    continue
                self.assertEqual(expected_zip.read(name), actual_zip.read(name), name)

    def test_saving_output_does_not_change_template(self):
        template_path = os.path.join(ROOT, 'sgis_plugin', 'resources', 'templates', 'folder_face.xlsx')
        with open(template_path, 'rb') as source:
            before = hashlib.sha256(source.read()).digest()
        workbook, sheet = sgis_excel_templates.load_output_template('folder_face.xlsx', 'face')
        sheet['A1'] = 'Example client'
        with tempfile.TemporaryDirectory() as directory:
            output = os.path.join(directory, 'face.xlsx')
            sgis_excel_templates.save_output_workbook(workbook, output)
            self.assertEqual(load_workbook(output)['face']['A1'].value, 'Example client')
        with open(template_path, 'rb') as source:
            self.assertEqual(before, hashlib.sha256(source.read()).digest())

    def test_missing_and_invalid_templates_are_reported(self):
        with self.assertRaisesRegex(sgis_excel_templates.ExcelTemplateError, 'Cannot open Excel template'):
            sgis_excel_templates.load_output_template('missing.xlsx', 'face')
        with self.assertRaisesRegex(sgis_excel_templates.ExcelTemplateError, 'missing the missing worksheet'):
            sgis_excel_templates.load_output_template('folder_face.xlsx', 'missing')
        with tempfile.TemporaryDirectory() as directory:
            os.mkdir(os.path.join(directory, 'templates'))
            with open(os.path.join(directory, 'templates', 'broken.xlsx'), 'wb') as output:
                output.write(b'not an Excel workbook')
            with patch('sgis_plugin.resource_paths.TEMPLATES_ROOT', os.path.join(directory, 'templates')):
                with self.assertRaisesRegex(sgis_excel_templates.ExcelTemplateError, 'Cannot open Excel template'):
                    sgis_excel_templates.load_output_template('broken.xlsx', 'face')

    def test_save_failure_is_reported(self):
        workbook, _ = sgis_excel_templates.load_output_template('folder_face.xlsx', 'face')
        with tempfile.TemporaryDirectory() as directory:
            output = os.path.join(directory, 'missing', 'face.xlsx')
            with self.assertRaisesRegex(sgis_excel_templates.ExcelTemplateError, 'Cannot save Excel output'):
                sgis_excel_templates.save_output_workbook(workbook, output)


if __name__ == '__main__':
    unittest.main()

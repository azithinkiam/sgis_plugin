from pathlib import Path
import unittest
from unittest.mock import Mock
import xml.etree.ElementTree as ET

from test_job_status_form import load_form


class JobOutputRequirementsTests(unittest.TestCase):
    def test_optional_output_values_do_not_block_validation(self):
        import ast
        from types import SimpleNamespace
        from test_job_status_form import Fields, Field
        path = Path(__file__).resolve().parents[1] / 'sgis_plugin' / 'exporters' / 'sgis_outputs.py'
        tree = ast.parse(path.read_text(encoding='utf-8-sig'))
        function = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == 'folder_face_contacts')
        contact = {'contact_id': 3, 'contact_name': 'Client'}
        contacts = Mock()
        contacts.getFeatures.return_value = [contact]
        contacts.fields.return_value.field.return_value.convertCompatible.return_value = 3
        links = Mock()
        links.getFeatures.return_value = [{'contact_id': 3, 'is_client': True}]
        namespace = {
            'QgsVariantUtils': SimpleNamespace(isNull=lambda value: value is None),
            'FolderFaceNeedsEditing': RuntimeError,
            '_folder_face_layer': lambda name, fields: contacts if name == 'contacts' else links,
            'QgsExpression': SimpleNamespace(quotedValue=str), 'QgsFeatureRequest': Mock(),
        }
        exec(compile(ast.Module(body=[function], type_ignores=[]), str(path), 'exec'), namespace)

        class Job(dict):
            def fields(self):
                return Fields(Field(name) for name in self)

        job = Job(job_id=1, job_number='J1', folder_contact_id=3, folder_type='Job',
                  job_type='Survey', job_subtype='Boundary', date_due=None, locus_addr=None,
                  town=None, map_bk_lot=None, rev_no=None)
        self.assertEqual(namespace['folder_face_contacts'](job)[:2], (contact, contact))
        job['date_due'] = '1900-01-01'
        namespace['folder_face_contacts'](job)
        job['folder_type'] = None
        with self.assertRaisesRegex(RuntimeError, 'folder_type'):
            namespace['folder_face_contacts'](job)

    def test_legacy_revision_expression_and_not_null_are_removed(self):
        module = load_form()
        layer = Mock()
        layer.fields.return_value.lookupField.return_value = 21
        layer.fields.return_value.field.return_value.constraints.return_value.constraintExpression.return_value = (
            'CASE WHEN "rev_no" IS NULL THEN \'\' ELSE "rev_no"\r\nEND')
        module.make_revision_optional(layer)
        layer.removeFieldConstraint.assert_called_once_with(
            21, module.QgsFieldConstraints.Constraint.ConstraintNotNull)
        layer.setConstraintExpression.assert_called_once_with(21, '')

    def test_unrelated_revision_format_validation_is_preserved(self):
        module = load_form()
        layer = Mock()
        layer.fields.return_value.lookupField.return_value = 21
        layer.fields.return_value.field.return_value.constraints.return_value.constraintExpression.return_value = (
            '"rev_no" IS NULL OR length("rev_no") < 10')
        module.make_revision_optional(layer)
        layer.setConstraintExpression.assert_not_called()

    def test_output_required_labels_are_yellow_and_revision_is_optional(self):
        root = ET.parse(Path(__file__).resolve().parents[1] / 'sgis_plugin' / 'gui' / 'forms' / 'jobs_custom.ui').getroot()
        style = root.find("widget/property[@name='styleSheet']/string").text
        self.assertIn('QLineEdit[requiredMissing="true"]', style)
        self.assertIn('QComboBox[requiredMissing="true"]', style)
        self.assertNotIn('QLabel[requiredMissing="true"]', style)
        for name in ('rev_no', 'date_due', 'locus_addr', 'town', 'map_bk_lot'):
            self.assertNotIn('QLabel#label_' + name, style)
        self.assertIn('QPushButton#primary_contact[requiredMissing="true"]', style)
        self.assertIn('background: #1f6feb', style)
        self.assertIsNone(root.find(".//widget[@name='output_required_hint']"))


if __name__ == '__main__':
    unittest.main()

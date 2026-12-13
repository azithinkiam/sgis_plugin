import os
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sgis_plugin.core.sgis_job_folders import create_job_folders


class JobFolderTests(unittest.TestCase):
    def test_creates_expected_folders_in_selected_root(self):
        with tempfile.TemporaryDirectory() as root:
            path = create_job_folders(root, '26-001')
            self.assertEqual(path, os.path.join(root, '2026', '26-001'))
            for name in ('Job_Info', 'dwg', 'From_Others', 'GIS', 'prints',
                         'survey', os.path.join('survey', '360Pano'), 'research'):
                self.assertTrue(os.path.isdir(os.path.join(path, name)), name)
            self.assertTrue(os.path.isfile(os.path.join(path, 'survey', '360Pano', 'coords.cmd')))

    def test_existing_files_are_preserved_and_missing_folders_created(self):
        with tempfile.TemporaryDirectory() as root:
            path = os.path.join(root, '2026', '26-001')
            pano = os.path.join(path, 'survey', '360Pano')
            os.makedirs(pano)
            coords = os.path.join(pano, 'coords.cmd')
            with open(coords, 'w') as stream:
                stream.write('custom')
            create_job_folders(root, '26-001')
            create_job_folders(root, '26-001')
            with open(coords) as stream:
                self.assertEqual(stream.read(), 'custom')
            self.assertTrue(os.path.isdir(os.path.join(path, 'GIS')))

    def test_missing_root_does_not_create_directory(self):
        with tempfile.TemporaryDirectory() as root:
            missing = os.path.join(root, 'unavailable')
            with self.assertRaisesRegex(ValueError, 'unavailable'):
                create_job_folders(missing, '26-001')
            self.assertFalse(os.path.exists(missing))

    def test_invalid_job_numbers_cannot_escape_root(self):
        with tempfile.TemporaryDirectory() as root:
            for value in (None, '', '.', '..', '../other', '..\\other', 'C:other'):
                with self.subTest(value=value):
                    with self.assertRaises(ValueError):
                        create_job_folders(root, value)
            self.assertEqual(os.listdir(root), [])

    def test_directory_errors_are_not_hidden(self):
        with tempfile.TemporaryDirectory() as root:
            with patch('sgis_plugin.core.sgis_job_folders.os.makedirs', side_effect=PermissionError('denied')):
                with self.assertRaisesRegex(PermissionError, 'denied'):
                    create_job_folders(root, '26-001')


if __name__ == '__main__':
    unittest.main()

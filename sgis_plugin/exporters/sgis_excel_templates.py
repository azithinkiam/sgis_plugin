"""Loading and saving plugin Excel output templates."""

import os
from zipfile import BadZipFile

from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException


class ExcelTemplateError(Exception):
    """An Excel template or output could not be used."""


def load_output_template(filename, sheet_name):
    from ..resource_paths import TEMPLATES_ROOT

    path = os.path.join(TEMPLATES_ROOT, filename)
    try:
        workbook = load_workbook(path)
    except (OSError, BadZipFile, InvalidFileException) as error:
        raise ExcelTemplateError('Cannot open Excel template {}: {}'.format(path, error)) from error

    if sheet_name not in workbook.sheetnames:
        workbook.close()
        raise ExcelTemplateError('Excel template {} is missing the {} worksheet.'.format(path, sheet_name))

    for name in workbook.sheetnames:
        if name != sheet_name:
            workbook.remove(workbook[name])
    workbook.active = 0
    return workbook, workbook[sheet_name]


def save_output_workbook(workbook, path):
    try:
        workbook.save(path)
    except OSError as error:
        raise ExcelTemplateError('Cannot save Excel output {}: {}'.format(path, error)) from error

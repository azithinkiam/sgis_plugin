"""Read-only checks of the current project and local plugin dependencies."""

import os
import shutil
import winreg
from zipfile import BadZipFile

from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException
from qgis.PyQt.QtCore import QSettings, Qt
from qgis.PyQt.QtWidgets import (
    QApplication, QDialog, QDialogButtonBox, QHeaderView, QLabel,
    QTableWidget, QTableWidgetItem, QVBoxLayout,
)
from qgis.core import Qgis, QgsDataSourceUri, QgsMessageLog, QgsProject, QgsProviderConnectionException, QgsProviderRegistry, QgsVectorLayer

from ..core import sgis_config
from ..core.sgis_database import database_log_description, project_database_layer
from ..gui.form_initializers.sgis_contact_form import CONTACT_FIELDS
from ..gui.form_initializers.sgis_job_form import JOB_FIELDS
from ..gui.form_initializers.sgis_supplemental_form import FORM_FIELDS
from ..gui.sgis_job_folder_ui import JOBS_ROOT_SETTING


from ..resource_paths import PACKAGE_ROOT, GUI_ROOT, INITIALIZERS_ROOT, FORMS_ROOT, QML_ROOT, RESOURCES_ROOT, TEMPLATES_ROOT

ROOT = PACKAGE_ROOT
LAYER_FIELDS = {
    'jobs': JOB_FIELDS,
    'contacts': CONTACT_FIELDS,
    'job_contacts': ('job_id', 'contact_id', 'is_client', 'contact_role'),
    'job_lines': ('job_id', 'line_id'),
    'supplementals': tuple(name for name, _, _ in FORM_FIELDS),
    'supplemental_parcels': ('supplemental_id', 'parcel_id'),
    'supplemental_lines': ('supplemental_id', 'line_id'),
    'parcels': ('gid',),
    'abutters': ('gid', 'job_id', 'parcel_id', 'referrer', 'referrerj'),
}


def collect_health_checks(active_layer=None):
    results = []

    def add(status, check, details):
        results.append((status, check, details))

    project = QgsProject.instance()
    for name, required in LAYER_FIELDS.items():
        layers = project.mapLayersByName(name)
        if len(layers) != 1:
            add('ERROR', name, 'Expected exactly one layer; found {}. Load or rename layers.'.format(len(layers)))
            continue
        layer = layers[0]
        if not isinstance(layer, QgsVectorLayer) or not layer.isValid():
            add('ERROR', name, 'Invalid or non-vector layer. Check its data source and connection.')
            continue
        missing = [field for field in required if layer.fields().lookupField(field) < 0]
        add('ERROR' if missing else 'OK', name + ' fields',
            'Missing: {}. Review migrations and reload fields.'.format(', '.join(missing))
            if missing else 'Layer is valid; expected fields are present.')
        if layer.subsetString():
            add('WARNING', name + ' filter', 'A subset filter is active; some workflows require it cleared.')
        if layer.isEditable():
            add('WARNING', name + ' edits', 'Edit mode is active. Save or discard edits before form configuration or outputs.')
        form_spec = {
            'jobs': ('jobs_custom.ui', 'sgis_job_form.py', 'form_open'),
            'contacts': ('contacts_custom.ui', None, ''),
            'supplementals': ('supplemental_custom.ui', 'sgis_supplemental_form.py', 'formOpen'),
        }.get(name)
        if form_spec:
            ui, initializer, function = form_spec
            config = layer.editFormConfig()
            expected_ui = os.path.join(FORMS_ROOT, ui)
            configured_ui = project.pathResolver().readPath(config.uiForm())
            differences = []
            if os.path.normcase(os.path.abspath(configured_ui)) != os.path.normcase(expected_ui):
                differences.append('UI path: {!r}; expected {!r}'.format(configured_ui, expected_ui))
            if config.layout() != Qgis.AttributeFormLayout.UiFile:
                differences.append('Layout: {}; expected UiFile'.format(config.layout()))
            if config.initFunction() != function:
                differences.append('Initializer function: {!r}; expected {!r}'.format(config.initFunction(), function))
            if initializer:
                configured_init = project.pathResolver().readPath(config.initFilePath())
                expected_init = os.path.join(INITIALIZERS_ROOT, initializer)
                if os.path.normcase(os.path.abspath(configured_init)) != os.path.normcase(expected_init):
                    differences.append('Initializer file: {!r}; expected {!r}'.format(configured_init, expected_init))
                if config.initCodeSource() != Qgis.AttributeFormPythonInitCodeSource.File:
                    differences.append('Initializer source must be File.')
            elif config.initCodeSource() != Qgis.AttributeFormPythonInitCodeSource.NoSource:
                differences.append('Initializer source must be NoSource.')
            module, configure = {
                'jobs': ('sgis_job_form', 'configure_job_form'),
                'contacts': ('sgis_contact_form', 'configure_contact_form'),
                'supplementals': ('sgis_supplemental_form', 'configure_supplemental_form'),
            }[name]
            if differences:
                differences.append('After saving/discarding edits, run in the QGIS Python Console: '
                                   'from sgis_plugin.gui.form_initializers.{} import {}; '
                                   '{}(QgsProject.instance().mapLayersByName({!r})[0]); '
                                   'then save the project.'.format(module, configure, configure, name))
            add('WARNING' if differences else 'OK', name + ' form',
                '\n'.join(differences) if differences else 'Current custom form is configured.')

    paths = (
        ('Jobs root', QSettings().value(JOBS_ROOT_SETTING, '', type=str)),
        ('Reports folder', sgis_config.reportsPath),
        ('Estimates folder', sgis_config.estimatesPath),
    )
    for name, path in paths:
        available = bool(path) and os.path.isdir(path)
        add('OK' if available else 'WARNING', name,
            path if available else 'Folder is unset or unavailable. Review plugin settings.')

    for relative in (
        os.path.join(FORMS_ROOT, 'jobs_custom.ui'),
        os.path.join(FORMS_ROOT, 'contacts_custom.ui'),
        os.path.join(FORMS_ROOT, 'supplemental_custom.ui'),
        os.path.join(INITIALIZERS_ROOT, 'sgis_job_form.py'),
        os.path.join(INITIALIZERS_ROOT, 'sgis_contact_form.py'),
        os.path.join(INITIALIZERS_ROOT, 'sgis_supplemental_form.py'),
        os.path.join(QML_ROOT, 'jobs_print.qml'),
        os.path.join(QML_ROOT, 'jobs_siteMap.qml'),
        os.path.join(QML_ROOT, 'abutters_print.qml'),
    ):
        exists = os.path.isfile(relative)
        add('OK' if exists else 'ERROR', relative, 'Present.' if exists else 'Missing plugin resource; restore it from the plugin package.')

    templates = (
        (os.path.join(RESOURCES_ROOT, 'GIS_templates.xlsx'), ('yellow', 'contacts', 'maptable')),
        (os.path.join(TEMPLATES_ROOT, 'folder_face.xlsx'), ('face',)),
        (os.path.join(TEMPLATES_ROOT, 'folder_label.xlsx'), ('label',)),
        (os.path.join(sgis_config.reportsPath, 'GIS_Estimates_TEMPLATE.xlsx'), ()),
    )
    for path, sheets in templates:
        try:
            workbook = load_workbook(path, read_only=True)
            try:
                missing = [sheet for sheet in sheets if sheet not in workbook.sheetnames]
            finally:
                workbook.close()
            add('ERROR' if missing else 'OK', os.path.basename(path),
                'Missing worksheets: {}'.format(', '.join(missing)) if missing else 'Workbook is readable.')
        except (OSError, BadZipFile, InvalidFileException, ValueError, KeyError) as error:
            add('ERROR', os.path.basename(path), 'Cannot read workbook ({}). Check the template file and access.'.format(type(error).__name__))

    add('OK' if shutil.which('ogr2ogr') else 'WARNING', 'CAD: ogr2ogr',
        'Available on PATH.' if shutil.which('ogr2ogr') else 'Not on PATH; CAD conversion requires the QGIS/GDAL executable environment.')
    try:
        with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, 'Excel.Application\\CLSID'):
            pass
        add('OK', 'Excel registration', 'Excel COM registration found. Excel was not launched; PDF export was not tested.')
    except FileNotFoundError:
        add('WARNING', 'Excel registration', 'Excel COM registration not found. Desktop Excel is required for spreadsheet PDF outputs.')
    except OSError:
        add('WARNING', 'Excel registration', 'Cannot inspect Excel COM registration. Check Windows registry access.')

    try:
        layer = project_database_layer(active_layer)
        provider = QgsProviderRegistry.instance().providerMetadata('postgres')
        if provider is None:
            raise RuntimeError('The PostgreSQL provider is unavailable.')
        uri = QgsDataSourceUri(layer.dataProvider().dataSourceUri())
        connection = provider.createConnection(uri.connectionInfo(False), {})
        if connection is None:
            raise RuntimeError('Could not open the QGIS layer connection.')
        reachable = connection.executeSql('SELECT 1') == [[1]]
        add('OK' if reachable else 'ERROR', 'QGIS database',
            database_log_description(layer) + '. SELECT 1 succeeded; table permissions are not verified.'
            if reachable else 'Unexpected database probe result.')
    except (RuntimeError, QgsProviderConnectionException):
        add('ERROR', 'QGIS database',
            'No usable QGIS PostgreSQL connection or SELECT 1 failed. Activate a valid PostgreSQL layer '
            'and check its QGIS authentication/network access. Connection errors are omitted.')
    return results


class HealthCheckDialog(QDialog):
    def __init__(self, iface):
        super().__init__(iface.mainWindow())
        self.iface = iface
        self.setWindowTitle('sGIS Health Check')
        self.resize(960, 620)
        layout = QVBoxLayout(self)
        self.summary = QLabel('Read-only checks; no repairs, writes or external tools are run.', self)
        self.summary.setWordWrap(True)
        layout.addWidget(self.summary)
        self.table = QTableWidget(0, 3, self)
        self.table.setHorizontalHeaderLabels(('Status', 'Check', 'Details / Action'))
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.table)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, self)
        self.rerun = buttons.addButton('Run Checks', QDialogButtonBox.ButtonRole.ActionRole)
        self.rerun.clicked.connect(self.run_checks)
        copy = buttons.addButton('Copy Report', QDialogButtonBox.ButtonRole.ActionRole)
        copy.clicked.connect(self.copy_report)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.results = []

    def run_checks(self):
        self.rerun.setEnabled(False)
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            self.results = collect_health_checks(self.iface.activeLayer())
            self.table.setRowCount(len(self.results))
            for row, result in enumerate(self.results):
                for column, value in enumerate(result):
                    self.table.setItem(row, column, QTableWidgetItem(value))
            self.table.resizeRowsToContents()
            errors = sum(status == 'ERROR' for status, _, _ in self.results)
            warnings = sum(status == 'WARNING' for status, _, _ in self.results)
            self.summary.setText('{} error(s), {} warning(s). Read-only checks; no repairs made. '
                                 'Folder write access, record integrity and Potree are not checked.'.format(errors, warnings))
            QgsMessageLog.logMessage('Health check: {} error(s), {} warning(s).'.format(errors, warnings),
                                     'sGIS', level=Qgis.Warning if errors or warnings else Qgis.Info)
        finally:
            QApplication.restoreOverrideCursor()
            self.rerun.setEnabled(True)

    def copy_report(self):
        report = '\n'.join(' | '.join(result) for result in self.results)
        QApplication.clipboard().setText('sGIS Health Check\n' + self.summary.text() + '\n\n' + report)

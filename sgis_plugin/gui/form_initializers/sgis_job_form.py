import os
from decimal import Decimal, InvalidOperation

from qgis.PyQt import sip
from qgis.PyQt.QtCore import QPropertyAnimation, QSignalBlocker, Qt, QTimer
from qgis.PyQt.QtGui import QBrush, QColor
from qgis.PyQt.QtWidgets import (
    QComboBox, QDialog, QDialogButtonBox, QFormLayout, QGraphicsOpacityEffect, QGroupBox, QHeaderView,
    QLabel, QLineEdit, QMessageBox, QPushButton, QTableWidget, QTableWidgetItem, QTabWidget,
)
from qgis.core import (
    Qgis, QgsDataSourceUri, QgsEditorWidgetSetup, QgsExpression, QgsFeatureRequest, QgsFieldConstraints, QgsMessageLog,
    QgsProject, QgsProviderRegistry, QgsVariantUtils, QgsVectorLayer, QgsVectorLayerUtils,
)
from qgis.gui import QgsAttributeForm, QgsDateTimeEdit
from qgis.utils import iface

from sgis_plugin.gui.form_initializers.sgis_contact_form import CONTACT_DETAIL_FIELDS


JOB_FIELDS = (
    'job_id', 'job_number', 'status', 'notes', 'locus_addr', 'state_id', 'map_bk_lot',
    'town', 'county', 'state', 'zip', 'area', 'perimeter', 'object_type', 'lat_lon',
    'folder_contact_id', 'folder_type', 'job_type', 'job_subtype', 'date_due',
    'rev_no', 'lowtide', 'lowtide_hrs', 'zdistrict', 'date_recorded', 'recorded_by',
    'planbook_page', 'job_desc',
)


def make_revision_optional(layer):
    index = layer.fields().lookupField('rev_no')
    if index < 0:
        return
    layer.removeFieldConstraint(index, QgsFieldConstraints.Constraint.ConstraintNotNull)
    expression = layer.fields().field(index).constraints().constraintExpression()
    if ' '.join(expression.split()).lower() == 'case when "rev_no" is null then \'\' else "rev_no" end':
        layer.setConstraintExpression(index, '')


def configure_job_form(layer):
    if layer.isEditable():
        raise RuntimeError('Save or discard jobs layer edits before configuring the job form.')
    missing = [name for name in JOB_FIELDS if layer.fields().lookupField(name) < 0]
    if missing:
        raise RuntimeError('The jobs layer is missing fields: {}.'.format(', '.join(missing)))
    from ...resource_paths import FORMS_ROOT

    ui_path = os.path.join(FORMS_ROOT, 'jobs_custom.ui')
    if not os.path.isfile(ui_path):
        raise RuntimeError('Job form not found: {}'.format(ui_path))
    config = layer.editFormConfig()
    config.setUiForm(ui_path)
    config.setLayout(Qgis.AttributeFormLayout.UiFile)
    config.setInitCodeSource(Qgis.AttributeFormPythonInitCodeSource.File)
    config.setInitFilePath(os.path.abspath(__file__))
    config.setInitFunction('form_open')
    config.setReadOnly(layer.fields().lookupField('job_id'), True)
    JobFormController.get_layer('contacts', ('contact_id', 'contact_name'))
    for name in JOB_FIELDS:
        if name not in ('job_id', 'date_due', 'date_recorded', 'lowtide'):
            layer.setEditorWidgetSetup(layer.fields().lookupField(name),
                                       QgsEditorWidgetSetup('TextEdit', {'IsMultiline': name in ('notes', 'job_desc')}))
    layer.setFieldAlias(layer.fields().lookupField('folder_contact_id'), 'Folder Name')
    for name in ('date_due', 'date_recorded'):
        layer.setEditorWidgetSetup(layer.fields().lookupField(name), QgsEditorWidgetSetup(
            'DateTime', {'display_format': 'MM/dd/yyyy', 'calendar_popup': True, 'allow_null': True}))
    lowtide_index = layer.fields().lookupField('lowtide')
    is_boolean = layer.fields().field(lowtide_index).typeName().lower() in ('bool', 'boolean')
    layer.setEditorWidgetSetup(lowtide_index, QgsEditorWidgetSetup(
        'CheckBox', {'AllowNullState': True, 'CheckedState': True if is_boolean else 't',
                     'UncheckedState': False if is_boolean else 'f'}))
    make_revision_optional(layer)
    layer.setEditFormConfig(config)


def form_open(dialog, layer, feature):
    make_revision_optional(layer)
    form = dialog
    while form is not None and not isinstance(form, QgsAttributeForm):
        form = form.parentWidget()
    if form is None:
        form = dialog.findChild(QgsAttributeForm)
    if form is None:
        raise RuntimeError('Cannot find the QGIS attribute form containing the custom job form.')
    parent = form.parentWidget()
    while parent is not None:
        # QGIS disables custom UIs here but still invokes the layer initializer.
        if parent.inherits('QgsFixAttributeDialog'):
            QgsMessageLog.logMessage(
                'Job paste attribute correction: using QGIS controls; custom job validation runs on the final job form.',
                'sGIS', level=Qgis.Info)
            return
        parent = parent.parentWidget()
    controller = JobFormController(form, layer, feature)
    form._sgis_job_form_controller = controller
    QTimer.singleShot(0, lambda f=form, c=controller: c.install_validation(f))


class JobFormController:
    def __init__(self, dialog, layer, feature):
        self.dialog = dialog
        self.layer = layer
        self.form = dialog
        self.initial_feature = feature
        notice = dialog.findChild(QLabel, 'output_required_hint')
        if notice is not None:
            self.notice_effect = QGraphicsOpacityEffect(notice)
            self.notice_effect.setOpacity(1.0)
            notice.setGraphicsEffect(self.notice_effect)
            self.notice_animation = QPropertyAnimation(self.notice_effect, b'opacity', notice)
            self.notice_animation.setDuration(400)
            self.notice_animation.setStartValue(1.0)
            self.notice_animation.setEndValue(0.0)
            self.notice_animation.finished.connect(notice.hide)
            self.notice_timer = QTimer(notice)
            self.notice_timer.setSingleShot(True)
            self.notice_timer.timeout.connect(self.notice_animation.start)
            self.notice_timer.start(10000)
        self.folder_contact = dialog.findChild(QComboBox, 'folder_name_contact')
        if self.folder_contact is None:
            raise RuntimeError('The loaded jobs UI is missing its Folder Name selector. Configure forms\\jobs_custom.ui and reopen the form.')
        self.folder_contact.currentIndexChanged.connect(self.folder_contact_changed)
        self.job_id = None
        if feature and feature.isValid() and feature.fields().lookupField('job_id') >= 0:
            value = feature['job_id']
            if not QgsVariantUtils.isNull(value):
                self.job_id = value
        self.status_selector = dialog.findChild(QComboBox, 'job_status_selector')
        self.status_hint = dialog.findChild(QLabel, 'job_status_hint')
        if self.status_selector is None or self.status_hint is None:
            raise RuntimeError('The job form is missing its linked status selector or hint.')
        self.status_selector.activated.connect(self.status_changed)
        self.table = dialog.findChild(QTableWidget, 'job_contacts_table')
        self.summary = dialog.findChild(QLabel, 'contact_summary')
        self.buttons = {name: dialog.findChild(QPushButton, name) for name in
                        ('link_contact', 'create_contact', 'primary_contact', 'contact_role_button', 'unlink_contact',
                         'manage_contacts', 'refresh_contacts')}
        if self.table is None or self.summary is None or any(button is None for button in self.buttons.values()):
            raise RuntimeError('The job form is missing its contacts table or controls.')
        self.pages = dialog.findChild(QTabWidget, 'pages')
        self.abutters_table = dialog.findChild(QTableWidget, 'job_abutters_table')
        self.abutters_summary = dialog.findChild(QLabel, 'abutters_summary')
        self.abutters_refresh = dialog.findChild(QPushButton, 'refresh_abutters')
        if any(widget is None for widget in (self.pages, self.abutters_table, self.abutters_summary, self.abutters_refresh)):
            raise RuntimeError('The job form is missing its Abutters tab or controls.')
        self.abutters_summary.setTextFormat(Qt.TextFormat.PlainText)
        self.abutters_table.setColumnCount(6)
        self.abutters_table.setHorizontalHeaderLabels([
            'Map/Block/Lot', 'Owner', 'Addressee', 'Locus Address', 'Mailing Address', 'Book / Page'])
        self.abutters_table.verticalHeader().setVisible(False)
        self.abutters_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        for column in range(6):
            self.abutters_table.setColumnWidth(column, 180 if column in (1, 2, 3, 4) else 110)
        self.pages.currentChanged.connect(self.abutters_tab_changed)
        self.abutters_refresh.clicked.connect(self.refresh_abutters)
        self.summary.setTextFormat(Qt.TextFormat.PlainText)
        self.summary.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(['Designation', 'Contact', 'Job Role', 'Email', 'Phone'])
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(30)
        header = self.table.horizontalHeader()
        for column in (0, 2, 4):
            header.setSectionResizeMode(column, QHeaderView.ResizeMode.ResizeToContents)
        for column in (1, 3):
            header.setSectionResizeMode(column, QHeaderView.ResizeMode.Stretch)
        self.buttons['link_contact'].clicked.connect(self.link_contact)
        self.buttons['create_contact'].clicked.connect(self.create_contact)
        self.buttons['primary_contact'].clicked.connect(self.set_primary)
        self.buttons['contact_role_button'].clicked.connect(self.edit_role)
        self.buttons['unlink_contact'].clicked.connect(self.unlink_contact)
        self.buttons['manage_contacts'].clicked.connect(self.manage_contacts)
        self.buttons['refresh_contacts'].clicked.connect(self.refresh)
        self.buttons['refresh_contacts'].clicked.connect(self.refresh_status)
        for field, label in (('locus_addr', 'Locus Address'), ('map_bk_lot', 'Map/Block/Lot')):
            display = dialog.findChild(QLineEdit, field + '_location')
            if display is not None:
                editor = dialog.findChild(QLineEdit, field)
                if editor is None:
                    raise RuntimeError('The job form is missing its bound {} editor.'.format(label))
                editor.textChanged.connect(display.setText)
                display.setText(editor.text())
        for name in ('area', 'perimeter'):
            widget = dialog.findChild(QLineEdit, name)
            if widget is not None:
                self.format_measurement(widget)
        for name in ('date_due', 'date_recorded'):
            date_widget = dialog.findChild(QgsDateTimeEdit, name)
            if date_widget is not None:
                date_widget.setDisplayFormat('MM/dd/yyyy')
                date_widget.setCalendarPopup(True)
        self.folder_contact.setEnabled(False)
        self.status_selector.setEnabled(False)
        for button in self.buttons.values():
            button.setEnabled(False)

    def abutters_tab_changed(self, index):
        if self.pages.widget(index).objectName() == 'abuttersPage':
            self.refresh_abutters()

    def refresh_abutters(self):
        if any(sip.isdeleted(widget) for widget in (self.form, self.abutters_table, self.abutters_summary)):
            return
        self.abutters_table.setRowCount(0)
        try:
            current = self.form.currentFormFeature()
            if not current.isValid() or current.id() < 0 or current.fields().lookupField('job_id') < 0:
                raise RuntimeError('Save the job before viewing its abutters.')
            job_id = current['job_id']
            if QgsVariantUtils.isNull(job_id):
                raise RuntimeError('The displayed job has no job_id.')
            fields = ('map_bk_lot', 'owner1', 'addressee', 'locusaddress', 'mailingaddress', 'bookpage',
                      'own_street1', 'own_street2', 'own_city', 'own_state', 'own_zip')
            layer = self.get_layer('abutters', ('job_id',) + fields)
            if self.layer.providerType() == 'postgres':
                job_uri = QgsDataSourceUri(self.layer.dataProvider().dataSourceUri())
                abutters_uri = QgsDataSourceUri(layer.dataProvider().dataSourceUri())
                database = lambda uri: (uri.host(), uri.port(), uri.database(), uri.service(), uri.schema())
                if layer.providerType() != 'postgres' or database(job_uri) != database(abutters_uri) or abutters_uri.table() != 'abutters':
                    raise RuntimeError('Abutters must come from the same PostgreSQL schema and database as jobs.')
            request = QgsFeatureRequest().setFilterExpression('"job_id" = {}'.format(QgsExpression.quotedValue(job_id)))
            request.setFlags(Qgis.FeatureRequestFlag.NoGeometry)
            request.setSubsetOfAttributes(list(fields), layer.fields())
            rows = sorted(layer.getFeatures(request), key=lambda row: (
                self.text(row['owner1']).casefold(), self.text(row['map_bk_lot'])))
            self.abutters_table.setRowCount(len(rows))
            for index, row in enumerate(rows):
                mailing = self.text(row['mailingaddress']).strip()
                if not mailing:
                    mailing = ', '.join(self.text(row[name]).strip() for name in
                                        ('own_street1', 'own_street2', 'own_city', 'own_state', 'own_zip')
                                        if self.text(row[name]).strip())
                values = [self.text(row[name]) for name in fields[:6]]
                values[4] = mailing
                for column, value in enumerate(values):
                    item = QTableWidgetItem(value)
                    item.setToolTip(value)
                    self.abutters_table.setItem(index, column, item)
            self.abutters_summary.setText('{} abutter(s) for job {}. Read-only owner information from the abutters layer.'.format(len(rows), job_id))
        except RuntimeError as error:
            self.abutters_table.setRowCount(0)
            self.abutters_summary.setText(str(error))
            QgsMessageLog.logMessage('Job abutters: {}'.format(error), 'sGIS', level=Qgis.Warning)

    def _widgets_alive(self):
        widgets = [self.form, self.table, self.summary, self.folder_contact, self.status_selector, self.status_hint] + list(self.buttons.values())
        return all(widget is not None and not sip.isdeleted(widget) for widget in widgets)

    def status_layer(self):
        status = self.get_layer('job_status', ('job_id', 'highlighted_col'))
        if self.layer.providerType() != 'postgres' or status.providerType() != 'postgres':
            raise RuntimeError('Jobs and job_status must be PostgreSQL layers in the same database.')
        job_uri = QgsDataSourceUri(self.layer.dataProvider().dataSourceUri())
        status_uri = QgsDataSourceUri(status.dataProvider().dataSourceUri())
        database = lambda uri: (uri.host(), uri.port(), uri.database(), uri.service())
        if (database(job_uri) != database(status_uri) or job_uri.schema() != status_uri.schema()
                or job_uri.table() != 'jobs' or status_uri.table() != 'job_status'):
            raise RuntimeError('Jobs and job_status must come from the same PostgreSQL schema and database.')
        return status

    def status_rows(self, status):
        expression = '"job_id" = {}'.format(QgsExpression.quotedValue(self.job_id))
        request = QgsFeatureRequest().setFilterExpression(expression)
        request.setFlags(Qgis.FeatureRequestFlag.NoGeometry)
        request.setSubsetOfAttributes(['job_id', 'highlighted_col'], status.fields())
        rows = list(status.getFeatures(request))
        if len(rows) > 1:
            raise RuntimeError('Multiple job_status records exist for this job; resolve them before editing status.')
        return rows

    def validate_status_job(self):
        if self.job_id is None or self.initial_feature.id() < 0:
            raise RuntimeError('Save the job before editing its linked status.')
        current = self.form.currentFormFeature()
        if (not current.isValid() or current.id() != self.initial_feature.id()
                or current.fields().lookupField('job_id') < 0 or current['job_id'] != self.job_id):
            raise RuntimeError('The displayed job has changed. Reopen its form to view or edit its status.')

    def refresh_status(self):
        if not self._widgets_alive():
            return
        self.status_selector.setEnabled(False)
        blocker = QSignalBlocker(self.status_selector)
        self.status_selector.clear()
        try:
            self.validate_status_job()
            status = self.status_layer()
            rows = self.status_rows(status)
            columns = self.status_columns(status)
            for name in columns:
                self.status_selector.addItem(name.replace('_', ' ').upper(), name)
            value = None if not rows or QgsVariantUtils.isNull(rows[0]['highlighted_col']) else rows[0]['highlighted_col']
            if value is not None and value not in columns:
                self.status_selector.addItem('{} (NOT AN AVAILABLE COLUMN)'.format(str(value).upper()), value)
                self.status_selector.model().item(self.status_selector.findData(value)).setEnabled(False)
                self.status_hint.setText('The saved highlighted column is not available. Select a checkbox column.')
            else:
                self.status_hint.setText('Edit Job saves or discards status changes with the job. In other forms, save or discard job_status edits separately in QGIS.')
            self.status_selector.setCurrentIndex(self.status_selector.findData(value))
            self.status_selector.setEnabled(self.form.editable())
        except RuntimeError as error:
            self.status_hint.setText(str(error))
            QgsMessageLog.logMessage('Job status: {}'.format(error), 'sGIS', level=Qgis.Warning)
        finally:
            del blocker

    @staticmethod
    def status_columns(status):
        return [field.name() for field in status.fields() if field.typeName().lower() in ('bool', 'boolean')]

    def status_changed(self, index):
        if not self._widgets_alive() or not self.form.editable():
            return
        try:
            self.validate_status_job()
            status = self.status_layer()
            rows = self.status_rows(status)
            value = self.status_selector.itemData(index)
            columns = self.status_columns(status)
            if value not in columns:
                raise RuntimeError('Select an available job_status checkbox column.')
            if rows and rows[0]['highlighted_col'] == value:
                return
            if not status.isEditable() and not status.startEditing():
                raise RuntimeError('Could not start editing job_status.')
            status.beginEditCommand('Change highlighted job status')
            try:
                if rows:
                    success = status.changeAttributeValue(rows[0].id(), status.fields().lookupField('highlighted_col'), value)
                else:
                    feature = QgsVectorLayerUtils.createFeature(status)
                    feature['job_id'] = self.job_id
                    feature['highlighted_col'] = value
                    success = status.addFeature(feature)
                if not success:
                    raise RuntimeError('Could not update job_status. Check its fields and edit permissions.')
            except Exception:
                status.destroyEditCommand()
                raise
            status.endEditCommand()
        except RuntimeError as error:
            QgsMessageLog.logMessage('Job status: {}'.format(error), 'sGIS', level=Qgis.Warning)
            QMessageBox.warning(self.dialog, 'Job Status', str(error))
        finally:
            self.refresh_status()

    def install_validation(self, form):
        if form is None or sip.isdeleted(form) or not self._widgets_alive():
            return
        self.refresh()
        self.refresh_status()
        self.form.editableChanged.connect(self.refresh_status)
        buttons = form.findChild(QDialogButtonBox)
        if buttons is None:
            # Embedded relation preview forms inside Identify Results do not own a QDialogButtonBox.
            return
        try:
            buttons.accepted.disconnect()
        except TypeError:
            button = buttons.button(QDialogButtonBox.StandardButton.Ok)
            if button is not None:
                button.setEnabled(False)
            message = 'Cannot connect job form validation; the form cannot be saved safely.'
            QgsMessageLog.logMessage(message, 'sGIS', level=Qgis.Critical)
            QMessageBox.critical(self.dialog, 'Job Form', message)
            return

        def accept():
            if form.editable():
                from sgis_plugin.exporters.sgis_outputs import folder_face_details
                try:
                    folder_face_details(form.currentFormFeature())
                except RuntimeError as error:
                    self.show_error(error)
                    return
            window = form.window()
            if isinstance(window, QDialog):
                window.accept()
            else:
                form.save()

        buttons.accepted.connect(accept)

    @staticmethod
    def format_measurement(widget):
        text = widget.text().strip()
        if not text or text.upper() == 'NULL':
            return
        try:
            value = Decimal(text)
            if not value.is_finite():
                raise InvalidOperation
        except InvalidOperation:
            QgsMessageLog.logMessage('Cannot format job measurement: invalid value.', 'sGIS', level=Qgis.Warning)
            return
        blocker = QSignalBlocker(widget)
        widget.setText(format(value, '.2f'))
        del blocker

    @staticmethod
    def get_layer(name, fields):
        layers = QgsProject.instance().mapLayersByName(name)
        if len(layers) != 1 or not isinstance(layers[0], QgsVectorLayer) or not layers[0].isValid():
            raise RuntimeError('Exactly one valid {} layer is required.'.format(name))
        layer = layers[0]
        if layer.subsetString():
            raise RuntimeError('Clear the {} layer filter before using the job form.'.format(name))
        missing = [field for field in fields if layer.fields().lookupField(field) < 0]
        if missing:
            raise RuntimeError('The {} layer is missing fields: {}.'.format(name, ', '.join(missing)))
        return layer

    def layers(self):
        contacts = self.get_layer('contacts', ('contact_id', 'contact_name', 'contact_role', 'email', 'phone'))
        links = self.get_layer('job_contacts', ('job_id', 'contact_id', 'is_client', 'contact_role'))
        return contacts, links

    def job_links(self, links):
        expression = '"job_id" = {}'.format(QgsExpression.quotedValue(self.job_id))
        request = QgsFeatureRequest().setFilterExpression(expression)
        request.setFlags(Qgis.FeatureRequestFlag.NoGeometry)
        return list(links.getFeatures(request))

    @staticmethod
    def linked_contacts(contacts, rows):
        contact_ids = {row['contact_id'] for row in rows if not QgsVariantUtils.isNull(row['contact_id'])}
        if not contact_ids:
            return {}
        expression = '"contact_id" IN ({})'.format(', '.join(
            QgsExpression.quotedValue(contact_id) for contact_id in contact_ids))
        request = QgsFeatureRequest().setFilterExpression(expression)
        request.setFlags(Qgis.FeatureRequestFlag.NoGeometry)
        request.setSubsetOfAttributes(['contact_id', 'contact_name', 'contact_role', 'email', 'phone'], contacts.fields())
        return {feature['contact_id']: feature for feature in contacts.getFeatures(request)}

    def verify_link_targets(self, links, contacts, contact_id):
        if any(layer.providerType() != 'postgres' for layer in (self.layer, contacts, links)):
            raise RuntimeError('Jobs, contacts and job_contacts must be PostgreSQL layers to verify the link.')
        link_uri = QgsDataSourceUri(links.dataProvider().dataSourceUri())
        job_uri = QgsDataSourceUri(self.layer.dataProvider().dataSourceUri())
        contact_uri = QgsDataSourceUri(contacts.dataProvider().dataSourceUri())
        for uri in (job_uri, contact_uri):
            if (uri.host(), uri.port(), uri.database(), uri.service()) != (link_uri.host(), link_uri.port(), link_uri.database(), link_uri.service()):
                raise RuntimeError('The jobs, contacts and job_contacts layers do not use the same PostgreSQL database. Check their sources before linking.')
        provider = QgsProviderRegistry.instance().providerMetadata('postgres')
        if provider is None:
            raise RuntimeError('The PostgreSQL provider is unavailable; the contact link was not added.')
        try:
            connection = provider.createConnection(link_uri.connectionInfo(False), {})
            if connection is None:
                raise RuntimeError('Could not open the job_contacts database connection.')
            sql = ("SELECT src.attname, ns.nspname, ref.relname, dst.attname "
                   "FROM pg_catalog.pg_constraint c "
                   "JOIN pg_catalog.pg_class rel ON rel.oid = c.conrelid "
                   "JOIN pg_catalog.pg_namespace rns ON rns.oid = rel.relnamespace "
                   "JOIN pg_catalog.pg_class ref ON ref.oid = c.confrelid "
                   "JOIN pg_catalog.pg_namespace ns ON ns.oid = ref.relnamespace "
                   "JOIN pg_catalog.pg_attribute src ON src.attrelid = rel.oid AND src.attnum = c.conkey[1] "
                   "JOIN pg_catalog.pg_attribute dst ON dst.attrelid = ref.oid AND dst.attnum = c.confkey[1] "
                   "WHERE c.contype = 'f' AND cardinality(c.conkey) = 1 "
                   "AND rns.nspname = {} AND rel.relname = {} AND src.attname IN ('job_id', 'contact_id')".format(
                       QgsExpression.quotedString(link_uri.schema()), QgsExpression.quotedString(link_uri.table())))
            references = connection.executeSql(sql)
            for source, uri, key, value in (('job_id', job_uri, 'job_id', self.job_id),
                                            ('contact_id', contact_uri, 'contact_id', contact_id)):
                matches = [row for row in references if row[0] == source]
                if len(matches) != 1 or tuple(matches[0][1:]) != (uri.schema(), uri.table(), key):
                    raise RuntimeError('The {} layer does not match the job_contacts {} foreign key. Check layer sources and database constraints.'.format(
                        'jobs' if source == 'job_id' else 'contacts', source))
                if source == 'contact_id' and contact_id is None:
                    continue
                if QgsVariantUtils.isNull(value):
                    raise RuntimeError('The selected {} has no saved identifier.'.format(source))
                query = 'SELECT 1 FROM {}.{} WHERE {} = {} LIMIT 1'.format(
                    QgsExpression.quotedColumnRef(uri.schema()), QgsExpression.quotedColumnRef(uri.table()),
                    QgsExpression.quotedColumnRef(key), QgsExpression.quotedValue(value))
                if not connection.executeSql(query):
                    raise RuntimeError('The selected {} ({} {}) is not visible in the job_contacts database. '
                                       'Save the {} record first, then reopen the job form and retry. '
                                       'No contact link was added.'.format(
                                           'job' if source == 'job_id' else 'contact', key, value,
                                           'job' if source == 'job_id' else 'contact'))
        except Exception as error:
            raise RuntimeError('Cannot verify contact link: {}'.format(error)) from error

    @staticmethod
    def text(value):
        return '' if QgsVariantUtils.isNull(value) else str(value)

    def role_combo(self, parent, contacts, links, current=''):
        roles = set()
        for layer in (contacts, links):
            for feature in layer.getFeatures():
                value = self.text(feature['contact_role']).strip()
                if value:
                    roles.add(value)
        combo = QComboBox(parent)
        combo.setEditable(True)
        combo.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        combo.addItem('')
        combo.addItems(sorted(roles, key=str.casefold))
        combo.setCurrentText(current)
        combo.lineEdit().setPlaceholderText('Select or type a role')
        return combo

    @staticmethod
    def check_field_length(layer, name, value, label):
        length = layer.fields().field(name).length()
        if length > 0 and len(value) > length:
            raise RuntimeError('{} exceeds the field length of {} characters.'.format(label, length))

    def current_folder_contact_id(self):
        form_feature = self.form.currentFormFeature()
        if form_feature.isValid() and form_feature.fields().lookupField('folder_contact_id') >= 0:
            return form_feature['folder_contact_id']
        if (self.initial_feature is not None and self.initial_feature.isValid()
                and self.initial_feature.fields().lookupField('folder_contact_id') >= 0):
            return self.initial_feature['folder_contact_id']
        fid = form_feature.id() if form_feature.isValid() else (
            self.initial_feature.id() if self.initial_feature is not None else -1
        )
        if fid is not None and fid >= 0 and self.layer is not None:
            full_feature = self.layer.getFeature(fid)
            if full_feature.isValid() and full_feature.fields().lookupField('folder_contact_id') >= 0:
                return full_feature['folder_contact_id']
        return None

    def folder_contact_changed(self, index):
        if self._widgets_alive() and self.form.editable():
            self.form.changeAttribute('folder_contact_id', self.folder_contact.itemData(index))

    def refresh_folder_contacts(self, contacts, rows):
        if not self._widgets_alive():
            return
        current = self.current_folder_contact_id()
        linked_ids = {link['contact_id'] for link in rows}
        available = [contact for contact in contacts.values()
                     if contact['contact_id'] in linked_ids and self.text(contact['contact_name']).strip()]
        available.sort(key=lambda contact: self.text(contact['contact_name']).casefold())
        blocker = QSignalBlocker(self.folder_contact)
        self.folder_contact.clear()
        self.folder_contact.addItem('Select a linked contact' if available else 'Link a contact to this job first', None)
        for contact in available:
            self.folder_contact.addItem('{} (ID {})'.format(self.text(contact['contact_name']), contact['contact_id']),
                                        contact['contact_id'])
        index = next((index for index in range(1, self.folder_contact.count())
                      if str(self.folder_contact.itemData(index)) == self.text(current)), 0)
        self.folder_contact.setCurrentIndex(index)
        self.folder_contact.setEnabled(self.form.editable() and bool(available))
        del blocker

    def refresh(self):
        if not self._widgets_alive():
            return
        self.table.setRowCount(0)
        self.summary.setStyleSheet('color: #e3b341; background: #292211; padding: 12px; border-radius: 6px;')
        if self.job_id is None:
            self.refresh_folder_contacts({}, [])
            self.summary.setText('Save the job before managing its contacts.')
            for button in self.buttons.values():
                button.setEnabled(False)
            return
        try:
            contacts, links = self.layers()
            rows = self.job_links(links)
            contact_by_id = self.linked_contacts(contacts, rows)
            self.refresh_folder_contacts(contact_by_id, rows)
            client_links = [link for link in rows
                            if not QgsVariantUtils.isNull(link['is_client']) and bool(link['is_client'])]
            client_ids = {link.id() for link in client_links}
            rows.sort(key=lambda link: (link.id() not in client_ids,
                                       self.text(contact_by_id[link['contact_id']]['contact_name']).casefold()
                                       if link['contact_id'] in contact_by_id else ''))
            for row, link in enumerate(rows):
                contact = contact_by_id.get(link['contact_id'])
                is_client = link.id() in client_ids
                values = ['CLIENT' if is_client else 'CONTACT',
                          self.text(contact['contact_name']) if contact else 'Missing contact {}'.format(link['contact_id']),
                          self.text(link['contact_role']) or (self.text(contact['contact_role']) if contact else ''),
                          self.text(contact['email']) if contact else '',
                          self.text(contact['phone']) if contact else '']
                self.table.insertRow(row)
                for column, value in enumerate(values):
                    item = QTableWidgetItem(value)
                    if column == 0:
                        item.setData(Qt.ItemDataRole.UserRole, link.id())
                    if is_client:
                        item.setBackground(QBrush(QColor('#153d2a')))
                        item.setForeground(QBrush(QColor('#a7f3c1')))
                        font = item.font()
                        font.setBold(True)
                        item.setFont(font)
                        item.setToolTip('CLIENT - primary contact for this job')
                    self.table.setItem(row, column, item)
            client = contact_by_id.get(client_links[0]['contact_id']) if len(client_links) == 1 else None
            client_name = self.text(client['contact_name']).strip() if client is not None else ''
            if client_name:
                details = [self.text(client[field]).strip() for field in ('email', 'phone')]
                self.summary.setText('CLIENT  |  {}\n{}'.format(
                    client_name, '  |  '.join(value for value in details if value)
                    or '{} linked contact(s)'.format(len(rows))))
                self.summary.setStyleSheet('color: #a7f3c1; background: #153d2a; border: 1px solid #238636; '
                                          'padding: 12px; border-radius: 6px; font-weight: 600;')
            else:
                self.summary.setText('{} linked contact(s) | {}'.format(
                    len(rows), 'Multiple CLIENT contacts: select one and choose Set CLIENT.' if len(client_links) > 1
                    else 'Select a named contact and choose Set CLIENT.'))
            for button in self.buttons.values():
                button.setEnabled(True)
        except RuntimeError as error:
            self.refresh_folder_contacts({}, [])
            self.summary.setText(str(error))
            QgsMessageLog.logMessage(str(error), 'sGIS', level=Qgis.Warning)
            for button in self.buttons.values():
                button.setEnabled(False)

    def selected_link(self, links):
        row = self.table.currentRow()
        item = self.table.item(row, 0) if row >= 0 else None
        if item is None:
            raise RuntimeError('Select a contact first.')
        link = links.getFeature(item.data(Qt.ItemDataRole.UserRole))
        if not link.isValid() or link['job_id'] != self.job_id:
            raise RuntimeError('The selected contact link is no longer available. Refresh the form.')
        return link

    def edit_layer(self, layer, description, operation):
        if not layer.isEditable() and not layer.startEditing():
            raise RuntimeError('Could not start editing {}.'.format(layer.name()))
        layer.beginEditCommand(description)
        try:
            operation()
        except Exception:
            layer.destroyEditCommand()
            raise
        layer.endEditCommand()
        self.refresh()

    def show_error(self, error):
        QgsMessageLog.logMessage('Job contacts: {}'.format(error), 'sGIS', level=Qgis.Warning)
        QMessageBox.warning(self.dialog, 'Job Contacts', str(error))

    def manage_contacts(self):
        try:
            contacts, _ = self.layers()
            iface.showAttributeTable(contacts)
        except RuntimeError as error:
            self.show_error(error)

    @staticmethod
    def sql_text(value):
        if not value:
            return 'NULL'
        return "E'{}'".format(value.replace('\\', '\\\\').replace("'", "''"))

    def create_contact(self):
        try:
            contacts, links = self.layers()
            if contacts.isModified() or links.isModified():
                raise RuntimeError('Save or discard pending contacts and job_contacts edits before creating and linking a contact.')
            self.verify_link_targets(links, contacts, None)
            if not isinstance(self.job_id, int) or isinstance(self.job_id, bool):
                raise RuntimeError('The job has no valid integer identifier; no contact was created.')
            choice = QDialog(self.dialog)
            choice.setWindowTitle('Create Contact')
            layout = QFormLayout(choice)
            name = QLineEdit(choice)
            email = QLineEdit(choice)
            phone = QLineEdit(choice)
            missing = [field for field, _ in CONTACT_DETAIL_FIELDS if contacts.fields().lookupField(field) < 0]
            if missing:
                raise RuntimeError('The contacts layer is missing fields: {}. Apply the YellowSheet migration and reload the layer fields.'.format(', '.join(missing)))
            details = {field: QLineEdit(choice) for field, _ in CONTACT_DETAIL_FIELDS}
            role = self.role_combo(choice, contacts, links)
            job_role = self.role_combo(choice, contacts, links)
            role.currentTextChanged.connect(job_role.setCurrentText)
            layout.addRow('Name', name)
            layout.addRow('Email', email)
            layout.addRow('Primary Phone', phone)
            for field, label in CONTACT_DETAIL_FIELDS:
                layout.addRow(label, details[field])
            layout.addRow('Default role', role)
            layout.addRow('Job role', job_role)
            layout.addRow(QLabel('The contact and job link are saved immediately, even if the job form is cancelled.', choice))
            buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel, choice)
            buttons.accepted.connect(choice.accept)
            buttons.rejected.connect(choice.reject)
            layout.addRow(buttons)
            while choice.exec():
                values = {'contact_name': name.text().strip(), 'email': email.text().strip(),
                          'phone': phone.text().strip(), 'contact_role': role.currentText().strip()}
                values.update({field: widget.text().strip() for field, widget in details.items()})
                try:
                    if not values['contact_name']:
                        raise RuntimeError('Enter a contact name.')
                    for field, value in values.items():
                        self.check_field_length(contacts, field, value, field.replace('_', ' ').capitalize())
                    job_role_value = job_role.currentText().strip()
                    self.check_field_length(links, 'contact_role', job_role_value, 'Job role')
                except RuntimeError as error:
                    QMessageBox.warning(choice, 'Create Contact', str(error))
                    continue
                break
            else:
                return
            if contacts.isModified() or links.isModified():
                raise RuntimeError('Contacts or job_contacts edits changed while the dialog was open. Save or discard them and retry.')
            contact_uri = QgsDataSourceUri(contacts.dataProvider().dataSourceUri())
            link_uri = QgsDataSourceUri(links.dataProvider().dataSourceUri())
            quote = QgsExpression.quotedColumnRef
            contact_table = '{}.{}'.format(quote(contact_uri.schema()), quote(contact_uri.table()))
            link_table = '{}.{}'.format(quote(link_uri.schema()), quote(link_uri.table()))
            sql = ('WITH new_contact AS ('
                   'INSERT INTO {} ({}) VALUES ({}) '
                   'RETURNING contact_id), new_link AS ('
                   'INSERT INTO {} (job_id, contact_id, is_client, contact_role) '
                   'SELECT {}, contact_id, FALSE, {} FROM new_contact RETURNING job_id, contact_id) '
                   'SELECT job_id, contact_id FROM new_link').format(
                       contact_table, ', '.join(quote(field) for field in values),
                       ', '.join(self.sql_text(value) for value in values.values()),
                       link_table, self.job_id, self.sql_text(job_role_value))
            provider = QgsProviderRegistry.instance().providerMetadata('postgres')
            try:
                connection = provider.createConnection(link_uri.connectionInfo(False), {})
                if connection is None:
                    raise RuntimeError('Could not open the job_contacts database connection.')
                result = connection.executeSql(sql)
            except Exception as error:
                raise RuntimeError('Could not confirm saving the contact and job link. Check contacts and job_contacts before retrying: {}'.format(error)) from error
            if len(result) != 1 or result[0][0] != self.job_id or QgsVariantUtils.isNull(result[0][1]):
                raise RuntimeError('The database returned an unexpected result. Check contacts and job_contacts before retrying.')
            contacts.dataProvider().reloadData()
            links.dataProvider().reloadData()
            contacts.triggerRepaint()
            links.triggerRepaint()
            self.refresh()
        except RuntimeError as error:
            self.show_error(error)

    def link_contact(self):
        try:
            contacts, links = self.layers()
            existing = {link['contact_id'] for link in self.job_links(links)}
            available = [contact for contact in contacts.getFeatures() if contact['contact_id'] not in existing]
            available.sort(key=lambda contact: self.text(contact['contact_name']).casefold())
            if not available:
                raise RuntimeError('No unlinked contacts are available. Create contacts in the contacts layer first.')
            choice = QDialog(self.dialog)
            choice.setWindowTitle('Link Contact')
            layout = QFormLayout(choice)
            combo = QComboBox(choice)
            for contact in available:
                combo.addItem('{} (ID {})'.format(self.text(contact['contact_name']), contact['contact_id']), contact['contact_id'])
            role = self.role_combo(choice, contacts, links, self.text(available[0]['contact_role']).strip())
            def update_default_role(index):
                if 0 <= index < len(available):
                    role.setCurrentText(self.text(available[index]['contact_role']).strip())
            combo.currentIndexChanged.connect(update_default_role)
            layout.addRow('Contact', combo)
            layout.addRow('Job role', role)
            buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel, choice)
            buttons.accepted.connect(choice.accept)
            buttons.rejected.connect(choice.reject)
            layout.addRow(buttons)
            if not choice.exec():
                return
            role_value = role.currentText().strip()
            self.check_field_length(links, 'contact_role', role_value, 'Job role')
            contact_id = combo.currentData()
            self.verify_link_targets(links, contacts, contact_id)
            def add():
                job_index = links.fields().lookupField('job_id')
                contact_index = links.fields().lookupField('contact_id')
                attrs = {job_index: self.job_id,
                         contact_index: contact_id,
                         links.fields().lookupField('is_client'): False,
                         links.fields().lookupField('contact_role'): role_value or None}
                feature = QgsVectorLayerUtils.createFeature(links, attributes=attrs)
                # The feature helper may replace repeated foreign keys to satisfy per-field uniqueness.
                if (not feature.setAttribute(job_index, self.job_id)
                        or not feature.setAttribute(contact_index, contact_id)
                        or feature[job_index] != self.job_id or feature[contact_index] != contact_id):
                    raise RuntimeError('Could not set the selected job and contact identifiers on the link.')
                if not feature.setAttribute(links.fields().lookupField('contact_role'), role_value or None):
                    raise RuntimeError('Could not set the selected job role on the link.')
                if not links.addFeature(feature):
                    raise RuntimeError('Could not add the contact link for job ID {} and contact ID {}: {}'.format(
                        self.job_id, contact_id, links.dataProvider().lastError()))
            self.edit_layer(links, 'Link job contact', add)
        except RuntimeError as error:
            self.show_error(error)

    def set_primary(self):
        try:
            _, links = self.layers()
            selected = self.selected_link(links)
            def update():
                index = links.fields().lookupField('is_client')
                for link in self.job_links(links):
                    if not links.changeAttributeValue(link.id(), index, link.id() == selected.id()):
                        raise RuntimeError('Could not update the primary client.')
            self.edit_layer(links, 'Set primary client', update)
        except RuntimeError as error:
            self.show_error(error)

    def edit_role(self):
        try:
            contacts, links = self.layers()
            selected = self.selected_link(links)
            choice = QDialog(self.dialog)
            choice.setWindowTitle('Job Contact Role')
            layout = QFormLayout(choice)
            role = self.role_combo(choice, contacts, links, self.text(selected['contact_role']).strip())
            layout.addRow('Role for this job', role)
            buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel, choice)
            buttons.accepted.connect(choice.accept)
            buttons.rejected.connect(choice.reject)
            layout.addRow(buttons)
            if not choice.exec():
                return
            value = role.currentText().strip()
            index = links.fields().lookupField('contact_role')
            self.check_field_length(links, 'contact_role', value, 'Job role')
            def update():
                if not links.changeAttributeValue(selected.id(), index, value or None):
                    raise RuntimeError('Could not update the job role.')
            self.edit_layer(links, 'Edit job contact role', update)
        except RuntimeError as error:
            self.show_error(error)

    def unlink_contact(self):
        try:
            _, links = self.layers()
            selected = self.selected_link(links)
            answer = QMessageBox.question(self.dialog, 'Unlink Contact',
                                          'Remove this contact from the job? The contact record will not be deleted.',
                                          QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                          QMessageBox.StandardButton.No)
            if answer != QMessageBox.StandardButton.Yes:
                return
            def remove():
                if not links.deleteFeature(selected.id()):
                    raise RuntimeError('Could not remove the contact link.')
            self.edit_layer(links, 'Unlink job contact', remove)
        except RuntimeError as error:
            self.show_error(error)

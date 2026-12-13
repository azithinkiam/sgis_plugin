import os
from qgis.PyQt import sip
from qgis.PyQt.QtCore import Qt, QTimer
from qgis.PyQt.QtWidgets import (
    QApplication, QDialog, QGridLayout, QHeaderView, QLabel, QLineEdit, QMessageBox, QPushButton,
    QTableWidget, QTableWidgetItem, QTabWidget, QWidget,
)
from qgis.core import (
    Qgis, QgsEditorWidgetSetup, QgsFeatureRequest, QgsMessageLog, QgsProject, QgsVariantUtils,
)
from qgis.gui import QgsAttributeForm
from qgis.utils import iface


def configure_parcel_form(layer=None):
    """Bind forms/parcels_custom.ui to the parcels layer in the current QGIS project."""
    proj = QgsProject.instance()
    if layer is None:
        matches = proj.mapLayersByName('parcels')
        if not matches:
            raise RuntimeError("Layer 'parcels' not found in the current QGIS project.")
        layer = matches[0]

    if layer.isEditable():
        raise RuntimeError('Save or discard parcels layer edits before configuring the parcel form.')

    for required_field in ('gid', 'town', 'map_bk_lot'):
        idx = layer.fields().lookupField(required_field)
        if idx < 0:
            raise RuntimeError(f"The parcels layer is missing required field: {required_field}")
        if required_field in ('town', 'map_bk_lot'):
            layer.setEditorWidgetSetup(idx, QgsEditorWidgetSetup('TextEdit', {'IsMultiline': False}))

    ui_path = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        '..',
        'forms',
        'parcels_custom.ui',
    )
    if not os.path.isfile(ui_path):
        raise RuntimeError(f'Parcel form not found: {ui_path}')

    config = layer.editFormConfig()
    config.setUiForm(ui_path)
    config.setLayout(Qgis.AttributeFormLayout.UiFile)
    config.setInitCodeSource(Qgis.AttributeFormPythonInitCodeSource.File)
    config.setInitFilePath(os.path.abspath(__file__))
    config.setInitFunction('form_open')

    layer.setEditFormConfig(config)
    print(f"Configured {ui_path} on layer '{layer.name()}'. Press Ctrl+S to save the project.")


def form_open(dialog, layer, feature):
    form = dialog
    while form is not None and not isinstance(form, QgsAttributeForm):
        form = form.parentWidget()
    if form is None:
        form = dialog.findChild(QgsAttributeForm)
    target = form or dialog

    controller = ParcelFormController(target, layer, feature)
    target._sgis_parcel_form_controller = controller
    window = target.window()
    if isinstance(window, QDialog) and window.isWindow():
        QTimer.singleShot(0, lambda: fit_parcel_dialog_to_screen(window))


def fit_parcel_dialog_to_screen(window):
    if sip.isdeleted(window):
        return
    handle = window.windowHandle()
    screen = handle.screen() if handle else QApplication.screenAt(window.frameGeometry().center())
    if screen is None:
        screen = QApplication.primaryScreen()
    if screen is None:
        QgsMessageLog.logMessage('Cannot determine the screen for the parcel form.', 'sGIS', level=Qgis.Warning)
        return
    available = screen.availableGeometry()
    frame = window.frameGeometry()
    width = max(1, available.width() - max(0, frame.width() - window.width()))
    height = max(1, available.height() - max(0, frame.height() - window.height()))
    window.setMaximumSize(width, height)
    window.resize(min(width, max(window.width(), int(width * 0.9))),
                  min(height, max(window.height(), int(height * 0.9))))
    frame = window.frameGeometry()
    x = max(available.left(), min(frame.left(), available.right() - frame.width() + 1))
    y = max(available.top(), min(frame.top(), available.bottom() - frame.height() + 1))
    window.move(x, y)


class ParcelFormController:
    def __init__(self, dialog, layer, feature):
        self.dialog = dialog
        self.layer = layer
        self.feature = feature

        for field_name in ('town', 'map_bk_lot'):
            widget = dialog.findChild(QLineEdit, field_name)
            if widget is not None:
                widget.setReadOnly(True)

        self.tabs = dialog.findChild(QTabWidget, 'relationsTabWidget')
        self.jobs_table = dialog.findChild(QTableWidget, 'related_jobs_table')
        self.supps_table = dialog.findChild(QTableWidget, 'related_supps_table')
        self.jobs_status = dialog.findChild(QLabel, 'jobs_status_label')
        self.supps_status = dialog.findChild(QLabel, 'supps_status_label')
        self.open_job_btn = dialog.findChild(QPushButton, 'open_job_btn')
        self.open_supp_btn = dialog.findChild(QPushButton, 'open_supp_btn')

        self.populate_parcel_details()

        if self.jobs_table is not None:
            self._setup_table(
                self.jobs_table,
                ['Job Number', 'Status', 'Job Type', 'Locus Address', 'Due Date'],
            )
            self.jobs_table.itemDoubleClicked.connect(lambda _: self.open_selected_job())

        if self.supps_table is not None:
            self._setup_table(
                self.supps_table,
                ['Supp Number', 'Type', 'Job Type', 'Title / Description', 'Recorded'],
            )
            self.supps_table.itemDoubleClicked.connect(lambda _: self.open_selected_supp())

        if self.open_job_btn is not None:
            self.open_job_btn.clicked.connect(self.open_selected_job)
        if self.open_supp_btn is not None:
            self.open_supp_btn.clicked.connect(self.open_selected_supp)

        self.parcel_gid = self._resolve_parcel_gid()
        self.populate_jobs()
        self.populate_supplementals()

    def populate_parcel_details(self):
        grid = self.dialog.findChild(QGridLayout, 'parcelDetailsGrid')
        if grid is None:
            QgsMessageLog.logMessage('Parcel details grid not found in the configured form.', 'sGIS', level=Qgis.Warning)
            return
        feature = self.feature
        if feature is not None and feature.isValid() and feature.id() >= 0:
            full_feature = self.layer.getFeature(feature.id())
            if full_feature.isValid():
                feature = full_feature
        count = 0
        for index, field in enumerate(self.layer.fields()):
            name = field.name()
            if name in ('town', 'map_bk_lot'):
                continue
            label = QLabel(self.layer.attributeDisplayName(index), self.dialog)
            label.setToolTip(name)
            value = QLineEdit(self.dialog)
            value.setReadOnly(True)
            value.setMinimumWidth(0)
            value.setToolTip(name)
            if feature is not None and feature.isValid() and feature.fields().lookupField(name) >= 0:
                value.setText(self._txt(feature[name]))
            row, column = divmod(count, 2)
            grid.addWidget(label, row, column * 2)
            grid.addWidget(value, row, column * 2 + 1)
            count += 1
        grid.setColumnStretch(1, 1)
        grid.setColumnStretch(3, 1)
        grid.setRowStretch((count + 1) // 2, 1)

    @staticmethod
    def _setup_table(table, headers):
        table.setColumnCount(len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.verticalHeader().setVisible(False)
        table.verticalHeader().setDefaultSectionSize(28)
        header = table.horizontalHeader()
        for col in range(len(headers)):
            mode = QHeaderView.ResizeMode.Stretch if col == 3 else QHeaderView.ResizeMode.ResizeToContents
            header.setSectionResizeMode(col, mode)

    @staticmethod
    def _txt(val):
        if val is None or QgsVariantUtils.isNull(val):
            return ''
        if hasattr(val, 'toString'):
            return val.toString('MM/dd/yyyy')
        return str(val)

    def _resolve_parcel_gid(self):
        # 1. Try currentFormFeature() if dialog is a QgsAttributeForm
        if isinstance(self.dialog, QgsAttributeForm):
            cf = self.dialog.currentFormFeature()
            if cf is not None and cf.isValid() and cf.fields().lookupField('gid') >= 0:
                val = cf['gid']
                if not QgsVariantUtils.isNull(val):
                    return int(val)

        # 2. Try the feature passed to form_open()
        if self.feature is not None and self.feature.isValid():
            if self.feature.fields().lookupField('gid') >= 0:
                val = self.feature['gid']
                if not QgsVariantUtils.isNull(val):
                    return int(val)
            # 3. Fallback: fetch full feature from layer by feature.id()
            if self.layer is not None and self.feature.id() >= 0:
                full = self.layer.getFeature(self.feature.id())
                if full.isValid() and full.fields().lookupField('gid') >= 0:
                    val = full['gid']
                    if not QgsVariantUtils.isNull(val):
                        return int(val)

        # 4. Fallback: match by town + map_bk_lot from the populated QLineEdits
        town_w = self.dialog.findChild(QLineEdit, 'town')
        mbl_w = self.dialog.findChild(QLineEdit, 'map_bk_lot')
        if self.layer is not None and town_w is not None and mbl_w is not None:
            mbl_val = mbl_w.text().strip()
            town_val = town_w.text().strip()
            if mbl_val and mbl_val.upper() != 'NULL':
                safe_mbl = mbl_val.replace("'", "''")
                expr = f"\"map_bk_lot\" = '{safe_mbl}'"
                if town_val and town_val.upper() != 'NULL':
                    safe_town = town_val.replace("'", "''")
                    expr += f" AND \"town\" = '{safe_town}'"
                for feat in self.layer.getFeatures(QgsFeatureRequest().setFilterExpression(expr).setLimit(1)):
                    val = feat['gid']
                    if not QgsVariantUtils.isNull(val):
                        return int(val)

        return None

    @staticmethod
    def _get_layer(name):
        matches = QgsProject.instance().mapLayersByName(name)
        return matches[0] if matches and matches[0].isValid() else None

    def _set_related_tab_text(self, tab_name, text):
        if self.tabs is None:
            return
        page = self.tabs.findChild(QWidget, tab_name)
        index = self.tabs.indexOf(page) if page is not None else -1
        if index < 0:
            QgsMessageLog.logMessage('Parcel form tab {} not found.'.format(tab_name), 'sGIS', level=Qgis.Warning)
            return
        self.tabs.setTabText(index, text)

    def populate_jobs(self):
        if self.jobs_table is None or sip.isdeleted(self.jobs_table):
            return
        self.jobs_table.setSortingEnabled(False)
        self.jobs_table.setRowCount(0)

        if self.parcel_gid is None:
            if self.jobs_status:
                self.jobs_status.setText('Parcel GID unavailable.')
            if self.open_job_btn:
                self.open_job_btn.setEnabled(False)
            return

        jp_layer = self._get_layer('job_parcels')
        jobs_layer = self._get_layer('jobs')
        if jp_layer is None or jobs_layer is None:
            if self.jobs_status:
                self.jobs_status.setText("Missing 'jobs' or 'job_parcels' layer in project.")
            if self.open_job_btn:
                self.open_job_btn.setEnabled(False)
            return

        expr = f'"parcel_id" = {int(self.parcel_gid)}'
        job_ids = []
        for link in jp_layer.getFeatures(QgsFeatureRequest().setFilterExpression(expr)):
            jid = link['job_id']
            if not QgsVariantUtils.isNull(jid):
                job_ids.append(int(jid))

        job_ids = sorted(set(job_ids))
        if not job_ids:
            if self.jobs_status:
                self.jobs_status.setText(f'No linked jobs found for parcel gid={self.parcel_gid}.')
            if self.open_job_btn:
                self.open_job_btn.setEnabled(False)
            self._set_related_tab_text('tab_jobs', 'Related Jobs (0)')
            return

        id_list = ', '.join(str(j) for j in job_ids)
        job_req = QgsFeatureRequest().setFilterExpression(f'"job_id" IN ({id_list})')
        jobs = list(jobs_layer.getFeatures(job_req))
        jobs.sort(key=lambda f: self._txt(f['job_number']), reverse=True)

        for row, feat in enumerate(jobs):
            self.jobs_table.insertRow(row)
            vals = [
                self._txt(feat['job_number']),
                self._txt(feat['status']),
                self._txt(feat['job_type']),
                self._txt(feat['locus_addr']),
                self._txt(feat['date_due']),
            ]
            for col, text in enumerate(vals):
                item = QTableWidgetItem(text)
                if col == 0:
                    item.setData(Qt.ItemDataRole.UserRole, feat.id())
                self.jobs_table.setItem(row, col, item)

        self.jobs_table.setSortingEnabled(True)
        if self.jobs_status:
            self.jobs_status.setText(f'{len(jobs)} linked job(s) for parcel gid={self.parcel_gid} — double-click to open')
        if self.open_job_btn:
            self.open_job_btn.setEnabled(bool(jobs))
        self._set_related_tab_text('tab_jobs', f'Related Jobs ({len(jobs)})')

    def populate_supplementals(self):
        if self.supps_table is None or sip.isdeleted(self.supps_table):
            return
        self.supps_table.setSortingEnabled(False)
        self.supps_table.setRowCount(0)

        if self.parcel_gid is None:
            if self.supps_status:
                self.supps_status.setText('Parcel GID unavailable.')
            if self.open_supp_btn:
                self.open_supp_btn.setEnabled(False)
            return

        sp_layer = self._get_layer('supplemental_parcels')
        supps_layer = self._get_layer('supplementals')
        if sp_layer is None or supps_layer is None:
            if self.supps_status:
                self.supps_status.setText("Missing 'supplementals' or 'supplemental_parcels' layer in project.")
            if self.open_supp_btn:
                self.open_supp_btn.setEnabled(False)
            return

        expr = f'"parcel_id" = {int(self.parcel_gid)}'
        supp_ids = []
        for link in sp_layer.getFeatures(QgsFeatureRequest().setFilterExpression(expr)):
            sid = link['supplemental_id']
            if not QgsVariantUtils.isNull(sid):
                supp_ids.append(int(sid))

        supp_ids = sorted(set(supp_ids))
        if not supp_ids:
            if self.supps_status:
                self.supps_status.setText(f'No linked supplementals found for parcel gid={self.parcel_gid}.')
            if self.open_supp_btn:
                self.open_supp_btn.setEnabled(False)
            self._set_related_tab_text('tab_supplementals', 'Related Supplementals (0)')
            return

        id_list = ', '.join(str(s) for s in supp_ids)
        supp_req = QgsFeatureRequest().setFilterExpression(f'"sid" IN ({id_list})')
        supps = list(supps_layer.getFeatures(supp_req))
        supps.sort(key=lambda f: self._txt(f['supp_number']), reverse=True)

        for row, feat in enumerate(supps):
            self.supps_table.insertRow(row)
            desc = self._txt(feat['title']) or self._txt(feat['job_desc'])
            vals = [
                self._txt(feat['supp_number']),
                self._txt(feat['supp_type']),
                self._txt(feat['job_type']),
                desc,
                self._txt(feat['date_recorded']),
            ]
            for col, text in enumerate(vals):
                item = QTableWidgetItem(text)
                if col == 0:
                    item.setData(Qt.ItemDataRole.UserRole, feat.id())
                self.supps_table.setItem(row, col, item)

        self.supps_table.setSortingEnabled(True)
        if self.supps_status:
            self.supps_status.setText(f'{len(supps)} linked supplemental(s) for parcel gid={self.parcel_gid} — double-click to open')
        if self.open_supp_btn:
            self.open_supp_btn.setEnabled(bool(supps))
        self._set_related_tab_text('tab_supplementals', f'Related Supplementals ({len(supps)})')

    def open_selected_job(self):
        row = self.jobs_table.currentRow()
        item = self.jobs_table.item(row, 0) if row >= 0 else None
        if item is None:
            QMessageBox.information(self.dialog, 'Related Jobs', 'Select a job row first.')
            return
        jobs_layer = self._get_layer('jobs')
        if jobs_layer is None:
            return
        feat = jobs_layer.getFeature(item.data(Qt.ItemDataRole.UserRole))
        if feat.isValid():
            iface.openFeatureForm(jobs_layer, feat, False)

    def open_selected_supp(self):
        row = self.supps_table.currentRow()
        item = self.supps_table.item(row, 0) if row >= 0 else None
        if item is None:
            QMessageBox.information(self.dialog, 'Related Supplementals', 'Select a supplemental row first.')
            return
        supps_layer = self._get_layer('supplementals')
        if supps_layer is None:
            return
        feat = supps_layer.getFeature(item.data(Qt.ItemDataRole.UserRole))
        if feat.isValid():
            iface.openFeatureForm(supps_layer, feat, False)

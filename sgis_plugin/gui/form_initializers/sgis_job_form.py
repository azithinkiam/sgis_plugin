import math
import os
from decimal import Decimal, InvalidOperation
from qgis.PyQt import sip
from qgis.PyQt.QtCore import QEvent, QPointF, QRectF, QSignalBlocker, Qt, QTimer
from qgis.PyQt.QtGui import QBrush, QColor, QFont, QIcon, QKeySequence, QPainter, QPixmap, QPolygonF
from qgis.PyQt.QtWidgets import (
    QComboBox, QDialog, QDialogButtonBox, QFormLayout, QGroupBox, QHeaderView,
    QLabel, QLineEdit, QMessageBox, QPushButton, QShortcut, QSizePolicy, QTableWidget, QTableWidgetItem, QTabWidget, QVBoxLayout, QWidget,
)
from qgis.core import (
    Qgis, QgsCoordinateReferenceSystem, QgsCoordinateTransform, QgsDataSourceUri, QgsEditorWidgetSetup,
    QgsExpression, QgsFeatureRequest, QgsFieldConstraints, QgsFillSymbol, QgsGeometry, QgsLineSymbol, QgsMessageLog,
    QgsPalLayerSettings, QgsProject, QgsProviderRegistry, QgsSingleSymbolRenderer, QgsTextFormat, QgsUnitTypes, QgsVariantUtils,
    QgsVectorLayer, QgsVectorLayerSimpleLabeling, QgsVectorLayerUtils,
)
from qgis.gui import QgsAttributeForm, QgsDateTimeEdit, QgsMapCanvas, QgsMapCanvasItem, QgsRubberBand
from qgis.utils import iface
from sgis_plugin.gui.form_initializers.sgis_contact_form import CONTACT_DETAIL_FIELDS

JOB_FIELDS = (
    'job_id', 'job_number', 'status', 'notes', 'locus_addr', 'state_id', 'map_bk_lot',
    'town', 'county', 'state', 'zip', 'area', 'perimeter', 'object_type', 'lat_lon',
    'folder_contact_id', 'folder_type', 'job_type', 'job_subtype', 'date_due',
    'rev_no', 'lowtide', 'lowtide_hrs', 'zdistrict', 'date_recorded', 'recorded_by',
    'planbook_page', 'job_desc',
)

STATUS_COLUMN_CATEGORIES = {
    'schedule_chris': 'green', 'field_work': 'green', 'chris_2nd_visit': 'green',
    'res_dept': 'blue', 'res_dept_2': 'blue', 'cad': 'pink', 'cad_changes': 'pink',
    'review_by_nick': 'orange', 'nicholas_review_2': 'orange', 'invoicing': 'yellow',
}
STATUS_CATEGORY_COLORS = {
    'green': ('#3fb950', '#14301f'),
    'blue': ('#58a6ff', '#13273e'),
    'pink': ('#db61a2', '#2d1629'),
    'orange': ('#f0883e', '#352315'),
    'yellow': ('#d29922', '#332b12'),
}
STATUS_TEXT_COLOR = '#c9d1d9'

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
            layer.setEditorWidgetSetup(layer.fields().lookupField(name), QgsEditorWidgetSetup('TextEdit', {'IsMultiline': name in ('notes', 'job_desc')}))
    layer.setFieldAlias(layer.fields().lookupField('folder_contact_id'), 'Folder Name')
    for name in ('date_due', 'date_recorded'):
        layer.setEditorWidgetSetup(layer.fields().lookupField(name), QgsEditorWidgetSetup('DateTime', {'display_format': 'MM/dd/yyyy', 'calendar_popup': True, 'allow_null': True}))
    lowtide_index = layer.fields().lookupField('lowtide')
    is_boolean = layer.fields().field(lowtide_index).typeName().lower() in ('bool', 'boolean')
    layer.setEditorWidgetSetup(lowtide_index, QgsEditorWidgetSetup('CheckBox', {'AllowNullState': True, 'CheckedState': True if is_boolean else 't', 'UncheckedState': False if is_boolean else 'f'}))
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
        if parent.inherits('QgsFixAttributeDialog'):
            QgsMessageLog.logMessage('Job paste attribute correction: using QGIS controls; custom job validation runs on the final job form.', 'sGIS', level=Qgis.Info)
            return
        parent = parent.parentWidget()
    controller = JobFormController(form, layer, feature)
    form._sgis_job_form_controller = controller
    QTimer.singleShot(0, lambda f=form, c=controller: c.install_validation(f))

class PreviewDecorations(QWidget):
    def __init__(self, canvas):
        super().__init__(canvas.viewport())
        self.canvas = canvas
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        canvas.viewport().installEventFilter(self)
        canvas.extentsChanged.connect(self.update)
        self.setGeometry(canvas.viewport().rect())
        self.show()

    def eventFilter(self, watched, event):
        if watched == self.canvas.viewport() and event.type() == QEvent.Type.Resize:
            self.setGeometry(watched.rect())
        return super().eventFilter(watched, event)

    def scale_bar(self):
        units = self.canvas.mapSettings().destinationCrs().mapUnits()
        if units in (Qgis.DistanceUnit.Degrees, Qgis.DistanceUnit.Unknown):
            return None
        feet_per_pixel = self.canvas.mapUnitsPerPixel() * QgsUnitTypes.fromUnitToUnitFactor(units, Qgis.DistanceUnit.Feet)
        if not math.isfinite(feet_per_pixel) or feet_per_pixel <= 0:
            return None
        target = feet_per_pixel * 140
        magnitude = 10 ** math.floor(math.log10(target))
        length = max(value * magnitude for value in (1, 2, 5) if value * magnitude <= target)
        return length, length / feet_per_pixel

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QColor('#aab4c0'))
        painter.setBrush(QColor('#526071'))
        x = self.width() - 24
        painter.drawPolygon(QPolygonF([QPointF(x, 12), QPointF(x - 9, 38), QPointF(x, 32), QPointF(x + 9, 38)]))
        painter.drawText(x - 5, 11, 'N')
        scale = self.scale_bar()
        if scale is not None:
            length, pixels = scale
            left, bottom = 16, self.height() - 12
            painter.drawLine(QPointF(left, bottom), QPointF(left + pixels, bottom))
            for offset in (0, pixels / 2, pixels):
                painter.drawLine(QPointF(left + offset, bottom), QPointF(left + offset, bottom - 7))
            painter.drawText(QPointF(left, bottom - 10), '0')
            painter.drawText(QPointF(left + pixels / 2 - 8, bottom - 10), '{:g}'.format(length / 2))
            painter.drawText(QPointF(left + pixels - 8, bottom - 10), '{:g} ft'.format(length))
        painter.end()

class PreviewLabel(QgsMapCanvasItem):
    def __init__(self, canvas, color):
        super().__init__(canvas)
        self.color = QColor(color)
        self.text = ''
        self.point = None
        self.setZValue(100)
        self.hide()

    def set_content(self, geometry, text):
        if geometry is None or geometry.isEmpty() or not text:
            self.hide()
            self.point = None
            return
        self.point = geometry.pointOnSurface().asPoint()
        self.text = text
        self.updatePosition()
        self.show()
        self.update()

    def boundingRect(self):
        return QRectF(-100, -35, 200, 70)

    def updatePosition(self):
        if self.point is not None:
            self.setPos(self.toCanvasCoordinates(self.point))

    def paint(self, painter, option, widget=None):
        painter.setPen(self.color)
        font = QFont()
        font.setPointSize(9)
        font.setBold(True)
        painter.setFont(font)
        painter.drawText(self.boundingRect(), int(Qt.AlignmentFlag.AlignCenter) | int(Qt.TextFlag.TextWordWrap), self.text)

class JobFormController:
    def __init__(self, dialog, layer, feature):
        self.dialog, self.layer, self.form, self.initial_feature = dialog, layer, dialog, feature
        self.job_id = None
        if feature and feature.isValid() and feature.fields().lookupField('job_id') >= 0:
            value = feature['job_id']
            if not QgsVariantUtils.isNull(value):
                self.job_id = value
        self.job_id_badge = dialog.findChild(QLabel, 'job_id_badge')
        if self.job_id_badge is not None:
            self.job_id_badge.setText(f'Job ID: {self.job_id}' if self.job_id is not None else 'Job ID: New')
        self.folder_contact = dialog.findChild(QComboBox, 'folder_name_contact')
        if self.folder_contact is None:
            raise RuntimeError('The loaded jobs UI is missing its Folder Name selector. Configure forms\\jobs_custom.ui and reopen the form.')
        self.folder_contact.currentIndexChanged.connect(self.folder_contact_changed)
        self.status_selector = dialog.findChild(QComboBox, 'job_status_selector')
        if self.status_selector is None:
            raise RuntimeError('The job form is missing its linked status selector.')
        self.status_hint = dialog.findChild(QLabel, 'job_status_hint')
        if self.status_hint is None:
            raise RuntimeError('The job form is missing its status information label.')
        self.status_selector.activated.connect(self.status_changed)
        self.table = dialog.findChild(QTableWidget, 'job_contacts_table')
        self.summary = dialog.findChild(QLabel, 'contact_summary')
        self.buttons = {name: dialog.findChild(QPushButton, name) for name in ('link_contact', 'create_contact', 'primary_contact', 'contact_role_button', 'unlink_contact', 'manage_contacts', 'refresh_contacts')}
        if self.table is None or self.summary is None or any(b is None for b in self.buttons.values()):
            raise RuntimeError('The job form is missing its contacts table or controls.')
        self._init_editable_combos()
        self.required_widgets = {}
        for name in ('job_number', 'folder_type', 'job_type', 'job_subtype'):
            w = dialog.findChild((QLineEdit, QComboBox), name)
            if w is not None:
                self.required_widgets[name] = w
                (w.textChanged if isinstance(w, QLineEdit) else w.currentTextChanged).connect(self.refresh_required_highlights)
        self.folder_contacts_loaded = False
        self.folder_contact.currentIndexChanged.connect(self.refresh_required_highlights)
        self.refresh_required_highlights()
        self.set_required_missing(self.buttons['primary_contact'], False)
        self.fill_geom_btn = dialog.findChild(QPushButton, 'fill_from_geometry')
        if self.fill_geom_btn is not None:
            self.fill_geom_btn.clicked.connect(self.fill_from_geometry)
        self.pages = dialog.findChild(QTabWidget, 'pages')
        self.abutters_page = dialog.findChild(QWidget, 'abuttersPage')
        self.abutters_table = dialog.findChild(QTableWidget, 'job_abutters_table')
        self.abutters_summary = dialog.findChild(QLabel, 'abutters_summary')
        self.abutters_refresh = dialog.findChild(QPushButton, 'refresh_abutters')
        self.zoom_all_abutters_btn = dialog.findChild(QPushButton, 'zoom_all_abutters')
        self.zoom_abutter_btn = dialog.findChild(QPushButton, 'zoom_to_abutter')
        self.pan_subject_btn = dialog.findChild(QPushButton, 'pan_to_subject')
        self.refresh_preview_btn = dialog.findChild(QPushButton, 'refresh_preview')
        self._subject_band = None
        self._abutter_band = None
        self._subject_label = None
        self._abutter_label = None
        self._preview_decorations = None
        self._preview_layers = []
        self._preview_sources = None
        self._abutter_geoms = {}
        self._abutter_labels = {}
        self.abutter_canvas = self._ensure_abutter_canvas(dialog)
        if any(w is None for w in (self.pages, self.abutters_table, self.abutters_summary, self.abutters_refresh)):
            raise RuntimeError('The job form is missing its Abutters tab or controls.')
        self.abutters_summary.setTextFormat(Qt.TextFormat.PlainText)
        self.abutters_table.setColumnCount(6)
        self.abutters_table.setHorizontalHeaderLabels(['Map/Block/Lot', 'Owner', 'Addressee', 'Locus Address', 'Mailing Address', 'Book / Page'])
        self.abutters_table.verticalHeader().setVisible(False)
        self.abutters_table.verticalHeader().setDefaultSectionSize(32)
        self.abutters_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.abutters_table.horizontalHeader().setStretchLastSection(True)
        for col, width in enumerate((125, 190, 160, 180, 250, 130)):
            self.abutters_table.setColumnWidth(col, width)
        self.pages.currentChanged.connect(self.abutters_tab_changed)
        self.abutters_refresh.clicked.connect(self.refresh_abutters)
        self.abutters_table.itemSelectionChanged.connect(self.abutter_selection_changed)
        for btn, fn in ((self.zoom_all_abutters_btn, self.zoom_to_all_abutters), (self.zoom_abutter_btn, self.zoom_to_selected_abutter), (self.pan_subject_btn, self.pan_to_subject), (self.refresh_preview_btn, self.setup_abutter_preview_canvas)):
            if btn is not None:
                btn.clicked.connect(fn)
        self.summary.setTextFormat(Qt.TextFormat.PlainText)
        self.summary.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(['Designation', 'Contact', 'Job Role', 'Email', 'Phone'])
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(30)
        header = self.table.horizontalHeader()
        for col in (0, 2, 4):
            header.setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)
        for col in (1, 3):
            header.setSectionResizeMode(col, QHeaderView.ResizeMode.Stretch)
        self.buttons['link_contact'].clicked.connect(self.link_contact)
        self.buttons['create_contact'].clicked.connect(self.create_contact)
        self.buttons['primary_contact'].clicked.connect(self.set_primary)
        self.buttons['contact_role_button'].clicked.connect(self.edit_role)
        self.buttons['unlink_contact'].clicked.connect(self.unlink_contact)
        self.buttons['manage_contacts'].clicked.connect(self.manage_contacts)
        self.buttons['refresh_contacts'].clicked.connect(self.refresh)
        self.buttons['refresh_contacts'].clicked.connect(self.refresh_status)
        for name in ('area', 'perimeter'):
            w = dialog.findChild(QLineEdit, name)
            if w is not None:
                self.format_measurement(w)
        for name in ('date_due', 'date_recorded'):
            dw = dialog.findChild(QgsDateTimeEdit, name)
            if dw is not None:
                dw.setDisplayFormat('MM/dd/yyyy')
                dw.setCalendarPopup(True)
        self.folder_contact.setEnabled(False)
        self.status_selector.setEnabled(False)
        for b in self.buttons.values():
            b.setEnabled(False)
        self.form.destroyed.connect(self._cleanup_rubber_bands)

    @staticmethod
    def _ensure_abutter_canvas(dialog):
        existing = dialog.findChild(QgsMapCanvas, 'abutter_preview_canvas')
        if existing is not None:
            existing.setMinimumHeight(320)
            existing.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
            return existing
        placeholder = dialog.findChild(QWidget, 'abutter_preview_canvas')
        group = dialog.findChild(QGroupBox, 'abutterPreviewGroup') or next((b for b in dialog.findChildren(QGroupBox) if 'Preview' in b.title()), None)
        canvas = QgsMapCanvas(group or dialog)
        canvas.setObjectName('abutter_preview_canvas')
        canvas.setMinimumHeight(320)
        canvas.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        if placeholder is not None and placeholder.parentWidget() is not None:
            if placeholder.parentWidget().layout() is not None:
                placeholder.parentWidget().layout().replaceWidget(placeholder, canvas)
            placeholder.hide()
            placeholder.deleteLater()
        elif group is not None:
            if group.layout() is None:
                group.setLayout(QVBoxLayout(group))
            group.layout().addWidget(canvas, 1)
        return canvas

    def _cleanup_rubber_bands(self):
        for band in (self._subject_band, self._abutter_band):
            if band is not None and not sip.isdeleted(band):
                band.reset()

    def _init_editable_combos(self):
        defaults = {'state': ['ME', 'NH', 'MA', 'VT', 'CT', 'RI']}
        for field in ('folder_type', 'job_type', 'state'):
            combo = self.dialog.findChild(QComboBox, field)
            if combo is None:
                continue
            values = set(defaults.get(field, []))
            idx = self.layer.fields().lookupField(field)
            if idx >= 0:
                values.update(self.text(v).strip() for v in self.layer.uniqueValues(idx) if self.text(v).strip())
            blocker = QSignalBlocker(combo)
            cur = combo.currentText()
            combo.clear()
            combo.addItem('')
            combo.addItems(sorted(values, key=str.casefold))
            combo.setCurrentText(cur)
            del blocker

    @staticmethod
    def set_required_missing(widget, missing):
        if widget is None or sip.isdeleted(widget):
            return
        widget.setProperty('requiredMissing', missing)
        widget.style().unpolish(widget)
        widget.style().polish(widget)
        widget.update()

    def refresh_required_highlights(self, *_):
        for w in self.required_widgets.values():
            if not sip.isdeleted(w):
                txt = w.currentText().strip() if isinstance(w, QComboBox) else w.text().strip()
                self.set_required_missing(w, not bool(txt))
        self.set_required_missing(self.folder_contact, self.folder_contacts_loaded and QgsVariantUtils.isNull(self.folder_contact.currentData()))

    @staticmethod
    def _status_category(col):
        return STATUS_COLUMN_CATEGORIES.get(str(col).lower(), 'blue') if col else ''

    @classmethod
    def _status_icon(cls, col):
        category = cls._status_category(col) or 'blue'
        pm = QPixmap(10, 10)
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setBrush(QColor(STATUS_CATEGORY_COLORS[category][0]))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(1, 1, 8, 8)
        p.end()
        return QIcon(pm)

    def _apply_status_style(self, col):
        self.status_selector.setProperty('statusCategory', self._status_category(col))
        self.status_selector.style().unpolish(self.status_selector)
        self.status_selector.style().polish(self.status_selector)
        self.status_selector.update()

    def _add_status_option(self, value, label):
        self.status_selector.addItem(self._status_icon(value), label, value)
        category = self._status_category(value) or 'blue'
        index = self.status_selector.count() - 1
        self.status_selector.setItemData(index, QColor(STATUS_CATEGORY_COLORS[category][1]), Qt.ItemDataRole.BackgroundRole)
        self.status_selector.setItemData(index, QColor(STATUS_TEXT_COLOR), Qt.ItemDataRole.ForegroundRole)

    def fill_from_geometry(self):
        if not self.form.editable():
            QMessageBox.information(self.dialog, 'Spatial Auto-Fill', 'Enable editing on the jobs layer first.')
            return
        feature = self.form.currentFormFeature()
        geom = feature.geometry() if feature.isValid() else QgsGeometry()
        if geom.isNull() or geom.isEmpty():
            QMessageBox.warning(self.dialog, 'Spatial Auto-Fill', 'This job feature has no geometry.')
            return
        da = QgsDistanceArea()
        da.setSourceCrs(self.layer.crs(), QgsProject.instance().transformContext())
        da.setEllipsoid(QgsProject.instance().ellipsoid())
        self._set_field_value('area', f"{da.convertAreaMeasurement(da.measureArea(geom), QgsUnitTypes.AreaUnit.AreaAcres):.2f}")
        self._set_field_value('perimeter', f"{da.convertLengthMeasurement(da.measurePerimeter(geom), QgsUnitTypes.DistanceUnit.DistanceFeet):.2f}")
        pt = QgsCoordinateTransform(self.layer.crs(), QgsCoordinateReferenceSystem('EPSG:4326'), QgsProject.instance()).transform(geom.pointOnSurface().asPoint())
        self._set_field_value('lat_lon', f'{pt.y():.6f}, {pt.x():.6f}')
        parcel_layers = QgsProject.instance().mapLayersByName('parcels')
        if len(parcel_layers) == 1 and isinstance(parcel_layers[0], QgsVectorLayer):
            parcels = parcel_layers[0]
            sg = QgsGeometry(geom)
            sg.transform(QgsCoordinateTransform(self.layer.crs(), parcels.crs(), QgsProject.instance()))
            matches = [p for p in parcels.getFeatures(QgsFeatureRequest().setFilterRect(sg.boundingBox())) if p.geometry().intersects(sg)]
            if matches:
                best = max(matches, key=lambda p: p.geometry().intersection(sg).area())
                fmap = {'map_bk_lot': ('map_bk_lot', 'mbl', 'parcel_id'), 'town': ('town', 'municipality', 'city'), 'county': ('county',), 'state': ('state',), 'zip': ('zip', 'zipcode', 'zip_code'), 'locus_addr': ('locus_addr', 'locusaddress', 'address', 'site_addr')}
                for target, cands in fmap.items():
                    cw = self.dialog.findChild((QLineEdit, QComboBox), target)
                    if cw and (cw.currentText() if isinstance(cw, QComboBox) else cw.text()).strip():
                        continue
                    for cand in cands:
                        idx = best.fields().lookupField(cand)
                        if idx >= 0 and not QgsVariantUtils.isNull(best[idx]) and str(best[idx]).strip():
                            self._set_field_value(target, str(best[idx]).strip())
                            break

    def _set_field_value(self, field_name, value):
        w = self.dialog.findChild((QLineEdit, QComboBox), field_name)
        if isinstance(w, QLineEdit):
            w.setText(value)
        elif isinstance(w, QComboBox):
            w.setCurrentText(value)
        self.form.changeAttribute(field_name, value)

    def abutters_tab_changed(self, index):
        if self.pages.widget(index).objectName() == 'abuttersPage':
            self.refresh_abutters()

    def refresh_abutters(self):
        if any(sip.isdeleted(w) for w in (self.form, self.abutters_table, self.abutters_summary)):
            return
        self.abutters_table.setRowCount(0)
        self._abutter_geoms.clear()
        self._abutter_labels.clear()
        tab_index = self.pages.indexOf(self.abutters_page) if self.abutters_page is not None else 1
        try:
            current = self.form.currentFormFeature()
            if not current.isValid() or current.id() < 0 or current.fields().lookupField('job_id') < 0:
                raise RuntimeError('Save the job before viewing its abutters.')
            job_id = current['job_id']
            if QgsVariantUtils.isNull(job_id):
                raise RuntimeError('The displayed job has no job_id.')
            fields = ('map_bk_lot', 'owner1', 'addressee', 'locusaddress', 'mailingaddress', 'bookpage', 'own_street1', 'own_street2', 'own_city', 'own_state', 'own_zip')
            layer = self.get_layer('abutters', ('job_id',) + fields)
            if self.layer.providerType() == 'postgres':
                juri = QgsDataSourceUri(self.layer.dataProvider().dataSourceUri())
                auri = QgsDataSourceUri(layer.dataProvider().dataSourceUri())
                db = lambda u: (u.host(), u.port(), u.database(), u.service(), u.schema())
                if layer.providerType() != 'postgres' or db(juri) != db(auri) or auri.table() != 'abutters':
                    raise RuntimeError('Abutters must come from the same PostgreSQL schema and database as jobs.')
            req = QgsFeatureRequest().setFilterExpression('"job_id" = {}'.format(QgsExpression.quotedValue(job_id))).setSubsetOfAttributes(list(fields), layer.fields())
            rows = sorted(layer.getFeatures(req), key=lambda r: (self.text(r['owner1']).casefold(), self.text(r['map_bk_lot'])))
            parcel_geom_by_mbl = {}
            pl = QgsProject.instance().mapLayersByName('parcels')
            parcels = pl[0] if len(pl) == 1 and isinstance(pl[0], QgsVectorLayer) else None
            if parcels is not None:
                mf = next((f for f in ('map_bk_lot', 'mbl', 'parcel_id') if parcels.fields().lookupField(f) >= 0), None)
                if mf:
                    mbls = {self.text(r['map_bk_lot']).strip() for r in rows if (not r.hasGeometry() or r.geometry().isEmpty()) and self.text(r['map_bk_lot']).strip()}
                    if mbls:
                        for pf in parcels.getFeatures(QgsFeatureRequest().setFilterExpression('"{}" IN ({})'.format(mf, ', '.join(QgsExpression.quotedValue(m) for m in mbls)))):
                            k = self.text(pf[mf]).strip()
                            if k and pf.hasGeometry() and not pf.geometry().isEmpty():
                                g = QgsGeometry(pf.geometry())
                                if parcels.crs() != self.layer.crs():
                                    g.transform(QgsCoordinateTransform(parcels.crs(), self.layer.crs(), QgsProject.instance()))
                                parcel_geom_by_mbl[k] = g
            self.pages.setTabText(tab_index, f'Abutters ({len(rows)})')
            self.abutters_table.setRowCount(len(rows))
            for idx, row in enumerate(rows):
                g = QgsGeometry(row.geometry()) if row.hasGeometry() and not row.geometry().isEmpty() else QgsGeometry()
                if not g.isEmpty() and layer.crs() != self.layer.crs():
                    g.transform(QgsCoordinateTransform(layer.crs(), self.layer.crs(), QgsProject.instance()))
                if g.isEmpty():
                    g = parcel_geom_by_mbl.get(self.text(row['map_bk_lot']).strip(), QgsGeometry())
                self._abutter_geoms[row.id()] = g
                owner = self.text(row['owner1']).strip()
                self._abutter_labels[row.id()] = '\n'.join(['SELECTED ABUTTER'] + ([owner] if owner else []))
                mailing = self.text(row['mailingaddress']).strip() or ', '.join(self.text(row[n]).strip() for n in ('own_street1', 'own_street2', 'own_city', 'own_state', 'own_zip') if self.text(row[n]).strip())
                vals = [self.text(row[n]) for n in fields[:6]]
                vals[4] = mailing
                for col, val in enumerate(vals):
                    item = QTableWidgetItem(val)
                    if col == 0:
                        item.setData(Qt.ItemDataRole.UserRole, row.id())
                    item.setToolTip(val)
                    self.abutters_table.setItem(idx, col, item)
            self.abutters_summary.setText(f'{len(rows)} abutter(s) for job {job_id}. Click a row to preview its parcel.')
            self.setup_abutter_preview_canvas()
        except RuntimeError as error:
            self.pages.setTabText(tab_index, 'Abutters')
            self.abutters_table.setRowCount(0)
            self.abutters_summary.setText(str(error))
            for band in (self._subject_band, self._abutter_band):
                if band is not None and not sip.isdeleted(band):
                    band.reset(Qgis.GeometryType.Polygon)
            for label in (self._subject_label, self._abutter_label):
                if label is not None and not sip.isdeleted(label):
                    label.set_content(None, '')
            QgsMessageLog.logMessage('Job abutters: {}'.format(error), 'sGIS', level=Qgis.Warning)

    @staticmethod
    def _preview_context_layer(source, kind):
        layer = source.clone()
        if not layer.isValid():
            raise RuntimeError('Could not load {} for the abutters preview.'.format(source.name()))
        if kind == 'parcels':
            symbol = QgsFillSymbol.createSimple({'color': '13,17,23,0', 'outline_color': '64,79,98,255', 'outline_width': '0.35'})
            candidates = ()
        else:
            symbol = QgsLineSymbol.createSimple({'line_color': '86,99,114,255', 'line_width': '0.65'})
            candidates = ('ST_FULLNAME', 'MAP_LABEL', 'RDNAME', 'ST_NAME')
        layer.setRenderer(QgsSingleSymbolRenderer(symbol))
        field = next((name for name in candidates if layer.fields().lookupField(name) >= 0), None)
        layer.setLabelsEnabled(bool(field))
        if field:
            settings = QgsPalLayerSettings()
            settings.fieldName = field
            settings.placement = Qgis.LabelPlacement.Line
            text_format = QgsTextFormat()
            text_format.setSize(8)
            text_format.setColor(QColor('#aab4c0'))
            settings.setFormat(text_format)
            layer.setLabeling(QgsVectorLayerSimpleLabeling(settings))
        return layer

    def _configure_preview_layers(self):
        project = QgsProject.instance()
        sources = []
        for name, kind in (('Maine NG911 Roads', 'roads'), ('parcels', 'parcels')):
            matches = project.mapLayersByName(name)
            if len(matches) == 1 and isinstance(matches[0], QgsVectorLayer) and matches[0].isValid():
                sources.append((matches[0], kind))
        source_ids = tuple((layer.id(), kind) for layer, kind in sources)
        errors = []
        if source_ids != self._preview_sources:
            layers = []
            for layer, kind in sources:
                try:
                    layers.append(self._preview_context_layer(layer, kind))
                except RuntimeError as error:
                    errors.append(str(error))
                    QgsMessageLog.logMessage('Abutters preview: {}'.format(error), 'sGIS', level=Qgis.Warning)
            self.abutter_canvas.setLayers(layers)
            self._preview_layers = layers
            self._preview_sources = source_ids if not errors else None
        hint = self.dialog.findChild(QLabel, 'preview_hint')
        if hint is not None:
            text = 'Click an abutter row to highlight (Green: Subject Job, Blue: Selected Abutter).'
            if not any(kind == 'parcels' for _, kind in sources):
                text += ' Load a valid parcels layer to show surrounding parcels.'
            if errors:
                text += ' ' + ' '.join(errors)
            hint.setText(text)

    def setup_abutter_preview_canvas(self):
        if self.abutter_canvas is None or sip.isdeleted(self.abutter_canvas):
            return
        self.abutter_canvas.setCanvasColor(QColor('#0d1117'))
        self.abutter_canvas.setDestinationCrs(self.layer.crs())
        self._configure_preview_layers()
        if self._subject_band is None or sip.isdeleted(self._subject_band):
            self._subject_band = QgsRubberBand(self.abutter_canvas, Qgis.GeometryType.Polygon)
            self._subject_band.setColor(QColor(46, 160, 67, 85))
            self._subject_band.setStrokeColor(QColor('#3fb950'))
            self._subject_band.setWidth(2)
        if self._abutter_band is None or sip.isdeleted(self._abutter_band):
            self._abutter_band = QgsRubberBand(self.abutter_canvas, Qgis.GeometryType.Polygon)
            self._abutter_band.setColor(QColor(56, 139, 253, 95))
            self._abutter_band.setStrokeColor(QColor('#58a6ff'))
            self._abutter_band.setWidth(3)
        if self._subject_label is None:
            self._subject_label = PreviewLabel(self.abutter_canvas, '#3fb950')
            self._abutter_label = PreviewLabel(self.abutter_canvas, '#58a6ff')
        if self._preview_decorations is None:
            self._preview_decorations = PreviewDecorations(self.abutter_canvas)
        feature = self.form.currentFormFeature()
        sg = feature.geometry()
        if sg and not sg.isEmpty():
            self._subject_band.setToGeometry(sg, self.layer)
            job_number = self.text(feature['job_number']).strip() if feature.fields().lookupField('job_number') >= 0 else ''
            self._subject_label.set_content(sg, '\n'.join(['SUBJECT'] + ([job_number] if job_number else [])))
        else:
            self._subject_band.reset(Qgis.GeometryType.Polygon)
            self._subject_label.set_content(None, '')
        self.abutter_selection_changed()

    def abutter_selection_changed(self):
        if self.abutter_canvas is None or self._abutter_band is None:
            return
        row = self.abutters_table.currentRow()
        item = self.abutters_table.item(row, 0) if row >= 0 else None
        key = item.data(Qt.ItemDataRole.UserRole) if item is not None else None
        geom = self._abutter_geoms.get(key)
        if geom is None or geom.isEmpty():
            self._abutter_band.reset(Qgis.GeometryType.Polygon)
            if self._abutter_label is not None:
                self._abutter_label.set_content(None, '')
            self.pan_to_subject()
            return
        self._abutter_band.setToGeometry(geom, self.layer)
        if self._abutter_label is not None:
            self._abutter_label.set_content(geom, self._abutter_labels.get(key, 'SELECTED ABUTTER'))
        self.zoom_to_selected_abutter()

    def zoom_to_selected_abutter(self):
        if self.abutter_canvas is None or self._abutter_band is None:
            return
        rect = self._abutter_band.asGeometry().boundingBox()
        subj = self.form.currentFormFeature().geometry()
        if subj and not subj.isEmpty():
            rect.combineExtentWith(subj.boundingBox())
        if not rect.isEmpty():
            rect.scale(1.25)
            self.abutter_canvas.setExtent(rect)
            self.abutter_canvas.refresh()

    def zoom_to_all_abutters(self):
        if self.abutter_canvas is None:
            return
        rect = self.form.currentFormFeature().geometry().boundingBox()
        for g in self._abutter_geoms.values():
            if g and not g.isEmpty():
                rect.combineExtentWith(g.boundingBox())
        if not rect.isEmpty():
            rect.scale(1.25)
            self.abutter_canvas.setExtent(rect)
            self.abutter_canvas.refresh()

    def pan_to_subject(self):
        if self.abutter_canvas is None:
            return
        subj = self.form.currentFormFeature().geometry()
        if subj and not subj.isEmpty():
            rect = subj.boundingBox()
            rect.scale(1.5)
            self.abutter_canvas.setExtent(rect)
            self.abutter_canvas.refresh()

    def _widgets_alive(self):
        widgets = [self.form, self.table, self.summary, self.folder_contact, self.status_selector,
                   self.status_hint] + list(self.buttons.values())
        return all(w is not None and not sip.isdeleted(w) for w in widgets)

    def status_layer(self):
        status = self.get_layer('job_status', ('job_id', 'highlighted_col'))
        if self.layer.providerType() != 'postgres' or status.providerType() != 'postgres':
            raise RuntimeError('Jobs and job_status must be PostgreSQL layers in the same database.')
        juri = QgsDataSourceUri(self.layer.dataProvider().dataSourceUri())
        suri = QgsDataSourceUri(status.dataProvider().dataSourceUri())
        db = lambda u: (u.host(), u.port(), u.database(), u.service())
        if db(juri) != db(suri) or juri.schema() != suri.schema() or juri.table() != 'jobs' or suri.table() != 'job_status':
            raise RuntimeError('Jobs and job_status must come from the same PostgreSQL schema and database.')
        return status

    def status_rows(self, status):
        req = QgsFeatureRequest().setFilterExpression('"job_id" = {}'.format(QgsExpression.quotedValue(self.job_id)))
        req.setFlags(Qgis.FeatureRequestFlag.NoGeometry)
        req.setSubsetOfAttributes(['job_id', 'highlighted_col'], status.fields())
        rows = list(status.getFeatures(req))
        if len(rows) > 1:
            raise RuntimeError('Multiple job_status records exist for this job; resolve them before editing status.')
        return rows

    def validate_status_job(self):
        if self.job_id is None or self.initial_feature.id() < 0:
            raise RuntimeError('Save the job before editing its linked status.')
        cur = self.form.currentFormFeature()
        if not cur.isValid() or cur.id() != self.initial_feature.id() or cur.fields().lookupField('job_id') < 0 or cur['job_id'] != self.job_id:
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
            if not status.isEditable():
                status.dataProvider().reloadData()
            rows = self.status_rows(status)
            columns = self.status_columns(status)
            for name in columns:
                self._add_status_option(name, name.replace('_', ' ').upper())
            value = None if not rows or QgsVariantUtils.isNull(rows[0]['highlighted_col']) else rows[0]['highlighted_col']
            if value is not None and value not in columns:
                self._add_status_option(value, '{} (NOT AN AVAILABLE COLUMN)'.format(str(value).upper()))
                self.status_selector.model().item(self.status_selector.findData(value)).setEnabled(False)
                hint = 'The saved highlighted column is not available. Select a checkbox column.'
                self.status_selector.setToolTip(hint)
                self.status_hint.setText(hint)
            else:
                hint = 'Edit Job saves or discards status changes with the job. In other forms, save or discard job_status edits separately in QGIS.'
                self.status_selector.setToolTip(hint)
                self.status_hint.setText(hint)
            self.status_selector.setCurrentIndex(self.status_selector.findData(value))
            self._apply_status_style(value)
            self.status_selector.setEnabled(self.form.editable())
        except RuntimeError as error:
            self.status_selector.setToolTip(str(error))
            self.status_hint.setText(str(error))
            self._apply_status_style(None)
            QgsMessageLog.logMessage('Job status: {}'.format(error), 'sGIS', level=Qgis.Warning)
        finally:
            del blocker

    @staticmethod
    def status_columns(status):
        return [f.name() for f in status.fields() if f.typeName().lower() in ('bool', 'boolean')]

    def status_changed(self, index):
        if not self._widgets_alive() or not self.form.editable():
            return
        try:
            self.validate_status_job()
            status = self.status_layer()
            rows = self.status_rows(status)
            value = self.status_selector.itemData(index)
            if value not in self.status_columns(status):
                raise RuntimeError('Select an available job_status checkbox column.')
            if rows and rows[0]['highlighted_col'] == value:
                return
            if not status.isEditable() and not status.startEditing():
                raise RuntimeError('Could not start editing job_status.')
            status.beginEditCommand('Change highlighted job status')
            try:
                if rows:
                    ok = status.changeAttributeValue(rows[0].id(), status.fields().lookupField('highlighted_col'), value)
                else:
                    feat = QgsVectorLayerUtils.createFeature(status)
                    feat['job_id'] = self.job_id
                    feat['highlighted_col'] = value
                    ok = status.addFeature(feat)
                if not ok:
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
        self.refresh_abutters()
        self.form.editableChanged.connect(self.refresh_status)
        buttons = form.findChild(QDialogButtonBox)
        if buttons is None:
            return
        try:
            buttons.accepted.disconnect()
        except TypeError:
            btn = buttons.button(QDialogButtonBox.StandardButton.Ok)
            if btn is not None:
                btn.setEnabled(False)
            msg = 'Cannot connect job form validation; the form cannot be saved safely.'
            QgsMessageLog.logMessage(msg, 'sGIS', level=Qgis.Critical)
            QMessageBox.critical(self.dialog, 'Job Form', msg)
            return
        def accept():
            if form.editable():
                from sgis_plugin.exporters.sgis_outputs import folder_face_details
                try:
                    folder_face_details(form.currentFormFeature())
                except RuntimeError as error:
                    self.show_error(error)
                    return
            w = form.window()
            w.accept() if isinstance(w, QDialog) else form.save()
        buttons.accepted.connect(accept)
        QShortcut(QKeySequence('Ctrl+Return'), form).activated.connect(accept)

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
        missing = [f for f in fields if layer.fields().lookupField(f) < 0]
        if missing:
            raise RuntimeError('The {} layer is missing fields: {}.'.format(name, ', '.join(missing)))
        return layer

    def layers(self):
        return (
            self.get_layer('contacts', ('contact_id', 'contact_name', 'contact_role', 'email', 'phone')),
            self.get_layer('job_contacts', ('job_id', 'contact_id', 'is_client', 'contact_role')),
        )

    def job_links(self, links):
        req = QgsFeatureRequest().setFilterExpression('"job_id" = {}'.format(QgsExpression.quotedValue(self.job_id))).setFlags(Qgis.FeatureRequestFlag.NoGeometry)
        return list(links.getFeatures(req))

    @staticmethod
    def linked_contacts(contacts, rows):
        cids = {r['contact_id'] for r in rows if not QgsVariantUtils.isNull(r['contact_id'])}
        if not cids:
            return {}
        req = QgsFeatureRequest().setFilterExpression('"contact_id" IN ({})'.format(', '.join(QgsExpression.quotedValue(c) for c in cids))).setFlags(Qgis.FeatureRequestFlag.NoGeometry).setSubsetOfAttributes(['contact_id', 'contact_name', 'contact_role', 'email', 'phone'], contacts.fields())
        return {f['contact_id']: f for f in contacts.getFeatures(req)}

    def verify_link_targets(self, links, contacts, contact_id):
        if any(l.providerType() != 'postgres' for l in (self.layer, contacts, links)):
            raise RuntimeError('Jobs, contacts and job_contacts must be PostgreSQL layers to verify the link.')
        luri, juri, curi = [QgsDataSourceUri(x.dataProvider().dataSourceUri()) for x in (links, self.layer, contacts)]
        for u in (juri, curi):
            if (u.host(), u.port(), u.database(), u.service()) != (luri.host(), luri.port(), luri.database(), luri.service()):
                raise RuntimeError('The jobs, contacts and job_contacts layers do not use the same PostgreSQL database. Check their sources before linking.')
        provider = QgsProviderRegistry.instance().providerMetadata('postgres')
        if provider is None:
            raise RuntimeError('The PostgreSQL provider is unavailable; the contact link was not added.')
        try:
            conn = provider.createConnection(luri.connectionInfo(False), {})
            if conn is None:
                raise RuntimeError('Could not open the job_contacts database connection.')
            sql = ("SELECT src.attname, ns.nspname, ref.relname, dst.attname FROM pg_catalog.pg_constraint c "
                   "JOIN pg_catalog.pg_class rel ON rel.oid = c.conrelid JOIN pg_catalog.pg_namespace rns ON rns.oid = rel.relnamespace "
                   "JOIN pg_catalog.pg_class ref ON ref.oid = c.confrelid JOIN pg_catalog.pg_namespace ns ON ns.oid = ref.relnamespace "
                   "JOIN pg_catalog.pg_attribute src ON src.attrelid = rel.oid AND src.attnum = c.conkey[1] "
                   "JOIN pg_catalog.pg_attribute dst ON dst.attrelid = ref.oid AND dst.attnum = c.confkey[1] "
                   "WHERE c.contype = 'f' AND cardinality(c.conkey) = 1 AND rns.nspname = {} AND rel.relname = {} AND src.attname IN ('job_id', 'contact_id')").format(QgsExpression.quotedString(luri.schema()), QgsExpression.quotedString(luri.table()))
            refs = conn.executeSql(sql)
            for src, u, key, val in (('job_id', juri, 'job_id', self.job_id), ('contact_id', curi, 'contact_id', contact_id)):
                m = [r for r in refs if r[0] == src]
                if len(m) != 1 or tuple(m[0][1:]) != (u.schema(), u.table(), key):
                    raise RuntimeError('The {} layer does not match the job_contacts {} foreign key. Check layer sources and database constraints.'.format('jobs' if src == 'job_id' else 'contacts', src))
                if src == 'contact_id' and contact_id is None:
                    continue
                if QgsVariantUtils.isNull(val):
                    raise RuntimeError('The selected {} has no saved identifier.'.format(src))
                if not conn.executeSql('SELECT 1 FROM {}.{} WHERE {} = {} LIMIT 1'.format(QgsExpression.quotedColumnRef(u.schema()), QgsExpression.quotedColumnRef(u.table()), QgsExpression.quotedColumnRef(key), QgsExpression.quotedValue(val))):
                    raise RuntimeError('The selected {} ({} {}) is not visible in the job_contacts database. Save the {} record first, then reopen the job form and retry. No contact link was added.'.format('job' if src == 'job_id' else 'contact', key, val, 'job' if src == 'job_id' else 'contact'))
        except Exception as error:
            raise RuntimeError('Cannot verify contact link: {}'.format(error)) from error

    @staticmethod
    def text(value):
        return '' if QgsVariantUtils.isNull(value) else str(value)

    def role_combo(self, parent, contacts, links, current=''):
        roles = {self.text(f['contact_role']).strip() for l in (contacts, links) for f in l.getFeatures() if self.text(f['contact_role']).strip()}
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
        ff = self.form.currentFormFeature()
        if ff.isValid() and ff.fields().lookupField('folder_contact_id') >= 0:
            return ff['folder_contact_id']
        if self.initial_feature is not None and self.initial_feature.isValid() and self.initial_feature.fields().lookupField('folder_contact_id') >= 0:
            return self.initial_feature['folder_contact_id']
        fid = ff.id() if ff.isValid() else (self.initial_feature.id() if self.initial_feature is not None else -1)
        if fid is not None and fid >= 0 and self.layer is not None:
            full = self.layer.getFeature(fid)
            if full.isValid() and full.fields().lookupField('folder_contact_id') >= 0:
                return full['folder_contact_id']
        return None

    def folder_contact_changed(self, index):
        if self._widgets_alive() and self.form.editable():
            self.form.changeAttribute('folder_contact_id', self.folder_contact.itemData(index))

    def refresh_folder_contacts(self, contacts, rows):
        if not self._widgets_alive():
            return
        cur = self.current_folder_contact_id()
        lids = {l['contact_id'] for l in rows}
        avail = sorted([c for c in contacts.values() if c['contact_id'] in lids and self.text(c['contact_name']).strip()], key=lambda c: self.text(c['contact_name']).casefold())
        blocker = QSignalBlocker(self.folder_contact)
        self.folder_contact.clear()
        self.folder_contact.addItem('Select a linked contact' if avail else 'Link a contact to this job first', None)
        for c in avail:
            self.folder_contact.addItem('{} (ID {})'.format(self.text(c['contact_name']), c['contact_id']), c['contact_id'])
        self.folder_contact.setCurrentIndex(next((i for i in range(1, self.folder_contact.count()) if str(self.folder_contact.itemData(i)) == self.text(cur)), 0))
        self.folder_contact.setEnabled(self.form.editable() and bool(avail))
        del blocker
        if hasattr(self, 'required_widgets'):
            self.folder_contacts_loaded = True
            self.refresh_required_highlights()

    def refresh(self):
        if not self._widgets_alive():
            return
        self.table.setRowCount(0)
        self.summary.setStyleSheet('color: #e3b341; background: #292211; padding: 12px; border-radius: 6px;')
        if self.job_id is None:
            self.refresh_folder_contacts({}, [])
            self.set_required_missing(self.buttons.get('primary_contact'), True)
            self.summary.setText('Save the job before managing its contacts.')
            for b in self.buttons.values():
                b.setEnabled(False)
            return
        try:
            contacts, links = self.layers()
            rows = self.job_links(links)
            cbyid = self.linked_contacts(contacts, rows)
            self.refresh_folder_contacts(cbyid, rows)
            clinks = [l for l in rows if not QgsVariantUtils.isNull(l['is_client']) and bool(l['is_client'])]
            cids = {l.id() for l in clinks}
            rows.sort(key=lambda l: (l.id() not in cids, self.text(cbyid[l['contact_id']]['contact_name']).casefold() if l['contact_id'] in cbyid else ''))
            for r, l in enumerate(rows):
                c = cbyid.get(l['contact_id'])
                isc = l.id() in cids
                vals = ['CLIENT' if isc else 'CONTACT', self.text(c['contact_name']) if c else 'Missing contact {}'.format(l['contact_id']), self.text(l['contact_role']) or (self.text(c['contact_role']) if c else ''), self.text(c['email']) if c else '', self.text(c['phone']) if c else '']
                self.table.insertRow(r)
                for col, val in enumerate(vals):
                    item = QTableWidgetItem(val)
                    if col == 0:
                        item.setData(Qt.ItemDataRole.UserRole, l.id())
                    if isc:
                        item.setBackground(QBrush(QColor('#153d2a')))
                        item.setForeground(QBrush(QColor('#a7f3c1')))
                        f = item.font()
                        f.setBold(True)
                        item.setFont(f)
                        item.setToolTip('CLIENT - primary contact for this job')
                    self.table.setItem(r, col, item)
            client = cbyid.get(clinks[0]['contact_id']) if len(clinks) == 1 else None
            cname = self.text(client['contact_name']).strip() if client is not None else ''
            self.set_required_missing(self.buttons.get('primary_contact'), not bool(cname))
            if cname:
                details = [self.text(client[f]).strip() for f in ('email', 'phone')]
                self.summary.setText('CLIENT  |  {}\n{}'.format(cname, '  |  '.join(v for v in details if v) or '{} linked contact(s)'.format(len(rows))))
                self.summary.setStyleSheet('color: #a7f3c1; background: #153d2a; border: 1px solid #238636; padding: 12px; border-radius: 6px; font-weight: 600;')
            else:
                self.summary.setText('{} linked contact(s) | {}'.format(len(rows), 'Multiple CLIENT contacts: select one and choose Set CLIENT.' if len(clinks) > 1 else 'Select a named contact and choose Set CLIENT.'))
            for b in self.buttons.values():
                b.setEnabled(True)
        except RuntimeError as error:
            self.refresh_folder_contacts({}, [])
            self.summary.setText(str(error))
            QgsMessageLog.logMessage(str(error), 'sGIS', level=Qgis.Warning)
            for b in self.buttons.values():
                b.setEnabled(False)

    def selected_link(self, links):
        row = self.table.currentRow()
        item = self.table.item(row, 0) if row >= 0 else None
        if item is None:
            raise RuntimeError('Select a contact first.')
        link = links.getFeature(item.data(Qt.ItemDataRole.UserRole))
        if not link.isValid() or link['job_id'] != self.job_id:
            raise RuntimeError('The selected contact link is no longer available. Refresh the form.')
        return link

    def edit_layer(self, layer, desc, op):
        if not layer.isEditable() and not layer.startEditing():
            raise RuntimeError('Could not start editing {}.'.format(layer.name()))
        layer.beginEditCommand(desc)
        try:
            op()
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
            iface.showAttributeTable(self.layers()[0])
        except RuntimeError as error:
            self.show_error(error)

    @staticmethod
    def sql_text(value):
        return 'NULL' if not value else "E'{}'".format(value.replace('\\', '\\\\').replace("'", "''"))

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
            name, email, phone = QLineEdit(choice), QLineEdit(choice), QLineEdit(choice)
            missing = [f for f, _ in CONTACT_DETAIL_FIELDS if contacts.fields().lookupField(f) < 0]
            if missing:
                raise RuntimeError('The contacts layer is missing fields: {}. Apply the YellowSheet migration and reload the layer fields.'.format(', '.join(missing)))
            details = {f: QLineEdit(choice) for f, _ in CONTACT_DETAIL_FIELDS}
            role, job_role = self.role_combo(choice, contacts, links), self.role_combo(choice, contacts, links)
            role.currentTextChanged.connect(job_role.setCurrentText)
            for lbl, w in (('Name', name), ('Email', email), ('Primary Phone', phone)):
                layout.addRow(lbl, w)
            for f, lbl in CONTACT_DETAIL_FIELDS:
                layout.addRow(lbl, details[f])
            layout.addRow('Default role', role)
            layout.addRow('Job role', job_role)
            layout.addRow(QLabel('The contact and job link are saved immediately, even if the job form is cancelled.', choice))
            btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel, choice)
            btns.accepted.connect(choice.accept)
            btns.rejected.connect(choice.reject)
            layout.addRow(btns)
            while choice.exec():
                vals = {'contact_name': name.text().strip(), 'email': email.text().strip(), 'phone': phone.text().strip(), 'contact_role': role.currentText().strip()}
                vals.update({f: w.text().strip() for f, w in details.items()})
                try:
                    if not vals['contact_name']:
                        raise RuntimeError('Enter a contact name.')
                    for f, v in vals.items():
                        self.check_field_length(contacts, f, v, f.replace('_', ' ').capitalize())
                    jrole = job_role.currentText().strip()
                    self.check_field_length(links, 'contact_role', jrole, 'Job role')
                except RuntimeError as error:
                    QMessageBox.warning(choice, 'Create Contact', str(error))
                    continue
                break
            else:
                return
            if contacts.isModified() or links.isModified():
                raise RuntimeError('Contacts or job_contacts edits changed while the dialog was open. Save or discard them and retry.')
            curi, luri = QgsDataSourceUri(contacts.dataProvider().dataSourceUri()), QgsDataSourceUri(links.dataProvider().dataSourceUri())
            q = QgsExpression.quotedColumnRef
            sql = 'WITH new_contact AS (INSERT INTO {}.{} ({}) VALUES ({}) RETURNING contact_id), new_link AS (INSERT INTO {}.{} (job_id, contact_id, is_client, contact_role) SELECT {}, contact_id, FALSE, {} FROM new_contact RETURNING job_id, contact_id) SELECT job_id, contact_id FROM new_link'.format(
                q(curi.schema()), q(curi.table()), ', '.join(q(f) for f in vals), ', '.join(self.sql_text(v) for v in vals.values()), q(luri.schema()), q(luri.table()), self.job_id, self.sql_text(jrole))
            try:
                conn = QgsProviderRegistry.instance().providerMetadata('postgres').createConnection(luri.connectionInfo(False), {})
                if conn is None:
                    raise RuntimeError('Could not open the job_contacts database connection.')
                res = conn.executeSql(sql)
            except Exception as error:
                raise RuntimeError('Could not confirm saving the contact and job link. Check contacts and job_contacts before retrying: {}'.format(error)) from error
            if len(res) != 1 or result_invalid(res, self.job_id):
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
            existing = {l['contact_id'] for l in self.job_links(links)}
            avail = sorted([c for c in contacts.getFeatures() if c['contact_id'] not in existing], key=lambda c: self.text(c['contact_name']).casefold())
            if not avail:
                raise RuntimeError('No unlinked contacts are available. Create contacts in the contacts layer first.')
            choice = QDialog(self.dialog)
            choice.setWindowTitle('Link Contact')
            layout = QFormLayout(choice)
            combo = QComboBox(choice)
            for c in avail:
                combo.addItem('{} (ID {})'.format(self.text(c['contact_name']), c['contact_id']), c['contact_id'])
            role = self.role_combo(choice, contacts, links, self.text(avail[0]['contact_role']).strip())
            combo.currentIndexChanged.connect(lambda i: role.setCurrentText(self.text(avail[i]['contact_role']).strip()) if 0 <= i < len(avail) else None)
            layout.addRow('Contact', combo)
            layout.addRow('Job role', role)
            btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel, choice)
            btns.accepted.connect(choice.accept)
            btns.rejected.connect(choice.reject)
            layout.addRow(btns)
            if not choice.exec():
                return
            rval = role.currentText().strip()
            self.check_field_length(links, 'contact_role', rval, 'Job role')
            cid = combo.currentData()
            self.verify_link_targets(links, contacts, cid)
            def add():
                ji, ci, ri = links.fields().lookupField('job_id'), links.fields().lookupField('contact_id'), links.fields().lookupField('contact_role')
                feat = QgsVectorLayerUtils.createFeature(links, attributes={ji: self.job_id, ci: cid, links.fields().lookupField('is_client'): False, ri: rval or None})
                if not feat.setAttribute(ji, self.job_id) or not feat.setAttribute(ci, cid) or feat[ji] != self.job_id or feat[ci] != cid:
                    raise RuntimeError('Could not set the selected job and contact identifiers on the link.')
                if not feat.setAttribute(ri, rval or None):
                    raise RuntimeError('Could not set the selected job role on the link.')
                if not links.addFeature(feat):
                    raise RuntimeError('Could not add the contact link for job ID {} and contact ID {}: {}'.format(self.job_id, cid, links.dataProvider().lastError()))
            self.edit_layer(links, 'Link job contact', add)
        except RuntimeError as error:
            self.show_error(error)

    def set_primary(self):
        try:
            _, links = self.layers()
            sel = self.selected_link(links)
            def update():
                idx = links.fields().lookupField('is_client')
                for l in self.job_links(links):
                    if not links.changeAttributeValue(l.id(), idx, l.id() == sel.id()):
                        raise RuntimeError('Could not update the primary client.')
            self.edit_layer(links, 'Set primary client', update)
        except RuntimeError as error:
            self.show_error(error)

    def edit_role(self):
        try:
            contacts, links = self.layers()
            sel = self.selected_link(links)
            choice = QDialog(self.dialog)
            choice.setWindowTitle('Job Contact Role')
            layout = QFormLayout(choice)
            role = self.role_combo(choice, contacts, links, self.text(sel['contact_role']).strip())
            layout.addRow('Role for this job', role)
            btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel, choice)
            btns.accepted.connect(choice.accept)
            btns.rejected.connect(choice.reject)
            layout.addRow(btns)
            if not choice.exec():
                return
            val = role.currentText().strip()
            self.check_field_length(links, 'contact_role', val, 'Job role')
            def update():
                if not links.changeAttributeValue(sel.id(), links.fields().lookupField('contact_role'), val or None):
                    raise RuntimeError('Could not update the job role.')
            self.edit_layer(links, 'Edit job contact role', update)
        except RuntimeError as error:
            self.show_error(error)

    def unlink_contact(self):
        try:
            _, links = self.layers()
            sel = self.selected_link(links)
            if QMessageBox.question(self.dialog, 'Unlink Contact', 'Remove this contact from the job? The contact record will not be deleted.', QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes:
                return
            def remove():
                if not links.deleteFeature(sel.id()):
                    raise RuntimeError('Could not remove the contact link.')
            self.edit_layer(links, 'Unlink job contact', remove)
        except RuntimeError as error:
            self.show_error(error)

def result_invalid(res, job_id):
    return res[0][0] != job_id or QgsVariantUtils.isNull(res[0][1])

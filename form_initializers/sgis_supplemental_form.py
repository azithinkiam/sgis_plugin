import os

from qgis.core import Qgis, QgsEditorWidgetSetup, QgsMessageLog, QgsVariantUtils
from qgis.gui import QgsDateTimeEdit
from qgis.PyQt.QtWidgets import QComboBox, QDateTimeEdit, QGridLayout, QLabel, QWidget


SUPPLEMENTAL_TYPES = ('D', 'R', 'P', 'H', 'T', 'M', 'O', 'Q', 'K', 'B', 'F')
DATE_FIELDS = ('date_requested', 'photo_date', 'pls_date', 'document_date', 'date_recorded')

# Each field appears once; the type expressions control its containing row.
FORM_FIELDS = (
    ('supp_number', 'Supplemental Number', None),
    ('supp_type', 'Supplemental Type', None),
    ('job_desc', 'Description', None),
    ('rev_no', 'Revision Number', 'PHTMKBF'),
    ('date_requested', 'Date Requested', 'DPHTMOQKBF'),
    ('photo_date', 'Photo Date', 'R'),
    ('job_type', 'Job Type', 'RPMKBF'),
    ('job_purpose', 'Job Purpose', 'RPMKBF'),
    ('document_type', 'Document Type', 'D'),
    ('design_type', 'Design Type', 'PM'),
    ('map_type', 'Map Type', 'HMQ'),
    ('map_purpose', 'Map Purpose', 'HMQ'),
    ('photo_purpose', 'Photo Purpose', 'R'),
    ('obtained_from', 'Obtained From', 'DRPHTMKBF'),
    ('client_name', 'Client Name', 'RPKBF'),
    ('owner_name', 'Owner Name', 'D'),
    ('surveyor_name', 'Surveyor', 'KBF'),
    ('author', 'Author', 'PHTM'),
    ('photographer', 'Photographer', 'R'),
    ('pls_no', 'PLS Number', 'KBF'),
    ('pls_date', 'PLS Date', 'KBF'),
    ('title', 'Title', 'PHQ'),
    ('scale', 'Scale', 'MQ'),
    ('media', 'Media', 'RTM'),
    ('quality', 'Quality', 'RTM'),
    ('color', 'Color', 'RTM'),
    ('document_date', 'Document Date', 'DPHTMQ'),
    ('date_recorded', 'Recorded Date', 'KBF'),
    ('planbook_page', 'Plan / Deed Book and Page', 'DPHKBF'),
    ('map_number', 'Map Number', 'TM'),
    ('record_jurisdiction', 'Recording Jurisdiction', 'DHTMKBF'),
    ('record_office', 'Recording Office', 'DHTMKBF'),
    ('recorded_by', 'Recorded By', 'DKBF'),
    ('locus_addr', 'Locus Address', 'PKBF'),
    ('town', 'Town', None),
    ('county', 'County', None),
    ('state', 'State', None),
    ('zipcode', 'ZIP Code', None),
    ('lat_lon', 'Latitude / Longitude', None),
    ('map_bk_lot', 'Map / Book / Lot', None),
    ('object_type', 'Object Type', None),
    ('perimeter', 'Perimeter', None),
    ('area', 'Area', None),
)

def formOpen(dialog, layer, feature):
    supp_type = dialog.findChild(QComboBox, 'supp_type')
    sections = getattr(dialog, '_sgis_supplemental_sections', None)
    if sections is None:
        sections = {}
        missing = []
        for name, _, types in FORM_FIELDS:
            widget = dialog.findChild(QWidget, name)
            label = dialog.findChild(QLabel, 'label_' + name)
            layout = widget.parentWidget().layout() if widget is not None and widget.parentWidget() is not None else None
            if widget is None or label is None or not isinstance(layout, QGridLayout):
                missing.append(name)
                continue
            widget_index = layout.indexOf(widget)
            if widget_index < 0 or layout.indexOf(label) < 0:
                missing.append(name)
                continue
            row, column, _, column_span = layout.getItemPosition(widget_index)
            sections.setdefault(layout, []).append((row, column, widget, label, types, column_span > 1))
        if supp_type is None or missing:
            message = 'Supplemental form is missing widgets or grid positions: {}'.format(
                ', '.join(missing + ([] if supp_type else ['supp_type'])))
            QgsMessageLog.logMessage(message, 'sGIS', level=Qgis.Warning)
            raise RuntimeError(message)
        for items in sections.values():
            items.sort(key=lambda item: (item[0], item[1]))
        dialog._sgis_supplemental_sections = sections

    def update_visibility(code):
        for layout, items in sections.items():
            visible_items = []
            for _, _, widget, label, types, wide in items:
                visible = types is None or code not in SUPPLEMENTAL_TYPES or code in types
                layout.removeWidget(widget)
                layout.removeWidget(label)
                widget.setVisible(visible)
                label.setVisible(visible)
                if visible:
                    visible_items.append((widget, label, wide))

            row = 0
            column = 0
            for position, (widget, label, wide) in enumerate(visible_items):
                if wide and column:
                    row += 1
                    column = 0
                last_in_row = position + 1 == len(visible_items) or visible_items[position + 1][2]
                span = 3 if wide or (column == 0 and last_in_row) else 1
                layout.addWidget(label, row, column)
                layout.addWidget(widget, row, column + 1, 1, span)
                if wide or column == 2 or span == 3:
                    row += 1
                    column = 0
                else:
                    column = 2
            layout.setColumnStretch(1, 1)
            layout.setColumnStretch(3, 1)
            layout.parentWidget().setVisible(bool(visible_items))

    def type_changed(_index):
        value = supp_type.currentData()
        code = '' if QgsVariantUtils.isNull(value) else str(value).strip().upper()
        update_visibility(code)

    previous_handler = getattr(dialog, '_sgis_supplemental_type_handler', None)
    if previous_handler is not None:
        supp_type.currentIndexChanged.disconnect(previous_handler)
    dialog._sgis_supplemental_type_handler = type_changed
    supp_type.currentIndexChanged.connect(type_changed)

    index = feature.fields().lookupField('supp_type')
    value = feature[index] if index >= 0 else None
    if not QgsVariantUtils.isNull(value) and str(value).strip().upper() in SUPPLEMENTAL_TYPES:
        update_visibility(str(value).strip().upper())
    else:
        type_changed(supp_type.currentIndex())

    for name in DATE_FIELDS:
        widget = dialog.findChild(QWidget, name)
        date_edit = widget if isinstance(widget, QDateTimeEdit) else (
            widget.findChild(QDateTimeEdit) if widget is not None else None)
        if date_edit is None:
            widget_type = widget.metaObject().className() if widget is not None else 'missing'
            message = 'Supplemental date field {} has no supported date editor ({}). Reapply configure_supplemental_form.'.format(name, widget_type)
            QgsMessageLog.logMessage(message, 'sGIS', level=Qgis.Warning)
            continue
        date_edit.setDisplayFormat('MM/dd/yyyy')
        date_edit.setCalendarPopup(True)
        tooltip = 'Enter a date or use the calendar.'
        if isinstance(date_edit, QgsDateTimeEdit):
            tooltip += ' Use the clear button to remove a date.'
        date_edit.setToolTip(tooltip)


def configure_supplemental_form(layer):
    if layer.isEditable():
        raise RuntimeError('Save or discard supplementals edits before configuring its form.')
    missing = [name for name, _, _ in FORM_FIELDS if layer.fields().lookupField(name) < 0]
    if missing:
        raise RuntimeError(
            'The supplementals layer is missing fields: {}. Reload its fields and check '
            'the database schema before configuring the form.'.format(', '.join(missing))
        )

    ui_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'forms', 'supplemental_custom.ui')
    if not os.path.isfile(ui_path):
        raise RuntimeError('Supplemental form not found: {}'.format(ui_path))
    config = layer.editFormConfig()
    config.setUiForm(ui_path)
    config.setLayout(Qgis.AttributeFormLayout.UiFile)
    config.setInitCodeSource(Qgis.AttributeFormPythonInitCodeSource.File)
    config.setInitFilePath(os.path.abspath(__file__))
    config.setInitFunction('formOpen')
    for name, label, _ in FORM_FIELDS:
        index = layer.fields().lookupField(name)
        layer.setFieldAlias(index, label)
        widget_type = 'DateTime' if name in DATE_FIELDS else 'TextEdit'
        if name in DATE_FIELDS:
            options = {'display_format': 'MM/dd/yyyy', 'calendar_popup': True, 'allow_null': True}
        else:
            options = {'IsMultiline': True} if name in ('job_desc', 'map_bk_lot') else {}
        layer.setEditorWidgetSetup(index, QgsEditorWidgetSetup(widget_type, options))

    layer.setEditorWidgetSetup(layer.fields().lookupField('supp_type'), QgsEditorWidgetSetup('ValueMap', {
        'map': [{code: code} for code in SUPPLEMENTAL_TYPES]
    }))
    config.setReadOnly(layer.fields().lookupField('supp_number'), True)
    layer.setEditFormConfig(config)

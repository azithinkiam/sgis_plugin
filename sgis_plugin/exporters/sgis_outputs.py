# printMapTable has been moved to a separate module.

import os
import sys
import shutil
import datetime
from time import perf_counter
from contextlib import contextmanager, ExitStack
from qgis.PyQt.QtWidgets import QAction, QMessageBox, QDialog, QCheckBox
from qgis.PyQt.QtGui import QIcon, QFont, QGuiApplication
from qgis.PyQt.QtCore import Qt, QRectF, QVariant
from qgis.core import (
    QgsProject, QgsMessageLog, Qgis, QgsPrintLayout, QgsUnitTypes, QgsLayoutSize,
    QgsLayoutItemMap, QgsLayoutItemLabel, QgsLayoutItemScaleBar, QgsLayoutExporter,
    QgsExpression, QgsFeatureRequest, QgsVectorLayer, QgsField, QgsVectorFileWriter,
    QgsCoordinateTransform, QgsCoordinateReferenceSystem, QgsWkbTypes, QgsProcessingFeedback,
    QgsProcessingContext, QgsProcessingFeatureSourceDefinition, QgsGeometry, QgsSymbol, QgsVariantUtils,
    QgsMapLayer, QgsMapLayerStyle, QgsRectangle, QgsLayerTreeGroup, QgsEditFormConfig,
    QgsTextFormat
)
from qgis import processing
from win32com import client
from pypdf import PdfWriter

from ..core.sgis_config import reportsPath, estimatesPath
from .sgis_excel_templates import ExcelTemplateError, load_output_template, save_output_workbook
from ..gui.sgis_job_folder_ui import get_jobs_root, jobFolders
from ..core.sgis_utils import get_output_job, resetLegend
from ..core.sgis_abutters import *
from ..core.sgis_relatedwork import *
from .sgis_printMapTable import ExcelPdfExporter, sgis_printMapTable
from ..gui.sgis_output_progress import output_progress, set_output_stage


class FolderFaceNeedsEditing(RuntimeError):
    """The selected job needs its folder-label details corrected."""


def _folder_face_layer(name, fields):
    layers = QgsProject.instance().mapLayersByName(name)
    if len(layers) != 1 or not isinstance(layers[0], QgsVectorLayer) or not layers[0].isValid():
        raise RuntimeError('Exactly one valid {} layer is required.'.format(name))
    layer = layers[0]
    if layer.subsetString():
        raise RuntimeError('Clear the {} layer filter before using folder labels.'.format(name))
    missing = [field for field in fields if layer.fields().lookupField(field) < 0]
    if missing:
        raise RuntimeError('The {} layer is missing fields: {}.'.format(name, ', '.join(missing)))
    return layer


def folder_face_contacts(job):
    fields = ('job_id', 'job_number', 'folder_contact_id', 'folder_type', 'job_type',
              'job_subtype', 'date_due', 'locus_addr', 'town', 'map_bk_lot')
    missing_fields = [name for name in fields if job.fields().lookupField(name) < 0]
    if missing_fields:
        raise RuntimeError('The jobs layer is missing fields: {}. Review the folder-label migration and reload the layer fields.'.format(', '.join(missing_fields)))
    missing = [name for name in fields if QgsVariantUtils.isNull(job[name]) or not str(job[name]).strip()]
    if missing:
        labels = ['Folder Name (select a linked job contact)' if name == 'folder_contact_id' else name
                  for name in missing]
        raise FolderFaceNeedsEditing('Complete the folder label fields before saving or generating a label: {}.'.format(', '.join(labels)))
    if str(job['date_due']) == '1900-01-01':
        raise FolderFaceNeedsEditing('Enter a valid due date for the folder label.')
    contacts = _folder_face_layer('contacts', ('contact_id', 'contact_name'))
    links = _folder_face_layer('job_contacts', ('job_id', 'contact_id', 'is_client'))
    contacts_by_id = {contact['contact_id']: contact for contact in contacts.getFeatures()}
    try:
        folder_contact_id = contacts.fields().field('contact_id').convertCompatible(job['folder_contact_id'])
    except ValueError as error:
        raise FolderFaceNeedsEditing('The Folder Name contact ID is invalid. Select a linked contact again.') from error
    selected = contacts_by_id.get(folder_contact_id)
    if selected is None or QgsVariantUtils.isNull(selected['contact_name']) or not str(selected['contact_name']).strip():
        raise FolderFaceNeedsEditing('Select an existing contact with a name for the folder label.')
    expression = '"job_id" = {}'.format(QgsExpression.quotedValue(job['job_id']))
    job_links = list(links.getFeatures(QgsFeatureRequest().setFilterExpression(expression)))
    if not any(link['contact_id'] == folder_contact_id for link in job_links):
        raise FolderFaceNeedsEditing('Select a linked job contact as the Folder Name. Use Link Existing to add a contact first.')
    primary = [link for link in job_links
               if not QgsVariantUtils.isNull(link['is_client']) and bool(link['is_client'])]
    if len(primary) != 1:
        raise FolderFaceNeedsEditing('Link a contact and select Set CLIENT before saving the job.')
    primary_contact = contacts_by_id.get(primary[0]['contact_id'])
    if (primary_contact is None or QgsVariantUtils.isNull(primary_contact['contact_name'])
            or not str(primary_contact['contact_name']).strip()):
        raise FolderFaceNeedsEditing('The primary contact is missing or has no name. Correct the job contact before saving.')
    return selected, primary_contact, primary[0]


def folder_face_details(job):
    folder_contact, primary_contact, _ = folder_face_contacts(job)
    return str(folder_contact['contact_name']).strip(), str(primary_contact['contact_name']).strip()


@contextmanager
def _output_step(stage):
    set_output_stage(stage)
    start = perf_counter()
    completed = False
    QgsMessageLog.logMessage('{} started'.format(stage), 'sGIS', level=Qgis.Info)
    try:
        yield
        completed = True
    finally:
        QgsMessageLog.logMessage('{} took {:.2f} seconds{}'.format(
            stage, perf_counter() - start, '' if completed else ' (interrupted)'),
            'sGIS', level=Qgis.Info)


def _load_map_print_style(layer, path):
    categories = (QgsMapLayer.StyleCategory.Symbology
                  | QgsMapLayer.StyleCategory.Labeling
                  | QgsMapLayer.StyleCategory.Rendering)
    message, loaded = layer.loadNamedStyle(path, categories=categories)
    if not loaded:
        message = 'Could not load print style for {}: {}'.format(layer.name(), message)
        QgsMessageLog.logMessage(message, 'sGIS', level=Qgis.Critical)
        raise RuntimeError(message)


@contextmanager
def _temporary_map_output(iface, layers):
    canvas = iface.mapCanvas()
    root = QgsProject.instance().layerTreeRoot()

    def nodes(group):
        for node in group.children():
            yield node
            if isinstance(node, QgsLayerTreeGroup):
                yield from nodes(node)

    def clear_filter(layer):
        if not layer.setSubsetString(''):
            message = 'Could not clear the filter for {}.'.format(layer.name())
            QgsMessageLog.logMessage(message, 'sGIS', level=Qgis.Critical)
            iface.messageBar().pushCritical('Map Output Cleanup', message)
            raise RuntimeError(message)
        QgsMessageLog.logMessage('Map output cleanup: {} layer is unfiltered.'.format(layer.name()),
                                 'sGIS', level=Qgis.Info)

    with ExitStack() as cleanup:
        with _output_step('Map output state snapshot'):
            cleanup.callback(canvas.refresh)
            cleanup.callback(iface.setActiveLayer, iface.activeLayer())
            cleanup.callback(canvas.setExtent, QgsRectangle(canvas.extent()))
            for node in nodes(root):
                cleanup.callback(node.setItemVisibilityChecked, node.itemVisibilityChecked())
            for layer in QgsProject.instance().mapLayers().values():
                if layer.name() in ('jobs', 'parcels', 'abutters') and layer not in layers:
                    cleanup.callback(layer.triggerRepaint)
                    cleanup.callback(clear_filter, layer)
            for layer in layers:
                style = QgsMapLayerStyle()
                style.readFromLayer(layer)
                cleanup.callback(layer.triggerRepaint)
                cleanup.callback(layer.selectByIds, list(layer.selectedFeatureIds()))
                cleanup.callback(clear_filter, layer)
                cleanup.callback(layer.setEditFormConfig, QgsEditFormConfig(layer.editFormConfig()))
                cleanup.callback(style.writeToLayer, layer)
        try:
            yield cleanup
        finally:
            with _output_step('Map output state restoration and temporary layer removal'):
                cleanup.close()


class sgis_printFolderLabel(object):
    def __init__(self, iface):
        # save reference to the QGIS interface
        self.iface = iface

    def __call__(self):
        self.action = QAction("PFL", self.iface.mainWindow())
        self.action.triggered.connect(self.run)
        self.action.trigger()

    def initGui(self):

        icon = QIcon(os.path.dirname(__file__) + "/icons/sgis_voronoi.png")

        self.action = QAction(icon, "PFL", self.iface.mainWindow())
        self.action.triggered.connect(self.run)
        self.action.trigger()
        self.iface.removeToolBarIcon(self.action)

    def edit_missing_details(self, feature, reason):
        layers = [self.vl]
        for name in ('contacts', 'job_contacts'):
            matches = QgsProject.instance().mapLayersByName(name)
            if len(matches) != 1 or not isinstance(matches[0], QgsVectorLayer) or not matches[0].isValid():
                raise RuntimeError('Exactly one valid {} layer is required to edit the job.'.format(name))
            layers.append(matches[0])
        editing = [layer.name() for layer in QgsProject.instance().mapLayers().values()
                   if isinstance(layer, QgsVectorLayer) and layer.isEditable()
                   and (layer in layers or layer.providerType() == 'postgres')]
        if editing:
            raise RuntimeError('Save or discard edits and stop editing PostgreSQL layers before updating the job for this output: {}.'.format(', '.join(editing)))

        QMessageBox.information(self.iface.mainWindow(), 'Folder Face Label',
                                '{}\n\nThe job form will open. Complete the required details and save to continue.'.format(reason))
        if not self.vl.startEditing():
            raise RuntimeError('Could not start editing the jobs layer.')
        accepted = self.iface.openFeatureForm(self.vl, feature, False, True)
        if not accepted:
            QgsMessageLog.logMessage('Folder face cancelled; any job and contact edits remain staged.', 'sGIS', level=Qgis.Info)
            self.iface.messageBar().pushWarning('Folder Face Label',
                                                'Output cancelled. Save or discard any staged job and contact edits in QGIS.')
            return None

        updated = self.vl.getFeature(feature.id())
        if not updated.isValid():
            raise RuntimeError('The edited job could not be found; no label was generated. Check staged edits.')
        folder_face_details(updated)
        for layer in (layers[1], layers[2], layers[0]):
            if layer.isEditable() and not layer.commitChanges():
                raise RuntimeError('Could not save {} edits: {}. No label was generated; earlier layer changes may already be saved. Check all edits before retrying.'.format(
                    layer.name(), '; '.join(layer.commitErrors())))
        updated = self.vl.getFeature(feature.id())
        if not updated.isValid():
            raise RuntimeError('The saved job could not be found; no label was generated.')
        folder_face_details(updated)
        return updated

    @output_progress('Generating Folder Face Label')
    def run(self):
        import datetime
        year = datetime.datetime.today().strftime('%Y')
        attribs = get_output_job(self.iface, self.run)
        if attribs is None:
            return
        self.vl = self.iface.activeLayer()

        try:
            try:
                folderName, primaryContact = folder_face_details(attribs)
            except FolderFaceNeedsEditing as error:
                attribs = self.edit_missing_details(attribs, str(error))
                if attribs is None:
                    return
                folderName, primaryContact = folder_face_details(attribs)
        except RuntimeError as error:
            QgsMessageLog.logMessage(str(error), 'sGIS', level=Qgis.Warning)
            QMessageBox.warning(self.iface.mainWindow(), 'Folder Face Label', str(error))
            return

        jobNo = attribs['job_number']
        map_bk_lot = str(attribs['map_bk_lot'])
        mbl = map_bk_lot.split('-')
        if len(mbl) == 2:
            map_bk_lot = 'Map ' + mbl[0].lstrip('0') + ', Lot ' + mbl[1].lstrip('0')
        elif len(mbl) == 3:
            map_bk_lot = 'Map ' + mbl[0].lstrip('0') + ', Lot ' + mbl[1].lstrip('0') + '-' + mbl[2].lstrip('0')
        date_due = attribs['date_due']
        if hasattr(date_due, 'toPyDate'):
            date_due = date_due.toPyDate()

        path = jobFolders(jobNo, self.iface)
        if path is None:
            return
        jipath = os.path.join(path, "Job_Info")

        try:
            wb, ws = load_output_template('folder_face.xlsx', 'face')
        except ExcelTemplateError as error:
            QgsMessageLog.logMessage(str(error), 'sGIS', level=Qgis.Critical)
            QMessageBox.critical(self.iface.mainWindow(), 'Folder Face Label', str(error))
            return

        ws['A1'] = folderName
        ws['A2'] = 'c/o: ' + primaryContact if folderName != primaryContact else ''
        ws['A3'] = ''
        ws['B1'] = attribs['folder_type']
        ws['A6'] = attribs['locus_addr']
        ws['A7'] = str(attribs['town']).upper()
        ws['A10'] = map_bk_lot
        ws['A12'] = '{} | {}'.format(attribs['job_type'], attribs['job_subtype'])
        ws['A15'] = jobNo
        ws['A20'] = date_due

        facefile = str(jipath) + "\\" + jobNo + "_FolderFaceLabel_" + datetime.datetime.today().strftime(
            '%Y.%m.%d') + ".xlsx"
        QgsMessageLog.logMessage('Saving file: ' + facefile + '...', 'sGIS', level=Qgis.Info)
        try:
            save_output_workbook(wb, facefile)
        except ExcelTemplateError as error:
            QgsMessageLog.logMessage(str(error), 'sGIS', level=Qgis.Critical)
            QMessageBox.critical(self.iface.mainWindow(), 'Folder Face Label', str(error))
            return
        resetLegend()


class sgis_printYellowSheet(object):

    def __init__(self, iface):
        # save reference to the QGIS interface
        self.iface = iface

    def initGui(self):

        self.action = QAction("PYS", self.iface.mainWindow())
        self.action.triggered.connect(self.run)
        self.action.trigger()

    @output_progress('Generating YellowSheet')
    def run(self):
        import datetime
        year = datetime.datetime.today().strftime('%Y')
        attribs = get_output_job(self.iface, self.run)
        if attribs is None:
            return
        self.vl = self.iface.activeLayer()

        def excel_value(feature, name):
            value = feature[name]
            if QgsVariantUtils.isNull(value):
                return ''
            if hasattr(value, 'toPyDate'):
                return value.toPyDate()
            if hasattr(value, 'toPyDateTime'):
                return value.toPyDateTime()
            return value

        try:
            folder_contact, primary_contact, primary_link = folder_face_contacts(attribs)
            job_fields = ('rev_no', 'lowtide', 'lowtide_hrs', 'zdistrict',
                          'date_recorded', 'recorded_by', 'planbook_page', 'job_desc')
            contact_fields = ('contact_addr', 'phone', 'phone_mobile', 'phone_home', 'phone_work',
                              'extension', 'email', 'email_secondary', 'contact_role')
            missing_fields = []
            for label, feature, fields in (('jobs', attribs, job_fields), ('contacts', primary_contact, contact_fields),
                                           ('job_contacts', primary_link, ('contact_role',))):
                missing_fields.extend('{}.{}'.format(label, name) for name in fields
                                      if feature.fields().lookupField(name) < 0)
            if missing_fields:
                raise RuntimeError('Missing YellowSheet fields: {}. Review sql\\add_job_yellowsheet_fields.sql and reload the layer fields.'.format(
                    ', '.join(missing_fields)))
            date_due = excel_value(attribs, 'date_due')
            jobNo = str(attribs['job_number'])
            revNo = excel_value(attribs, 'rev_no')
            folderName = str(folder_contact['contact_name']).strip()
            clientName = str(primary_contact['contact_name']).strip()
            folderType = str(attribs['folder_type'])
            clientRole = excel_value(primary_link, 'contact_role') or excel_value(primary_contact, 'contact_role')
            mail_addr = excel_value(primary_contact, 'contact_addr')
            locus_addr = excel_value(attribs, 'locus_addr')
            phone_mobile = excel_value(primary_contact, 'phone_mobile') or excel_value(primary_contact, 'phone')
            phone_home = excel_value(primary_contact, 'phone_home')
            phone_work = excel_value(primary_contact, 'phone_work')
            extension = excel_value(primary_contact, 'extension')
            email_primary = excel_value(primary_contact, 'email')
            email_secondary = excel_value(primary_contact, 'email_secondary')
            tide_value = str(excel_value(attribs, 'lowtide')).strip().lower()
            if tide_value not in ('', 't', 'true', '1', 'yes', 'y', 'f', 'false', '0', 'no', 'n'):
                raise RuntimeError('Enter a valid yes/no value for lowtide before generating the YellowSheet.')
            lowtide = 'YES' if tide_value in ('t', 'true', '1', 'yes', 'y') else ''
            lowtide_hrs = excel_value(attribs, 'lowtide_hrs') if lowtide else ''
            zoning_district = excel_value(attribs, 'zdistrict')
            town = excel_value(attribs, 'town')
            map_bk_lot = str(attribs['map_bk_lot'])
            mbl = map_bk_lot.split('-')
            if len(mbl) == 2:
                map_bk_lot = 'Map ' + mbl[0].lstrip('0') + ', Lot ' + mbl[1].lstrip('0')
            elif len(mbl) == 3:
                map_bk_lot = 'Map ' + mbl[0].lstrip('0') + ', Lot ' + mbl[1].lstrip('0') + '-' + mbl[2].lstrip('0')
            jobType = excel_value(attribs, 'job_type')
            jobSubType = excel_value(attribs, 'job_subtype')
            date_recorded = excel_value(attribs, 'date_recorded')
            if str(date_recorded) == '1900-01-01':
                date_recorded = ''
            recorded_by = excel_value(attribs, 'recorded_by')
            planbook_page = excel_value(attribs, 'planbook_page')
            job_desc = excel_value(attribs, 'job_desc')
        except RuntimeError as error:
            QgsMessageLog.logMessage(str(error), 'sGIS', level=Qgis.Warning)
            QMessageBox.warning(self.iface.mainWindow(), 'YellowSheet', str(error))
            return

        rate_rs = ''
        rate_cad = ''
        rate_fw = ''
        rate_misc = ''

        path = jobFolders(jobNo, self.iface)
        if path is None:
            return
        jipath = os.path.join(path, "Job_Info")

        from openpyxl import load_workbook
        from openpyxl.utils.exceptions import InvalidFileException
        from zipfile import BadZipFile

        from ..resource_paths import GIS_TEMPLATES_PATH

        fPath = GIS_TEMPLATES_PATH
        try:
            wb = load_workbook(fPath)
            if 'yellow' not in wb.sheetnames:
                wb.close()
                raise RuntimeError('The Excel template is missing the yellow worksheet.')
            for name in wb.sheetnames:
                if name != 'yellow':
                    wb.remove(wb[name])
            wb.active = 0
        except (OSError, InvalidFileException, BadZipFile, RuntimeError) as error:
            message = 'Cannot load YellowSheet template: {}'.format(error)
            QgsMessageLog.logMessage(message, 'sGIS', level=Qgis.Critical)
            QMessageBox.critical(self.iface.mainWindow(), 'YellowSheet', message)
            return

        try:
            ws2 = wb.active
            ws2['A1'] = 'Date Due: '
            ws2['B1'] = date_due
            ws2['A2'] = ''
            ws2['B2'] = ''
            ws2['I1'] = jobNo
            ws2['I2'] = revNo

            ws2['B4'] = folderName + ' (' + folderType + ')'
            ws2['B5'] = clientName
            ws2['B6'] = locus_addr
            ws2['F4'] = mail_addr
            ws2['B7'] = town
            ws2['B8'] = map_bk_lot
            ws2['F6'] = phone_mobile
            ws2['B9'] = clientRole
            ws2['B10'] = folderType
            ws2['C1'] = jobType
            ws2['C3'] = jobSubType
            ws2['B11'] = lowtide
            ws2['B12'] = lowtide_hrs
            ws2['C18'] = rate_rs
            ws2['C17'] = rate_cad
            ws2['C16'] = rate_fw
            ws2['C19'] = rate_misc

            ws2['F10'] = email_secondary
            ws2['F9'] = email_primary
            ws2['F7'] = '{} {}'.format(phone_work, extension).strip() if phone_work else ''
            ws2['F8'] = phone_home
            ws2['B32'] = date_recorded
            ws2['B33'] = recorded_by
            ws2['B34'] = planbook_page
            ws2['B36'] = zoning_district
            ws2['A39'] = job_desc

        except (TypeError, ValueError) as error:
            wb.close()
            message = 'Cannot fill YellowSheet cells: {}'.format(error)
            QgsMessageLog.logMessage(message, 'sGIS', level=Qgis.Critical)
            QMessageBox.critical(self.iface.mainWindow(), 'YellowSheet', message)
            return

        yellowfile = str(jipath) + "\\" + jobNo + "_YellowSheet_" + datetime.datetime.today().strftime(
            '%Y.%m.%d') + ".xlsx"
        QgsMessageLog.logMessage('Saving file: ' + yellowfile + '...', 'sGIS', level=Qgis.Info)
        try:
            save_output_workbook(wb, yellowfile)
        except ExcelTemplateError as error:
            QgsMessageLog.logMessage(str(error), 'sGIS', level=Qgis.Critical)
            QMessageBox.critical(self.iface.mainWindow(), 'YellowSheet', str(error))
            return
        finally:
            wb.close()
        resetLegend()

       
class sgis_printContacts(object):

    def __init__(self, iface):
        # save reference to the QGIS interface
        self.iface = iface

    def initGui(self):

        self.action = QAction("PC", self.iface.mainWindow())
        self.action.triggered.connect(self.run)
        self.action.trigger()

    def run(self):
        self.identContacts()
        #resetLegend()

    @output_progress('Generating Contacts')
    def identContacts(self):
        attribs = get_output_job(self.iface, self.identContacts)
        if attribs is None:
            return
        path = jobFolders(attribs['job_number'], self.iface)
        if path is None:
            return
        filename = '{}_Contacts_{}.xlsx'.format(
            attribs['job_number'], datetime.datetime.today().strftime('%Y.%m.%d'))
        try:
            self.generate_workbook(attribs, os.path.join(path, 'Job_Info', filename))
        except (RuntimeError, ExcelTemplateError, OSError) as error:
            QgsMessageLog.logMessage(str(error), 'sGIS', level=Qgis.Critical)
            QMessageBox.critical(self.iface.mainWindow(), 'Contacts', str(error))

    def generate_workbook(self, job, path):
        def layer_with_fields(name, fields):
            matches = QgsProject.instance().mapLayersByName(name)
            if len(matches) != 1 or not isinstance(matches[0], QgsVectorLayer) or not matches[0].isValid():
                raise RuntimeError('Exactly one valid {} layer is required for Contacts output.'.format(name))
            layer = matches[0]
            if layer.subsetString():
                raise RuntimeError('Clear the {} layer filter before generating Contacts output.'.format(name))
            missing = [field for field in fields if layer.fields().lookupField(field) < 0]
            if missing:
                raise RuntimeError('The {} layer is missing fields: {}.'.format(name, ', '.join(missing)))
            return layer

        def text(feature, field):
            value = feature[field]
            return '' if QgsVariantUtils.isNull(value) else str(value).strip()

        set_output_stage('Contacts: reading linked job contacts')
        contacts = layer_with_fields('contacts', (
            'contact_id', 'contact_name', 'contact_role', 'contact_addr', 'phone',
            'phone_mobile', 'phone_work', 'extension', 'phone_home', 'email', 'email_secondary'))
        links = layer_with_fields('job_contacts', ('job_id', 'contact_id', 'contact_role'))
        expression = '"job_id" = {}'.format(QgsExpression.quotedValue(job['job_id']))
        job_links = list(links.getFeatures(QgsFeatureRequest().setFilterExpression(expression)))
        contact_ids = {link['contact_id'] for link in job_links}
        contacts_by_id = {}
        if contact_ids:
            expression = '"contact_id" IN ({})'.format(', '.join(
                QgsExpression.quotedValue(contact_id) for contact_id in contact_ids))
            contacts_by_id = {contact['contact_id']: contact for contact in contacts.getFeatures(
                QgsFeatureRequest().setFilterExpression(expression))}
        missing_ids = contact_ids.difference(contacts_by_id)
        if missing_ids:
            raise RuntimeError('Linked contacts could not be found: {}.'.format(
                ', '.join(sorted(str(contact_id) for contact_id in missing_ids))))

        from openpyxl import load_workbook

        set_output_stage('Contacts: filling workbook')
        from ..resource_paths import GIS_TEMPLATES_PATH

        template = GIS_TEMPLATES_PATH
        with open(template, 'rb') as source:
            wb = load_workbook(source)
        try:
            if 'contacts' not in wb.sheetnames:
                raise RuntimeError('The Excel template is missing the contacts worksheet.')
            for name in list(wb.sheetnames):
                if name != 'contacts':
                    wb.remove(wb[name])
            wb.active = 0
            ws = wb['contacts']
            ws['B2'] = '{} Contacts:'.format(job['job_number'])
            start_cell = 3
            for link in job_links:
                contact = contacts_by_id[link['contact_id']]
                ws['B{}'.format(start_cell)] = text(link, 'contact_role') or text(contact, 'contact_role')
                ws['B{}'.format(start_cell + 2)] = text(contact, 'contact_name')
                ws['C{}'.format(start_cell + 2)] = text(contact, 'contact_addr')
                ws['B{}'.format(start_cell + 3)] = 'Contact:'
                ws['C{}'.format(start_cell + 3)] = text(contact, 'contact_name')
                ws['B{}'.format(start_cell + 4)] = 'Phone:'
                ws['C{}'.format(start_cell + 4)] = text(contact, 'phone')
                ws['E{}'.format(start_cell + 3)] = text(contact, 'phone_mobile')
                ws['E{}'.format(start_cell + 4)] = text(contact, 'email')
                ws['G{}'.format(start_cell + 3)] = ' '.join(filter(None, (
                    text(contact, 'phone_work'), text(contact, 'extension'))))
                ws['G{}'.format(start_cell + 4)] = text(contact, 'email_secondary')
                ws['I{}'.format(start_cell + 3)] = text(contact, 'phone_home')
                start_cell += 5
            ws.delete_rows(start_cell, max(0, ws.max_row - start_cell + 1))
            QgsMessageLog.logMessage('{} contacts found.'.format(len(job_links)), 'sGIS', level=Qgis.Info)
            set_output_stage('Saving Contacts workbook')
            QgsMessageLog.logMessage('Saving file: {}...'.format(path), 'sGIS', level=Qgis.Info)
            save_output_workbook(wb, path)
        finally:
            wb.close()
        return path


class sgis_printEstimates(object):

    def __init__(self, iface):
        # save reference to the QGIS interface
        self.iface = iface

    def initGui(self):
        self.action = QAction("P.EST", self.iface.mainWindow())
        self.action.triggered.connect(self.run)
        self.action.trigger()

    @output_progress('Generating Estimates')
    def run(self):
        self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
        self.iface.setActiveLayer(self.vl)

        from openpyxl import Workbook
        from openpyxl.styles import PatternFill, Font
        from openpyxl.styles.differential import DifferentialStyle
        from openpyxl.formatting.rule import Rule
    
        eTemplate = os.path.join(reportsPath + '\\GIS_Estimates_TEMPLATE.xlsx')
        efile = os.path.join(estimatesPath)
        
        # this is crashing
        # wb = openpyxl.Workbook()
        # ws = wb.active

        from openpyxl import load_workbook

        #this works but could be improved or combined with main template.  revisit.
        wb = load_workbook(eTemplate)
        ws = wb.active


        grey_fill = PatternFill(bgColor="DDDDDD")
        dxf = DifferentialStyle(fill=grey_fill)
        r = Rule(type="expression", dxf=dxf, stopIfTrue=True)
        r.formula = ['$I1="A"']
        ws.conditional_formatting.add("A1:I9999", r)

        ws['A1'] = 'job_number'
        ws['B1'] = 'rev_no'
        ws['C1'] = 'job_type'
        ws['D1'] = 'client_name'
        ws['E1'] = 'town'
        ws['F1'] = 'locus_addr'
        ws['G1'] = 'folder_name'
        ws['H1'] = 'date_requested'
        ws['I1'] = 'active'

        hdrfont = Font(size=12, bold=True)
        for cell in ws["1:1"]:
            cell.font = hdrfont

        def get_jobNo(j):
            return j['job_number']

        def makeRow(active, j, ws):
            job_number = str(j["job_number"])
            rev_no = str(j["rev_no"])
            job_type = str(j["job_type"])
            client_name = str(j["client_name"])
            town = str(j["town"])
            locus_addr = str(j["locus_addr"])
            folder_name = str(j["folder_name"])
            date_requested = str(j["date_requested"])
            row = job_number + "|" + rev_no + "|" + job_type + "|" + client_name \
                  + "|" + town + "|" + locus_addr + "|" + folder_name + "|" + date_requested + "|" + active
            return row

        def writeActives(active, j, ws):
            if active == 'A':
                row = makeRow(active, j, ws)
                # QgsMessageLog.logMessage('row: ' + row + '...', 'sGIS', level=Qgis.Info)
                row = list(row.split("|"))
                ws.append(row)
            else:
                pass

        def writeInactives(active, j, ws):
            if active == 'A':
                pass
            else:
                row = makeRow(active, j, ws)
                # QgsMessageLog.logMessage('row: ' + row + '...', 'sGIS', level=Qgis.Info)
                row = list(row.split("|"))
                ws.append(row)

        exT = QgsExpression(u'"active" = \'%s\'' % ('True'))
        exF = QgsExpression(u'"active" = \'%s\'' % ('False'))
        requestT = QgsFeatureRequest(exT)
        requestT.setFlags(QgsFeatureRequest.NoGeometry)
        requestF = QgsFeatureRequest(exF)
        requestF.setFlags(QgsFeatureRequest.NoGeometry)

        activeJobs = sorted(self.vl.getFeatures(requestT), key=get_jobNo)
        inactiveJobs = sorted(self.vl.getFeatures(requestF), key=get_jobNo)

        for j in activeJobs:
            estimate = str(j["estimate"])
            if estimate == 'False':
                pass
            else:
                active = str(j["active"])
                if active == 'True':
                    active = 'A'
                    writeActives(active, j, ws)
                else:
                    active = ''
                    pass

        for j in inactiveJobs:
            estimate = str(j["estimate"])
            if estimate == 'False':
                pass
            else:
                active = str(j["active"])
                if active == 'True':
                    active = 'A'
                    pass
                else:
                    active = ''
                    writeInactives(active, j, ws)

        for column_cells in ws.columns:
            try:
                length = max(len(cell.value) + 5 for cell in column_cells)
                ws.column_dimensions[column_cells[0].column_letter].width = length
            except Exception as e:
                pass

        QgsMessageLog.logMessage('Saving file: ' + efile + '...', 'sGIS', level=Qgis.Info)
        wb.save(efile)


class sgis_printMapView(object):

    def __init__(self, iface):
        # save reference to the QGIS interface
        self.iface = iface

    def initGui(self):
        self.action = QAction("PMV", self.iface.mainWindow())
        self.action.triggered.connect(self.run)
        self.action.trigger()

    @output_progress('Generating MapView')
    def run(self):
        with _output_step('MapView total (including prompts)'):
            self._run()

    def _run(self):
        import datetime

        jstd = os.path.dirname(os.path.realpath(__file__)) + '/qml/jobs_std.qml'
        jprn =  os.path.dirname(os.path.realpath(__file__)) + '/qml/jobs_print.qml'
        astd =  os.path.dirname(os.path.realpath(__file__)) + '/qml/abutters_std.qml'
        aprn =  os.path.dirname(os.path.realpath(__file__)) + '/qml/abutters_print.qml'

        year = datetime.datetime.today().strftime('%Y')
        with _output_step('MapView job selection (including prompts)'):
            attribs = get_output_job(self.iface, self.run)
        if attribs is None:
            return
        self.vl = self.iface.activeLayer()

        jobNo = attribs["job_number"]
        jobType = attribs["job_type"]
        jobSubType = attribs["job_subtype"]
        county = attribs["county"]
        jobYear = '20' + jobNo[:2]

        ids = [attribs.id()]

        if jobYear == year:
            year = year
        else:
            year = jobYear

        try:
            with _output_step('MapView contact lookup and validation'):
                folder_name, _ = folder_face_details(attribs)
        except RuntimeError as error:
            QgsMessageLog.logMessage(str(error), 'sGIS', level=Qgis.Warning)
            QMessageBox.warning(self.iface.mainWindow(), 'MapView', str(error))
            return

        with _output_step('MapView output folder preparation (including prompts)'):
            path = jobFolders(jobNo, self.iface)
        if path is None:
            return
        jipath = os.path.join(path, "Job_Info")

        cfile = str(jipath) + "\\" + jobNo + "_MapView_" + datetime.datetime.today().strftime(
            '%Y.%m.%d') + ".pdf"
     
        contacts_file = os.path.join(jipath, '{}_Contacts_{}.xlsx'.format(
            jobNo, datetime.datetime.today().strftime('%Y.%m.%d')))
        with _output_step('MapView contacts workbook check and generation'):
            if not os.path.isfile(contacts_file):
                QgsMessageLog.logMessage('No Contacts workbook - will generate...', 'sGIS', level=Qgis.Info)
                try:
                    sgis_printContacts(self.iface).generate_workbook(attribs, contacts_file)
                except (RuntimeError, ExcelTemplateError, OSError) as error:
                    QgsMessageLog.logMessage(str(error), 'sGIS', level=Qgis.Critical)
                    QMessageBox.critical(self.iface.mainWindow(), 'MapView Contacts', str(error))
                    return
                if not os.path.isfile(contacts_file):
                    raise RuntimeError('Contacts workbook was not created: {}'.format(contacts_file))

        project = QgsProject.instance()
        jobs = self.vl
        abutters = project.mapLayersByName('abutters')[0]
        with _temporary_map_output(self.iface, (jobs, abutters)) as cleanup:
            with _output_step('MapView abutters print style and filter'):
                _load_map_print_style(abutters, aprn)
                abutters.setSubsetString('"referrerj"=\'%s\'' % jobNo)
            with _output_step('MapView jobs memory copy'):
                jobs.selectAll()
                self.clone_layer = processing.run('native:saveselectedfeatures', {
                    'INPUT': jobs, 'OUTPUT': 'memory:'})['OUTPUT']
                jobs.removeSelection()
            with _output_step('MapView temporary layer registration'):
                project.addMapLayer(self.clone_layer)
                cleanup.callback(project.removeMapLayer, self.clone_layer.id())
                self.ol = self.clone_layer
            with _output_step('MapView jobs print style and filter'):
                _load_map_print_style(jobs, jprn)
                jobs.setSubsetString('"job_number"=\'%s\'' % jobNo)
            self.make_pdf(cfile, jobNo, folder_name, jobType, county, cfile)

    def spin(self, seconds):
        import time
        """Pause for set amount of seconds, replaces time.sleep so program doesn't stall"""
        time_end = time.time() + seconds
        while time.time() < time_end:
            QGuiApplication.processEvents()

    def toggleLayer(self, layer, status):
        # QgsMessageLog.logMessage('TOGGLE: ' + layer + '...', 'sGIS', level=Qgis.Info)
        try:
            lyr = QgsProject.instance().mapLayersByName(layer)[0]
            if status == 0:
                QgsProject.instance().layerTreeRoot().findLayer(lyr.id()).setItemVisibilityChecked(False)
            else:
                QgsProject.instance().layerTreeRoot().findLayer(lyr.id()).setItemVisibilityChecked(True)
        except Exception as e:
            pass

    def make_pdf(self, cf, jn, fn, jt, county, cfile):

        # QGuiApplication.setOverrideCursor(Qt.WaitCursor)
        if str(fn) == 'NULL':
            fn = 'Folder Name'
        else:
            fn = fn

        jobType = jt

        # enable layers based on job_type
        if jt == 'BRSDP':
            jt = 'SDP'
        else:
            jt = jt

        with _output_step('MapView job-specific layer visibility'):
            if jt == 'SDP':
                self.toggleLayer('HAT_2015', 1)
                self.toggleLayer('75ft_SB_HAT_2015', 1)
                self.toggleLayer('S_FIRM_PAN', 1)
            elif jt == 'MIS':
                self.toggleLayer('S_Fld_Haz_Ar', 1)
                self.toggleLayer('S_Fld_Haz_Ar VE', 1)
                self.toggleLayer('S_FIRM_PAN', 1)

        title = str(jn) + ' (' + str(jobType) + ')' + ' | ' + str(fn)

        project = QgsProject.instance()
        with _output_step('MapView layout initialization'):
            l = QgsPrintLayout(project)
            l.initializeDefaults()
            l.setUnits(QgsUnitTypes.LayoutMillimeters)
            page = l.pageCollection().pages()[0]

        msg = QMessageBox()
        msg.setWindowTitle('Select Orientation')
        msg.setText('Select the desired orientation for the mapView:')
        portrait = msg.addButton('Portrait', QMessageBox.ButtonRole.AcceptRole)
        landscape = msg.addButton('Landscape', QMessageBox.ButtonRole.AcceptRole)
        cancel = msg.addButton('Cancel', QMessageBox.ButtonRole.RejectRole)
        msg.setDefaultButton(portrait)
        with _output_step('MapView orientation prompt (user wait)'):
            QGuiApplication.setOverrideCursor(Qt.CursorShape.ArrowCursor)
            try:
                msg.exec()
            finally:
                QGuiApplication.restoreOverrideCursor()
                msg.deleteLater()

        if msg.clickedButton() is portrait:
            paperSize = self.setPaperSizePortrait()
            QgsMessageLog.logMessage('Saving file: ' + cfile + '...', 'sGIS', level=Qgis.Info)
        elif msg.clickedButton() is landscape:
            paperSize = self.setPaperSizeLandscape()
            QgsMessageLog.logMessage('Saving file: ' + cfile + '...', 'sGIS', level=Qgis.Info)
        else:
            QgsMessageLog.logMessage('DEBUG: MapView Export CANCELLED.', 'sGIS', level=Qgis.Info)
            return

        page.setPageSize(QgsLayoutSize(paperSize[0], paperSize[1]))

        lm = 10  # left margin
        tm = 30  # upper margin
        bm = 65  # lower margin

        refSize = paperSize[0]
        if paperSize[1] < refSize:
            refSize = paperSize[1]

        # add map
        x, y = lm, tm
        w, h = paperSize[0] - 2 * lm, paperSize[1] - bm

        with _output_step('MapView layout map setup'):
            theMap = QgsLayoutItemMap(l)
            theMap.updateBoundingRect()
            theMap.setRect(QRectF(x, y, w, h))
            theMap.setPos(x, y)
            theMap.setFrameEnabled(True)
            theMap.setLayers(project.mapThemeCollection().masterVisibleLayers())  # remember ANNOTATION!
            theMap.setExtent(self.iface.mapCanvas().extent())
            theMap.attemptSetSceneRect(QRectF(x, y, w, h))
            l.addItem(theMap)

        with _output_step('MapView title and scale bar setup'):
            titleFont = QFont("Arial", 20)
            titleFont.setBold(True)
            titleFormat = QgsTextFormat()
            titleFormat.setFont(titleFont)
            titleFormat.setSize(20)
            titleFormat.setSizeUnit(Qgis.RenderUnit.Points)

            titleLabel = QgsLayoutItemLabel(l)
            titleLabel.setText(title)
            titleLabel.setPos(lm, 10)
            titleLabel.setTextFormat(titleFormat)
            titleLabel.adjustSizeToText()
            l.addItem(titleLabel)

            scaleBar = QgsLayoutItemScaleBar(l)
            scaleBar.setLinkedMap(theMap)
            scaleBar.applyDefaultSettings()
            scaleBar.applyDefaultSize(QgsUnitTypes.DistanceFeet)

            scaleBar.setNumberOfSegmentsLeft(0)
            scaleBar.setNumberOfSegments(5)
            scaleBar.update()
            scaleBar.setPos(lm, tm + (paperSize[1] - bm) + 10)

            l.addItem(scaleBar)

        with _output_step('MapView map PDF rendering'):
            exporter = QgsLayoutExporter(l)
            pdf_settings = exporter.PdfExportSettings()  # dpi?
            exporter.exportToPdf(cf, pdf_settings)

        with _output_step('MapView layout resource release'):
            exporter = None
            scaleBar = None
            titleLabel = None
            theMap = None
            page = None
            l = None

        import datetime
        jipath = os.path.dirname(cf)

        cfile = str(jipath) + "\\" + jn + "_Contacts_" + datetime.datetime.today().strftime(
            '%Y.%m.%d') + ".xlsx"
        pfile = str(jipath) + "\\" + jn + "_Contacts_" + datetime.datetime.today().strftime(
            '%Y.%m.%d') + ".pdf"
        mvfile = str(jipath) + "\\" + jn + "_MapView_" + datetime.datetime.today().strftime(
            '%Y.%m.%d') + ".pdf"
        outfile = str(jipath) + "\\" + jn+ "_MapView&Contacts_" + datetime.datetime.today().strftime(
            '%Y.%m.%d') + ".pdf"

        with _output_step('MapView contacts PDF export (shared hidden Excel)'):
            pdf_exporter = ExcelPdfExporter(self.iface, jipath, jn)
            try:
                with pdf_exporter.session():
                    pdf_exporter.export_excel_to_pdf(cfile, pfile, fit_to_one_page=True)
            except RuntimeError as error:
                QgsMessageLog.logMessage(str(error), 'sGIS', level=Qgis.Critical)
                QMessageBox.critical(self.iface.mainWindow(), 'MapView Contacts PDF', str(error))
                raise
            QgsMessageLog.logMessage('MapView contacts workbook closed; hidden Excel retained for reuse.',
                                     'sGIS', level=Qgis.Info)

        with _output_step('MapView merging map and contacts PDFs'):
            filenames = [mvfile, pfile]
            merger = PdfWriter()
            try:
                for filename in filenames:
                    previous_count = len(merger.pages)
                    merger.append(filename)
                    if len(merger.pages) - previous_count != 1:
                        message = 'Expected one page in {}; combined PDF was not written. Intermediate files were retained.'.format(filename)
                        QgsMessageLog.logMessage(message, 'sGIS', level=Qgis.Critical)
                        QMessageBox.critical(self.iface.mainWindow(), 'MapView PDF', message)
                        raise RuntimeError(message)
                merger.write(outfile)
            finally:
                merger.close()
                merger = None
            QgsMessageLog.logMessage('Saved two-page PDF (MapView, Contacts): {}'.format(outfile),
                                     'sGIS', level=Qgis.Info)
            self.iface.messageBar().pushSuccess('MapView', 'Saved two-page PDF: {}'.format(outfile))

        with _output_step('MapView intermediate file cleanup'):
            for filename in (cfile, pfile, mvfile):
                try:
                    with _output_step('MapView deleting {}'.format(os.path.basename(filename))):
                        os.remove(filename)
                except OSError as error:
                    QgsMessageLog.logMessage('MapView could not delete {}: {}'.format(filename, error),
                                             'sGIS', level=Qgis.Warning)

    def setPaperSizePortrait(self):

        longSide = 279
        shortSide = 216
        width = shortSide
        height = longSide

        return width, height

    def setPaperSizeLandscape(self):

        longSide = 216
        shortSide = 279
        width = shortSide
        height = longSide

        return width, height

    def reset(self):

        self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
        self.iface.setActiveLayer(self.vl)
        jform = os.path.dirname(os.path.realpath(__file__)) + '/forms/jobs.ui'
        jpy = os.path.dirname(os.path.realpath(__file__)) + '/forms/jobs_init.py'
        form_config = self.iface.activeLayer().editFormConfig()
        form_config.setUiForm(jform)
        form_config.setInitFilePath(jpy)
        self.iface.activeLayer().setEditFormConfig(form_config)

        self.vl = QgsProject.instance().mapLayersByName('plans')[0]
        self.iface.setActiveLayer(self.vl)
        jform = os.path.dirname(os.path.realpath(__file__)) + '/forms/plans.ui'
        jpy = os.path.dirname(os.path.realpath(__file__)) + '/forms/plans_init.py'
        form_config.setUiForm(jform)
        form_config.setInitFilePath(jpy)
        self.iface.activeLayer().setEditFormConfig(form_config)

        self.vl = QgsProject.instance().mapLayersByName('contacts')[0]
        self.iface.setActiveLayer(self.vl)
        jform = os.path.dirname(os.path.realpath(__file__)) + '/forms/contacts.ui'
        jpy = os.path.dirname(os.path.realpath(__file__)) + '/forms/contacts_init.py'
        form_config.setUiForm(jform)
        form_config.setInitFilePath(jpy)
        self.iface.activeLayer().setEditFormConfig(form_config)

        self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
        self.iface.setActiveLayer(self.vl)


class sgis_printSiteMap(object):

    def __init__(self, iface):
        # save reference to the QGIS interface
        self.iface = iface

    def initGui(self):
        self.action = QAction("PMV", self.iface.mainWindow())
        self.action.triggered.connect(self.run)
        self.action.trigger()

    @output_progress('Generating SiteMap')
    def run(self):
        import datetime
        year = datetime.datetime.today().strftime('%Y')
        attribs = get_output_job(self.iface, self.run)
        if attribs is None:
            return
        self.vl = self.iface.activeLayer()

        ids = [attribs.id()]

        jobNo = attribs["job_number"]
        jobYear = '20' + jobNo[:2]

        if jobYear == year:
            year = year
        else:
            year = jobYear

        path = jobFolders(jobNo, self.iface)
        if path is None:
            return
        dwgpath = os.path.join(path, "dwg")

        self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
        ifile = os.path.join(dwgpath, 'site.jpg')
        QgsMessageLog.logMessage('Saving file: ' + ifile + '...', 'sGIS', level=Qgis.Info)
        from ..resource_paths import QML_ROOT

        prn = os.path.join(QML_ROOT, 'jobs_print.qml')

        with _temporary_map_output(self.iface, (self.vl,)):
            self.iface.setActiveLayer(self.vl)
            self.vl.setSubsetString('"job_number"=\'%s\'' % jobNo)
            for layer in self.iface.mapCanvas().layers():
                self.toggleLayer(layer.name(), 0)
            self.toggleLayer('USA_Topo_Maps', 1)
            self.toggleLayer('jobs', 1)
            self.toggleLayer('Maine NG911 Roads', 1)
            root = QgsProject.instance().layerTreeRoot()
            missing_groups = []
            for name in ('IMAGERY', 'State Orthos'):
                group = root.findGroup(name)
                if group is None:
                    missing_groups.append(name)
                else:
                    group.setItemVisibilityChecked(True)
            if missing_groups:
                message = 'Optional imagery groups not found: {}. SiteMap will use the available layers.'.format(
                    ', '.join(missing_groups))
                QgsMessageLog.logMessage(message, 'sGIS', level=Qgis.Warning)
                self.iface.messageBar().pushWarning('SiteMap', message)
            self.iface.mapCanvas().zoomScale(8000)
            _load_map_print_style(self.vl, prn)
            self.vl.triggerRepaint()
            self.make_jpg(dwgpath, jobNo)

    def make_jpg(self, cf, jn):

        set_output_stage('SiteMap layout setup')
        project = QgsProject.instance()
        l = QgsPrintLayout(project)
        l.initializeDefaults()
        l.setUnits(QgsUnitTypes.LayoutMillimeters)
        page = l.pageCollection().pages()[0]

        paperSize = self.setPaperSizeLandscape()
        page.setPageSize(QgsLayoutSize(paperSize[0], paperSize[1]))

        lm = 10  # left margin
        tm = 10  # upper margin
        bm = 20  # lower margin

        refSize = paperSize[0]
        if paperSize[1] < refSize:
            refSize = paperSize[1]

        # add map
        x, y = lm, tm
        w, h = paperSize[0] - 2 * lm, paperSize[1] - bm

        theMap = QgsLayoutItemMap(l)
        theMap.updateBoundingRect()
        theMap.setRect(QRectF(x, y, w, h))
        theMap.setPos(x, y)
        theMap.setFrameEnabled(True)

        theMap.setLayers(project.mapThemeCollection().masterVisibleLayers())  # remember ANNOTATION!
        theMap.setExtent(self.iface.mapCanvas().extent())
        theMap.attemptSetSceneRect(QRectF(x, y, w, h))
        l.addItem(theMap)

        exporter = QgsLayoutExporter(l)
        jpg_settings = exporter.ImageExportSettings()  # dpi?

        set_output_stage('SiteMap image rendering')
        res = exporter.exportToImage(cf + '\\site.jpg', jpg_settings)
        if res != QgsLayoutExporter.Success:
            res = exporter.exportToImage(cf + '\\site-1.jpg', jpg_settings)

    def toggleLayer(self, layer, status):
        # QgsMessageLog.logMessage('TOGGLE: ' + layer + '...', 'sGIS', level=Qgis.Info)
        lyr = QgsProject.instance().mapLayersByName(layer)[0]
        if status == 0:
            QgsProject.instance().layerTreeRoot().findLayer(lyr.id()).setItemVisibilityChecked(False)
        else:
            QgsProject.instance().layerTreeRoot().findLayer(lyr.id()).setItemVisibilityChecked(True)

    def setPaperSizePortrait(self):

        longSide = 297
        shortSide = 210
        width = shortSide
        height = longSide

        return width, height

    def setPaperSizeLandscape(self):

        longSide = 210
        shortSide = 297
        width = shortSide
        height = longSide

        return width, height

    def reset(self):

        self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
        self.iface.setActiveLayer(self.vl)
        jform = os.path.dirname(os.path.realpath(__file__)) + '/forms/jobs.ui'
        jpy = os.path.dirname(os.path.realpath(__file__)) + '/forms/jobs_init.py'
        form_config = self.iface.activeLayer().editFormConfig()
        form_config.setUiForm(jform)
        form_config.setInitFilePath(jpy)
        self.iface.activeLayer().setEditFormConfig(form_config)

        self.vl = QgsProject.instance().mapLayersByName('plans')[0]
        self.iface.setActiveLayer(self.vl)
        jform = os.path.dirname(os.path.realpath(__file__)) + '/forms/plans.ui'
        jpy = os.path.dirname(os.path.realpath(__file__)) + '/forms/plans_init.py'
        form_config.setUiForm(jform)
        form_config.setInitFilePath(jpy)
        self.iface.activeLayer().setEditFormConfig(form_config)

        self.vl = QgsProject.instance().mapLayersByName('contacts')[0]
        self.iface.setActiveLayer(self.vl)
        jform = os.path.dirname(os.path.realpath(__file__)) + '/forms/contacts.ui'
        jpy = os.path.dirname(os.path.realpath(__file__)) + '/forms/contacts_init.py'
        form_config.setUiForm(jform)
        form_config.setInitFilePath(jpy)
        self.iface.activeLayer().setEditFormConfig(form_config)

        self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
        self.iface.setActiveLayer(self.vl)


class sgis_exportPotreeOLD(object):

    def __init__(self, iface, ujnV, pnV, fLV, fPV, fOV, oX, oY, oZ, oS, oR, iC):

        self.iface = iface
        self.useJobNo = ujnV
        self.pageName = pnV
        self.fileLAS = fLV
        self.filePLY = fPV
        self.fileOBJ = fOV
        self.objX = oX
        self.objY = oY
        self.objZ = oZ
        self.objScale = oS
        self.objRotation = oR
        self.objParams = []
        self.includeContours = iC
        self.filePanos = 'YES'


    def initGui(self, ujnV, pnV, fLV, fPV, fOV, oX, oY, oZ, oS, oR, iC):

        self.run(ujnV, pnV, fLV, fPV, fOV, oX, oY, oZ, oS, oR, iC)

    def run(self, ujnV, pnV, fLV, fPV, fOV, oX, oY, oZ, oS, oR, iC):

        self.useJobNo = ujnV
        self.pageName = pnV
        self.fileLAS = fLV
        self.filePLY = fPV
        self.fileOBJ = fOV
        self.objX = oX
        self.objY = oY
        self.objZ = oZ
        self.objScale = oS
        self.objRotation = oR
        self.objParams = []
        self.includeContours = iC
        self.filePanos = 'YES'

        import math
        try:
            self.objRotation = float(self.objRotation)
            self.objRotation = self.objRotation *(math.pi/180)
        except Exception as e:
            self.objRotation = self.objRotation

        QgsMessageLog.logMessage('Starting PotreeConverter.EXE...', 'sGIS', level=Qgis.Info)
        self.iface.mapCanvas().selectionChanged.connect(self.select_changed)
        self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
        self.iface.setActiveLayer(self.vl)
        aLayer = self.iface.activeLayer()
        feats_count = aLayer.selectedFeatureCount()

        if feats_count == 0:
            msg = QMessageBox()
            msg.setWindowTitle('Selection')
            msg.setText('Choose the correct job feature and click OK to proceed.')
            cont = msg.addButton('Continue', QMessageBox.AcceptRole)
            cancel = msg.addButton('Cancel', QMessageBox.RejectRole)
            msg.setDefaultButton(cont)
            msg.exec_()
            msg.deleteLater()
            if msg.clickedButton() is cont:
                self.iface.actionSelect().trigger()
            else:
                QgsMessageLog.logMessage('DEBUG: exportPotree cancelled.', 'sGIS', level=Qgis.Info)
                try:
                    self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                except Exception as e:
                    pass
                return
        else:
            job = self.iface.activeLayer().selectedFeatures()[0]
            jobNo = job["job_number"]
            msg = QMessageBox()
            msg.setWindowTitle('SELECT Job')
            msg.setText(str(jobNo) + ' is selected. Do you want to export that selection or choose a new selection?')
            cont = msg.addButton('Continue', QMessageBox.AcceptRole)
            new = msg.addButton('New Selection', QMessageBox.AcceptRole)
            cancel = msg.addButton('Cancel', QMessageBox.RejectRole)
            msg.setDefaultButton(cont)
            msg.exec_()
            msg.deleteLater()

            if msg.clickedButton() is cont:
                try:
                    self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                except Exception as e:
                    pass
                self.select_changed()
            elif msg.clickedButton() is new:
                try:
                    self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                except Exception as e:
                    pass

                msg = QMessageBox()
                msg.setWindowTitle('Selection')
                msg.setText('Choose the correct job feature and click OK to proceed.')
                cont = msg.addButton('Continue', QMessageBox.AcceptRole)
                cancel = msg.addButton('Cancel', QMessageBox.RejectRole)
                msg.setDefaultButton(cont)
                msg.exec_()
                msg.deleteLater()
                if msg.clickedButton() is cont:
                    for a in self.iface.mainWindow().children():

                        if a.objectName() == 'mActionDeselectAll':
                            a.trigger()
                            QgsMessageLog.logMessage('FIRST RUN: Previous selection has been cleared.',
                                                     'sGIS', level=Qgis.Info)
                            self.iface.actionSelect().trigger()

                elif msg.clickedButton() is cancel:
                    try:
                        self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                    except Exception as e:
                        pass

            elif msg.clickedButton() is cancel:
                QgsMessageLog.logMessage('DEBUG: exportPotree cancelled.', 'sGIS', level=Qgis.Info)
                try:
                    self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                except Exception as e:
                    pass

        QgsMessageLog.logMessage('Potree Generation Complete.', 'sGIS', level=Qgis.Info)
        resetLegend()
        self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
        self.iface.setActiveLayer(self.vl)

    def select_changed(self):

        try:
            self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
        except Exception as e:
            pass

        try:
            feat = self.iface.activeLayer().selectedFeatures()[0]
            jobNo = str(feat["job_number"])
            import datetime
            import subprocess
            year = datetime.datetime.today().strftime('%Y')
            jobYear = '20' + jobNo[:2]

            if jobYear == year:
                year = year
            else:
                year = jobYear

            if str(self.useJobNo) == 'True':
                self.pageName = jobNo
            else:
                self.pageName = self.pageName

            self.objParams.append(self.pageName)
            self.objParams.append(self.objX)
            self.objParams.append(self.objY)
            self.objParams.append(self.objZ)
            self.objParams.append(self.objScale)
            self.objParams.append(self.objRotation)
            QgsMessageLog.logMessage('.OBJ Params: ' + str(self.objParams), 'sGIS', level=Qgis.Info)

            path = jobFolders(jobNo, self.iface)
            if path is None:
                return
            jipath = os.path.join(path, "Job_Info")
            supath = os.path.join(path, "survey")
            panopath = supath + "\\360Pano\\"
            town = str(feat["town"])

            self.strObjParams = str(self.objParams)
            self.strObjParams = self.strObjParams.replace('\'', '')
            self.strObjParams = self.strObjParams.replace(' ', '')
            self.strObjParams = self.strObjParams.replace('[', '')
            self.strObjParams = self.strObjParams.replace(']', '')

            QgsMessageLog.logMessage('fileLAS: ' + str(self.fileLAS), 'sGIS', level=Qgis.Info)
            command = ["c:\\program files\\qgis 3.40.1\\bin\\converter\\PotreeConverter.exe", self.fileLAS, "-o", supath, "-p",
                       self.strObjParams,
                       "--overwrite"]
            subprocess.check_call(command, stderr=subprocess.STDOUT, shell=False)

            if str(self.filePanos) == '':
                QgsMessageLog.logMessage('EXCLUDE PANOS', 'sGIS', level=Qgis.Info)
            else:
                if os.path.exists(supath + "\\pointclouds\\" + self.pageName + "\\360Pano"):
                    shutil.rmtree(supath + "\\pointclouds\\" + self.pageName + "\\360Pano")
                    shutil.copytree(panopath, supath + "\\pointclouds\\" + self.pageName + "\\360Pano")
                else:
                    if not os.path.exists(panopath):
                        os.makedirs(panopath)
                        shutil.copytree(panopath, supath + "\\pointclouds\\" + self.pageName + "\\360Pano")
                    else:
                        shutil.copytree(panopath, supath + "\\pointclouds\\" + self.pageName + "\\360Pano")
    
            if str(self.filePLY) == '':
                QgsMessageLog.logMessage('EXCLUDE .PLY', 'sGIS', level=Qgis.Info)
            else:
                QgsMessageLog.logMessage('filePLY: ' + str(self.filePLY), 'sGIS', level=Qgis.Info)
                shutil.copyfile(self.filePLY, supath + "\\pointclouds\\" + self.pageName + "\\" + self.pageName + ".ply")

            if str(self.fileOBJ) == '':
                QgsMessageLog.logMessage('EXCLUDE .OBJ', 'sGIS', level=Qgis.Info)
            else:
                QgsMessageLog.logMessage('fileOBJ: ' + str(self.fileOBJ), 'sGIS', level=Qgis.Info)
                shutil.copyfile(self.fileOBJ, supath + "\\pointclouds\\" + self.pageName + "\\" + self.pageName + ".obj")

            if str(self.includeContours) == 'NO':
                QgsMessageLog.logMessage('EXCLUDE CONTOURS', 'sGIS', level=Qgis.Info)
            else:
                self.fileGeoJSON = gispath + "\\contours.geojson"
                QgsMessageLog.logMessage('fileGeoJSON: ' + str(self.fileGeoJSON), 'sGIS', level=Qgis.Info)
                shutil.copyfile(self.fileGeoJSON, supath + "\\pointclouds\\" + self.pageName + "\\" + self.pageName + ".geojson")

            self.pcFolder = supath + "\\pointclouds\\" + self.pageName
            self.htmlFile = supath + "\\" + self.pageName + ".html"
            self.wwwRootFolder = wwwRootFolder
            self.wwwPCFolder = self.wwwRootFolder + '\\pointclouds\\' + self.pageName
            self.wwwURL = wwwURL + self.pageName + '.html'
            QgsMessageLog.logMessage('wwwRootFolder: ' + str(self.wwwRootFolder), 'sGIS', level=Qgis.Info)
            QgsMessageLog.logMessage('url: ' + str(self.wwwURL), 'sGIS', level=Qgis.Info)

            from distutils import file_util, dir_util

            distutils.file_util.copy_file(self.htmlFile, self.wwwRootFolder)
            # distutils.dir_util.copy_tree(self.pcFolder, self.wwwPCFolder)
            
            if not os.path.exists(self.wwwPCFolder):
                os.makedirs(self.wwwPCFolder)
                os.makedirs(self.wwwPCFolder + "\\360Pano")
                distutils.dir_util.copy_tree(self.pcFolder, self.wwwPCFolder)

            else:
              if not os.path.exists(self.wwwPCFolder + "\\360Pano"):
                    os.makedirs(self.wwwPCFolder + "\\360Pano")
                    distutils.dir_util.copy_tree(self.pcFolder, self.wwwPCFolder)
              else:
                  distutils.dir_util.copy_tree(self.pcFolder, self.wwwPCFolder)            

        except Exception as e:
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            QMessageBox.critical(self.iface.mainWindow(), "EXCEPTION",
                                 "Details: " + str(exc_type) + ' ' + str(fname) + ' ' + str(
                                     exc_tb.tb_lineno) + ' ' + str(e))


class sgis_allOutputs(object):

    def __init__(self, iface):
        self.iface = iface

    @output_progress('Generating All Outputs')
    def run(self):
        if get_output_job(self.iface, self.run) is None:
            return
        if get_jobs_root(self.iface) is None:
            return
        QgsMessageLog.logMessage('Generating Folder Face Label...', 'sGIS', level=Qgis.Info)
        self.folderFace_dialog = sgis_printFolderLabel(self.iface)
        self.folderFace_dialog.run()
        QgsMessageLog.logMessage('DONE!', 'sGIS', level=Qgis.Info)
        
        QgsMessageLog.logMessage('Generating Yellow Sheet...', 'sGIS', level=Qgis.Info)
        self.yellowSheet_dialog = sgis_printYellowSheet(self.iface)
        self.yellowSheet_dialog.run()
        QgsMessageLog.logMessage('DONE!', 'sGIS', level=Qgis.Info)
        
        QgsMessageLog.logMessage('Generating MapTable...', 'sGIS', level=Qgis.Info)
        self.mapTable_dialog = sgis_printMapTable(self.iface)
        self.mapTable_dialog.run()
        QgsMessageLog.logMessage('DONE!', 'sGIS', level=Qgis.Info)

        QgsMessageLog.logMessage('Generating Contacts...', 'sGIS', level=Qgis.Info)
        self.contacts_dialog = sgis_printContacts(self.iface)
        self.contacts_dialog.run()
        QgsMessageLog.logMessage('DONE!', 'sGIS', level=Qgis.Info)

        QgsMessageLog.logMessage('Generating MapView...', 'sGIS', level=Qgis.Info)
        self.mapView_dialog = sgis_printMapView(self.iface)
        self.mapView_dialog.run()
        QgsMessageLog.logMessage('DONE!', 'sGIS', level=Qgis.Info)
                
        QgsMessageLog.logMessage('Generating SiteMap...', 'sGIS', level=Qgis.Info)
        self.siteMap_dialog = sgis_printSiteMap(self.iface)
        self.siteMap_dialog.run()
        QgsMessageLog.logMessage('DONE!', 'sGIS', level=Qgis.Info)
        

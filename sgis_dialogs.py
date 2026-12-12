from __future__ import absolute_import
from __future__ import print_function

import base64
import datetime
import distutils
import os.path
import shutil
import sys
import threading
from builtins import range
from functools import partial

import openpyxl
import processing
import psycopg2
import pyperclip

import os
from qgis.PyQt import uic
from qgis.PyQt.QtWidgets import QDialog
import pypdf
from pypdf import PdfWriter

from win32com import client

from qgis.PyQt.QtCore import QVariant, Qt, QRectF, QSettings
from qgis.PyQt.QtGui import QIcon, QGuiApplication, QColor
from qgis.PyQt.QtSql import QSqlDatabase
from qgis.PyQt.QtWidgets import *
from openpyxl.styles import Alignment
from processing.core.Processing import Processing
from qgis.gui import QgsFileWidget
from qgis.core import *
from qgis.core import QgsProject, QgsMessageLog, QgsDataSourceUri, Qgis, QgsPrintLayout, QgsUnitTypes, QgsLayoutSize, \
    QgsLayoutItemMap, QgsLayoutItemLabel, QgsLayoutItemScaleBar, QgsLayoutExporter

sys.path.append(os.path.dirname(os.path.abspath(__file__)) + "/forms")
sys.path.append(os.path.dirname(os.path.abspath(__file__)) + "/QML")
sys.path.append(os.path.dirname(os.path.abspath(__file__)) + "/360Tools")

from .sgis_jobs import sgis_newLPJob

from .sgis_cad import sgis_exportCAD, sgis_exportDXF
from .sgis_utils import get_output_job, jobFolders, resetLegend, sgis_bufferOwners
from .sgis_config import dbServer, dbPort, db, dbUser, dbPass, estimatesPath, reportsPath, wwwURL, wwwRootFolder
from .sgis_potree import sgis_ExportPotree
from .sgis_excel_templates import ExcelTemplateError, load_output_template, save_output_workbook
from .sgis_folder_face import folder_face_details
from .sgis_output_progress import output_progress

QgsMessageLog.logMessage('surveyorGIS (sGIS) plugin | v4.4.0 | STATUS: loaded successfully...', 'sGIS', level=Qgis.Info)
QgsMessageLog.logMessage(db + '@' + dbServer + ':' + dbPort,  'sGIS', level=Qgis.Info)
QgsMessageLog.logMessage('welcome.', 'sGIS', level=Qgis.Info)
resetLegend()

class sgis_prep(object):
    def __init__(self, iface):
        # save reference to the QGIS interface
        self.iface = iface

    def __call__(self):
        self.action = QAction("PFL", self.iface.mainWindow())
        self.action.triggered.connect(self.run)
        self.action.trigger()

    def initGui(self):

        icon = QIcon(os.path.dirname(__file__) + "/icons/brsgis_voronoi.png")
        self.action = QAction(icon, "PREP", self.iface.mainWindow())
        self.action.triggered.connect(self.run)

        def load_project():
            self.action.trigger()

        self.iface.projectRead.connect(load_project)
        self.iface.removeToolBarIcon(self.action)
        # self.iface.projectRead.disconnect(load_project)

    def run(self):

      self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
      self.iface.setActiveLayer(self.vl)
      self.iface.messageBar().clearWidgets()



class sgis_label_dialog(QDialog):
    def __init__(self, iface):
        super().__init__()
        self.iface = iface
        # Load the .ui file
        ui_path = os.path.join(os.path.dirname(__file__), "forms", "sgis_label_form.ui")
        uic.loadUi(ui_path, self)
        buttonBox = self.buttonBox
        # Connect dial value change if needed
        self.dial = self.findChild(QDial, "dial")
        self.dValue = self.dial.value() if self.dial else 4
        if self.dial:
            self.dial.valueChanged.connect(self.dv)
        buttonBox.accepted.disconnect()
        buttonBox.accepted.connect(self.print_label)

    def dv(self):
        if self.dial:
            self.dValue = self.dial.value()
            QgsMessageLog.logMessage('Dial Value : ' + str(self.dValue) + '...', 'sGIS', level=Qgis.Info)

    @output_progress('Generating Folder Label')
    def print_label(self):
        if self.dial:
            self.dValue = self.dial.value()
        QgsMessageLog.logMessage('Labels Used: ' + str(self.dValue) + '...', 'sGIS', level=Qgis.Info)

        if not 0 <= self.dValue <= 6:
            QMessageBox.warning(self, 'Folder Label', 'All seven labels have been used. Load a new sheet and set Labels Used to 0.')
            return
        attribs = get_output_job(self.iface, self.print_label)
        if attribs is None:
            return
        self.vl = self.iface.activeLayer()
        try:
            folderName, _ = folder_face_details(attribs)
        except RuntimeError as error:
            QgsMessageLog.logMessage(str(error), 'sGIS', level=Qgis.Warning)
            QMessageBox.warning(self, 'Folder Label', str(error))
            return
        jobNo = str(attribs['job_number'])
        addr = str(attribs['locus_addr'])
        town = str(attribs['town'])
        jobType = str(attribs['job_type'])
        map_bk_lot = str(attribs['map_bk_lot'])
        mbl = map_bk_lot.split('-')
        if len(mbl) == 2:
            map_bk_lot = 'Map ' + mbl[0].lstrip('0') + ', Lot ' + mbl[1].lstrip('0')
        elif len(mbl) == 3:
            map_bk_lot = 'Map ' + mbl[0].lstrip('0') + ', Lot ' + mbl[1].lstrip('0') + '-' + mbl[2].lstrip('0')

        path = jobFolders(jobNo, self.iface)
        if path is None:
            return
        jipath = os.path.join(path, "Job_Info")

        try:
            wb, ws3 = load_output_template('folder_label.xlsx', 'label')
        except ExcelTemplateError as error:
            QgsMessageLog.logMessage(str(error), 'sGIS', level=Qgis.Critical)
            QMessageBox.critical(self, 'Folder Label', str(error))
            return

        row = 19 - 3 * self.dValue
        ws3['A{}'.format(row)] = folderName + '   ' + map_bk_lot
        ws3['A{}'.format(row + 1)] = addr + ', ' + town + '     ' + jobType

        labelfile = os.path.join(jipath, '{}_FolderLabel_{}.xlsx'.format(
            jobNo, datetime.datetime.today().strftime('%Y.%m.%d')))
        QgsMessageLog.logMessage('Saving file: ' + labelfile + '...', 'sGIS', level=Qgis.Info)
        try:
            save_output_workbook(wb, labelfile)
        except ExcelTemplateError as error:
            QgsMessageLog.logMessage(str(error), 'sGIS', level=Qgis.Critical)
            QMessageBox.critical(self, 'Folder Label', str(error))
            return
        finally:
            wb.close()
        resetLegend()
        self.accept()


class sgis_potreeExport_dialog(QDialog):
    def __init__(self, iface):
        super().__init__()
        self.iface = iface
        # Load the .ui file
        ui_path = os.path.join(os.path.dirname(__file__), "forms", "sgis_potree_form.ui")
        uic.loadUi(ui_path, self)
        buttonBox = self.buttonBox
        buttonBox.accepted.connect(self.launch_form)
        buttonBox.rejected.connect(self.finished)

        # Find widgets
        self.useJobNo = self.findChild(QRadioButton, "btnUseJobNo")
        self.pageName = self.findChild(QLineEdit, "pageName")

        # Connect signal to slot
        if self.useJobNo and self.pageName:
            self.useJobNo.toggled.connect(self.toggle_page_name)
            # Set initial state
            self.toggle_page_name(self.useJobNo.isChecked())

    def toggle_page_name(self, checked):
        # If radio button is checked (enabled), disable pageName
        # If radio button is unchecked (disabled), enable pageName
        self.pageName.setEnabled(not checked)

    def launch_form(self):
        useJobNoValue = self.useJobNo.isChecked()
        pageNameValue = self.pageName.text()
        fileLAS = self.findChild(QgsFileWidget, "fileLAS")
        fileLASValue = fileLAS.filePath()
        filePLY = self.findChild(QgsFileWidget, "filePLY")
        filePLYValue = filePLY.filePath()
        fileOBJ = self.findChild(QgsFileWidget, "fileOBJ")
        fileOBJValue = fileOBJ.filePath()
        objX = self.findChild(QLineEdit, "objX")
        objXValue = objX.text()
        objY = self.findChild(QLineEdit, "objY")
        objYValue = objY.text()
        objZ = self.findChild(QLineEdit, "objZ")
        objZValue = objZ.text()
        objScale = self.findChild(QLineEdit, "objScale")
        objScaleValue = objScale.text()
        objRotation = self.findChild(QLineEdit, "objRotation")
        objRotationValue = objRotation.text()
        includeContours = self.findChild(QComboBox, "includeContours")
        icValue = includeContours.currentText()

        self.ePotree_dialog = sgis_ExportPotree(
            self.iface, useJobNoValue, pageNameValue, fileLASValue, filePLYValue,
            fileOBJValue, objXValue, objYValue, objZValue, objScaleValue,
            objRotationValue, icValue
        )
        self.ePotree_dialog.init_gui(
            useJobNoValue, pageNameValue, fileLASValue, filePLYValue, fileOBJValue,
            objXValue, objYValue, objZValue, objScaleValue, objRotationValue, icValue
        )

    def finished(self, **kwargs):
        self.done(1)


class sgis_CADexportOrig_dialog(QDialog):
    def __init__(self, iface):
        super().__init__()
        self.iface = iface
        # Load the .ui file
        ui_path = os.path.join(os.path.dirname(__file__), "forms", "sgis_cadOutputs_form.ui")
        uic.loadUi(ui_path, self)
        buttonBox = self.buttonBox
        buttonBox.accepted.connect(self.launch_form)
        buttonBox.rejected.connect(self.finished)

    def launch_form(self):
        contours = self.findChild(QCheckBox, "cb_contours")
        parcels = self.findChild(QCheckBox, "cb_parcels")
        ae = self.findChild(QCheckBox, "cb_ae")
        ve = self.findChild(QCheckBox, "cb_ve")
        hat2015 = self.findChild(QCheckBox, "cb_hat2015")
        slope = self.findChild(QCheckBox, "cb_slope")
        rds = self.findChild(QCheckBox, "cb_rdss")

        cValue = contours.checkState()
        pValue = parcels.checkState()
        aeValue = ae.checkState()
        veValue = ve.checkState()
        hatValue = hat2015.checkState()
        slopeValue = slope.checkState()
        rdsValue = rds.checkState()

        self.eDXF_dialog = sgis_exportDXF(
            self.iface, cValue, pValue, aeValue, veValue, hatValue, slopeValue, rdsValue
        )
        self.eDXF_dialog.initGui(
            cValue, pValue, aeValue, veValue, hatValue, slopeValue, rdsValue
        )

    def finished(self, **kwargs):
        self.done(1)


class sgis_CADexportNEW_dialog(QDialog):
    def __init__(self, iface):
        super().__init__()
        self.iface = iface
        # Load the .ui file
        ui_path = os.path.join(os.path.dirname(__file__), "forms", "sgis_cadOutputs_form.ui")
        uic.loadUi(ui_path, self)
        buttonBox = self.buttonBox
        buttonBox.accepted.connect(self.launch_form)
        buttonBox.rejected.connect(self.finished)

    def launch_form(self):
        contours = self.findChild(QCheckBox, "cb_contours")
        parcels = self.findChild(QCheckBox, "cb_parcels")
        ae = self.findChild(QCheckBox, "cb_ae")
        ve = self.findChild(QCheckBox, "cb_ve")
        hat2015 = self.findChild(QCheckBox, "cb_hat2015")
        slope = self.findChild(QCheckBox, "cb_slope")
        rds = self.findChild(QCheckBox, "cb_rdss")

        cValue = contours.checkState()
        pValue = parcels.checkState()
        aeValue = ae.checkState()
        veValue = ve.checkState()
        hatValue = hat2015.checkState()
        slopeValue = slope.checkState()
        rdsValue = rds.checkState()

        self.eCAD_dialog = sgis_exportCAD(
            self.iface, cValue, pValue, aeValue, veValue, hatValue, slopeValue, rdsValue
        )
        self.eCAD_dialog.initGui(
            cValue, pValue, aeValue, veValue, hatValue, slopeValue, rdsValue
        )

    def finished(self, **kwargs):
        self.done(1)
                

class sgis_buffer_dialog(QDialog):
    def __init__(self, iface):
        super().__init__()
        self.iface = iface
        # Load the .ui file
        ui_path = os.path.join(os.path.dirname(__file__), "forms", "sgis_buffer_form.ui")
        uic.loadUi(ui_path, self)
        buttonBox = self.buttonBox
        buttonBox.accepted.connect(self.launch_form)
        buttonBox.rejected.connect(self.finished)

    def launch_form(self):
        bd = self.findChild(QLineEdit, "bufferDistance")
        self.bufferDistance = bd.text()
        self.sgis_Dialog = sgis_bufferOwners(self.iface, self.bufferDistance)
        self.sgis_Dialog.initGui(self.bufferDistance)

    def finished(self, **kwargs):
        self.done(1)


class sgis_supp_dialog(QDialog):
    def __init__(self, iface, pType):
        super().__init__()
        self.iface = iface
        # Load the .ui file
        ui_path = os.path.join(os.path.dirname(__file__), "forms", "sgis_supp_pre_form.ui")
        uic.loadUi(ui_path, self)
        buttonBox = self.buttonBox
        buttonBox.accepted.connect(partial(self.launch_form, pType))
        buttonBox.rejected.connect(self.finished)

    def launch_form(self, pType):
        supp_type = self.findChild(QComboBox, "supp_type")
        sType = str(supp_type.currentText())
        if not sType.strip():
            QMessageBox.warning(self.iface.mainWindow(), 'New Supplemental',
                                'Choose a supplemental type before continuing.')
            return
        self.newLPJob_dialog = sgis_newLPJob(self.iface, sType, pType)
        self.newLPJob_dialog.initGui(sType, pType)

    def finished(self, **kwargs):
        self.done(1)
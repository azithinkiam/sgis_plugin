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
from PyQt5 import uic
from PyQt5.QtWidgets import QDialog
import pypdf
from pypdf import PdfWriter

from win32com import client

from PyQt5.QtCore import QVariant, Qt, QRectF, QSettings
from PyQt5.QtGui import QIcon, QGuiApplication, QColor
from PyQt5.QtSql import QSqlDatabase
from PyQt5.QtWidgets import *
from openpyxl.styles import Alignment
from processing.core.Processing import Processing
from qgis._gui import QgsFileWidget
from qgis.core import *
from qgis.core import QgsProject, QgsMessageLog, QgsDataSourceUri, Qgis, QgsPrintLayout, QgsUnitTypes, QgsLayoutSize, \
    QgsLayoutItemMap, QgsLayoutItemLabel, QgsLayoutItemScaleBar, QgsLayoutExporter

sys.path.append(os.path.dirname(os.path.abspath(__file__)) + "/forms")
sys.path.append(os.path.dirname(os.path.abspath(__file__)) + "/QML")
sys.path.append(os.path.dirname(os.path.abspath(__file__)) + "/360Tools")

from .sgis_jobs import sgis_newLPJob

from .sgis_cad import sgis_exportCAD, sgis_exportDXF
from .sgis_utils import resetLegend, sgis_bufferOwners
from .sgis_config import dbServer, dbPort, db, dbUser, dbPass, jobsPath, estimatesPath, reportsPath, wwwURL, wwwRootFolder
from .sgis_potree import sgis_ExportPotree

QgsMessageLog.logMessage('surveyorGIS (sGIS) plugin | v3.40.1 | STATUS: loaded successfully...', 'sGIS', level=Qgis.Info)
QgsMessageLog.logMessage(db + '@' + dbServer + ':' + dbPort,  'sGIS', level=Qgis.Info)
QgsMessageLog.logMessage('jobsPath | ' + jobsPath, 'sGIS', level=Qgis.Info)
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
        buttonBox.accepted.connect(self.print_label)
        buttonBox.rejected.connect(self.finished)

    def dv(self):
        if self.dial:
            self.dValue = self.dial.value()
            QgsMessageLog.logMessage('Dial Value : ' + str(self.dValue) + '...', 'sGIS', level=Qgis.Info)

    def print_label(self):
        if self.dial:
            self.dValue = self.dial.value()
        QgsMessageLog.logMessage('Labels Used: ' + str(self.dValue) + '...', 'sGIS', level=Qgis.Info)

        year = datetime.datetime.today().strftime('%Y')
        self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
        self.iface.setActiveLayer(self.vl)
        attribs = self.iface.activeLayer().selectedFeatures()[0]
        clientLast = attribs["client_name"]
        clientFirst = attribs["client_name"]

        folderName = attribs["folder_name"]
        folderType = attribs["folder_type"]
        jobNo = attribs["job_no"]
        jobYear = '20' + jobNo[:2]

        if jobYear == year:
            year = year
        else:
            year = jobYear

        addr = attribs["locus_addr"]
        town = attribs["town"]

        try:
            map_bk_lot = attribs["map_bk_lot"]
            mbl = map_bk_lot.split('-')
            mbLen = len(mbl)

            if mbLen == 1:
                map_bk_lot = map_bk_lot
            elif mbLen == 2:
                map_bk_lot = 'Map ' + mbl[0].lstrip('0') + ', Lot ' + mbl[1].lstrip('0')
            elif mbLen == 3:
                map_bk_lot = 'Map ' + mbl[0].lstrip('0') + ', Lot ' + mbl[1].lstrip('0') + '-' + mbl[2].lstrip('0')

        except Exception as e:
            map_bk_lot = 'N/A'

        jobType = attribs["job_type"]
        jobSubType = attribs["jobSubtype"]


        path = os.path.join(jobsPath, year, jobNo)
        jipath = os.path.join(path, "Job_Info")
        if not os.path.exists(path):
            os.makedirs(path)
        if not os.path.exists(jipath):
            os.makedirs(jipath)

        from openpyxl import load_workbook

        fPath = os.path.dirname(os.path.abspath(__file__)) + '\\GIS_templates.xlsx'
        wb = load_workbook(fPath)
        sheets = wb.sheetnames
        for s in sheets:
            if s != 'label':
                sheet_name = wb.get_sheet_by_name(s)
                wb.remove_sheet(sheet_name)

        for s in range(len(wb.sheetnames)):
            if wb.sheetnames[s] == 'label':
                break

        wb.active = s
        ws3 = wb.active

        cv1 = str(folderName) + '   ' + str(map_bk_lot)
        cv2 = addr + ", " + town + "     " + jobType  # + " | " + jobSubType

        dv = self.dValue
        if dv == 0:
            ws3['A19'] = cv1
            ws3['A20'] = cv2
        elif dv == 1:
            ws3['A16'] = cv1
            ws3['A17'] = cv2
        elif dv == 2:
            ws3['A13'] = cv1
            ws3['A14'] = cv2
        elif dv == 3:
            ws3['A10'] = cv1
            ws3['A11'] = cv2
        elif dv == 4:
            ws3['A7'] = cv1
            ws3['A8'] = cv2
        elif dv == 5:
            ws3['A4'] = cv1
            ws3['A5'] = cv2
        elif dv == 6:
            ws3['A1'] = cv1
            ws3['A2'] = cv2
        elif dv == 7:
            QMessageBox.critical(self.iface.mainWindow(), "HEY, GENIUS...",
                                 "Your sheet of labels is empty - get a new one.  Derp.")
            return
        else:
            pass

        labelfile = str(jipath) + "\\" + jobNo + "_FolderLabel_" + datetime.datetime.today().strftime(
            '%Y.%m.%d') + ".xlsx"
        QgsMessageLog.logMessage('Saving file: ' + labelfile + '...', 'sGIS', level=Qgis.Info)
        wb.save(labelfile)
        resetLegend()

    def finished(self, **kwargs):
        self.done(1)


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
        self.eDXF_dialog.init_gui(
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
        self.newLPJob_dialog = sgis_newLPJob(self.iface, sType, pType)
        self.newLPJob_dialog.initGui(sType, pType)

    def finished(self, **kwargs):
        self.done(1)
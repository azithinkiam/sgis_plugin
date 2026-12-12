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

from .sgis_jobs import parcel_job_locus_address, save_job_boundaries, save_job_centroid, save_job_measurements

sys.path.append(os.path.dirname(os.path.abspath(__file__)) + "/forms")
sys.path.append(os.path.dirname(os.path.abspath(__file__)) + "/QML")
sys.path.append(os.path.dirname(os.path.abspath(__file__)) + "/360Tools")


class sgis_planImportXLSX(object):

    def __init__(self, iface):
        self.iface = iface

    def initGui(self):

        self.action = QAction("&Plan Import from .XLSX", self.iface.mainWindow())
        self.action.triggered.connect(self.run)
        self.action.trigger()

    def run(self):
        self.vl = QgsProject.instance().mapLayersByName('parcels')[0]
        self.iface.setActiveLayer(self.vl)
        cLayer = self.iface.mapCanvas().currentLayer()

        import openpyxl
        #if retained, reqork required
        path = "C:\\sGIS\\WIP.xlsx"
        wb_obj = openpyxl.load_workbook(path)
        sheet_obj = wb_obj.active

        max_col = sheet_obj.max_column
        max_row = sheet_obj.max_row
        planData = []
        allPlans = []
        error_count = 0

        for j in range(2, max_row + 1):

            for i in range(1, max_col + 1):
                cell_obj = sheet_obj.cell(row=j, column=i)
                planData.append(str(cell_obj.value))
            allPlans.append(planData)
            planData = []

        for plan in allPlans:

            idValue = plan[0]
            size_num = plan[1]
            file_num = plan[2]
            plan_no = plan[3]
            name = plan[4]
            address = plan[5]
            townLA = plan[6]
            job = plan[7]
            date = plan[8]
            if str(date) == 'None':
                date = '1900/01/01'
            initials = plan[9]
            map = plan[10]
            lot = plan[11]
            map_bk_lot = plan[12]
            surveyor = plan[13]
            notes = plan[14]
            cd_no = plan[15]
            latitude = plan[16]
            longitude = plan[17]
            sTown = self.getTown(townLA)

            maps = map_bk_lot.split(",")

            cLayer.setSubsetString("town = '{}' ".format(sTown))
            it = cLayer.getFeatures()
            ids = [i.id() for i in it]

            for x in range(0, len(maps)):

                try:
                    it2 = cLayer.getFeatures(
                        QgsFeatureRequest().setFilterExpression(u'"map_bk_lot" = {0}'.format(maps[x])))
                    newIds = [i2.id() for i2 in it2]
                    idsToSel = list(set(ids).intersection(newIds))

                    cLayer.selectByIds(idsToSel, 1)
                    features = cLayer.selectedFeatures()
                    provider = cLayer.dataProvider()
                    spIndex = QgsSpatialIndex()

                    feat = QgsFeature()
                    fit = provider.getFeatures()

                    while fit.nextFeature(feat):
                        spIndex.insertFeature(feat)

                    try:
                        geometry = features[0].geometry()
                    except Exception as e:
                        return

                    centroid = geometry.centroid().asPoint()
                    nearestIds = spIndex.nearestNeighbor(centroid, 1)

                    geom = None
                    for feat in features:

                        for f in nearestIds:
                            if feat['objectid'] == f:
                                pass
                            else:
                                zipcode = feat['zipcode']
                                county = feat['county']
                                l_l = feat['lat_lon']

                        if geom == None:
                            geom = feat.geometry()

                        else:
                            geom = geom.combine(feat.geometry())

                except Exception as e:
                    self.vl = QgsProject.instance().mapLayersByName('parcels')[0]
                    self.vl.setSubsetString('gid > 1')
                    self.vl.selectByIds([])
                    exc_type, exc_obj, exc_tb = sys.exc_info()
                    fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
                    QMessageBox.critical(self.iface.mainWindow(), "EXCEPTION",
                                         "Details: " + str(exc_type) + ' ' + str(fname) + ' ' + str(
                                             exc_tb.tb_lineno) + ' ' + str(e))
                    QGuiApplication.restoreOverrideCursor()
                    return

            cLayer.selectByIds([])

            self.vl = QgsProject.instance().mapLayersByName('plans')[0]
            self.iface.setActiveLayer(self.vl)
            self.iface.actionToggleEditing().trigger()
            feature = QgsFeature()

            try:

                sourceCrs = QgsCoordinateReferenceSystem(102683)
                destCrs = QgsCoordinateReferenceSystem(102683)
                tr = QgsCoordinateTransform(sourceCrs, destCrs, QgsProject.instance())
                geom.transform(tr)
                feature.setGeometry(geom)

                dataProvider = self.vl.dataProvider()
                dataProvider.addFeature(feature)
                self.iface.activeLayer().commitChanges()
                self.vl.dataProvider().forceReload()
                self.iface.mapCanvas().refresh()
                self.selectLastFeature()

                newF = self.vl.selectedFeatures()[0]
                self.iface.actionToggleEditing().trigger()

                idx = dataProvider.fieldNameIndex('idValue')
                self.vl.changeAttributeValue(newF.id(), idx, int(idValue))
                idx = dataProvider.fieldNameIndex('size_no')
                self.vl.changeAttributeValue(newF.id(), idx, size_num)
                idx = dataProvider.fieldNameIndex('file_no')
                self.vl.changeAttributeValue(newF.id(), idx, file_num)
                idx = dataProvider.fieldNameIndex('plan_no')
                self.vl.changeAttributeValue(newF.id(), idx, plan_no)
                idx = dataProvider.fieldNameIndex('name')
                self.vl.changeAttributeValue(newF.id(), idx, name)
                idx = dataProvider.fieldNameIndex('address')
                self.vl.changeAttributeValue(newF.id(), idx, address)
                idx = dataProvider.fieldNameIndex('town')
                self.vl.changeAttributeValue(newF.id(), idx, townLA)
                idx = dataProvider.fieldNameIndex('town_Parcels')
                self.vl.changeAttributeValue(newF.id(), idx, sTown)
                idx = dataProvider.fieldNameIndex('job')
                self.vl.changeAttributeValue(newF.id(), idx, job)
                idx = dataProvider.fieldNameIndex('date')
                self.vl.changeAttributeValue(newF.id(), idx, date)
                idx = dataProvider.fieldNameIndex('initials')
                self.vl.changeAttributeValue(newF.id(), idx, initials)
                idx = dataProvider.fieldNameIndex('map')
                self.vl.changeAttributeValue(newF.id(), idx, map)
                idx = dataProvider.fieldNameIndex('lot')
                self.vl.changeAttributeValue(newF.id(), idx, lot)
                idx = dataProvider.fieldNameIndex('map_bk_lot')
                self.vl.changeAttributeValue(newF.id(), idx, map_bk_lot)
                idx = dataProvider.fieldNameIndex('surveyor')
                self.vl.changeAttributeValue(newF.id(), idx, surveyor)
                idx = dataProvider.fieldNameIndex('notes')
                self.vl.changeAttributeValue(newF.id(), idx, notes)
                idx = dataProvider.fieldNameIndex('cd_no')
                self.vl.changeAttributeValue(newF.id(), idx, cd_no)
                idx = dataProvider.fieldNameIndex('latitude')
                self.vl.changeAttributeValue(newF.id(), idx, latitude)
                idx = dataProvider.fieldNameIndex('longitude')
                self.vl.changeAttributeValue(newF.id(), idx, longitude)
                self.vl.updateFields()
                self.iface.activeLayer().commitChanges()
                geom = None

            except Exception as e:

                error_count = error_count + 1
                exc_type, exc_obj, exc_tb = sys.exc_info()
                fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
                QMessageBox.critical(self.iface.mainWindow(), "EXCEPTION",
                                     "Details: " + str(exc_type) + ' ' + str(fname) + ' ' + str(
                                         exc_tb.tb_lineno) + ' ' + str(e))
                QgsMessageLog.logMessage('ERROR: | ' + str(plan_no) + ' with ' + str(maps[x]), 'sGIS',
                                         level=Qgis.Info)
                self.iface.actionToggleEditing().trigger()
                QGuiApplication.restoreOverrideCursor()

        self.vl = QgsProject.instance().mapLayersByName('parcels')[0]
        self.vl.setSubsetString('gid > 1')
        self.vl.selectByIds([])

        QgsMessageLog.logMessage('DONE.', 'sGIS', level=Qgis.Info)

    def getTown(self, town):

        if town == 'ARROW':
            town = 'Arrowsic'
        elif town == 'AUGUSTA':
            town = 'Augusta'
        elif town == 'ALNA':
            town = 'Alna'
        elif town == 'EDG':
            town = 'Edgecomb'
        elif town == 'EDGE':
            town = 'Edgecomb'
        elif town == 'BBY':
            town = 'Boothbay'
        elif town == 'BBH':
            town = 'Boothbay Harbor'
        elif town == 'WBATH':
            town = 'West Bath'
        elif town == 'SPT':
            town = 'Southport'
        elif town == 'BRISTOL':
            town = 'Bristol'
        elif town == 'BOWD':
            town = 'Bowdoinham'
        elif town == 'ELIOT':
            town = 'Eliot'
        elif town == 'BRUN':
            town = 'Brunswick'
        elif town == 'CAMDEN':
            town = 'Camden'
        elif town == 'BRIS':
            town = 'Bristol'
        elif town == 'CHRCOVE':
            town = 'South Bristol'
        elif town == 'S.BRIS':
            town = 'South Bristol'
        elif town == 'SBRIS':
            town = 'South Bristol'
        elif town == 'BATH':
            town = 'Bath'
        elif town == 'PHIP':
            town = 'Phippsburg'
        elif town == 'HARPS':
            town = 'Harpswell'
        elif town == 'BRUNS':
            town = 'Brunswick'
        elif town == 'FALMTH':
            town = 'Falmouth'
        elif town == 'FRNSHP':
            town = 'Friendship'
        elif town == 'FRPT':
            town = 'Freeport'
        elif town == 'GEO':
            town = 'Georgetown'
        elif town == 'GLDSBORO':
            town = 'Gouldsboro'
        elif town == 'Milbridge':
            town = 'Milbridge'
        elif town == 'MONMTH':
            town = 'Monmouth'
        elif town == 'NEWHRBR':
            town = 'Bristol'
        elif town == 'POWNL':
            town = 'Pownal'
        elif town == 'PORTLAND':
            town = 'Portland'
        elif town == 'READFIELD':
            town = 'Readfield'
        elif town == 'RICH':
            town = 'Richmond'
        elif town == 'RKPT':
            town = 'Rockport'
        elif town == 'RNDPND':
            town = 'Bristol'
        elif town == 'CUMB':
            town = 'Cumberland'
        elif town == 'St.GEO':
            town = 'Saint George'
        elif town == 'STGEO':
            town = 'Saint George'
        elif town == 'WALPOLE':
            town = 'Walpole'
        elif town == 'WATERBORO':
            town = 'Waterboro'
        elif town == 'WHTF':
            town = 'Whitefield'
        elif town == 'WTVL':
            town = 'Waterville'
        elif town == 'YAR':
            town = 'Yarmouth'
        elif town == 'WISC':
            town = 'Wiscasset'
        elif town == 'TOPS':
            town = 'Topsham'
        elif town == 'WOOL':
            town = 'Woolwich'
        elif town == 'WALDO':
            town = 'Waldoboro'
        elif town == 'Rnd Pond':
            town = 'Round Pond'
        elif town == 'JEFF':
            town = 'Jefferson'
        elif town == 'GEOTN':
            town = 'Georgetown'
        elif town == 'NOBLE':
            town = 'Nobleboro'
        elif town == 'NOB':
            town = 'Nobleboro'
        elif town == 'OWLHD':
            town = 'Owls Head'
        elif town == 'Bowdoin':
            pass
        elif town == 'DRES':
            town = 'Dresden'
        elif town == 'DAM':
            town = 'Damariscotta'
        elif town == 'NEWC':
            town = 'Newcastle'
        elif town == 'WESTP':
            town = 'Westport Island'
        elif town == 'WEST':
            town = 'Westport Island'
        elif town == 'BREM':
            town = 'Bremen'
        elif town == 'GARD':
            town = 'Gardiner'
        elif town == 'MONHE':
            town = 'Monhegan'
        elif town == 'POPHAM':
            town = 'Popham'
        elif town == 'BRIST':
            town = 'Bristol'
        elif town == 'ROCK':
            town = 'Rockland'
        elif town == 'LISBONFALLS':
            town = 'Lisbon'
        elif town == 'WHIT':
            town = 'Whiting'
        elif town == 'WATERBORO':
            town = 'Waterboro'
        else:
            pass
        return town

    def selectLastFeature(self):

        f2 = self.vl.getFeatures()
        fCount = self.vl.featureCount()

        fIds = []
        fIds = [f.id() for f in f2]
        fIds.sort()

        fId = [fIds[-1]]
        self.vl.selectByIds(fId)


class sgis_suppImportXLSX(object):

    def __init__(self, iface):
        self.iface = iface

    def initGui(self):

        self.action = QAction("&Supplemental Import from .XLSX", self.iface.mainWindow())
        self.action.triggered.connect(self.run)
        self.action.trigger()

    def run(self):
        global idsToSel
        self.vl = QgsProject.instance().mapLayersByName('parcels')[0]
        self.iface.setActiveLayer(self.vl)
        cLayer = self.iface.mapCanvas().currentLayer()

        import openpyxl
        # if retained, rework required
        path = "C:\\sGIS\\WIP.xlsx"
        wb_obj = openpyxl.load_workbook(path)
        sheet_obj = wb_obj.active

        max_col = sheet_obj.max_column
        max_row = sheet_obj.max_row
        planData = []
        allPlans = []
        error_count = 0

        for j in range(2, max_row + 1):

            for i in range(1, max_col + 1):
                cell_obj = sheet_obj.cell(row=j, column=i)
                planData.append(str(cell_obj.value))
            allPlans.append(planData)
            planData = []

        for plan in allPlans:

            idValue = plan[0]
            size_num = plan[1]
            file_num = plan[2]
            job_number = plan[3]
            name = plan[4]
            address = plan[5]
            townLA = plan[6]
            job_type = plan[7]
            date = plan[8]
            QgsMessageLog.logMessage(str(date), 'sGIS', level=Qgis.Info)
            if str(date) == 'None':
                date = '1900/01/01'

            initials = plan[9]
            map = plan[10]
            lot = plan[11]
            map_bk_lot = plan[12]
            surveyor = plan[13]
            notes = plan[14]
            cd_no = plan[15]
            latitude = plan[16]
            longitude = plan[17]
            sTown = self.getTown(townLA)

            maps = map_bk_lot.split(",")

            cLayer.setSubsetString("town = '{}' ".format(sTown))
            it = cLayer.getFeatures()
            ids = [i.id() for i in it]

            for x in range(0, len(maps)):

                expr2 = QgsExpression("map_bk_lot = '{}' ".format(maps[x]))

                try:
                    it2 = cLayer.getFeatures(
                        QgsFeatureRequest().setFilterExpression(u'"map_bk_lot" = {0}'.format(maps[x])))
                    newIds = [i2.id() for i2 in it2]
                    idsToSel = list(set(ids).intersection(newIds))
                    cLayer.selectByIds(idsToSel, 1)
                    features = cLayer.selectedFeatures()
                    provider = cLayer.dataProvider()

                    spIndex = QgsSpatialIndex()

                    feat = QgsFeature()
                    fit = provider.getFeatures()

                    while fit.nextFeature(feat):
                        spIndex.insertFeature(feat)

                    geometry = features[0].geometry()
                    centroid = geometry.centroid().asPoint()

                    nearestIds = spIndex.nearestNeighbor(centroid, 1)

                    geom = None
                    for feat in features:

                        for f in nearestIds:
                            if feat['objectid'] == f:
                                pass
                            else:
                                zipcode = feat['zipcode']
                                county = feat['county']
                                l_l = feat['lat_lon']

                        if geom == None:
                            geom = feat.geometry()

                        else:
                            geom = geom.combine(feat.geometry())

                except Exception as e:
                    exc_type, exc_obj, exc_tb = sys.exc_info()
                    fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
                    QMessageBox.critical(self.iface.mainWindow(), "EXCEPTION",
                                         "Details: " + str(exc_type) + ' ' + str(fname) + ' ' + str(
                                             exc_tb.tb_lineno) + ' ' + str(e))
                    QGuiApplication.restoreOverrideCursor()
                    return

            cLayer.selectByIds([])

            self.vl = QgsProject.instance().mapLayersByName('supplementals')[0]
            self.vl.setSubsetString('')
            self.iface.setActiveLayer(self.vl)
            feature = QgsFeature()
            sourceCrs = QgsCoordinateReferenceSystem(102683)
            destCrs = QgsCoordinateReferenceSystem(102683)
            tr = QgsCoordinateTransform(sourceCrs, destCrs, QgsProject.instance())
            geom.transform(tr)
            feature.setGeometry(geom)

            dataProvider = self.vl.dataProvider()
            dataProvider.addFeature(feature)
            self.iface.activeLayer().commitChanges()
            self.vl.dataProvider().forceReload()
            self.iface.mapCanvas().refresh()
            self.selectLastFeature()
            newF = self.vl.selectedFeatures()[0]

            try:
                lat_lon = formatLL(l_l)
            except Exception as e:
                lat_lon = ''
                pass

            self.iface.actionToggleEditing().trigger()

            sid = newF['sid']

            idx = dataProvider.fieldNameIndex('job_number')
            self.vl.changeAttributeValue(newF.id(), idx, job_number)
            idx = dataProvider.fieldNameIndex('client_name')
            self.vl.changeAttributeValue(newF.id(), idx, name)
            idx = dataProvider.fieldNameIndex('locus_addr')
            self.vl.changeAttributeValue(newF.id(), idx, address)
            idx = dataProvider.fieldNameIndex('town')
            self.vl.changeAttributeValue(newF.id(), idx, sTown)
            idx = dataProvider.fieldNameIndex('county')
            self.vl.changeAttributeValue(newF.id(), idx, county)
            idx = dataProvider.fieldNameIndex('zipcode')
            self.vl.changeAttributeValue(newF.id(), idx, zipcode)
            idx = dataProvider.fieldNameIndex('date_recorded')
            self.vl.changeAttributeValue(newF.id(), idx, date)
            idx = dataProvider.fieldNameIndex('map_bk_lot')
            self.vl.changeAttributeValue(newF.id(), idx, map_bk_lot)
            idx = dataProvider.fieldNameIndex('supp_type')
            self.vl.changeAttributeValue(newF.id(), idx, 'K')
            idx = dataProvider.fieldNameIndex('folder_type')
            self.vl.changeAttributeValue(newF.id(), idx, surveyor)
            idx = dataProvider.fieldNameIndex('job_desc')
            self.vl.changeAttributeValue(newF.id(), idx, 'Notes: ' + notes + ' | JOB: ' + job_type)
            idx = dataProvider.fieldNameIndex('job_type')
            self.vl.changeAttributeValue(newF.id(), idx, job_type)
            idx = dataProvider.fieldNameIndex('objectid')
            self.vl.changeAttributeValue(newF.id(), idx, idsToSel[0])
            idx = dataProvider.fieldNameIndex('plan_no')
            self.vl.changeAttributeValue(newF.id(), idx, job_number)
            idx = dataProvider.fieldNameIndex('old_plan')
            self.vl.changeAttributeValue(newF.id(), idx, job_number + ' (' + job_type + ')')
            idx = dataProvider.fieldNameIndex('lat_lon')
            self.vl.changeAttributeValue(newF.id(), idx, lat_lon)

            self.vl.updateFields()
            self.iface.activeLayer().commitChanges()
            self.vl.dataProvider().forceReload()
            self.iface.mapCanvas().refresh()
            geom = None

        self.vl = QgsProject.instance().mapLayersByName('supplementals')[0]
        self.iface.setActiveLayer(self.vl)
        self.vl.setSubsetString("supp_type != 'X'")
        cLayer.setSubsetString("gid > 1")

        QgsMessageLog.logMessage('DONE.', 'sGIS', level=Qgis.Info)

    def feature_added(self, featureAdded):
        layer = self.iface.activeLayer()
        layer.featureAdded.disconnect()
        layer.select(featureAdded)
        layer.commitChanges()
        self.selectLastFeature(layer)

    def getTown(self, town):
        if town == 'ARROW':
            town = 'Arrowsic'
        elif town == 'AUGUSTA':
            town = 'Augusta'
        elif town == 'ALNA':
            town = 'Alna'
        elif town == 'EDG':
            town = 'Edgecomb'
        elif town == 'EDGE':
            town = 'Edgecomb'
        elif town == 'BBY':
            town = 'Boothbay'
        elif town == 'BBH':
            town = 'Boothbay Harbor'
        elif town == 'WBATH':
            town = 'West Bath'
        elif town == 'SPT':
            town = 'Southport'
        elif town == 'BRISTOL':
            town = 'Bristol'
        elif town == 'BOWD':
            town = 'Bowdoinham'
        elif town == 'ELIOT':
            town = 'Eliot'
        elif town == 'BRUN':
            town = 'Brunswick'
        elif town == 'CAMDEN':
            town = 'Camden'
        elif town == 'BRIS':
            town = 'Bristol'
        elif town == 'CHRCOVE':
            town = 'South Bristol'
        elif town == 'S.BRIS':
            town = 'South Bristol'
        elif town == 'SBRIS':
            town = 'South Bristol'
        elif town == 'BATH':
            town = 'Bath'
        elif town == 'PHIP':
            town = 'Phippsburg'
        elif town == 'HARPS':
            town = 'Harpswell'
        elif town == 'BRUNS':
            town = 'Brunswick'
        elif town == 'FALMTH':
            town = 'Falmouth'
        elif town == 'FRNSHP':
            town = 'Friendship'
        elif town == 'FRPT':
            town = 'Freeport'
        elif town == 'GEO':
            town = 'Georgetown'
        elif town == 'GLDSBORO':
            town = 'Gouldsboro'
        elif town == 'Milbridge':
            town = 'Milbridge'
        elif town == 'MONMTH':
            town = 'Monmouth'
        elif town == 'NEWHRBR':
            town = 'Bristol'
        elif town == 'POWNL':
            town = 'Pownal'
        elif town == 'PORTLAND':
            town = 'Portland'
        elif town == 'READFIELD':
            town = 'Readfield'
        elif town == 'RICH':
            town = 'Richmond'
        elif town == 'RKPT':
            town = 'Rockport'
        elif town == 'RNDPND':
            town = 'Bristol'
        elif town == 'CUMB':
            town = 'Cumberland'
        elif town == 'St.GEO':
            town = 'Saint George'
        elif town == 'WALPOLE':
            town = 'Walpole'
        elif town == 'WATERBORO':
            town = 'Waterboro'
        elif town == 'WHTF':
            town = 'Whitefield'
        elif town == 'WTVL':
            town = 'Waterville'
        elif town == 'YAR':
            town = 'Yarmouth'
        elif town == 'WISC':
            town = 'Wiscasset'
        elif town == 'TOPS':
            town = 'Topsham'
        elif town == 'WOOL':
            town = 'Woolwich'
        elif town == 'WALDO':
            town = 'Waldoboro'
        elif town == 'Rnd Pond':
            town = 'Round Pond'
        elif town == 'JEFF':
            town = 'Jefferson'
        elif town == 'GEOTN':
            town = 'Georgetown'
        elif town == 'NOBLE':
            town = 'Nobleboro'
        elif town == 'NOB':
            town = 'Nobleboro'
        elif town == 'OWLHD':
            town = 'Owls Head'
        elif town == 'Bowdoin':
            pass
        elif town == 'DRES':
            town = 'Dresden'
        elif town == 'DAM':
            town = 'Damariscotta'
        elif town == 'NEWC':
            town = 'Newcastle'
        elif town == 'WESTP':
            town = 'Westport Island'
        elif town == 'WEST':
            town = 'Westport Island'
        elif town == 'BREM':
            town = 'Bremen'
        elif town == 'GARD':
            town = 'Gardiner'
        elif town == 'MONHE':
            town = 'Monhegan'
        elif town == 'POPHAM':
            town = 'Popham'
        elif town == 'BRIST':
            town = 'Bristol'
        elif town == 'ROCK':
            town = 'Rockland'
        elif town == 'LISBONFALLS':
            town = 'Lisbon'
        else:
            pass
        return town

    def selectLastFeature(self):

        f2 = self.vl.getFeatures()
        fCount = self.vl.featureCount()

        fIds = []
        fIds = [f.id() for f in f2]
        fIds.sort()

        fId = [fIds[-1]]
        self.vl.selectByIds(fId)


class sgis_jobImportXLSX(object):

    def __init__(self, iface):

        self.iface = iface

    def initGui(self):

        self.action = QAction("&Job Import from .XLSX", self.iface.mainWindow())
        self.action.triggered.connect(self.run)
        self.action.trigger()

    def run(self):

        self.vl = QgsProject.instance().mapLayersByName('parcels')[0]
        self.iface.setActiveLayer(self.vl)
        cLayer = self.iface.mapCanvas().currentLayer()

        jLayer = QgsProject.instance().mapLayersByName('jobs')[0]
        # path = "C:\\sGIS\\jobsWIP.xlsx"

        try:
            qfd = QFileDialog()
            title = 'Open File'
            # if retained, rework required
            path = "C:\\s_GIS\\"
            f = QFileDialog.getOpenFileName(qfd, title, path)
            path = f[0]
            wb_obj = openpyxl.load_workbook(path)

        except Exception:
            return

        sheet_obj = wb_obj.active
        max_col = sheet_obj.max_column
        max_row = sheet_obj.max_row
        jobData = []
        allJobs = []
        allIds = []
        error_count = 0
        QgsMessageLog.logMessage('LOADING | ' + str(path) + '...', 'sGIS', level=Qgis.Info)
        recs = max_row - 1
        QgsMessageLog.logMessage('Records found: ' + str(recs), 'sGIS', level=Qgis.Info)

        if recs == 0:
            return

        for j in range(2, max_row + 1):

            for i in range(1, max_col + 1):
                cell_obj = sheet_obj.cell(row=j, column=i)
                # QgsMessageLog.logMessage(str(j) + ' ' + str(i), 'sGIS', level=Qgis.Info)
                jobData.append(str(cell_obj.value))

            allJobs.append(jobData)
            jobData = []

        for job in allJobs:

            job_number = job[0]
            name = job[1]
            address = job[2]
            town = job[3]
            sTown = self.getTown(town)
            date = job[4]
            notes = job[5]
            job_type = job[5]
            map_bk_lot = job[6]

            QgsMessageLog.logMessage('IMPORTING | ' + str(job_number) + '...', 'sGIS', level=Qgis.Info)

            try:
                sDate = datetime.datetime.strptime(date, '%m/%d/%Y')
                finalDate = '{:%Y-%m-%d}'.format(sDate)
                date = finalDate

            except Exception:
                pass

            jLayer.setSubsetString("job_number = '{}' ".format(job_number))
            jIt = jLayer.getFeatures()

            for j in jIt:

                if job_number == j['job_number']:
                    QgsMessageLog.logMessage('WARNING | ' + str(job_number) + ' ALREADY EXISTS in DB!', 'sGIS',
                                             level=Qgis.Info)
                    jLayer.setSubsetString("id > 1")

                    reply = QMessageBox.question(self.iface.mainWindow(), str(job_number) + ' ALREADY EXISTS!',
                                                 'A duplicate will be created in GIS.  Continue?',
                                                 QMessageBox.Ok, QMessageBox.Cancel)
                    if reply == QMessageBox.Ok:
                        jLayer.setSubsetString("id > 1")

                    else:
                        jLayer.setSubsetString("id > 1")
                        self.iface.setActiveLayer(jLayer)
                        QgsMessageLog.logMessage('CANCELLED | ' + str(job_number) + ' import process aborted.', 'sGIS',
                                                 level=Qgis.Info)
                        return

                else:
                    jLayer.setSubsetString("id > 1")
                    self.iface.setActiveLayer(jLayer)
                    return

            maps = map_bk_lot.split(",")

            cLayer.setSubsetString("town = '{}' ".format(sTown))
            it = cLayer.getFeatures()
            ids = [i.id() for i in it]

            for x in range(0, len(maps)):

                expr2 = QgsExpression("map_bk_lot = '{}' ".format(maps[x]))

                try:
                    it2 = cLayer.getFeatures(QgsFeatureRequest(expr2))
                    newIds = [i2.id() for i2 in it2]
                    idsToSel = list(set(ids).intersection(newIds))
                    cLayer.selectByIds(idsToSel, 1)
                    features = cLayer.selectedFeatures()

                    provider = cLayer.dataProvider()

                    spIndex = QgsSpatialIndex()  # create spatial index object

                    feat = QgsFeature()
                    fit = provider.getFeatures()  # gets all features in layer

                    # insert features to index
                    while fit.nextFeature(feat):
                        spIndex.insertFeature(feat)

                    geometry = features[0].geometry()
                    centroid = geometry.centroid().asPoint()

                    # QgsSpatialIndex.nearestNeighbor (QgsPoint point, int neighbors)
                    nearestIds = spIndex.nearestNeighbor(centroid, 1)  # we need only one neighbour
                    QgsMessageLog.logMessage('nearestIds | ' + str(nearestIds), 'sGIS',
                                             level=Qgis.Info)

                    geom = None
                    for feat in features:

                        if geom == None:
                            geom = feat.geometry()

                        else:
                            geom = geom.combine(feat.geometry())

                except Exception as e:
                    exc_type, exc_obj, exc_tb = sys.exc_info()
                    fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
                    QMessageBox.critical(self.iface.mainWindow(), "EXCEPTION",
                                         "Details: " + str(exc_type) + ' ' + str(fname) + ' ' + str(
                                             exc_tb.tb_lineno) + ' ' + str(e))
                    QGuiApplication.restoreOverrideCursor()
                    return

            cLayer.selectByIds([])

            self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
            self.iface.setActiveLayer(self.vl)
            self.iface.actionToggleEditing().trigger()
            feature = QgsFeature()

            try:

                sourceCrs = QgsCoordinateReferenceSystem(102683)
                destCrs = QgsCoordinateReferenceSystem(26919)
                tr = QgsCoordinateTransform(sourceCrs, destCrs, QgsProject.instance())
                geom.transform(tr)
                feature.setGeometry(geom)

                dataProvider = self.vl.dataProvider()
                layer = QgsProject.instance().mapLayersByName('jobs')[0]
                dataProvider.addFeature(feature)
                self.iface.activeLayer().commitChanges()
                self.vl.dataProvider().forceReload()
                self.iface.mapCanvas().refresh()

                self.selectLastFeature()
                newF = self.vl.selectedFeatures()[0]
                try:
                    newF = save_job_centroid(newF, self.vl)
                    newF = save_job_measurements(newF, self.vl)
                    newF = save_job_boundaries(newF, self.vl)
                    locus_address = parcel_job_locus_address(newF, self.vl)
                except RuntimeError as error:
                    QgsMessageLog.logMessage('Job import stopped: {}'.format(error), 'sGIS', level=Qgis.Warning)
                    QMessageBox.critical(self.iface.mainWindow(), 'Job import stopped', str(error))
                    QGuiApplication.restoreOverrideCursor()
                    return

                self.iface.actionToggleEditing().trigger()

                job_id = newF['job_id']

                idx = dataProvider.fieldNameIndex('job_number')
                self.vl.changeAttributeValue(newF.id(), idx, job_number)
                idx = dataProvider.fieldNameIndex('locus_addr')
                if not self.vl.changeAttributeValue(newF.id(), idx, locus_address if locus_address is not None else address):
                    QMessageBox.critical(self.iface.mainWindow(), 'Job import stopped',
                                         'The job remains saved, but its locus address could not be updated. Review the jobs edits before retrying.')
                    QGuiApplication.restoreOverrideCursor()
                    return
                idx = dataProvider.fieldNameIndex('date_requested')
                self.vl.changeAttributeValue(newF.id(), idx, date)
                idx = dataProvider.fieldNameIndex('map_bk_lot')
                self.vl.changeAttributeValue(newF.id(), idx, map_bk_lot)
                idx = dataProvider.fieldNameIndex('job_desc')
                self.vl.changeAttributeValue(newF.id(), idx, notes)
                idx = dataProvider.fieldNameIndex('job_type')
                self.vl.changeAttributeValue(newF.id(), idx, job_type)
                idx = dataProvider.fieldNameIndex('objectid')
                self.vl.changeAttributeValue(newF.id(), idx, idsToSel[0])
                idx = dataProvider.fieldNameIndex('plan_no')
                self.vl.changeAttributeValue(newF.id(), idx, job_number)
                idx = dataProvider.fieldNameIndex('old_plan')
                self.vl.changeAttributeValue(newF.id(), idx, job_number + ' (' + job_type + ')')

                self.vl.updateFields()
                if not self.vl.commitChanges():
                    QMessageBox.critical(self.iface.mainWindow(), 'Job import stopped',
                                         'The job remains saved, but its imported attributes could not be saved: {}. Review the jobs edits before retrying.'.format(
                                             '; '.join(self.vl.commitErrors())))
                    QGuiApplication.restoreOverrideCursor()
                    return
                saved = self.vl.getFeature(newF.id())
                expected_locus = locus_address if locus_address is not None else address
                if not saved.isValid() or QgsVariantUtils.isNull(saved['locus_addr']) or str(saved['locus_addr']) != expected_locus:
                    QMessageBox.critical(self.iface.mainWindow(), 'Job import stopped',
                                         'The job remains saved, but its locus address could not be verified.')
                    QGuiApplication.restoreOverrideCursor()
                    return

                self.abutters_dialog = sgis_abutters(self.iface)
                self.abutters_dialog.run()

                feature = QgsFeature()
                self.vl = QgsProject.instance().mapLayersByName('contacts')[0]
                self.iface.setActiveLayer(self.vl)
                dataProvider = self.vl.dataProvider()

                self.iface.actionToggleEditing().trigger()
                dataProvider.addFeature(feature)
                self.iface.activeLayer().commitChanges()
                self.iface.mapCanvas().refresh()

                self.selectLastFeature()
                newF = self.vl.selectedFeatures()[0]

                self.iface.actionToggleEditing().trigger()
                idx = dataProvider.fieldNameIndex('jobs_id')
                self.vl.changeAttributeValue(newF.id(), idx, job_id)
                idx = dataProvider.fieldNameIndex('contact_name')
                self.vl.changeAttributeValue(newF.id(), idx, name)
                idx = dataProvider.fieldNameIndex('contact_type')
                self.vl.changeAttributeValue(newF.id(), idx, 'IMPORTED')
                idx = dataProvider.fieldNameIndex('contact_addr')
                self.vl.changeAttributeValue(newF.id(), idx, address)
                idx = dataProvider.fieldNameIndex('primary_contact')
                self.vl.changeAttributeValue(newF.id(), idx, name)
                idx = dataProvider.fieldNameIndex('client')
                self.vl.changeAttributeValue(newF.id(), idx, 't')
                idx = dataProvider.fieldNameIndex('folder')
                self.vl.changeAttributeValue(newF.id(), idx, 't')

                self.vl.updateFields()

                self.iface.activeLayer().commitChanges()
                self.vl.dataProvider().forceReload()
                self.iface.mapCanvas().refresh()
                geom = None

            except Exception as e:
                error_count = error_count + 1
                exc_type, exc_obj, exc_tb = sys.exc_info()
                fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]

                QgsMessageLog.logMessage('ERROR: | ' + str(job_number) + ' with ' + str(maps[x]) + ' | ' + 'Details: '
                                         + str(exc_type) + ' ' + str(fname) + ' ' + str(exc_tb.tb_lineno)
                                         + ' ' + str(e), 'sGIS', level=Qgis.Info)

                self.iface.actionToggleEditing().trigger()
                QGuiApplication.restoreOverrideCursor()

        self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
        self.iface.setActiveLayer(self.vl)
        cLayer.setSubsetString('gid > 1')
        self.vl.selectByIds([])

        QgsMessageLog.logMessage('DONE.', 'sGIS', level=Qgis.Info)

    def getTown(self, town):

        if town == 'Arrowsic':
            pass
        elif town == 'AUGUSTA':
            town = 'Augusta'
        elif town == 'EDG':
            town = 'Edgecomb'
        elif town == 'BBY':
            town = 'Boothbay'
        elif town == 'BBH':
            town = 'Boothbay Harbor'
        elif town == 'WBATH':
            town = 'West Bath'
        elif town == 'SPT':
            town = 'Southport'
        elif town == 'BRISTOL':
            town = 'Bristol'
        elif town == 'S.BRIS':
            town = 'South Bristol'
        elif town == 'BATH':
            town = 'Bath'
        elif town == 'PHIPPS':
            town = 'Phippsburg'
        elif town == 'HARPS':
            town = 'Harpswell'
        elif town == 'BRUNS':
            town = 'Brunswick'
        elif town == 'WISC':
            town = 'Wiscasset'
        elif town == 'TOPS':
            town = 'Topsham'
        elif town == 'WOOL':
            town = 'Woolwich'
        elif town == 'WALDO':
            town = 'Waldoboro'
        elif town == 'Rnd Pond':
            town = 'Round Pond'
        elif town == 'JEFF':
            town = 'Jefferson'
        elif town == 'GEOTN':
            town = 'Georgetown'
        elif town == 'Nobleboro':
            pass
        elif town == 'Bowdoin':
            pass
        elif town == 'DRES':
            town = 'Dresden'
        elif town == 'DAM':
            town = 'Damariscotta'
        elif town == 'NEWC':
            town = 'Newcastle'
        elif town == 'WESTP':
            town = 'Westport Island'
        elif town == 'BREM':
            town = 'Bremen'
        elif town == 'Gardiner':
            pass
        elif town == 'MONHE':
            town = 'Monhegan'
        elif town == 'POPHAM':
            town = 'Popham'
        elif town == 'BRIST':
            town = 'Bristol'
        else:
            pass
        return town

    def selectLastFeature(self):

        f2 = self.vl.getFeatures()
        fCount = self.vl.featureCount()

        fIds = []
        fIds = [f.id() for f in f2]
        fIds.sort()

        fId = [fIds[-1]]
        self.vl.selectByIds(fId)


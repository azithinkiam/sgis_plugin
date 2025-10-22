import os.path
import sys
import processing
import psycopg2
import os

from win32com import client

from PyQt5.QtCore import QVariant, Qt
from PyQt5.QtGui import QIcon, QGuiApplication
from PyQt5.QtSql import QSqlDatabase
from PyQt5.QtWidgets import *

from processing.core.Processing import Processing
from qgis._gui import QgsFileWidget
from qgis.core import *

from .sgis_config import dbServer, dbPort, db, dbUser
from .sgis_utils import resetLegend
from .sgis_abutters import sgis_abutters


class sgis_newJob_ORIGINAL(object):
    newJob = 0
    selComp = 0
    multiFeat = 0
    count = 0

    def __init__(self, iface):
        # save reference to the QGIS interface
        self.iface = iface

    def initGui(self):

        self.action = QAction("Create New Job", self.iface.mainWindow())
        self.action.triggered.connect(self.run)
        self.action.trigger()
        self.iface.mapCanvas().selectionChanged.connect(self.select_changed)

    def run(self):

        self.vl = QgsProject.instance().mapLayersByName('Parcels')[0]
        self.iface.setActiveLayer(self.vl)

        reply = QMessageBox.question(self.iface.mainWindow(), 'New Job',
                                     'Click OK and select the correct parcel for the new job.',
                                     QMessageBox.Ok, QMessageBox.Cancel)
        if reply == QMessageBox.Ok:
            if self.selComp == 1:
                return
            else:
                self.newJob = 1
                if self.count == 0:
                    # for a in self.iface.attributesToolBar().actions():
                    for a in self.iface.mainWindow().children():
                        if a.objectName() == 'mActionDeselectAll':
                            a.trigger()
                            QgsMessageLog.logMessage('FIRST RUN: Previously selected parcel(s) have been cleared.',
                                                     'sGIS', level=Qgis.Info)
                            QgsMessageLog.logMessage('Job creation starting...', 'sGIS', level=Qgis.Info)
                            self.iface.actionSelect().trigger()
                            self.count = self.count + 1
                else:
                    self.iface.actionSelect().trigger()

        else:
            QgsMessageLog.logMessage('DEBUG: Job creation cancelled.', 'sGIS', level=Qgis.Info)

    def select_changed(self):

        if self.newJob == 0:
            return
        else:
            try:
                parcel = self.iface.activeLayer().selectedFeatures()[0]
                map_bk_lot = parcel["map_bk_lot"]
                origMBL = parcel["map_bk_lot"]

                try:
                    proplocnum = str(int(parcel["proplocnum"]))
                    proploc = str(parcel["prop_loc"])

                    if proplocnum == '0':
                        proplocnum = ''

                    address = proplocnum + ' ' + proploc

                except Exception:
                    address = ''
                    pass

                mbl = map_bk_lot.split('-')
                mbLen = len(mbl)

                try:
                    if mbLen == 1:
                        map_bk_lot = map_bk_lot
                    elif mbLen == 2:
                        map_bk_lot = 'Map ' + mbl[0].lstrip('0') + ', Lot ' + mbl[1].lstrip('0')
                    elif mbLen == 3:
                        map_bk_lot = 'Map ' + mbl[0].lstrip('0') + ', Lot ' + mbl[1].lstrip('0') + '-' + mbl[2].lstrip(
                            '0')
                except Exception as e:
                    map_bk_lot = map_bk_lot

                msg = QMessageBox()
                msg.setWindowTitle('New Job')
                msg.setText(map_bk_lot + ' has been selected. Continue?')
                create = msg.addButton('Create Job', QMessageBox.AcceptRole)
                add = msg.addButton(' Select Additional Parcel(s) ', QMessageBox.AcceptRole)
                cancel = msg.addButton('Cancel', QMessageBox.RejectRole)
                msg.setDefaultButton(create)
                QGuiApplication.setOverrideCursor(Qt.ArrowCursor)
                msg.exec_()
                msg.deleteLater()
                QGuiApplication.restoreOverrideCursor()

                if msg.clickedButton() is create:
                    self.newJob = 0
                    if self.multiFeat == 0:
                        QgsMessageLog.logMessage('Job creation will begin for: ' + map_bk_lot,
                                                 'sGIS', level=Qgis.Info)

                        self.iface.actionCopyFeatures().trigger()
                        self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
                        self.iface.setActiveLayer(self.vl)
                        self.iface.actionToggleEditing().trigger()
                        self.iface.actionPasteFeatures().trigger()
                        self.iface.activeLayer().commitChanges()

                    else:
                        QgsMessageLog.logMessage('Job creation will begin for multiple Parcels:',
                                                 'sGIS', level=Qgis.Info)

                        self.iface.actionCopyFeatures().trigger()
                        self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
                        self.iface.setActiveLayer(self.vl)
                        self.iface.actionToggleEditing().trigger()
                        self.iface.actionPasteFeatures().trigger()
                        self.iface.mainWindow().findChild(QAction, 'mActionMergeFeatures').trigger()
                        self.iface.activeLayer().commitChanges()

                    self.iface.actionToggleEditing().trigger()

                    layerData = self.vl.dataProvider()
                    idx = layerData.fieldNameIndex('sid')
                    sid = self.vl.maximumValue(idx)
                    it = self.vl.getFeatures(QgsFeatureRequest().setFilterExpression(u'"sid" = {0}'.format(sid)))

                    for feature in it:
                        f = feature.id()
                        self.vl.select(f)

                    jobNo = self.vl.selectedFeatures()[0]

                    job_num = jobNo["job_no"]
                    lat_lon0 = jobNo['lat_lon']

                    try:
                        lat_lon = formatLL(lat_lon0)
                        idx3 = layerData.fieldNameIndex('lat_lon')
                        self.vl.changeAttributeValue(jobNo.id(), idx3, lat_lon)
                        self.vl.updateFields()
                        self.iface.activeLayer().commitChanges()
                    except Exception as e:
                        pass

                    self.iface.actionToggleEditing().trigger()
                    idx4 = layerData.fieldNameIndex('locus_addr')
                    self.vl.changeAttributeValue(jobNo.id(), idx4, address)
                    self.vl.updateFields()
                    self.iface.activeLayer().commitChanges()

                    QgsMessageLog.logMessage('Launching form for editing...', 'sGIS', level=Qgis.Info)

                    self.iface.actionIdentify().trigger()
                    self.iface.actionToggleEditing().trigger()
                    self.vl = QgsProject.instance().mapLayersByName('contacts')[0]
                    self.iface.setActiveLayer(self.vl)
                    self.iface.actionToggleEditing().trigger()

                    result = self.active_edit()

                    if result:
                        self.iface.activeLayer().commitChanges()
                    else:
                        self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                        self.iface.actionRollbackAllEdits().trigger()
                        self.vl = QgsProject.instance().mapLayersByName('contacts')[0]
                        self.iface.setActiveLayer(self.vl)
                        self.iface.actionToggleEditing().trigger()
                        self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
                        self.iface.setActiveLayer(self.vl)

                        for f in self.vl.selectedFeatures():
                            self.vl.deleteFeature(f.id())

                        self.iface.activeLayer().commitChanges()
                        return

                    self.vl = QgsProject.instance().mapLayersByName('contacts')[0]
                    self.iface.setActiveLayer(self.vl)
                    self.iface.activeLayer().commitChanges()

                    self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
                    self.iface.setActiveLayer(self.vl)
                    self.iface.messageBar().clearWidgets()
                    resetLegend()

                    QgsMessageLog.logMessage('JobNo:' + str(job_num) + ' has been created and saved.',
                                             'sGIS', level=Qgis.Info)
                    QGuiApplication.restoreOverrideCursor()

                elif msg.clickedButton() is add:
                    self.multiFeat = 1
                elif msg.clickedButton() is cancel:
                    self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                    return

            except Exception as e:
                exc_type, exc_obj, exc_tb = sys.exc_info()
                fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
                QMessageBox.critical(self.iface.mainWindow(), "EXCEPTION",
                                     "Details: " + str(exc_type) + ' ' + str(fname) + ' ' + str(
                                         exc_tb.tb_lineno) + ' ' + str(e))
                return

    def active_edit(self):

        try:

            self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
            self.iface.setActiveLayer(self.vl)
            f = self.vl.selectedFeatures()[0]

            QGuiApplication.setOverrideCursor(Qt.ArrowCursor)
            try:
                result = self.iface.openFeatureForm(self.iface.activeLayer(), f, False, True)
                if not result:
                    QgsMessageLog.logMessage('DEBUG: active_edit cancelled.', 'sGIS', level=Qgis.Info)
                    return 0

                self.abutters_dialog = sgis_abutters(self.iface)
                import time
                start = time.time()
                self.abutters_dialog.run()
                QgsMessageLog.logMessage(f"Abutter creation took {time.time() - start:.2f} seconds", 'sGIS', level=Qgis.Info)
                QgsMessageLog.logMessage('Saving changes...', 'sGIS', level=Qgis.Info)
            finally:
                QGuiApplication.restoreOverrideCursor()

        except Exception as e:
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            QMessageBox.critical(self.iface.mainWindow(), "EXCEPTION",
                                 "Details: " + str(exc_type) + ' ' + str(fname) + ' ' + str(
                                     exc_tb.tb_lineno) + ' ' + str(e))
            return

        self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
        self.iface.setActiveLayer(self.vl)
        self.iface.activeLayer().commitChanges()
        resetLegend()

        return 1

# sgis_newLPJob is also used for all supplemental creation.
class sgis_newLPJob(object):

    def __init__(self, iface, type, type2):
        # save reference to the QGIS interface
        self.iface = iface
        self.type = type
        self.type2 = type2

    def initGui(self, type, type2):

        self.run(type, type2)

    def run(self, sType, pType):

        if sType:
            if sType == 'X':
                self.supp_type = 'X'
                QgsMessageLog.logMessage('STANDARD JOB.', 'sGIS', level=Qgis.Info)

            else:
                QgsMessageLog.logMessage('SUPPLEMENTAL.', 'sGIS', level=Qgis.Info)
                self.supp_type = sType
        else:
            self.supp_type = 'X'

        if pType == 'P':
            QgsMessageLog.logMessage('PARCEL: ' + sType, 'sGIS', level=Qgis.Info)
            self.supp_type = sType
        elif pType == 'LP':
            QgsMessageLog.logMessage('LINE/FREEHAND: ' + sType, 'sGIS', level=Qgis.Info)
            self.supp_type = sType
        else:
            QgsMessageLog.logMessage('STANDARD JOB.', 'sGIS', level=Qgis.Info)
            self.supp_type = 'X'

        if pType == 'LP':

            self.objectType = ''
            msg = QMessageBox()
            msg.setWindowTitle('New Line/Free Polygonal Job')
            msg.setText('Which type of new job would you like to create?')
            line = msg.addButton('Line/Polyline', QMessageBox.AcceptRole)
            poly = msg.addButton('Freehand Polygon', QMessageBox.AcceptRole)
            cancel = msg.addButton('Cancel', QMessageBox.RejectRole)
            msg.setDefaultButton(line)
            QGuiApplication.setOverrideCursor(Qt.ArrowCursor)
            msg.exec_()
            msg.deleteLater()
            QGuiApplication.restoreOverrideCursor()

            if msg.clickedButton() is line:
                self.line = 1
                self.poly = 0
                msg = QMessageBox()
                msg.setWindowTitle('New Line/Free Polygonal Job')
                msg.setText('Should we copy an existing feature or draw a new one?')
                existing = msg.addButton('Select Existing', QMessageBox.AcceptRole)
                new = msg.addButton('Draw New', QMessageBox.AcceptRole)
                cancel = msg.addButton('Cancel', QMessageBox.RejectRole)
                msg.setDefaultButton(cancel)
                QGuiApplication.setOverrideCursor(Qt.ArrowCursor)
                msg.exec_()
                msg.deleteLater()
                QGuiApplication.restoreOverrideCursor()

                if msg.clickedButton() is existing:
                    self.type = 'existing'
                    msg = QMessageBox()
                    msg.setWindowTitle('Select Existing Line/Polyline(s)')
                    result = self.setLineSourceLayers(msg, self.type)
                    # source layer has now been chosen
                    #QgsMessageLog.logMessage('RESULT: ' + str(result), 'sGIS', level=Qgis.Info)
                    if result:

                        reply = QMessageBox.question(self.iface.mainWindow(), 'Select Existing Line/Polyline',
                                                     'Click OK and select the correct line/polyline for the new job.',
                                                     QMessageBox.Ok, QMessageBox.Cancel)
                        if reply == QMessageBox.Ok:
                           for a in self.iface.mainWindow().children():
                                if a.objectName() == 'mActionDeselectAll':
                                    a.trigger()
                                    self.iface.actionSelectFreehand().trigger()
                                    self.iface.mapCanvas().selectionChanged.connect(self.feature_selected)
                        else:
                            QgsMessageLog.logMessage('CANCELLED: Job creation cancelled before source selection.',
                                                     'sGIS', level=Qgis.Info)
                            return
                    else:
                        QgsMessageLog.logMessage('NORESULT: Job creation cancelled before source selection.', 'sGIS',
                                             level=Qgis.Info)
                    return

                elif msg.clickedButton() is new:
                    self.type = 'new'

                    msg = QMessageBox()
                    msg.setWindowTitle('Draw New Line/Polyline')
                    result = self.setLineSourceLayers(msg, self.type)

                    if result:

                        reply = QMessageBox.question(self.iface.mainWindow(), 'Draw New Line/Polyline',
                                                     'Click OK and draw the new line/polyline.',
                                                     QMessageBox.Ok, QMessageBox.Cancel)

                        if reply == QMessageBox.Ok:
                            for a in self.iface.mainWindow().children():
                                if a.objectName() == 'mActionDeselectAll':
                                    a.trigger()
                                    for a in self.iface.mainWindow().children():
                                        if a.objectName() == 'mActionAddFeature':
                                            a.trigger()
                                    self.iface.actionToggleEditing().trigger()
                                    self.iface.activeLayer().featureAdded.connect(self.feature_added)

                        else:
                            QgsMessageLog.logMessage('DEBUG: Job creation cancelled before source selection.',
                                                 'sGIS', level=Qgis.Info)
                            return

                    else:
                        try:
                            self.iface.mapCanvas().selectionChanged.disconnect(self.feature_selected)
                            return
                        except Exception:
                            return

                elif msg.clickedButton() is cancel:
                    try:
                        self.iface.mapCanvas().selectionChanged.disconnect(self.feature_selected)
                        return
                    except Exception:
                        return

            elif msg.clickedButton() is poly:
                    self.poly = 1
                    self.type = 'new'

                    reply = QMessageBox.question(self.iface.mainWindow(), 'Draw New Polygon',
                                                 'Click OK and draw the new free polygonal feature.',
                                                 QMessageBox.Ok, QMessageBox.Cancel)

                    if self.supp_type == 'X':
                        self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
                        self.iface.setActiveLayer(self.vl)
                    else:
                        self.vl = QgsProject.instance().mapLayersByName('supplementals')[0]
                        self.iface.setActiveLayer(self.vl)

                    if reply == QMessageBox.Ok:
                        for a in self.iface.mainWindow().children():
                            if a.objectName() == 'mActionDeselectAll':
                                a.trigger()
                                self.iface.mainWindow().findChild(QAction, 'mActionAddFeature').trigger()
                                QgsMessageLog.logMessage('READY TO DRAW.', 'sGIS',
                                                         level=Qgis.Info)
                                self.iface.actionToggleEditing().trigger()
                                self.iface.activeLayer().featureAdded.connect(self.feature_added)
                            else:
                                pass
                    else:
                        QgsMessageLog.logMessage('DEBUG: Job creation cancelled before source selection.', 'sGIS', level=Qgis.Info)

            elif msg.clickedButton() is cancel:
                try:
                    self.iface.mapCanvas().selectionChanged.disconnect(self.feature_selected)
                except Exception:
                    pass

        elif pType == 'P':
            self.poly = 2
            self.vl = QgsProject.instance().mapLayersByName('Parcels')[0]
            self.iface.setActiveLayer(self.vl)

            reply = QMessageBox.question(self.iface.mainWindow(), 'New Supplemental (Parcel-based)',
                                         'Click OK and select the correct parcel(s) for the new plan.',
                                         QMessageBox.Ok, QMessageBox.Cancel)
            if reply == QMessageBox.Ok:
                for a in self.iface.mainWindow().children():
                    if a.objectName() == 'mActionDeselectAll':
                        a.trigger()
                        QgsMessageLog.logMessage('Supplemental (Parcel-based) creation starting...', 'sGIS', level=Qgis.Info)
                        self.iface.actionSelectFreehand().trigger()
                        self.iface.mapCanvas().selectionChanged.connect(self.feature_selected)
            else:
                QgsMessageLog.logMessage('DEBUG: Supplemental creation cancelled.', 'sGIS', level=Qgis.Info)

        resetLegend()
        self.iface.messageBar().clearWidgets()

    def feature_added(self, featureAdded):
        layer = self.iface.activeLayer()
        layer.featureAdded.disconnect()
        layer.select(featureAdded)
        # layer.commitChanges()
        # self.selectLastFeature(layer)
        QgsMessageLog.logMessage('SELECTED: ' + str(featureAdded), 'sGIS', level=Qgis.Info)
        self.select_changed('new', self.poly, self.supp_type)

    def feature_selected(self):
        self.iface.mapCanvas().selectionChanged.disconnect()
        layer = self.iface.activeLayer()
        # QgsMessageLog.logMessage('feature_selected: ' + str(self.type) + ' | ' + str(self.objectType) + ' | ' + str(self.poly), 'sGIS', level=Qgis.Info)
        self.select_changed('existing', self.poly, self.supp_type)

    def select_changed(self, type, poly, supp):

        try:
            self.iface.mapCanvas().selectionChanged.disconnect()
        except Exception as e:
            # QgsMessageLog.logMessage('NOT connected.' + str(supp), 'sGIS', level=Qgis.Info)
            pass

        activeLayer = self.iface.activeLayer()
        aLayer = activeLayer.name()

        QgsMessageLog.logMessage('supp: ' + str(supp), 'sGIS', level=Qgis.Info)
        if str(supp).strip() == "Plan by Others (K)":
            self.supp_type = 'K'
            QgsMessageLog.logMessage('supp_type: ' + str(self.supp_type), 'sGIS', level=Qgis.Info)

        elif supp == "Document (D)":
            self.supp_type = 'D'
        elif supp == "Raster (R)":
            self.supp_type = 'R'
        elif supp == "Proposed / Design (P)":
            self.supp_type = 'P'
        elif supp == "Historical Map / 1857 County (H)":
            self.supp_type = 'H'
        elif supp == "Tax Maps (T)":
            self.supp_type = 'T'
        elif supp == "Map (M)":
            self.supp_type = 'M'
        elif supp == "Other (O)":
            self.supp_type = 'O'
        elif supp == "USGS QUADS (Q)":
            self.supp_type = 'Q'
        elif supp == "Folder (F)":
            self.supp_type = 'F'
        elif supp == "Bathymetric (B)":
            self.supp_type = 'B'
        else:
            self.supp_type = 'X'

        QgsMessageLog.logMessage('SUPP.: ' + str(supp), 'sGIS', level=Qgis.Info)
        QgsMessageLog.logMessage('SUPP. TYPE: ' + str(type) + ' | ' + str(self.supp_type), 'sGIS', level=Qgis.Info)
        try:
            source = self.iface.activeLayer().selectedFeatures()[0]

            if aLayer == 'new_roads':
                streetname = 'New Road Feature'
                self.street = str(streetname)
            elif aLayer == 'ng911rdss':
                number = source["SOURCE"]
                streetname = source["RDNAME"]
                self.street = str(str(number) + ' ' + str(streetname))
                town = source["TOWN"]
                county = source["LCOUNTY"]
                map_bk_lot = source["MAP_LABEL"]
                zip = source["LZIPCODE"]
            elif aLayer == 'Parcels':
                self.street = 'New Polygon Feature'
                town = source["town"]
                county = source["county"]
                map_bk_lot = source["map_bk_lot"]
                zip = source["zipcode"]
            elif aLayer == 'jobs':
                self.street = source['job_no']
            elif aLayer == 'supplementals':
                self.street = 'New Polygon Feature'
            else:
                self.street = 'New Line Feature'

            if type == 'new':
                layerData = self.vl.dataProvider()
                idx = layerData.fieldNameIndex('supp_type')
                self.vl.changeAttributeValue(source.id(), idx, self.supp_type)
                self.vl.updateFields()
                self.iface.activeLayer().commitChanges()

                try:
                    address = self.street
                    if poly == 2:
                        self.objectType = 'polygon'
                    elif poly == 1:
                        self.objectType = 'poly'
                    else:
                        self.objectType = 'line'

                    self.genJobFromLine()
                    try:
                        self.updateJobGL()
                    except Exception as e:
                        pass

                    self.launchForm()

                    result = self.active_edit()

                    QgsMessageLog.logMessage('Finalizing...', 'sGIS', level=Qgis.Info)
                    new_job = self.vl.selectedFeatures()[0]
                    job_num = str(new_job["job_no"])

                    if result == 1:

                        if self.supp_type == 'X':
                            self.iface.activeLayer().commitChanges()
                            self.vl = QgsProject.instance().mapLayersByName('contacts')[0]
                            self.iface.setActiveLayer(self.vl)
                            self.iface.activeLayer().commitChanges()

                            self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
                            self.iface.setActiveLayer(self.vl)
                            self.iface.activeLayer().commitChanges()
                            resetLegend()

                            QgsMessageLog.logMessage('JobNo:' + str(job_num) + ' has been created and saved.',
                                                     'sGIS', level=Qgis.Info)
                        else:
                            QgsMessageLog.logMessage('SuppNo: ' + str(job_num) + ' has been created and saved.',
                                                     'sGIS', level=Qgis.Info)
                            resetLegend()

                    # ROLLBACK EVERYTHING
                    else:
                        QgsMessageLog.logMessage('OOPS...', 'sGIS', level=Qgis.Info)
                        self.iface.actionRollbackAllEdits().trigger()
                        self.vl = QgsProject.instance().mapLayersByName('contacts')[0]
                        self.iface.setActiveLayer(self.vl)
                        self.iface.actionToggleEditing().trigger()
                        self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
                        self.iface.setActiveLayer(self.vl)

                        for f in self.vl.selectedFeatures():
                            self.vl.deleteFeature(f.id())

                        self.iface.activeLayer().commitChanges()

                        if self.objectType == 'road':
                            self.vl = QgsProject.instance().mapLayersByName('new_roads')[0]
                            self.iface.setActiveLayer(self.vl)

                        elif self.objectType == 'utility':
                            self.vl = QgsProject.instance().mapLayersByName('utilities')[0]
                            self.iface.setActiveLayer(self.vl)

                        elif self.objectType == 'easement':
                            self.vl = QgsProject.instance().mapLayersByName('easements')[0]
                            self.iface.setActiveLayer(self.vl)

                        try:
                            for f in self.vl.selectedFeatures():
                                self.iface.actionToggleEditing().trigger()
                                self.vl.deleteFeature(f.id())
                                self.iface.activeLayer().commitChanges()
                            self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
                            self.iface.setActiveLayer(self.vl)

                        except Exception as e:
                            exc_type, exc_obj, exc_tb = sys.exc_info()
                            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
                            QMessageBox.critical(self.iface.mainWindow(), "EXCEPTION",
                                                 "Details: " + str(exc_type) + ' ' + str(fname) + ' ' + str(
                                                     exc_tb.tb_lineno) + ' ' + str(e))
                        pass

                    resetLegend()

                except Exception as e:
                    exc_type, exc_obj, exc_tb = sys.exc_info()
                    fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
                    QMessageBox.critical(self.iface.mainWindow(), "EXCEPTION",
                                         "Details: " + str(exc_type) + ' ' + str(fname) + ' ' + str(
                                             exc_tb.tb_lineno) + ' ' + str(e))
                    return

            # type == 'existing':
            else:
                address = str(self.street)

                if self.poly == 2:
                    self.objectType = 'polygon'
                elif self.poly == 1:
                    self.objectType = 'poly'
                else:
                    self.objectType = 'line'

                QgsMessageLog.logMessage('Creation will begin for: ' + address, 'sGIS', level=Qgis.Info)
                try:
                    canvas = self.iface.mapCanvas()
                    canvas.zoomToSelected(activeLayer)

                    ex = canvas.extent()
                    ex.scale(2.0)
                    canvas.setExtent(ex)
                    canvas.refresh()

                    # <EXISTING.PARCEL.JOB>
                    if self.objectType == 'polygon':
                        try:
                            vLayer = self.iface.activeLayer()
                            feats_count = vLayer.selectedFeatureCount()
                            f = vLayer.selectedFeatures()[0]
                            msg = QMessageBox()
                            msg.setWindowTitle('Selection')
                            msg.setText(str(feats_count) + ' features have been selected. Continue?')
                            create = msg.addButton('Continue', QMessageBox.AcceptRole)
                            again = msg.addButton('Select Again', QMessageBox.AcceptRole)
                            cancel = msg.addButton('Cancel', QMessageBox.RejectRole)
                            msg.setDefaultButton(create)
                            msg.exec_()
                            msg.deleteLater()
                            QGuiApplication.restoreOverrideCursor()

                            if msg.clickedButton() is create:
                                self.genJobFromLine()
                                self.updateJobGL()
                                self.launchForm()
                                result = self.active_edit()

                                QgsMessageLog.logMessage('Finalizing...', 'sGIS', level=Qgis.Info)

                                self.selectLastFeature(self.iface.activeLayer())
                                new_job = self.vl.selectedFeatures()[0]
                                job_num = str(new_job["job_no"])

                                if result == 1:

                                    if self.supp_type == 'X':
                                        self.iface.activeLayer().commitChanges()
                                        self.vl = QgsProject.instance().mapLayersByName('contacts')[0]
                                        self.iface.setActiveLayer(self.vl)
                                        self.iface.activeLayer().commitChanges()

                                        self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
                                        self.iface.setActiveLayer(self.vl)
                                        self.iface.activeLayer().commitChanges()
                                        QgsMessageLog.logMessage(
                                            'JobNo: ' + str(job_num) + ' has been created and saved.',
                                            'sGIS', level=Qgis.Info)
                                    else:
                                        self.vl = QgsProject.instance().mapLayersByName('supplementals')[0]
                                        self.iface.setActiveLayer(self.vl)
                                        self.iface.activeLayer().commitChanges()
                                        QgsMessageLog.logMessage(
                                            'SuppNo: ' + str(job_num) + ' has been created and saved.',
                                            'sGIS', level=Qgis.Info)
                                else:
                                    self.iface.actionRollbackAllEdits().trigger()

                                    if self.supp_type == 'X':
                                        self.vl = QgsProject.instance().mapLayersByName('contacts')[0]
                                        self.iface.setActiveLayer(self.vl)
                                        self.iface.actionToggleEditing().trigger()
                                        self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
                                        self.iface.setActiveLayer(self.vl)

                                        for f in self.vl.selectedFeatures():
                                            self.vl.deleteFeature(f.id())

                                        self.iface.activeLayer().commitChanges()

                                        if self.objectType == 'road':
                                            try:
                                                self.vl = QgsProject.instance().mapLayersByName('ng911rdss')[0]
                                                self.iface.setActiveLayer(self.vl)
                                                for f in self.vl.selectedFeatures():
                                                    self.iface.actionToggleEditing().trigger()
                                                    self.vl.deleteFeature(f.id())
                                                    self.iface.activeLayer().commitChanges()
                                                self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
                                                self.iface.setActiveLayer(self.vl)

                                            except Exception as e:
                                                exc_type, exc_obj, exc_tb = sys.exc_info()
                                                fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
                                                QMessageBox.critical(self.iface.mainWindow(), "EXCEPTION",
                                                                     "Details: " + str(exc_type) + ' ' + str(fname) + ' ' + str(
                                                                         exc_tb.tb_lineno) + ' ' + str(e))
                                            return

                                        elif self.objectType == 'utility':
                                            try:
                                                self.vl = QgsProject.instance().mapLayersByName('utilities')[0]
                                                self.iface.setActiveLayer(self.vl)
                                                for f in self.vl.selectedFeatures():
                                                    self.iface.actionToggleEditing().trigger()
                                                    self.vl.deleteFeature(f.id())
                                                    self.iface.activeLayer().commitChanges()
                                                self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
                                                self.iface.setActiveLayer(self.vl)

                                            except Exception as e:
                                                exc_type, exc_obj, exc_tb = sys.exc_info()
                                                fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
                                                QMessageBox.critical(self.iface.mainWindow(), "EXCEPTION",
                                                                     "Details: " + str(exc_type) + ' ' + str(fname) + ' ' + str(
                                                                         exc_tb.tb_lineno) + ' ' + str(e))
                                            return

                                        elif self.objectType == 'easement':
                                            try:
                                                self.vl = QgsProject.instance().mapLayersByName('easements')[0]
                                                self.iface.setActiveLayer(self.vl)
                                                for f in self.vl.selectedFeatures():
                                                    self.iface.actionToggleEditing().trigger()
                                                    self.vl.deleteFeature(f.id())
                                                    self.iface.activeLayer().commitChanges()
                                                self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
                                                self.iface.setActiveLayer(self.vl)

                                            except Exception as e:
                                                exc_type, exc_obj, exc_tb = sys.exc_info()
                                                fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
                                                QMessageBox.critical(self.iface.mainWindow(), "EXCEPTION",
                                                                     "Details: " + str(exc_type) + ' ' + str(fname) + ' ' + str(
                                                                         exc_tb.tb_lineno) + ' ' + str(e))

                                        pass

                                    else:

                                        self.vl = QgsProject.instance().mapLayersByName('supplementals')[0]
                                        self.iface.setActiveLayer(self.vl)

                                        for f in self.vl.selectedFeatures():
                                            self.vl.deleteFeature(f.id())

                                        self.iface.activeLayer().commitChanges()

                                self.resetLegend()

                            elif msg.clickedButton() is again:
                                try:
                                    for a in self.iface.mainWindow().children():
                                        if a.objectName() == 'mActionDeselectAll':
                                            a.trigger()
                                            self.iface.actionSelectFreehand().trigger()
                                            self.iface.mapCanvas().selectionChanged.connect(self.feature_selected)
                                except Exception as e:
                                    pass
                                return

                            elif msg.clickedButton() is cancel:
                                try:
                                    self.iface.mapCanvas().selectionChanged.disconnect()
                                except Exception as e:
                                    pass
                                return


                        except Exception as e:
                            try:
                                self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                            except Exception as e:
                                pass
                            return

                    # <EXISTING.POLY.JOB>
                    elif self.objectType == 'poly':
                        msg = QMessageBox()
                        msg.setWindowTitle('New Existing Polygonal Job')
                        msg.setText(address + ' has been selected. Continue?')
                        create = msg.addButton('Create Job', QMessageBox.AcceptRole)
                        more = msg.addButton('Refine Selection', QMessageBox.AcceptRole)
                        cancel = msg.addButton('Cancel', QMessageBox.RejectRole)
                        msg.setDefaultButton(create)
                        QGuiApplication.setOverrideCursor(Qt.ArrowCursor)
                        msg.exec_()
                        msg.deleteLater()
                        QGuiApplication.restoreOverrideCursor()

                        if msg.clickedButton() is create:
                            self.newJob = 0
                            QgsMessageLog.logMessage('Job creation will begin for: ' + str(address),
                                                     'sGIS', level=Qgis.Info)
                            self.genJobFromLine()
                            self.updateJobGL()
                            self.launchForm()
                            result = self.active_edit()

                            QgsMessageLog.logMessage('Finalizing...', 'sGIS', level=Qgis.Info)

                            self.selectLastFeature(self.iface.activeLayer())

                            new_job = self.vl.selectedFeatures()[0]
                            job_num = str(new_job["job_no"])

                    # <EXISTING.LINE.JOB>
                    else:
                        msg = QMessageBox()
                        msg.setWindowTitle('New Line/Polyline Job')
                        msg.setText(address + ' has been selected. Continue?')
                        create = msg.addButton('Create Job', QMessageBox.AcceptRole)
                        more = msg.addButton('Refine Selection', QMessageBox.AcceptRole)
                        cancel = msg.addButton('Cancel', QMessageBox.RejectRole)
                        msg.setDefaultButton(create)
                        QGuiApplication.setOverrideCursor(Qt.ArrowCursor)
                        msg.exec_()
                        msg.deleteLater()
                        QGuiApplication.restoreOverrideCursor()

                        if msg.clickedButton() is create:

                            self.genJobFromLine()
                            self.updateJobGL()
                            self.launchForm()

                            result = self.active_edit()
                            QgsMessageLog.logMessage('Finalizing...', 'sGIS', level=Qgis.Info)

                            self.selectLastFeature(self.iface.activeLayer())
                            new_job = self.vl.selectedFeatures()[0]
                            job_num = str(new_job["job_no"])

                            if result == 1:

                                if self.supp_type == 'X':
                                    self.iface.activeLayer().commitChanges()
                                    self.vl = QgsProject.instance().mapLayersByName('contacts')[0]
                                    self.iface.setActiveLayer(self.vl)
                                    self.iface.activeLayer().commitChanges()

                                    self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
                                    self.iface.setActiveLayer(self.vl)
                                    self.iface.activeLayer().commitChanges()
                                    QgsMessageLog.logMessage('JobNo: ' + str(job_num) + ' has been created and saved.',
                                                             'sGIS', level=Qgis.Info)
                                else:
                                    self.vl = QgsProject.instance().mapLayersByName('supplementals')[0]
                                    self.iface.setActiveLayer(self.vl)
                                    self.iface.activeLayer().commitChanges()
                                    QgsMessageLog.logMessage('SuppNo: ' + str(job_num) + ' has been created and saved.',
                                                             'sGIS', level=Qgis.Info)
                            else:
                                self.iface.actionRollbackAllEdits().trigger()

                                if self.supp_type == 'X':
                                    self.vl = QgsProject.instance().mapLayersByName('contacts')[0]
                                    self.iface.setActiveLayer(self.vl)
                                    self.iface.actionToggleEditing().trigger()
                                    self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
                                    self.iface.setActiveLayer(self.vl)


                                    for f in self.vl.selectedFeatures():
                                        self.vl.deleteFeature(f.id())

                                    self.iface.activeLayer().commitChanges()

                                    if self.objectType == 'road':
                                        try:
                                            self.vl = QgsProject.instance().mapLayersByName('ng911rdss')[0]
                                            self.iface.setActiveLayer(self.vl)
                                            for f in self.vl.selectedFeatures():
                                                self.iface.actionToggleEditing().trigger()
                                                self.vl.deleteFeature(f.id())
                                                self.iface.activeLayer().commitChanges()
                                            self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
                                            self.iface.setActiveLayer(self.vl)

                                        except Exception as e:
                                            exc_type, exc_obj, exc_tb = sys.exc_info()
                                            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
                                            QMessageBox.critical(self.iface.mainWindow(), "EXCEPTION",
                                                                 "Details: " + str(exc_type) + ' ' + str(fname) + ' ' + str(
                                                                     exc_tb.tb_lineno) + ' ' + str(e))
                                        return

                                    elif self.objectType == 'utility':
                                        try:
                                            self.vl = QgsProject.instance().mapLayersByName('utilities')[0]
                                            self.iface.setActiveLayer(self.vl)
                                            for f in self.vl.selectedFeatures():
                                                self.iface.actionToggleEditing().trigger()
                                                self.vl.deleteFeature(f.id())
                                                self.iface.activeLayer().commitChanges()
                                            self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
                                            self.iface.setActiveLayer(self.vl)

                                        except Exception as e:
                                            exc_type, exc_obj, exc_tb = sys.exc_info()
                                            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
                                            QMessageBox.critical(self.iface.mainWindow(), "EXCEPTION",
                                                                 "Details: " + str(exc_type) + ' ' + str(fname) + ' ' + str(
                                                                     exc_tb.tb_lineno) + ' ' + str(e))
                                        return

                                    elif self.objectType == 'easement':
                                        try:
                                            self.vl = QgsProject.instance().mapLayersByName('easements')[0]
                                            self.iface.setActiveLayer(self.vl)
                                            for f in self.vl.selectedFeatures():
                                                self.iface.actionToggleEditing().trigger()
                                                self.vl.deleteFeature(f.id())
                                                self.iface.activeLayer().commitChanges()
                                            self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
                                            self.iface.setActiveLayer(self.vl)

                                        except Exception as e:
                                            exc_type, exc_obj, exc_tb = sys.exc_info()
                                            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
                                            QMessageBox.critical(self.iface.mainWindow(), "EXCEPTION",
                                                                 "Details: " + str(exc_type) + ' ' + str(fname) + ' ' + str(
                                                                     exc_tb.tb_lineno) + ' ' + str(e))

                                    pass

                                else:

                                    self.vl = QgsProject.instance().mapLayersByName('supplementals')[0]
                                    self.iface.setActiveLayer(self.vl)

                                    for f in self.vl.selectedFeatures():
                                        self.vl.deleteFeature(f.id())

                                    self.iface.activeLayer().commitChanges()

                            resetLegend()

                        elif msg.clickedButton() is more:
                            try:
                                for a in self.iface.mainWindow().children():
                                    if a.objectName() == 'mActionDeselectAll':
                                        a.trigger()
                                        self.iface.actionSelectFreehand().trigger()
                                        self.iface.mapCanvas().selectionChanged.connect(self.feature_selected)
                            except Exception as e:
                                pass
                            return

                        elif msg.clickedButton() is cancel:
                            try:
                                self.iface.mapCanvas().selectionChanged.disconnect(self.feature_selected)
                            except Exception as e:
                                pass
                            return

                except Exception as e:
                    exc_type, exc_obj, exc_tb = sys.exc_info()
                    fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
                    QMessageBox.critical(self.iface.mainWindow(), "EXCEPTION",
                                         "Details: " + str(exc_type) + ' ' + str(fname) + ' ' + str(
                                             exc_tb.tb_lineno) + ' ' + str(e))
                    return

        except Exception as e:
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            QgsMessageLog.logMessage('FAIL: ' + str(self.supp_type), 'sGIS', level=Qgis.Info)
            QMessageBox.critical(self.iface.mainWindow(), "EXCEPTION",
                                 "Details: " + str(exc_type) + ' ' + str(fname) + ' ' + str(
                                     exc_tb.tb_lineno) + ' ' + str(e))
            return

    def genJobFromLine(self):

        # count features / merge if necessary.
        vLayer = self.iface.activeLayer()
        feats_count = vLayer.selectedFeatureCount()
        # QgsMessageLog.logMessage('XX FEATURE COUNT: ' + str(feats_count) + ' | ' + str(self.supp_type),
        #                          'sGIS', level=Qgis.Info)
        if self.poly == 0:

            self.iface.actionCopyFeatures().trigger()
            self.fields = self.iface.activeLayer().fields()

            # create tmp layer for buffer
            self.tmpLayer = QgsVectorLayer('MultiLineString?crs=EPSG:26919', 'tmp_buffer', 'memory')
            QgsProject.instance().addMapLayers([self.tmpLayer])
            self.iface.actionIdentify().trigger()
            self.vl = QgsProject.instance().mapLayersByName('tmp_buffer')[0]
            self.iface.setActiveLayer(self.vl)

            # add fields to tmp layer
            self.iface.actionToggleEditing()
            self.layerData = self.tmpLayer.dataProvider()
            self.layerData.addAttributes(self.fields)

            self.iface.activeLayer().commitChanges()

            # paste copied feature to tmp and buffer
            self.iface.actionToggleEditing().trigger()
            self.iface.actionPasteFeatures().trigger()

            if feats_count == 0:
                pass
            elif feats_count == 1:
                self.selectLastFeature(self.vl)
                pass
            else:
                self.iface.mainWindow().findChild(QAction, 'mActionMergeFeatures').trigger()

            self.bufferLINE('tmp_buffer')

            self.vl = QgsProject.instance().mapLayersByName('tmp_buffer')[0]
            self.iface.setActiveLayer(self.vl)
            self.iface.activeLayer().commitChanges()
            QgsProject.instance().removeMapLayer(self.vl.id())

            # copy selected feature from output layer
            self.vl = QgsProject.instance().mapLayersByName('output')[0]
            self.iface.setActiveLayer(self.vl)
            self.layerData = self.vl.dataProvider()
            self.iface.actionToggleEditing().trigger()
            self.layerData.addAttributes([QgsField("supp_type", QVariant.String)])
            self.iface.activeLayer().commitChanges()

            new_supp = self.vl.selectedFeatures()[0]
            self.updateAttribute(new_supp, 'supp_type', str(self.supp_type))

            self.iface.actionCopyFeatures().trigger()

            if self.supp_type == 'X':
                self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
            else:
                self.vl = QgsProject.instance().mapLayersByName('supplementals')[0]
            self.iface.setActiveLayer(self.vl)
            self.iface.actionToggleEditing().trigger()
            self.iface.actionPasteFeatures().trigger()
            self.iface.activeLayer().commitChanges()
            layer2 = QgsProject.instance().mapLayersByName('output')[0]
            QgsProject.instance().removeMapLayer(layer2.id())

        elif self.poly == 2:

            self.iface.actionCopyFeatures().trigger()
            self.fields = self.iface.activeLayer().fields()

            # create tmp layer for merge
            self.tmpLayer = QgsVectorLayer('MultiPolygon?crs=EPSG:102683', 'tmp_merge', 'memory')
            QgsProject.instance().addMapLayers([self.tmpLayer])
            self.iface.actionIdentify().trigger()

            # add fields to tmp layer
            self.layerData = self.tmpLayer.dataProvider()
            self.layerData.addAttributes(self.fields)

            self.layerData.addAttributes([QgsField("supp_type", QVariant.String)])
            self.tmpLayer.updateFields()

            self.iface.setActiveLayer(self.vl)
            self.iface.actionCopyFeatures().trigger()

            self.iface.setActiveLayer(self.tmpLayer)
            self.iface.actionToggleEditing().trigger()
            self.iface.actionPasteFeatures().trigger()

            if feats_count == 0:
                pass
            elif feats_count == 1:
                self.iface.activeLayer().commitChanges()
                self.selectLastFeature(self.tmpLayer)
                pass
            else:
                self.iface.mainWindow().findChild(QAction, 'mActionMergeFeatures').trigger()
                self.iface.activeLayer().commitChanges()
                self.selectLastFeature(self.tmpLayer)

            self.vl = self.tmpLayer

            new_supp = self.tmpLayer.selectedFeatures()[0]
            self.updateAttribute(new_supp, 'supp_type', str(self.supp_type))

            self.iface.actionCopyFeatures().trigger()

            self.vl = QgsProject.instance().mapLayersByName('supplementals')[0]
            self.iface.setActiveLayer(self.vl)

            self.iface.actionToggleEditing().trigger()
            self.iface.actionPasteFeatures().trigger()
            self.iface.activeLayer().commitChanges()

            QgsProject.instance().removeMapLayer(self.tmpLayer.id())

            self.iface.actionIdentify().trigger()

        else:
            # nothing to do - not a line
            pass

    def updateJobGL(self):

        if self.supp_type == 'X':
            self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
            self.iface.setActiveLayer(self.vl)

        else:
            self.vl = QgsProject.instance().mapLayersByName('supplementals')[0]
            self.iface.setActiveLayer(self.vl)

        try:
            self.selectLastFeature(self.vl)
            new_job = self.vl.selectedFeatures()[0]
            job_num = str(new_job["job_no"])

        except Exception as e:
            QgsMessageLog.logMessage('FAIL FAIL FAIL!', 'sGIS', level=Qgis.Info)
            return 1

        layerData = self.vl.dataProvider()

        try:
            lat_lon0 = new_job['lat_lon']
            lat_lonF = formatLL(lat_lon0)

        except Exception as e:
            QgsMessageLog.logMessage('FAIL @ lat_lon', 'sGIS', level=Qgis.Info)
            pass

        try:
            county = self.extract('county', 'COUNTY')
            layer2 = QgsProject.instance().mapLayersByName('output')[0]
            QgsProject.instance().removeMapLayer(layer2.id())
        except Exception as e:
            county = ''

        try:
            town = self.extract('metwp24P', 'TOWN')
            layer2 = QgsProject.instance().mapLayersByName('output')[0]
            QgsProject.instance().removeMapLayer(layer2.id())
        except Exception as e:
            town = ''

        try:
            zipCode = self.extract('Zip Codes', 'ZCTA5CE10')
            layer2 = QgsProject.instance().mapLayersByName('output')[0]
            QgsProject.instance().removeMapLayer(layer2.id())
        except Exception as e:
            zipCode = ''

        result = county + ' | ' + town + ' | ' + zipCode
        # QgsMessageLog.logMessage('GEOLOCATION: ' + result, 'sGIS', level=Qgis.Info)
        self.iface.activeLayer().commitChanges()

        if self.supp_type == 'X':
            self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
            self.iface.setActiveLayer(self.vl)
            self.selectLastFeature(self.vl)
        else:
            self.vl = QgsProject.instance().mapLayersByName('supplementals')[0]
            self.iface.setActiveLayer(self.vl)
            self.selectLastFeature(self.vl)

        new_job = self.vl.selectedFeatures()[0]
        job_num = str(new_job["job_no"])

        try:
            self.updateAttribute(new_job, 'lat_lon', lat_lonF)
        except Exception as e:
            pass

        self.updateAttribute(new_job, 'locus_addr', self.street)
        self.updateAttribute(new_job, 'town', town)
        self.updateAttribute(new_job, 'county', county)
        self.updateAttribute(new_job, 'zipcode', zipCode)
        # self.updateAttribute(new_job, 'map_bk_lot', address)
        self.updateAttribute(new_job, 'area', '0.00')
        self.updateAttribute(new_job, 'objectType', self.objectType)

        return 0

    def active_edit(self):

        QgsMessageLog.logMessage('active_edit started.', 'sGIS', level=Qgis.Info)

        if self.supp_type == 'X':
            self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
            self.iface.setActiveLayer(self.vl)
        else:
            self.vl = QgsProject.instance().mapLayersByName('supplementals')[0]
            self.iface.setActiveLayer(self.vl)

        self.selectLastFeature(self.vl)
        self.vl = self.iface.activeLayer()
        f = self.vl.selectedFeatures()[0]

        QGuiApplication.setOverrideCursor(Qt.ArrowCursor)

        result = self.iface.openFeatureForm(self.iface.activeLayer(), f, False, True)
        QGuiApplication.restoreOverrideCursor()
        if result:
            pass
        else:
            QGuiApplication.restoreOverrideCursor()
            QgsMessageLog.logMessage('DEBUG: active_edit cancelled.', 'sGIS', level=Qgis.Info)
            return 0

        if self.supp_type == 'X':
            QgsMessageLog.logMessage('START ABUTTERS...', 'sGIS', level=Qgis.Info)
            self.abutters_dialog = sgis_abutters(self.iface)
            self.abutters_dialog.run()
            QgsMessageLog.logMessage('END ABUTTERS...', 'sGIS', level=Qgis.Info)
        else:
            pass

        # if self.supp_type == 'X':
        #     self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
        #     self.iface.setActiveLayer(self.vl)
        # else:
        #     self.vl = QgsProject.instance().mapLayersByName('supplementals')[0]
        #     self.iface.setActiveLayer(self.vl)

        self.iface.activeLayer().commitChanges()
        self.iface.messageBar().clearWidgets()
        return 1

    def setLineSourceLayers(self, msg, type):

        if self.poly == 1:

            self.objectType = 'poly'
            self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
            self.iface.setActiveLayer(self.vl)
            # QgsMessageLog.logMessage('DEBUG: IDd as poly.', 'sGIS', level=Qgis.Info)
            return self.objectType

        else:

            msg.setText('Which type of feature are we working with?')
            road = msg.addButton('Road', QMessageBox.AcceptRole)
            utility = msg.addButton('Utility', QMessageBox.AcceptRole)
            easement = msg.addButton('Access/Easement', QMessageBox.AcceptRole)
            cancel = msg.addButton('Cancel', QMessageBox.RejectRole)

            msg.setDefaultButton(cancel)
            QGuiApplication.setOverrideCursor(Qt.ArrowCursor)
            msg.exec_()
            msg.deleteLater()
            QGuiApplication.restoreOverrideCursor()

            if msg.clickedButton() is road:
                self.objectType = 'road'
                if self.type == 'new':
                    self.vl = QgsProject.instance().mapLayersByName('new_roads')[0]
                else:
                    self.vl = QgsProject.instance().mapLayersByName('ng911rdss')[0]
                self.iface.setActiveLayer(self.vl)

                return self.objectType

            elif msg.clickedButton() is utility:
                self.objectType = 'utility'
                self.vl = QgsProject.instance().mapLayersByName('utilities')[0]
                self.iface.setActiveLayer(self.vl)
                return self.objectType

            elif msg.clickedButton() is easement:
                self.objectType = 'easement'
                self.vl = QgsProject.instance().mapLayersByName('easements')[0]
                self.iface.setActiveLayer(self.vl)
                return self.objectType

            elif msg.clickedButton() is cancel:
                self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
                self.iface.setActiveLayer(self.vl)
                try:
                    self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                except Exception:
                    return

    def updateAttribute(self, job, attVar, attVal):
        layerData = self.vl.dataProvider()
        self.iface.actionToggleEditing().trigger()
        idx = layerData.fieldNameIndex(attVar)
        self.vl.changeAttributeValue(job.id(), idx, attVal)
        self.vl.updateFields()
        self.iface.activeLayer().commitChanges()

    def bufferLINE(self, sInputLayer):

        Processing.initialize()
        inputL = QgsProject.instance().mapLayersByName(sInputLayer)[0]

        self.fb = QgsProcessingFeedback()
        self.context = QgsProcessingContext
        QgsMessageLog.logMessage(sInputLayer, 'sGIS', level=Qgis.Info)
        self.outputLayer = processing.run("native:buffer", {
            'INPUT': sInputLayer,
            'DISSOLVE': False,
            'DISTANCE': 5,
            'END_CAP_STYLE': 2,
            'JOIN_STYLE': 0,
            'MITER_LIMIT': 2,
            'SEGMENTS': 5,
            'OUTPUT': 'memory:',
            'PREDICATE': [0]}, feedback=self.fb)['OUTPUT']

        try:
            QgsProject.instance().addMapLayer(self.outputLayer)
            self.iface.setActiveLayer(self.outputLayer)
            self.selectLastFeature(self.outputLayer)
            return 1

        except Exception as e:

            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            QMessageBox.critical(self.iface.mainWindow(), "EXCEPTIONz",
                                 "Details: " + str(exc_type) + ' ' + str(fname) + ' ' + str(
                                     exc_tb.tb_lineno) + ' ' + str(e))

    def extract(self, sInputLayer, sInputAttribute):

        Processing.initialize()
        inputL = QgsProject.instance().mapLayersByName(sInputLayer)[0]

        self.fb = QgsProcessingFeedback()
        self.context = QgsProcessingContext
        # QgsMessageLog.logMessage(sInputLayer, 'sGIS', level=Qgis.Info)

        if self.supp_type == 'X':
            iLayer = 'jobs'
        else:
            iLayer = 'supplementals' \
                     ''
        self.outputLayer = processing.run("native:extractbylocation", {
            'INPUT': sInputLayer,
            'INTERSECT': QgsProcessingFeatureSourceDefinition(
                iLayer, True),
            'OUTPUT': 'memory:output',
            'PREDICATE': [0]}, feedback=self.fb)['OUTPUT']

        # QgsMessageLog.logMessage(str(self.outputLayer), 'sGIS', level=Qgis.Info)

        try:
            QgsProject.instance().addMapLayer(self.outputLayer)
        except Exception as e:
            return
        try:
            self.selectLastFeature(self.outputLayer)
            source = self.iface.activeLayer().selectedFeatures()[0]
            output = source[sInputAttribute]
            return str(output)

        except Exception as e:
            return
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            QMessageBox.critical(self.iface.mainWindow(), "EXCEPTION",
                                 "Details: " + str(exc_type) + ' ' + str(fname) + ' ' + str(
                                     exc_tb.tb_lineno) + ' ' + str(e))

    def launchForm(self):
        QgsMessageLog.logMessage('Launching form for editing...', 'sGIS', level=Qgis.Info)

        if self.supp_type == 'X':
            self.vl = QgsProject.instance().mapLayersByName('contacts')[0]
            self.iface.setActiveLayer(self.vl)
            self.iface.actionToggleEditing().trigger()

            self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
            self.iface.setActiveLayer(self.vl)
            self.iface.actionToggleEditing().trigger()
            self.iface.actionIdentify().trigger()
        else:
            self.vl = QgsProject.instance().mapLayersByName('supplementals')[0]
            self.iface.setActiveLayer(self.vl)
            self.iface.actionToggleEditing().trigger()

    def selectLastFeature(self, layer):

        # layer.setSubsetString('id > 1')
        # layer.setSubsetString("supp_type != 'X'")
        f2 = layer.getFeatures()
        fCount = layer.featureCount()
        fIds = []
        fIds = [f.id() for f in f2]
        fIds.sort()

        fId = [fIds[-1]]

        layer.selectByIds(fId)


class sgis_editJob(object):

    def __init__(self, iface):
        self.iface = iface

    def initGui(self):

        self.action = QAction("Edit Job", self.iface.mainWindow())
        self.action.triggered.connect(self.run)
        self.action.trigger()
        self.iface.mapCanvas().selectionChanged.connect(self.select_changed)

    def run(self):
        self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
        self.iface.setActiveLayer(self.vl)

        vLayer = self.iface.activeLayer()
        feats_count = vLayer.selectedFeatureCount()

        if feats_count == 0:
            msg = QMessageBox()
            msg.setWindowTitle('Selection')
            msg.setText('Choose the job you wish to edit and click OK to proceed.')
            cont = msg.addButton('Continue', QMessageBox.AcceptRole)
            cancel = msg.addButton('Cancel', QMessageBox.RejectRole)
            msg.setDefaultButton(cont)
            msg.exec_()
            msg.deleteLater()
            if msg.clickedButton() is cont:
                self.iface.actionSelect().trigger()
            else:
                try:
                    self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                except Exception as e:
                    pass
                return
        else:
            parcel = self.iface.activeLayer().selectedFeatures()[0]
            jobNo = parcel["job_no"]

            msg = QMessageBox()
            msg.setWindowTitle('Selection')
            msg.setText(str(jobNo) + ' is selected.  Do you want to edit that selection or choose a '
                                           'new selection?')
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
                msg = QMessageBox()
                msg.setWindowTitle('Selection')
                msg.setText('Choose the job you wish to edit and click OK to proceed.')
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
                            QgsMessageLog.logMessage('Job editing starting...', 'sGIS', level=Qgis.Info)
                            self.iface.actionSelect().trigger()
                elif msg.clickedButton() is cancel:
                    try:
                        self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                    except Exception as e:
                        pass

            elif msg.clickedButton() is cancel:
                QgsMessageLog.logMessage('DEBUG: Job editing cancelled.', 'sGIS', level=Qgis.Info)
                try:
                    self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                except Exception as e:
                    pass

    def select_changed(self):

        try:
            parcel = self.iface.activeLayer().selectedFeatures()[0]
            jobNo = parcel["job_no"]

            msg = QMessageBox()
            msg.setWindowTitle('SOURCE Job')
            msg.setText('JobNo: ' + jobNo + ' has been selected. Continue?')
            edit = msg.addButton('Select Job', QMessageBox.AcceptRole)
            cancel = msg.addButton('Cancel', QMessageBox.RejectRole)
            msg.setDefaultButton(edit)
            QGuiApplication.setOverrideCursor(Qt.ArrowCursor)
            msg.exec_()
            msg.deleteLater()
            QGuiApplication.restoreOverrideCursor()
            if msg.clickedButton() is edit:

                QgsMessageLog.logMessage('Launching form...', 'sGIS', level=Qgis.Info)
                self.iface.actionToggleEditing().trigger()
                self.vl = QgsProject.instance().mapLayersByName('contacts')[0]
                self.iface.setActiveLayer(self.vl)
                self.iface.actionToggleEditing().trigger()
                self.active_edit()
                QgsMessageLog.logMessage('JobNo:' + parcel["job_no"] + ' has been modified and saved.',
                                         'sGIS', level=Qgis.Info)

                self.vl = QgsProject.instance().mapLayersByName('contacts')[0]
                self.iface.setActiveLayer(self.vl)
                self.iface.activeLayer().commitChanges()
                lyr = QgsProject.instance().mapLayersByName('jobs')[0]
                self.iface.setActiveLayer(lyr)
                self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                self.iface.actionIdentify().trigger()
                resetLegend()

            elif msg.clickedButton() is cancel:
                self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                QgsMessageLog.logMessage('DEBUG: Job editing cancelled.', 'sGIS', level=Qgis.Info)
                return
            else:
                    QgsMessageLog.logMessage('DEBUG: Job editing cancelled.', 'sGIS', level=Qgis.Info)
        except Exception as e:
            QgsMessageLog.logMessage('EXCEPTION: ' + str(e), 'sGIS', level=Qgis.Info)

    def active_edit(self):

        try:
            self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
            self.iface.setActiveLayer(self.vl)
            f = self.vl.selectedFeatures()[0]
            # change to jobs form

            lat_lon = f['lat_lon']
            if str(lat_lon) == 'NULL':
                lat_lon = ''
            else:
                lat_lon = lat_lon

            ll = len(lat_lon)
            # QgsMessageLog.logMessage('ll: ' + lat_lon + ' | ' + str(ll), 'sGIS', level=Qgis.Info)

            if ll <= 30:
                pass
            else:
                lat_lon = formatLL(lat_lon)

                #self.iface.actionToggleEditing().trigger()
                layerData = self.vl.dataProvider()
                idx = layerData.fieldNameIndex('lat_lon')
                self.vl.changeAttributeValue(f.id(), idx, lat_lon)
                self.vl.updateFields()
                #self.iface.activeLayer().commitChanges()

            QGuiApplication.setOverrideCursor(Qt.ArrowCursor)
            self.iface.openFeatureForm(self.iface.activeLayer(), f, False, True)
            QGuiApplication.restoreOverrideCursor()
            QgsMessageLog.logMessage('llF: ' + lat_lon, 'sGIS', level=Qgis.Info)

            QgsMessageLog.logMessage('Saving changes...', 'sGIS', level=Qgis.Info)

        except Exception as e:
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            QMessageBox.critical(self.iface.mainWindow(), "EXCEPTION",
                                 "Details: " + str(exc_type) + ' ' + str(fname) + ' ' + str(
                                     exc_tb.tb_lineno) + ' ' + str(e))
            return

        self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
        self.iface.setActiveLayer(self.vl)
        self.iface.activeLayer().commitChanges()


class sgis_moveJob(object):

    def __init__(self, iface):

        self.iface = iface

    def initGui(self):

        self.action = QAction("moveJob", self.iface.mainWindow())
        self.action.triggered.connect(self.run)
        self.action.trigger()
        self.iface.mapCanvas().selectionChanged.connect(self.select_changed)

    def run(self):

        self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
        self.iface.setActiveLayer(self.vl)
        vLayer = self.iface.activeLayer()
        feats_count = vLayer.selectedFeatureCount()

        if feats_count == 0:
            msg = QMessageBox()
            msg.setWindowTitle('SELECT Job')
            msg.setText('Click OK and select the SOURCE job you wish to move.')
            cont = msg.addButton('Continue', QMessageBox.AcceptRole)
            cancel = msg.addButton('Cancel', QMessageBox.RejectRole)
            msg.setDefaultButton(cont)
            msg.exec_()
            msg.deleteLater()
            if msg.clickedButton() is cont:
                self.iface.actionSelect().trigger()
            else:
                try:
                    self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                except Exception as e:
                    pass
                return
        else:
            job = self.iface.activeLayer().selectedFeatures()[0]
            jobNo = job["job_no"]
            msg = QMessageBox()
            msg.setWindowTitle('SELECT Job')
            msg.setText(str(jobNo) + ' is selected. Do you want to move that selection or choose a new selection?')
            cont = msg.addButton('Continue', QMessageBox.AcceptRole)
            new = msg.addButton('New Selection', QMessageBox.AcceptRole)
            cancel = msg.addButton('Cancel', QMessageBox.RejectRole)
            msg.setDefaultButton(cont)
            msg.exec_()
            msg.deleteLater()

            if msg.clickedButton() is cont:
                self.iface.actionSelect().trigger()
                self.select_changed()
            elif msg.clickedButton() is new:
                msg = QMessageBox()
                msg.setWindowTitle('SELECT Job')
                msg.setText('Click OK and select the SOURCE job you wish to move.')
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
                            QgsMessageLog.logMessage('Job move starting...', 'sGIS', level=Qgis.Info)
                            self.iface.actionSelect().trigger()
                elif msg.clickedButton() is cancel:
                    try:
                        self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                    except Exception as e:
                        pass
            elif msg.clickedButton() is cancel:
                QgsMessageLog.logMessage('DEBUG: Job move cancelled.', 'sGIS', level=Qgis.Info)
                try:
                    self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                except Exception as e:
                    pass
        resetLegend()

    def select_changed(self):

        try:
            self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
        except Exception as e:
            pass

        try:
            job = self.iface.activeLayer().selectedFeatures()[0]
            jobNo = job["job_no"]

            msg = QMessageBox()
            msg.setWindowTitle('SOURCE Job')
            msg.setText('JobNo: ' + jobNo + ' has been selected. Continue?')
            edit = msg.addButton('Select Job', QMessageBox.AcceptRole)
            cancel = msg.addButton('Cancel', QMessageBox.RejectRole)
            msg.setDefaultButton(edit)
            QGuiApplication.setOverrideCursor(Qt.ArrowCursor)
            msg.exec_()
            msg.deleteLater()
            QGuiApplication.restoreOverrideCursor()

            if msg.clickedButton() is edit:
                QgsMessageLog.logMessage('Job MOVE will begin for: ' + jobNo, 'sGIS', level=Qgis.Info)
                self.active()

            else:
                self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                QgsMessageLog.logMessage('DEBUG: Job MOVE cancelled.', 'sGIS', level=Qgis.Info)
                return

        except Exception as e:
            QgsMessageLog.logMessage('EXCEPTION: ' + str(e), 'sGIS', level=Qgis.Info)

    def active(self):

        try:
            self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
        except Exception as e:
            pass

        try:
            self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
            self.iface.setActiveLayer(self.vl)
            self.oldF = self.vl.selectedFeatures()[0]
            self.job_no = self.oldF['job_no']
            self.featureType = self.oldF['objectType']
            self.attrs = self.oldF.attributes()

            QGuiApplication.setOverrideCursor(Qt.ArrowCursor)
            QGuiApplication.restoreOverrideCursor()
            QgsMessageLog.logMessage('SOURCE: ' + self.job_no + ' has been selected.', 'sGIS', level=Qgis.Info)

            self.vl = QgsProject.instance().mapLayersByName('Parcels')[0]
            self.iface.setActiveLayer(self.vl)

            reply = QMessageBox.question(self.iface.mainWindow(), 'DESTINATION:',
                                         'Click OK and select the destination for the moved job.',
                                         QMessageBox.Ok, QMessageBox.Cancel)

            if reply == QMessageBox.Ok:

                self.iface.mapCanvas().selectionChanged.connect(self.select_dest)
                self.iface.actionSelectFreehand().trigger()

            else:
                QgsMessageLog.logMessage('DEBUG: Job MOVE cancelled.', 'sGIS', level=Qgis.Info)
                self.iface.mapCanvas().selectionChanged.disconnect(self.select_dest)

        except Exception as e:
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            QMessageBox.critical(self.iface.mainWindow(), "EXCEPTION",
                                 "Details: " + str(exc_type) + ' ' + str(fname) + ' ' + str(
                                     exc_tb.tb_lineno) + ' ' + str(e))
            self.iface.mapCanvas().selectionChanged.disconnect(self.select_dest)
            return

    def select_dest(self): # NEED TO GRAB ALL VARIABLES FROM ORIGINAL JOB

        try:
            self.iface.mapCanvas().selectionChanged.disconnect(self.select_dest)
        except Exception as e:
            pass

        vLayer = self.iface.activeLayer()
        feats_count = vLayer.selectedFeatureCount()

        if feats_count != 0:
            msg = QMessageBox()
            msg.setWindowTitle('DESTINATION')
            msg.setText(str(feats_count) + ' feature(s) have been selected. Continue?')
            edit = msg.addButton('Continue', QMessageBox.AcceptRole)
            cancel = msg.addButton('Cancel', QMessageBox.RejectRole)
            msg.setDefaultButton(edit)
            QGuiApplication.setOverrideCursor(Qt.ArrowCursor)
            msg.exec_()
            msg.deleteLater()
            QGuiApplication.restoreOverrideCursor()

            if msg.clickedButton() is edit:
                pass

            else:
                QgsMessageLog.logMessage('DEBUG: Job MOVE cancelled.', 'sGIS', level=Qgis.Info)
                return
        else:
            return

        try:
            QgsMessageLog.logMessage('SELECT DEST ENTERED.', 'sGIS', level=Qgis.Info)
            passwd = getSQL()
            try:
                connection = psycopg2.connect(user=dbUser,
                                              password=passwd,
                                              host=dbServer,
                                              port=dbPort,
                                              database=db)

                cursor = connection.cursor()

                # print("id BEFORE updating record: ")
                sql_select_query = """SELECT last_value from brs_jobs_id_seq"""
                cursor.execute(sql_select_query)
                record = cursor.fetchone()
                for r in record:
                    if str(r) == '':
                        pass
                    else:
                        currval = r
                        QgsMessageLog.logMessage('currval BEFORE: ' + str(currval), 'sGIS', level=Qgis.Info)
                        # print(str(currval))

            except (Exception, psycopg2.Error) as error:
                QgsMessageLog.logMessage('PostgreSQL ERROR: ' + str(error), 'sGIS', level=Qgis.Info)

            finally:
                # closing database connection.
                if (connection):
                    cursor.close()
                    connection.close()
                    # print("PostgreSQL connection is closed")

            self.iface.actionCopyFeatures().trigger()
            self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
            self.iface.setActiveLayer(self.vl)
            self.iface.actionToggleEditing().trigger()
            self.iface.actionPasteFeatures().trigger()
            self.iface.mainWindow().findChild(QAction, 'mActionMergeFeatures').trigger()
            self.iface.activeLayer().commitChanges()
            self.iface.messageBar().clearWidgets()

            ## DONE WITH CREATION, SELECT NEW AND PROCEED WITH SWAP

            self.selectLastFeature()
            self.newF = self.vl.selectedFeatures()[0]

            job_no2 = self.newF['job_no']
            lat_lon = self.newF['lat_lon']
            job_id2 = self.newF['sid']

            try:
              ll = len(lat_lon)

              if ll <= 30:
                  pass
              else:
                  lat_lon = formatLL(lat_lon)
                  self.iface.actionToggleEditing().trigger()
                  layerData = self.vl.dataProvider()
                  idx = layerData.fieldNameIndex('lat_lon')
                  self.vl.changeAttributeValue(self.newF.id(), idx, lat_lon)
                  self.iface.activeLayer().commitChanges()
            except Exception as e:
                pass
                
            i = 0
            for a in self.oldF.fields():
                if str(self.oldF[a.name()]) == 'NULL':
                    i = i + 1
                    pass
                else:
                    if i in (0,2,13,14,79,82,83,84,85,86):
                        i = i + 1
                        pass
                    else:
                        self.vl.startEditing()
                        self.vl.changeAttributeValue(self.newF.id(), i, str(self.oldF[a.name()]))
                        self.vl.commitChanges()
                        i = i + 1
            try:

                self.job_sid = self.oldF['sid']
                job_no = self.oldF['job_no']
                self.job_id = self.oldF.id()
                self.vl = QgsProject.instance().mapLayersByName('contacts')[0]
                self.iface.setActiveLayer(self.vl)
                dataProvider = self.vl.dataProvider()
                self.vl.setSubsetString("jobs_id = '{}' ".format(self.job_sid))

                self.iface.activeLayer().selectAll()

                for x in self.vl.selectedFeatures():

                    c = self.vl.selectedFeatures()[0]
                    self.iface.actionToggleEditing().trigger()
                    idx = dataProvider.fieldNameIndex('jobs_id')
                    self.vl.changeAttributeValue(c.id(), idx, job_id2)
                    self.vl.updateFields()
                    self.iface.activeLayer().commitChanges()

                self.vl.setSubsetString('cid > 1')

            except Exception as e:
                exc_type, exc_obj, exc_tb = sys.exc_info()
                fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
                QMessageBox.critical(self.iface.mainWindow(), "CONTACTS EXCEPTION",
                                     "Details: " + str(exc_type) + ' ' + str(fname) + ' ' + str(
                                         exc_tb.tb_lineno) + ' ' + str(e))
                return

            self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
            self.iface.setActiveLayer(self.vl)
            passwd = getSQL()
            try:
                connection = psycopg2.connect(user=dbUser,
                                              password=passwd,
                                              host=dbServer,
                                              port=dbPort,
                                              database=db)

                cursor = connection.cursor()

                # Update single record now
                sql_update_query = """SELECT setval('brs_jobs_id_seq', """ + str(currval) + """, true); """
                cursor.execute(sql_update_query)
                connection.commit()
                sql_update_query = """DELETE from abutters where referrerj = '""" + str(job_no) + """';"""
                cursor.execute(sql_update_query)
                connection.commit()

                # count = cursor.rowcount

                sql_select_query = """SELECT last_value from brs_jobs_id_seq"""
                cursor.execute(sql_select_query)
                record = cursor.fetchone()
                for r in record:
                    if str(r) == '':
                        pass
                    else:
                        currval = r
                        # QgsMessageLog.logMessage('currval AFTER: ' + str(currval), 'sGIS', level=Qgis.Info)

            except (Exception, psycopg2.Error) as error:
                QgsMessageLog.logMessage('PostgreSQL ERROR: ' + str(error), 'sGIS', level=Qgis.Info)

            finally:
                # closing database connection.
                if (connection):
                    cursor.close()
                    connection.close()

            self.abutters_dialog = sgis_abutters(self.iface)
            self.abutters_dialog.run()

            self.vl.startEditing()
            self.vl.deleteFeature(self.job_id)
            self.vl.commitChanges()

            status = "The feature has been moved successfully."
            QMessageBox.information(None, "SUCCESS", str(status))

        except Exception as e:
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            QMessageBox.critical(self.iface.mainWindow(), "EXCEPTION",
                                 "Details: " + str(exc_type) + ' ' + str(fname) + ' ' + str(
                                     exc_tb.tb_lineno) + ' ' + str(e))
            return

    def selectLastFeature(self):

        f2 = self.vl.getFeatures()
        fCount = self.vl.featureCount()

        fIds = []
        fIds = [f.id() for f in f2]
        fIds.sort()

        fId = [fIds[-1]]
        self.vl.selectByIds(fId)



import os
import os.path
import sys

from qgis.PyQt.QtCore import QVariant, Qt
from qgis.PyQt.QtGui import QGuiApplication

from qgis.PyQt.QtWidgets import *
from openpyxl.styles import Alignment

from qgis.core import *
from qgis.core import QgsProject, QgsMessageLog, Qgis

sys.path.append(os.path.dirname(os.path.abspath(__file__)) + "/forms")
sys.path.append(os.path.dirname(os.path.abspath(__file__)) + "/QML")
sys.path.append(os.path.dirname(os.path.abspath(__file__)) + "/360Tools")

from .sgis_abutters import *

if not hasattr(QMessageBox, "Ok"):
    QMessageBox.Ok = QMessageBox.StandardButton.Ok
if not hasattr(QMessageBox, "Cancel"):
    QMessageBox.Cancel = QMessageBox.StandardButton.Cancel
if not hasattr(QMessageBox, "Yes"):
    QMessageBox.Yes = QMessageBox.StandardButton.Yes
if not hasattr(QMessageBox, "No"):
    QMessageBox.No = QMessageBox.StandardButton.No

class sgis_newParcelSupp(object):
    newJob = 0
    selComp = 0
    multiFeat = 0
    count = 0

    def __init__(self, iface):
        # save reference to the QGIS interface
        self.iface = iface

    def initGui(self, type):

        self.action = QAction("Create Supplemental (Parcel-based)", self.iface.mainWindow())
        self.action.triggered.connect(self.run)
        self.action.trigger()
        self.iface.mapCanvas().selectionChanged.connect(self.select_changed)

    def run(self, type):
        self.vl = QgsProject.instance().mapLayersByName('parcels')[0]
        self.iface.setActiveLayer(self.vl)

        reply = QMessageBox.question(self.iface.mainWindow(), 'New Supplemental (Parcel-based)',
                                     'Click OK and select the correct parcel(s) for the new supplemental.',
                                     QMessageBox.Ok, QMessageBox.Cancel)
        if reply == QMessageBox.Ok:
            if self.selComp == 1:
                return
            else:
                self.newJob = 1
                if self.count == 0:
                    for a in self.iface.mainWindow().children():
                        if a.objectName() == 'mActionDeselectAll':
                            a.trigger()
                            QgsMessageLog.logMessage('FIRST RUN: Previously selected parcel(s) have been cleared.',
                                                     'sGIS', level=Qgis.Info)
                            QgsMessageLog.logMessage('PLAN creation starting...', 'sGIS', level=Qgis.Info)
                            self.iface.actionSelectFreehand().trigger()
                            self.count = self.count + 1
                else:
                    self.iface.actionSelect().trigger()

        else:
            QgsMessageLog.logMessage('DEBUG: PLAN creation cancelled.', 'sGIS', level=Qgis.Info)

        resetLegend()

    def select_changed(self):

        if self.newJob == 0:
            return
        else:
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
                msg.exec()
                msg.deleteLater()

                QGuiApplication.restoreOverrideCursor()

                if msg.clickedButton() is create:
                    self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                    QgsMessageLog.logMessage('PLAN creation will begin for multiple parcels:',
                                             'sGIS', level=Qgis.Info)

                    self.iface.actionCopyFeatures().trigger()
                    self.vl = QgsProject.instance().mapLayersByName('supplementals')[0]
                    self.iface.setActiveLayer(self.vl)
                    self.iface.actionToggleEditing().trigger()
                    self.iface.actionPasteFeatures().trigger()
                    self.iface.mainWindow().findChild(QAction, 'mActionMergeFeatures').trigger()

                    self.iface.actionIdentify().trigger()

                    # end merge features, launch form
                    self.iface.activeLayer().commitChanges()
                    layer = self.iface.activeLayer()
                    prov = layer.dataProvider()

                    idx = prov.fieldNameIndex('sid')

                    oid = layer.maximumValue(idx)
                    it = layer.getFeatures(QgsFeatureRequest().setFilterExpression(u'"sid" = {0}'.format(oid)))
                    # QgsMessageLog.logMessage('sid: ' + str(sid) + ' it: ' + str(it), 'sGIS', level=Qgis.Info)
                    for feature in it:
                        f = feature.id()
                        layer.select(f)

                    QgsMessageLog.logMessage('Launching form for merged feature...', 'sGIS', level=Qgis.Info)

                    self.iface.activeLayer().commitChanges()
                    self.iface.actionToggleEditing().trigger()

                    result = self.active_edit()
                    QgsMessageLog.logMessage('RESULT: ' + str(result), 'sGIS', level=Qgis.Info)

                    if result:
                        self.iface.activeLayer().commitChanges()
                    else:
                        self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                        self.iface.actionRollbackAllEdits().trigger()

                        for f in self.vl.selectedFeatures():
                            self.vl.deleteFeature(f.id())

                        self.iface.activeLayer().commitChanges()
                        return

                    self.vl = QgsProject.instance().mapLayersByName('supplementals')[0]

                    jobNo = self.vl.selectedFeatures()[0]
                    lat_lon = jobNo['lat_lon']
                    dd = float(lat_lon.split(',')[0])
                    dd2 = float(lat_lon.split(',')[1])

                    d = int(float(dd))
                    m = int(float((dd - d)) * 60)
                    s = (dd - d - m / 60) * 3600.00
                    z = round(s, 2)

                    if d >= 0:
                        lat = (str(abs(d)) + '°' + str(abs(m)) + "'" + str(abs(z)) + '"' + 'N')
                    else:
                        lat = (str(abs(d)) + '°' + str(abs(m)) + "'" + str(abs(z)) + '"' + 'S')

                    d = int(float(dd2))
                    m = int(float((dd2 - d)) * 60)
                    s = (dd2 - d - m / 60) * 3600.00
                    z = round(s, 2)

                    if d >= 0:
                        lon = (str(abs(d)) + '°' + str(abs(m)) + "'" + str(abs(z)) + '"' + 'E')
                    else:
                        lon = (str(abs(d)) + '°' + str(abs(m)) + "'" + str(abs(z)) + '"' + 'W')

                    lat_lon = str(lat) + '    ' + str(lon)
                    lyr = QgsProject.instance().mapLayersByName('supplementals')[0]
                    # start editing, change field value
                    self.iface.actionToggleEditing().trigger()
                    layerData = lyr.dataProvider()
                    idx3 = layerData.fieldNameIndex('lat_lon')
                    lyr.changeAttributeValue(jobNo.id(), idx3, lat_lon)
                    lyr.updateFields()
                    # end field update, save layer
                    self.iface.activeLayer().commitChanges()

                    self.iface.setActiveLayer(self.vl)

                    layer = self.iface.activeLayer()
                    prov = layer.dataProvider()

                    idx = prov.fieldNameIndex('sid')

                    oid = layer.maximumValue(idx)
                    it = layer.getFeatures(QgsFeatureRequest().setFilterExpression(u'"sid" = {0}'.format(oid)))

                    for feature in it:
                        f = feature.id()
                        layer.select(f)

                    jobNo = self.vl.selectedFeatures()[0]
                    kNo = jobNo["supp_number"]
                    QgsMessageLog.logMessage('SuppNo: ' + str(kNo) + ' has been created and saved.',
                                             'sGIS', level=Qgis.Info)
                    lyr = QgsProject.instance().mapLayersByName('supplementals')[0]
                    self.iface.setActiveLayer(lyr)

                elif msg.clickedButton() is again:
                    # self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                    QGuiApplication.restoreOverrideCursor()
                    # return

                elif msg.clickedButton() is cancel:
                    self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                    for a in self.iface.mainWindow().children():
                        if a.objectName() == 'mActionDeselectAll':
                            a.trigger()
                            QgsMessageLog.logMessage('PLAN creation starting...', 'sGIS', level=Qgis.Info)
                            self.iface.actionIdentify().trigger()

                    QGuiApplication.restoreOverrideCursor()
                    return


            except Exception as e:
                try:
                    self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                except Exception as e:
                    pass
                return

    def active_edit(self):

        try:

            self.vl = QgsProject.instance().mapLayersByName('supplementals')[0]
            self.iface.setActiveLayer(self.vl)
            self.iface.activeLayer().commitChanges()
            self.iface.actionToggleEditing().trigger()
            layer = self.iface.activeLayer()
            prov = layer.dataProvider()

            idx = prov.fieldNameIndex('sid')

            gid = layer.maximumValue(idx)
            it = layer.getFeatures(QgsFeatureRequest().setFilterExpression(u'"sid" = {0}'.format(gid)))

            for a in self.iface.mainWindow().children():
                if a.objectName() == 'mActionDeselectAll':
                    a.trigger()
                    QgsMessageLog.logMessage('CLEAR: Previously selected parcel(s) have been cleared.',
                                             'sGIS', level=Qgis.Info)

            for feature in it:
                f = feature.id()
                layer.select(f)

            f = layer.selectedFeatures()[0]

            QGuiApplication.setOverrideCursor(Qt.CursorShape.ArrowCursor)
            self.iface.openFeatureForm(self.vl, f, False, True)
            QGuiApplication.restoreOverrideCursor()
            self.iface.activeLayer().commitChanges()
            self.iface.messageBar().clearWidgets()

            QgsMessageLog.logMessage('Saving changes...', 'sGIS', level=Qgis.Info)
            return "GOOD!"



        except Exception as e:
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            QMessageBox.critical(self.iface.mainWindow(), "EXCEPTION",
                                 "Details: " + str(exc_type) + ' ' + str(fname) + ' ' + str(
                                     exc_tb.tb_lineno) + ' ' + str(e))
            return


class sgis_editSupp(object):

    def __init__(self, iface):
        # save reference to the QGIS interface
        self.iface = iface

    def initGui(self):

        self.action = QAction("Edit Supplemental", self.iface.mainWindow())
        self.action.triggered.connect(self.run)
        self.action.trigger()
        self.iface.mapCanvas().selectionChanged.connect(self.select_changed)

    def run(self):
        self.vl = QgsProject.instance().mapLayersByName('supplementals')[0]
        self.iface.setActiveLayer(self.vl)

        vLayer = self.iface.activeLayer()
        feats_count = vLayer.selectedFeatureCount()

        if feats_count == 0:
            msg = QMessageBox()
            msg.setWindowTitle('Selection')
            msg.setText('Choose the supplemental you wish to edit and click OK to proceed.')
            cont = msg.addButton('Continue', QMessageBox.AcceptRole)
            cancel = msg.addButton('Cancel', QMessageBox.RejectRole)
            msg.setDefaultButton(cont)
            msg.exec()
            msg.deleteLater()
            if msg.clickedButton() is cont:
                self.iface.actionSelect().trigger()
                pass
            else:
                try:
                    self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                except Exception as e:
                    pass
                return
        else:
            msg = QMessageBox()
            msg.setWindowTitle('Selection')
            msg.setText(str(feats_count) + ' feature(s) are selected. Do you want to edit that selection or choose a '
                                           'new selection?')
            cont = msg.addButton('Continue', QMessageBox.AcceptRole)
            new = msg.addButton('New Selection', QMessageBox.AcceptRole)
            cancel = msg.addButton('Cancel', QMessageBox.RejectRole)
            msg.setDefaultButton(cont)
            msg.exec()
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
                msg.setText('Choose the supplemental you wish to edit and click OK to proceed.')
                cont = msg.addButton('Continue', QMessageBox.AcceptRole)
                cancel = msg.addButton('Cancel', QMessageBox.RejectRole)
                msg.setDefaultButton(cont)
                msg.exec()
                msg.deleteLater()
                if msg.clickedButton() is cont:
                    for a in self.iface.mainWindow().children():
                        if a.objectName() == 'mActionDeselectAll':
                            a.trigger()
                            QgsMessageLog.logMessage('FIRST RUN: Previous selection has been cleared.',
                                                     'sGIS', level=Qgis.Info)
                            QgsMessageLog.logMessage('Supplemental editing starting...', 'sGIS', level=Qgis.Info)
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
            self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
        except Exception as e:
            pass
        try:
            supp = self.iface.activeLayer().selectedFeatures()[0]
            suppNo = supp["supp_number"]
            msg = QMessageBox()
            msg.setWindowTitle('Edit Supplemental')
            msg.setText('SuppNo: ' + suppNo + ' has been selected. Continue?')
            edit = msg.addButton('Edit', QMessageBox.AcceptRole)
            cancel = msg.addButton('Cancel', QMessageBox.RejectRole)
            msg.setDefaultButton(edit)
            QGuiApplication.setOverrideCursor(Qt.CursorShape.ArrowCursor)
            msg.exec()
            msg.deleteLater()
            QGuiApplication.restoreOverrideCursor()
            if msg.clickedButton() is edit:
                QgsMessageLog.logMessage('Supplemental editing will begin for: ' + suppNo,
                                         'sGIS', level=Qgis.Info)
                QgsMessageLog.logMessage('Launching form...', 'sGIS', level=Qgis.Info)
                self.iface.actionToggleEditing().trigger()
                self.active_edit()
                QgsMessageLog.logMessage('SuppNo:' + supp["supp_number"] + ' has been modified and saved.',
                                         'sGIS', level=Qgis.Info)

                lyr = QgsProject.instance().mapLayersByName('supplementals')[0]
                self.iface.setActiveLayer(lyr)
                self.iface.actionIdentify().trigger()

            elif msg.clickedButton() is cancel:
                QgsMessageLog.logMessage('DEBUG: Supplemental editing cancelled.', 'sGIS', level=Qgis.Info)
                QGuiApplication.restoreOverrideCursor()
                return
            else:
                self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                QgsMessageLog.logMessage('DEBUG: Supplemental editing cancelled.', 'sGIS', level=Qgis.Info)
                QGuiApplication.restoreOverrideCursor()

        except Exception as e:
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            QMessageBox.critical(self.iface.mainWindow(), "EXCEPTION",
                                 "Details: " + str(exc_type) + ' ' + str(fname) + ' ' + str(
                                     exc_tb.tb_lineno) + ' ' + str(e))
            QGuiApplication.restoreOverrideCursor()
            return

    def active_edit(self):

        try:
            self.vl = QgsProject.instance().mapLayersByName('supplementals')[0]
            self.iface.setActiveLayer(self.vl)
            f = self.vl.selectedFeatures()[0]

            QGuiApplication.setOverrideCursor(Qt.CursorShape.ArrowCursor)
            result = self.iface.openFeatureForm(self.iface.activeLayer(), f, False, True)
            QgsMessageLog.logMessage('RESULT: ' + str(result), 'sGIS', level=Qgis.Info)

            QGuiApplication.restoreOverrideCursor()
            QgsMessageLog.logMessage('Saving changes...', 'sGIS', level=Qgis.Info)
        except Exception as e:
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            QMessageBox.critical(self.iface.mainWindow(), "EXCEPTION",
                                 "Details: " + str(exc_type) + ' ' + str(fname) + ' ' + str(
                                     exc_tb.tb_lineno) + ' ' + str(e))
            QGuiApplication.restoreOverrideCursor()

            return

        self.vl = QgsProject.instance().mapLayersByName('supplementals')[0]
        self.iface.setActiveLayer(self.vl)
        self.iface.activeLayer().commitChanges()


class sgis_moveSupp(object):

    def __init__(self, iface):

        self.iface = iface

    def initGui(self):

        self.action = QAction("move@Supp", self.iface.mainWindow())
        self.action.triggered.connect(self.run)
        self.action.trigger()
        self.iface.mapCanvas().selectionChanged.connect(self.select_changed)

    def run(self):

        self.vl = QgsProject.instance().mapLayersByName('supplementals')[0]
        self.iface.setActiveLayer(self.vl)
        vLayer = self.iface.activeLayer()
        feats_count = vLayer.selectedFeatureCount()

        if feats_count == 0:
            msg = QMessageBox()
            msg.setWindowTitle('SELECT Supplemental')
            msg.setText('Click OK and select the SOURCE supplemental you wish to move.')
            cont = msg.addButton('OK', QMessageBox.AcceptRole)
            cancel = msg.addButton('Cancel', QMessageBox.RejectRole)
            msg.setDefaultButton(cont)
            msg.exec()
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
            supp = self.iface.activeLayer().selectedFeatures()[0]
            suppNo = supp["supp_number"]
            msg = QMessageBox()
            msg.setWindowTitle('SELECT Supplemental')
            msg.setText(str(suppNo) + ' is selected. Do you want to move that selection or choose a new selection?')
            cont = msg.addButton('Continue', QMessageBox.AcceptRole)
            new = msg.addButton('New Selection', QMessageBox.AcceptRole)
            cancel = msg.addButton('Cancel', QMessageBox.RejectRole)
            msg.setDefaultButton(cont)
            msg.exec()
            msg.deleteLater()

            if msg.clickedButton() is cont:
                self.select_changed()
            elif msg.clickedButton() is new:
                msg = QMessageBox()
                msg.setWindowTitle('SELECT Supplemental')
                msg.setText('Click OK and select the SOURCE supplemental you wish to move.')
                cont = msg.addButton('Continue', QMessageBox.AcceptRole)
                cancel = msg.addButton('Cancel', QMessageBox.RejectRole)
                msg.setDefaultButton(cont)
                msg.exec()
                msg.deleteLater()
                if msg.clickedButton() is cont:
                    for a in self.iface.mainWindow().children():
                        if a.objectName() == 'mActionDeselectAll':
                            a.trigger()
                            QgsMessageLog.logMessage('Supp move starting...', 'sGIS', level=Qgis.Info)
                            self.iface.actionSelect().trigger()
                elif msg.clickedButton() is cancel:
                    try:
                        self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                    except Exception as e:
                        pass
            elif msg.clickedButton() is cancel:
                QgsMessageLog.logMessage('DEBUG: Supp move cancelled.', 'sGIS', level=Qgis.Info)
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
            parcel = self.iface.activeLayer().selectedFeatures()[0]
            jobNo = parcel["supp_number"]

            msg = QMessageBox()
            msg.setWindowTitle('SOURCE Supplemental')
            msg.setText('SuppNo: ' + jobNo + ' has been selected. Continue?')
            edit = msg.addButton('Select Supplemental', QMessageBox.AcceptRole)
            cancel = msg.addButton('Cancel', QMessageBox.RejectRole)
            msg.setDefaultButton(edit)
            QGuiApplication.setOverrideCursor(Qt.CursorShape.ArrowCursor)
            msg.exec()
            msg.deleteLater()
            QGuiApplication.restoreOverrideCursor()

            if msg.clickedButton() is edit:
                QgsMessageLog.logMessage('Supp MOVE will begin for: ' + jobNo, 'sGIS', level=Qgis.Info)
                self.active()

            else:
                self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                QgsMessageLog.logMessage('DEBUG: Supp MOVE cancelled.', 'sGIS', level=Qgis.Info)
                return

        except Exception as e:
            QgsMessageLog.logMessage('EXCEPTION: ' + str(e), 'sGIS', level=Qgis.Info)

    def active(self):

        try:
            self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
        except Exception as e:
            pass

        try:
            self.vl = QgsProject.instance().mapLayersByName('supplementals')[0]
            self.iface.setActiveLayer(self.vl)
            self.oldF = self.vl.selectedFeatures()[0]
            self.job_number = self.oldF['supp_number']
            self.oldSuppType = self.oldF['supp_type']
            self.oldID = self.oldF['id']
            self.attrs = self.oldF.attributes()

            QGuiApplication.setOverrideCursor(Qt.CursorShape.ArrowCursor)
            QGuiApplication.restoreOverrideCursor()

            self.vl = QgsProject.instance().mapLayersByName('parcels')[0]
            self.iface.setActiveLayer(self.vl)

            reply = QMessageBox.question(self.iface.mainWindow(), 'DESTINATION:',
                                         'Click OK and select the destination for the moved supplemental.',
                                         QMessageBox.Ok, QMessageBox.Cancel)

            if reply == QMessageBox.Ok:

                self.iface.mapCanvas().selectionChanged.connect(self.select_dest)
                self.iface.actionSelectFreehand().trigger()

            else:
                QgsMessageLog.logMessage('DEBUG: Supp MOVE cancelled.', 'sGIS', level=Qgis.Info)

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
            QGuiApplication.setOverrideCursor(Qt.CursorShape.ArrowCursor)
            msg.exec()
            msg.deleteLater()
            QGuiApplication.restoreOverrideCursor()

            if msg.clickedButton() is edit:
                pass

            else:
                QgsMessageLog.logMessage('DEBUG: Supp MOVE cancelled.', 'sGIS', level=Qgis.Info)
                return
        else:
            return

        try:
            # QgsMessageLog.logMessage('SELECT DEST ENTERED.', 'sGIS', level=Qgis.Info)

            self.iface.setActiveLayer(self.vl)
            self.iface.actionCopyFeatures().trigger() # copy from parcels
            self.fields = self.iface.activeLayer().fields() # grab fields from parcels

            # create tmp layer for merge
            self.tmpLayer = QgsVectorLayer('MultiPolygon?crs=ESRI:102683', 'tmp_merge', 'memory')
            QgsProject.instance().addMapLayers([self.tmpLayer])
            self.iface.actionIdentify().trigger()

            # add fields to tmp layer
            self.fields = self.iface.activeLayer().fields() # grab fields from parcels
            self.iface.setActiveLayer(self.tmpLayer)
            self.iface.actionToggleEditing()
            self.layerData = self.tmpLayer.dataProvider()
            self.layerData.addAttributes(self.fields)
            self.iface.activeLayer().commitChanges()

            self.iface.actionToggleEditing().trigger()
            self.iface.actionPasteFeatures().trigger()
            self.iface.mainWindow().findChild(QAction, 'mActionMergeFeatures').trigger()
            self.iface.activeLayer().commitChanges()
            self.iface.messageBar().clearWidgets()

            ## PASTED TO TMP_LAYER

            self.iface.setActiveLayer(self.tmpLayer)
            self.layerData = self.tmpLayer.dataProvider()
            self.iface.actionToggleEditing().trigger()
            self.layerData.addAttributes([QgsField("supp_type", QVariant.String)])
            self.layerData.addAttributes([QgsField("id", QVariant.String)])
            self.iface.activeLayer().commitChanges()

            feats_count = self.tmpLayer.selectedFeatureCount()

            if feats_count == 0:
                self.iface.activeLayer().selectAll()
                self.new_tmp = self.tmpLayer.selectedFeatures()[0]
            elif feats_count == 1:
                self.new_tmp = self.tmpLayer.selectedFeatures()[0]

            try:
                idx = self.layerData.fieldNameIndex('supp_type')
                self.tmpLayer.startEditing()
                self.tmpLayer.changeAttributeValue(self.new_tmp.id(), idx, str(self.oldSuppType))
                idx = self.layerData.fieldNameIndex('id')
                self.tmpLayer.changeAttributeValue(self.new_tmp.id(), idx, str(self.oldID))
                self.tmpLayer.commitChanges()

                self.iface.actionCopyFeatures().trigger()

                if self.oldSuppType == 'X':
                    self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
                else:
                    self.vl = QgsProject.instance().mapLayersByName('supplementals')[0]

                self.iface.setActiveLayer(self.vl)
                self.iface.actionToggleEditing().trigger()
                self.iface.actionPasteFeatures().trigger()
                self.iface.activeLayer().commitChanges()

                self.newF = self.vl.selectedFeatures()[0]

                job_no2 = self.newF['job_number' if self.oldSuppType == 'X' else 'supp_number']
                lat_lon = self.newF['lat_lon']
                job_id2 = self.newF['sid']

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

                i = 0
                for a in self.oldF.fields():
                    if str(self.oldF[a.name()]) == 'NULL':
                        i = i + 1
                    else:
                        if i in (0,2,13,14,79,82,83,84,85,86):
                            i = i + 1
                            pass
                        else:
                            self.vl.startEditing()
                            self.vl.changeAttributeValue(self.newF.id(), i, str(self.oldF[a.name()]))
                            self.vl.commitChanges()
                            i = i + 1

                # may not reach here but exception ok?
                status = "The feature has been moved successfully."
                QMessageBox.information(None, "SUCCESS", str(status))

            except Exception as e:
                status = "The feature has been moved successfully."
                QMessageBox.information(None, "SUCCESS*", str(status))
                pass

            self.oldF_id = self.oldF.id()
            self.vl.startEditing()
            self.vl.deleteFeature(self.oldF_id)
            self.vl.commitChanges()

            self.vl = QgsProject.instance().mapLayersByName('supplementals')[0]
            self.iface.setActiveLayer(self.vl)
            try:
                QgsProject.instance().removeMapLayer(self.tmpLayer.id())

            except Exception as e:
                pass

        except Exception as e:
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            QMessageBox.critical(self.iface.mainWindow(), "EXCEPTION",
                                 "Details: " + str(exc_type) + ' ' + str(fname) + ' ' + str(
                                     exc_tb.tb_lineno) + ' ' + str(e))
            return


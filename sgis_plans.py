import sys

from qgis.PyQt.QtCore import QVariant, Qt, QRectF, QSettings
from qgis.PyQt.QtWidgets import QAction, QMessageBox
from qgis.PyQt.QtGui import QGuiApplication

from qgis.core import QgsProject, QgsMessageLog, QgsDataSourceUri, Qgis, QgsPrintLayout, QgsUnitTypes, QgsLayoutSize, \
    QgsLayoutItemMap, QgsLayoutItemLabel, QgsLayoutItemScaleBar, QgsLayoutExporter

if not hasattr(QMessageBox, "Ok"):
    QMessageBox.Ok = QMessageBox.StandardButton.Ok
if not hasattr(QMessageBox, "Cancel"):
    QMessageBox.Cancel = QMessageBox.StandardButton.Cancel
if not hasattr(QMessageBox, "Yes"):
    QMessageBox.Yes = QMessageBox.StandardButton.Yes
if not hasattr(QMessageBox, "No"):
    QMessageBox.No = QMessageBox.StandardButton.No

class sgis_newPlan(object):

    newJob = 0
    selComp = 0
    multiFeat = 0
    count = 0

    def __init__(self, iface):
        # save reference to the QGIS interface
        self.iface = iface

    def initGui(self):

        self.action = QAction("Create New Plan", self.iface.mainWindow())
        self.action.triggered.connect(self.run)
        self.action.trigger()

    def run(self):
        self.vl = QgsProject.instance().mapLayersByName('parcels')[0]
        self.iface.setActiveLayer(self.vl)

        reply = QMessageBox.question(self.iface.mainWindow(), 'New Plan',
                                     'Click OK and select the correct parcel(s) for the new plan.',
                                     QMessageBox.Ok, QMessageBox.Cancel)
        if reply == QMessageBox.Ok:
            if self.selComp == 1:
                return
            else:
                if self.count == 0:
                    for a in self.iface.mainWindow().children():
                        if a.objectName() == 'mActionDeselectAll':
                            a.trigger()
                            QgsMessageLog.logMessage('Job creation starting...', 'sGIS', level=Qgis.Info)
                            self.iface.actionSelectFreehand().trigger()
                            self.count = self.count + 1
                else:
                    self.iface.actionSelect().trigger()
                self.newJob = 1
                self.iface.mapCanvas().selectionChanged.connect(self.select_changed)

        else:
            QgsMessageLog.logMessage('DEBUG: Plan creation cancelled.', 'sGIS', level=Qgis.Info)

    def select_changed(self, changed_layer=None):

        if self.newJob == 0 or (changed_layer is not None and changed_layer != self.vl):
            return
        else:
            vLayer = self.vl
            feats_count = vLayer.selectedFeatureCount()
            if not feats_count:
                return

            msg = QMessageBox()
            msg.setWindowTitle('Selection')
            msg.setText(str(feats_count) + ' features have been selected. Continue?')
            create = msg.addButton('Continue', QMessageBox.ButtonRole.AcceptRole)
            cancel = msg.addButton('Cancel', QMessageBox.ButtonRole.RejectRole)
            msg.setDefaultButton(create)
            msg.exec()
            msg.deleteLater()

            QGuiApplication.restoreOverrideCursor()

            if msg.clickedButton() is create:

                    self.newJob = 0
                    self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                    QgsMessageLog.logMessage('Plan creation will begin...', 'sGIS', level=Qgis.Info)
                    self.iface.actionCopyFeatures().trigger()
                    self.vl = QgsProject.instance().mapLayersByName('plans')[0]
                    self.iface.setActiveLayer(self.vl)

                    self.iface.actionIdentify().trigger()
                    self.iface.actionToggleEditing().trigger()
                    self.iface.actionPasteFeatures().trigger()

                    self.iface.mainWindow().findChild(QAction, 'mActionMergeFeatures').trigger()
                    # end merge features, launch form

                    QgsMessageLog.logMessage('Launching form for merged feature...', 'sGIS', level=Qgis.Info)
                    self.iface.activeLayer().commitChanges()

                    self.vl = QgsProject.instance().mapLayersByName('plans')[0]

                    feats_count = self.vl.selectedFeatureCount()

                    if feats_count == 0:
                        self.selectLastFeature()
                        jobNo = self.vl.selectedFeatures()[0]
                    else:
                        jobNo = self.vl.selectedFeatures()[0]

                    try:
                        self.iface.actionToggleEditing().trigger()
                        f = self.vl.selectedFeatures()[0]
                        QGuiApplication.setOverrideCursor(Qt.CursorShape.ArrowCursor)
                        self.iface.openFeatureForm(self.iface.activeLayer(), f, False, True)
                        QGuiApplication.restoreOverrideCursor()
                    except Exception as e:
                        pass

                    QgsMessageLog.logMessage('Saving changes...', 'sGIS', level=Qgis.Info)

                    #result = self.active_edit()
                    #QgsMessageLog.logMessage('RESULT: ' + str(result), 'sGIS', level=Qgis.Info)

                    self.iface.activeLayer().commitChanges()

                    lat_lon = 'UNAVAILABLE'
                    lyr = QgsProject.instance().mapLayersByName('plans')[0]
                    # start editing, change field value
                    self.iface.actionToggleEditing().trigger()
                    layerData = lyr.dataProvider()
                    idx3 = layerData.fieldNameIndex('lat_lon')
                    lyr.changeAttributeValue(jobNo.id(), idx3, lat_lon)
                    lyr.updateFields()
                    # end field update, save layer
                    self.iface.activeLayer().commitChanges()
                    jobNo = self.vl.selectedFeatures()[0]
                    QgsMessageLog.logMessage('Plan: ' + str(jobNo) + ' has been created and saved.',
                                             'sGIS', level=Qgis.Info)
                    lyr = QgsProject.instance().mapLayersByName('plans')[0]
                    self.iface.setActiveLayer(lyr)
                    self.iface.messageBar().clearWidgets()

            else:
                self.newJob = 0
                self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                return

    def active_edit(self):

        #try:

            self.vl = QgsProject.instance().mapLayersByName('plans')[0]
            self.iface.setActiveLayer(self.vl)
            self.iface.activeLayer().commitChanges()
            self.iface.actionToggleEditing().trigger()

            f = self.vl.selectedFeatures()[0]

            QGuiApplication.setOverrideCursor(Qt.ArrowCursor)
            self.iface.openFeatureForm(self.iface.activeLayer(), f, False, True)
            QGuiApplication.restoreOverrideCursor()

            QgsMessageLog.logMessage('Saving changes...', 'sGIS', level=Qgis.Info)

        #except Exception as e:
        #    exc_type, exc_obj, exc_tb = sys.exc_info()
        #    fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
        #    QMessageBox.critical(self.iface.mainWindow(), "EXCEPTION",
        #                         "Details: " + str(exc_type) + ' ' + str(fname) + ' ' + str(
        #                             exc_tb.tb_lineno) + ' ' + str(e))
        #    return

            self.vl = QgsProject.instance().mapLayersByName('plans')[0]
            self.iface.setActiveLayer(self.vl)
            self.iface.activeLayer().commitChanges()

    def selectLastFeature(self):

        f2 = self.vl.getFeatures()
        fCount = self.vl.featureCount()

        fIds = []
        fIds = [f["gid"] for f in f2]
        fIds.sort()

        fId = [fIds[-1]]
        self.vl.selectByIds(fId)


class sgis_newFreehandPlan(object):

    def __init__(self, iface):
        # save reference to the QGIS interface
        self.iface = iface

    def initGui(self):

        self.action = QAction("Create New Freehand Plan", self.iface.mainWindow())
        self.action.triggered.connect(self.run)
        self.action.trigger()
        # self.iface.mapCanvas().selectionChanged.connect(self.select_changed)

    def run(self):
        self.vl = QgsProject.instance().mapLayersByName('plans')[0]
        self.iface.setActiveLayer(self.vl)

        reply = QMessageBox.question(self.iface.mainWindow(), 'New Freehand Plan',
                                     'Click OK and draw the freehand polygon for the new plan.',
                                     QMessageBox.Ok, QMessageBox.Cancel)
        if reply == QMessageBox.Ok:
            for a in self.iface.mainWindow().children():
                if a.objectName() == 'mActionDeselectAll':
                    a.trigger()
                    QgsMessageLog.logMessage('FIRST RUN: Previously selected parcel(s) have been cleared.',
                                             'sGIS', level=Qgis.Info)
                    QgsMessageLog.logMessage('Plan creation starting...', 'sGIS', level=Qgis.Info)
                    for a in self.iface.mainWindow().children():
                        if a.objectName() == 'mActionAddFeature':
                            a.trigger()
                    self.iface.actionToggleEditing().trigger()
                    self.iface.activeLayer().featureAdded.connect(self.feature_added)

        else:
            QgsMessageLog.logMessage('DEBUG: Plan creation cancelled.', 'sGIS', level=Qgis.Info)

    def feature_added(self, featureAdded):
        layer = self.iface.activeLayer()
        layer.featureAdded.disconnect()
        layer.select(featureAdded)
        # layer.commitChanges()
        # self.selectLastFeature(layer)
        QgsMessageLog.logMessage('SELECTED: ' + str(featureAdded), 'sGIS', level=Qgis.Info)
        self.select_changed()

    def select_changed(self):

        self.vl = QgsProject.instance().mapLayersByName('plans')[0]
        self.iface.setActiveLayer(self.vl)
        self.iface.activeLayer().commitChanges()
        self.iface.actionToggleEditing().trigger()

        f = self.vl.selectedFeatures()[0]

        QGuiApplication.setOverrideCursor(Qt.ArrowCursor)
        self.iface.openFeatureForm(self.iface.activeLayer(), f, False, True)
        QGuiApplication.restoreOverrideCursor()

        QgsMessageLog.logMessage('Saving changes...', 'sGIS', level=Qgis.Info)

        self.vl = QgsProject.instance().mapLayersByName('plans')[0]
        self.iface.setActiveLayer(self.vl)
        self.iface.activeLayer().commitChanges()

    def selectLastFeature(self):

        f2 = self.vl.getFeatures()
        fCount = self.vl.featureCount()

        fIds = []
        fIds = [f["gid"] for f in f2]
        fIds.sort()

        fId = [fIds[-1]]
        self.vl.selectByIds(fId)


class sgis_editPlan(object):

    def __init__(self, iface):
        # save reference to the QGIS interface
        self.iface = iface

    def initGui(self):

        self.action = QAction("Edit Plan", self.iface.mainWindow())
        self.action.triggered.connect(self.run)
        self.action.trigger()
        self.iface.mapCanvas().selectionChanged.connect(self.select_changed)

    def run(self):
        self.vl = QgsProject.instance().mapLayersByName('plans')[0]
        self.iface.setActiveLayer(self.vl)
        vLayer = self.iface.activeLayer()
        feats_count = vLayer.selectedFeatureCount()

        if feats_count == 0:
            msg = QMessageBox()
            msg.setWindowTitle('Selection')
            msg.setText('Choose the correct parcel for the plan you wish to edit and click OK to proceed.')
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
            msg = QMessageBox()
            msg.setWindowTitle('Selection')
            msg.setText(str(feats_count) + ' feature(s) are selected. Do you want to edit that selection or choose a '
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
                msg.setText('Choose the plan you wish to edit and click OK to proceed.')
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
                            QgsMessageLog.logMessage('Plan editing starting...', 'sGIS', level=Qgis.Info)
                            self.iface.actionSelect().trigger()
                elif msg.clickedButton() is cancel:
                    try:
                        self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                    except Exception as e:
                        pass
            elif msg.clickedButton() is cancel:
                QgsMessageLog.logMessage('DEBUG: Plan editing cancelled.', 'sGIS', level=Qgis.Info)
                try:
                    self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                except Exception as e:
                    pass

    def select_changed(self):

        try:
            parcel = self.iface.activeLayer().selectedFeatures()[0]
            planNo = parcel["plan_no"]
            msg = QMessageBox()
            msg.setWindowTitle('Last Chance')
            msg.setText('PlanNo: ' + planNo + ' will be edited. Continue?')
            edit = msg.addButton('Edit Plan', QMessageBox.AcceptRole)
            cancel = msg.addButton('Cancel', QMessageBox.RejectRole)
            msg.setDefaultButton(edit)
            QGuiApplication.setOverrideCursor(Qt.ArrowCursor)
            msg.exec_()
            msg.deleteLater()
            QGuiApplication.restoreOverrideCursor()
            if msg.clickedButton() is edit:
                QgsMessageLog.logMessage('Plan editing will begin for: ' + planNo,
                                         'sGIS', level=Qgis.Info)
                QgsMessageLog.logMessage('Launching form...', 'sGIS', level=Qgis.Info)
                self.iface.actionToggleEditing().trigger()
                self.active_edit()
                QgsMessageLog.logMessage('PlanNo:' + parcel["plan_no"] + ' has been modified and saved.',
                                         'sGIS', level=Qgis.Info)

                lyr = QgsProject.instance().mapLayersByName('plans')[0]
                self.iface.setActiveLayer(lyr)
                try:
                    self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                except Exception as e:
                    self.iface.actionIdentify().trigger()

            elif msg.clickedButton() is cancel:
                QgsMessageLog.logMessage('DEBUG: Plan editing cancelled.', 'sGIS', level=Qgis.Info)
                QGuiApplication.restoreOverrideCursor()
                return
            else:
                self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                QgsMessageLog.logMessage('DEBUG: Plan editing cancelled.', 'sGIS', level=Qgis.Info)
                QGuiApplication.restoreOverrideCursor()
        
            print('')
        
        except Exception as e:
            import os
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            QMessageBox.critical(self.iface.mainWindow(), "EXCEPTION",
                                 "Details: " + str(exc_type) + ' ' + str(fname) + ' ' + str(
                                    exc_tb.tb_lineno) + ' ' + str(e))
            QGuiApplication.restoreOverrideCursor()
            return

    def updateAttribute(self, job, attVar, attVal):
        layerData = self.vl.dataProvider()
        self.iface.actionToggleEditing().trigger()
        idx = layerData.fieldNameIndex(attVar)
        self.vl.changeAttributeValue(job.id(), idx, attVal)
        self.vl.updateFields()
        self.iface.activeLayer().commitChanges()


    def active_edit(self):

        try:
            self.vl = QgsProject.instance().mapLayersByName('plans')[0]
            self.iface.setActiveLayer(self.vl)
            f = self.vl.selectedFeatures()[0]
            l_l = f['lat_lon']
            try:
                self.iface.actionToggleEditing().trigger()
                lat_lon = formatLL(l_l)
                self.updateAttribute(f, 'lat_lon', lat_lon)
            except Exception as e:
                pass
            self.iface.actionToggleEditing().trigger()
            #change to plans form

            QGuiApplication.setOverrideCursor(Qt.ArrowCursor)
            result = self.iface.openFeatureForm(self.iface.activeLayer(), f, False, True)
            # QgsMessageLog.logMessage('RESULT: ' + str(result), 'sGIS', level=Qgis.Info)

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

        self.vl = QgsProject.instance().mapLayersByName('plans')[0]
        self.iface.setActiveLayer(self.vl)
        self.iface.activeLayer().commitChanges()


class sgis_movePlan(object):

    def __init__(self, iface):

        self.iface = iface

    def initGui(self):

        self.action = QAction("move@Plan", self.iface.mainWindow())
        self.action.triggered.connect(self.run)
        self.action.trigger()
        self.iface.mapCanvas().selectionChanged.connect(self.select_changed)

    def run(self):

        self.vl = QgsProject.instance().mapLayersByName('plans')[0]
        self.iface.setActiveLayer(self.vl)
        vLayer = self.iface.activeLayer()
        feats_count = vLayer.selectedFeatureCount()

        if feats_count == 0:
            msg = QMessageBox()
            msg.setWindowTitle('SELECT Plan')
            msg.setText('Click OK and select the SOURCE plan you wish to move.')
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
            plan = self.iface.activeLayer().selectedFeatures()[0]
            planNo = plan["plan_no"]
            msg = QMessageBox()
            msg.setWindowTitle('SELECT Plan')
            msg.setText(str(planNo) + ' is selected. Do you want to move that selection or choose a new selection?')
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
                msg.setWindowTitle('SELECT Plan')
                msg.setText('Click OK and select the SOURCE plan you wish to move.')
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
                            QgsMessageLog.logMessage('Plan move starting...', 'sGIS', level=Qgis.Info)
                            self.iface.actionSelect().trigger()
                elif msg.clickedButton() is cancel:
                    try:
                        self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                    except Exception as e:
                        pass
            elif msg.clickedButton() is cancel:
                QgsMessageLog.logMessage('DEBUG: Plan move cancelled.', 'sGIS', level=Qgis.Info)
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
            planNo = parcel["plan_no"]

            msg = QMessageBox()
            msg.setWindowTitle('SOURCE Plan')
            msg.setText('PlanNo: ' + planNo + ' has been selected. Continue?')
            edit = msg.addButton('Continue', QMessageBox.AcceptRole)
            cancel = msg.addButton('Cancel', QMessageBox.RejectRole)
            msg.setDefaultButton(edit)
            QGuiApplication.setOverrideCursor(Qt.ArrowCursor)
            msg.exec_()
            msg.deleteLater()
            QGuiApplication.restoreOverrideCursor()

            if msg.clickedButton() is edit:
                QgsMessageLog.logMessage('Plan MOVE will begin for: ' + planNo, 'sGIS', level=Qgis.Info)
                self.active()

            else:
                self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                QgsMessageLog.logMessage('DEBUG: Plan MOVE cancelled.', 'sGIS', level=Qgis.Info)
                return

        except Exception as e:
            QgsMessageLog.logMessage('EXCEPTION: ' + str(e), 'sGIS', level=Qgis.Info)

    def active(self):

        try:
            self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
        except Exception as e:
            pass

        try:
            self.vl = QgsProject.instance().mapLayersByName('plans')[0]
            self.iface.setActiveLayer(self.vl)
            self.oldF = self.vl.selectedFeatures()[0]
            self.job_number = self.oldF['plan_no']
            self.attrs = self.oldF.attributes()

            QGuiApplication.setOverrideCursor(Qt.ArrowCursor)
            QGuiApplication.restoreOverrideCursor()
            QgsMessageLog.logMessage('SOURCE: ' + self.job_number + ' has been selected.', 'sGIS', level=Qgis.Info)

            self.vl = QgsProject.instance().mapLayersByName('parcels')[0]
            self.iface.setActiveLayer(self.vl)

            reply = QMessageBox.question(self.iface.mainWindow(), 'DESTINATION:',
                                         'Click OK and select the destination for the moved plan.',
                                         QMessageBox.Ok, QMessageBox.Cancel)

            if reply == QMessageBox.Ok:

                self.iface.mapCanvas().selectionChanged.connect(self.select_dest)
                self.iface.actionSelectFreehand().trigger()

            else:
                QgsMessageLog.logMessage('DEBUG: Plan MOVE cancelled.', 'sGIS', level=Qgis.Info)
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
                QgsMessageLog.logMessage('DEBUG: Plan MOVE cancelled.', 'sGIS', level=Qgis.Info)
                return
        else:
            return

        try:
            # QgsMessageLog.logMessage('SELECT DEST ENTERED.', 'sGIS', level=Qgis.Info)
            self.iface.actionCopyFeatures().trigger()
            self.vl = QgsProject.instance().mapLayersByName('plans')[0]
            self.iface.setActiveLayer(self.vl)
            self.iface.actionToggleEditing().trigger()
            self.iface.actionPasteFeatures().trigger()

            self.iface.mainWindow().findChild(QAction, 'mActionMergeFeatures').trigger()
            self.iface.activeLayer().commitChanges()
            self.iface.messageBar().clearWidgets()

            ## DONE WITH CREATION, SELECT NEW AND PROCEED WITH SWAP

            feats_count = self.vl.selectedFeatureCount()

            if feats_count == 0:
                self.selectLastFeature()
                self.newF = self.vl.selectedFeatures()[0]
            else:
                self.newF = self.vl.selectedFeatures()[0]

            lat_lon = self.newF['lat_lon']

            # QgsMessageLog.logMessage('lat_lon: ' + str(lat_lon), 'sGIS', level=Qgis.Info)
            
            if str(lat_lon) == 'NULL':
                ll = 1
                pass
            else:
                ll = len(lat_lon)

            if ll <= 30:
                pass
            else:
                lat_lon = formatLL(lat_lon)
                self.iface.actionToggleEditing().trigger()
                layerData = self.vl.dataProvider()
                idx = layerData.fieldNameIndex('lat_lon')
                self.vl.changeAttributeValue(self.newF.id(), idx, lat_lon)
                # self.vl.updateFields()
                self.iface.activeLayer().commitChanges()

            i = 0
            for a in self.oldF.fields():
                if str(self.oldF[a.name()]) == 'NULL':
                    i = i + 1
                    pass
                else:
                    # QgsMessageLog.logMessage('i: ' + str(i) + ' | '+ str(self.oldF[a.name()]), 'sGIS', level=Qgis.Info)
                    if i in (0,1,2,4,11,13):
                        # QgsMessageLog.logMessage('pass: ' + str(i), 'sGIS', level=Qgis.Info)
                        i = i + 1
                        pass
                    elif i == 8:
                        self.vl.startEditing()
                        self.vl.changeAttributeValue(self.newF.id(), i, self.oldF[a.name()])
                        self.vl.commitChanges()
                        # QgsMessageLog.logMessage('SET: ' + str(i) + ' ' + str(self.oldF[a.name()]), 'sGIS', level=Qgis.Info)
                        i = i + 1
                    elif i == 15:
                        self.vl.startEditing()
                        self.vl.changeAttributeValue(self.newF.id(), i, self.oldF[a.name()])
                        self.vl.commitChanges()
                        i = i + 1
                    else:
                        # self.updateAttribute(self.newF, i, str(self.oldF[a.name()]))
                        self.vl.startEditing()
                        self.vl.changeAttributeValue(self.newF.id(), i, str(self.oldF[a.name()]))
                        self.vl.commitChanges()
                        i = i + 1

            self.vl = QgsProject.instance().mapLayersByName('plans')[0]
            self.iface.setActiveLayer(self.vl)
            self.iface.actionIdentify().trigger()

            self.oldF_id = self.oldF.id()
            self.vl.startEditing()
            self.vl.deleteFeature(self.oldF_id)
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


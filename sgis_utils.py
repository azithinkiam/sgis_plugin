import os
import shutil
import base64
import datetime
import json
import processing
from qgis.core import (
    QgsProject, QgsMessageLog, Qgis, QgsVectorLayer, QgsField,
    QgsProcessingFeedback, QgsProcessingFeatureSourceDefinition, QgsFeatureRequest, QgsProperty, QgsVectorFileWriter, edit
)
from PyQt5.QtWidgets import QAction, QMessageBox, QLineEdit
from PyQt5.QtGui import QGuiApplication
from PyQt5.QtCore import Qt, QVariant

from .sgis_config import jobsPath, dbPass

# Utility Functions
def resetLegend():
    root = QgsProject.instance().layerTreeRoot()
    for child in root.children():
        child.setExpanded(False)
    aGroup = root.findGroup('Surveyor')
    aGroup.setExpanded(True)
    # Uncheck orthoCoastalMidcoast2023 layer if present
    ortho_layer = QgsProject.instance().mapLayersByName('orthoCoastalMidcoast2023')
    if ortho_layer:
        layer_node = root.findLayer(ortho_layer[0].id())
        if layer_node:
            layer_node.setItemVisibilityChecked(False)



def jobFolders(jobNo):
    year = datetime.datetime.today().strftime('%Y')
    jobYear = '20' + jobNo[:2]
    if jobYear == year:
        year = year
    else:
        year = jobYear
    path = os.path.join(jobsPath, jobYear, jobNo)
    jipath = os.path.join(path, "Job_Info")
    dwgpath = os.path.join(path, "dwg")
    frcpath = os.path.join(path, "From_Others")
    gispath = os.path.join(path, "GIS")
    ppath = os.path.join(path, "prints")
    supath = os.path.join(path, "survey")
    panopath = os.path.join(supath, "360Pano")
    rspath = os.path.join(path, "research")

    QgsMessageLog.logMessage('Checking output folder: ' + path + '...', 'sGIS', level=Qgis.Info)
    if not os.path.exists(path):
        os.makedirs(path)
        os.makedirs(jipath)
        os.makedirs(dwgpath)
        os.makedirs(gispath)
        os.makedirs(frcpath)
        os.makedirs(ppath)
        os.makedirs(supath)
        os.makedirs(panopath)
        os.makedirs(rspath)

    if not os.path.exists(jipath):
        os.makedirs(jipath)
    if not os.path.exists(dwgpath):
        os.makedirs(dwgpath)
    if not os.path.exists(gispath):
        os.makedirs(gispath)
    if not os.path.exists(frcpath):
        os.makedirs(frcpath)
    if not os.path.exists(ppath):
        os.makedirs(ppath)
    if not os.path.exists(supath):
        os.makedirs(supath)
    if not os.path.exists(rspath):
        os.makedirs(rspath)
    if not os.path.exists(panopath):
        os.makedirs(panopath)

    cmdpath = os.path.dirname(os.path.realpath(__file__)) + '\\360Tools\\coords.cmd'
    shutil.copy(cmdpath, panopath)

# Classes
class sgis_bulkMapExport(object):
    """
    Deselects all features, prompts the user to select features freehand,
    and copies the map_bk_lot attribute(s) of the selection to the clipboard.
    Usage:
        exporter = sgis_bulkMapExport(iface)
        exporter.run()
    """
    def __init__(self, iface):
        self.iface = iface

    def run(self):
        from PyQt5.QtWidgets import QMessageBox, QApplication

        layer = self.iface.activeLayer()
        if not layer:
            QMessageBox.warning(self.iface.mainWindow(), "Bulk Map Export", "No active layer selected.")
            return

        # Deselect all features before beginning
        layer.removeSelection()

        # Set the freehand selection tool as active
        self.iface.actionSelectFreehand().trigger()

        # Connect the selectionChanged signal to the handler
        layer.selectionChanged.connect(self.on_selection_changed)

        # Prompt user to select features freehand
        QMessageBox.information(
            self.iface.mainWindow(),
            "Select Features",
            "Once selected, map_bk_lot values will be copied to the clipboard."
        )

    def on_selection_changed(self):
        from PyQt5.QtWidgets import QMessageBox, QApplication

        layer = self.iface.activeLayer()
        selected = layer.selectedFeatures()
        if not selected:
            QMessageBox.warning(self.iface.mainWindow(), "Bulk Map Export", "No features selected.")
        else:
            mbl_values = [str(f["map_bk_lot"]) for f in selected if "map_bk_lot" in f.fields().names()]
            if not mbl_values:
                QMessageBox.warning(self.iface.mainWindow(), "Bulk Map Export", "No map_bk_lot attributes found in selection.")
            else:
                clipboard = QApplication.clipboard()
                clipboard.setText(", ".join(mbl_values))
                QMessageBox.information(
                    self.iface.mainWindow(),
                    "Bulk Map Export",
                    f"Copied {len(mbl_values)} map_bk_lot value(s) to clipboard."
                )
        # Disconnect after handling
        layer.selectionChanged.disconnect(self.on_selection_changed)


class sgis_deleteFeature(object):

    def __init__(self, iface):
        self.iface = iface

    def initGui(self):

        self.action = QAction("Delete Feature", self.iface.mainWindow())
        self.action.triggered.connect(self.run)
        self.action.trigger()
        self.iface.mapCanvas().selectionChanged.connect(self.select_changed)

    def run(self):

        msg = QMessageBox()
        msg.setWindowTitle('DELETE Feature')
        msg.setText('Which type of feature do you want to delete?')
        job = msg.addButton('Job', QMessageBox.AcceptRole)
        plan = msg.addButton('Plan', QMessageBox.AcceptRole)
        supp = msg.addButton('Supplemental', QMessageBox.AcceptRole)
        cancel = msg.addButton('Cancel', QMessageBox.RejectRole)
        msg.setDefaultButton(job)
        QGuiApplication.setOverrideCursor(Qt.ArrowCursor)
        msg.exec_()
        msg.deleteLater()
        QGuiApplication.restoreOverrideCursor()

        if msg.clickedButton() is job:
            # do job stuff
            self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
            self.iface.setActiveLayer(self.vl)

            vLayer = self.iface.activeLayer()
            feats_count = vLayer.selectedFeatureCount()

            if feats_count == 0:
                msg = QMessageBox()
                msg.setWindowTitle('Selection')
                msg.setText('Choose the job you wish to delete and click OK to proceed.')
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
                msg.setText(
                    str(feats_count) + ' feature(s) are selected. Do you want to delete the current selection '
                                       'or choose a new selection?')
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
                    msg.setText('Choose the job you wish to delete and click OK to proceed.')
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
                                QgsMessageLog.logMessage('Job deletion starting...', 'sGIS', level=Qgis.Info)
                                self.iface.actionSelect().trigger()
                    elif msg.clickedButton() is cancel:
                        try:
                            self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                        except Exception as e:
                            pass

                elif msg.clickedButton() is cancel:
                    QgsMessageLog.logMessage('DEBUG: Job deletion cancelled.', 'sGIS', level=Qgis.Info)
                    try:
                        self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                    except Exception as e:
                        pass
        elif msg.clickedButton() is plan:
            # do plan stuff
            self.vl = QgsProject.instance().mapLayersByName('plans')[0]
            self.iface.setActiveLayer(self.vl)

            vLayer = self.iface.activeLayer()
            feats_count = vLayer.selectedFeatureCount()

            if feats_count == 0:
                msg = QMessageBox()
                msg.setWindowTitle('Selection')
                msg.setText('Choose the plan you wish to delete and click OK to proceed.')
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
                msg.setText(
                    str(feats_count) + ' feature(s) are selected. Do you want to delete the current selection '
                                       'or choose a selection?')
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
                    msg.setText('Choose the plan you wish to delete and click OK to proceed.')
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
                                QgsMessageLog.logMessage('Plan deletion starting...', 'sGIS', level=Qgis.Info)
                                self.iface.actionSelect().trigger()
                    elif msg.clickedButton() is cancel:
                        try:
                            self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                        except Exception as e:
                            pass

                elif msg.clickedButton() is cancel:
                    QgsMessageLog.logMessage('DEBUG: Plan deletion cancelled.', 'sGIS', level=Qgis.Info)
                    try:
                        self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                    except Exception as e:
                        pass
        elif msg.clickedButton() is supp:
            # do supp stuff
            self.vl = QgsProject.instance().mapLayersByName('supplementals')[0]
            self.iface.setActiveLayer(self.vl)

            vLayer = self.iface.activeLayer()
            feats_count = vLayer.selectedFeatureCount()

            if feats_count == 0:
                msg = QMessageBox()
                msg.setWindowTitle('Selection')
                msg.setText('Choose the supplemental you wish to delete and click OK to proceed.')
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
                msg.setText(
                    str(feats_count) + ' feature(s) are selected. Do you want to delete the current selection '
                                       'or choose a selection?')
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
                    msg.setText('Choose the supplemental you wish to delete and click OK to proceed.')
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
                                QgsMessageLog.logMessage('Supplemental deletion starting...', 'sGIS', level=Qgis.Info)
                                self.iface.actionSelect().trigger()
                    elif msg.clickedButton() is cancel:
                        try:
                            self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                        except Exception as e:
                            pass

                elif msg.clickedButton() is cancel:
                    QgsMessageLog.logMessage('DEBUG: Supplemental deletion cancelled.', 'sGIS', level=Qgis.Info)
                    try:
                        self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                    except Exception as e:
                        pass
        elif msg.clickedButton() is cancel:
            QgsMessageLog.logMessage('DEBUG: Supplemental deletion cancelled.', 'sGIS', level=Qgis.Info)
            return

    def select_changed(self):
        try:
            self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
        except Exception as e:
            pass

        try:
            layerActive = self.iface.activeLayer()
            parcel = self.iface.activeLayer().selectedFeatures()[0]

            if layerActive.name() == 'jobs':
                jobNo = parcel["job_no"]
                msg = QMessageBox()
                msg.setWindowTitle('DELETE Job')
                msg.setText('JobNo: ' + jobNo + ' has been selected. Continue?\n\nNOTE: This action CANNOT be undone!')
                delete = msg.addButton('Delete Job', QMessageBox.AcceptRole)
                cancel = msg.addButton('Cancel', QMessageBox.RejectRole)
                msg.setDefaultButton(delete)
                QGuiApplication.setOverrideCursor(Qt.ArrowCursor)
                msg.exec_()
                msg.deleteLater()
                QGuiApplication.restoreOverrideCursor()

                if msg.clickedButton() is delete:
                    QgsMessageLog.logMessage('Deleting job...', 'sGIS', level=Qgis.Info)
                    self.iface.actionToggleEditing().trigger()
                    lyr = QgsProject.instance().mapLayersByName('jobs')[0]
                    self.iface.setActiveLayer(lyr)
                    lyr.deleteFeature(parcel.id())
                    self.iface.activeLayer().commitChanges()
                    self.iface.actionIdentify().trigger()
                    resetLegend()

                elif msg.clickedButton() is cancel:
                    QgsMessageLog.logMessage('DEBUG: Job deletion cancelled.', 'sGIS', level=Qgis.Info)
                    return
                else:
                        QgsMessageLog.logMessage('DEBUG: Job deletion cancelled.', 'sGIS', level=Qgis.Info)
            elif layerActive.name() == 'plans':
                planNo = parcel["plan_no"]
                msg = QMessageBox()
                msg.setWindowTitle('DELETE Plan')
                msg.setText('PlanNo: ' + planNo + ' has been selected. Continue?\n\nNOTE: This action CANNOT be undone!')
                delete = msg.addButton('Delete Plan', QMessageBox.AcceptRole)
                cancel = msg.addButton('Cancel', QMessageBox.RejectRole)
                msg.setDefaultButton(delete)
                QGuiApplication.setOverrideCursor(Qt.ArrowCursor)
                msg.exec_()
                msg.deleteLater()
                QGuiApplication.restoreOverrideCursor()

                if msg.clickedButton() is delete:
                    QgsMessageLog.logMessage('Deleting plan...', 'sGIS', level=Qgis.Info)
                    self.iface.actionToggleEditing().trigger()
                    lyr = QgsProject.instance().mapLayersByName('plans')[0]
                    self.iface.setActiveLayer(lyr)
                    lyr.deleteFeature(parcel.id())
                    self.iface.activeLayer().commitChanges()
                    self.iface.actionIdentify().trigger()
                    resetLegend()

                elif msg.clickedButton() is cancel:
                    QgsMessageLog.logMessage('DEBUG: Plan deletion cancelled.', 'sGIS', level=Qgis.Info)
                    return
                else:
                    QgsMessageLog.logMessage('DEBUG: Plan deletion cancelled.', 'sGIS', level=Qgis.Info)

            elif layerActive.name() == 'supplementals':
                suppNo = parcel["supp_no"]
                msg = QMessageBox()
                msg.setWindowTitle('DELETE Supplemental')
                msg.setText('SuppNo: ' + suppNo + ' has been selected. Continue?\n\nNOTE: This action CANNOT be undone!')
                delete = msg.addButton('Delete Supplemental', QMessageBox.AcceptRole)
                cancel = msg.addButton('Cancel', QMessageBox.RejectRole)
                msg.setDefaultButton(delete)
                QGuiApplication.setOverrideCursor(Qt.ArrowCursor)
                msg.exec_()
                msg.deleteLater()
                QGuiApplication.restoreOverrideCursor()

                if msg.clickedButton() is delete:
                    QgsMessageLog.logMessage('Deleting supplemental...', 'sGIS', level=Qgis.Info)
                    self.iface.actionToggleEditing().trigger()
                    lyr = QgsProject.instance().mapLayersByName('supplementals')[0]
                    self.iface.setActiveLayer(lyr)
                    lyr.deleteFeature(parcel.id())
                    self.iface.activeLayer().commitChanges()
                    self.iface.actionIdentify().trigger()
                    resetLegend()

                elif msg.clickedButton() is cancel:
                    QgsMessageLog.logMessage('DEBUG: Supp deletion cancelled.', 'sGIS', level=Qgis.Info)
                    return
                else:
                    QgsMessageLog.logMessage('DEBUG: Supp deletion cancelled.', 'sGIS', level=Qgis.Info)
        except Exception as e:
            QgsMessageLog.logMessage('EXCEPTION: ' + str(e), 'sGIS', level=Qgis.Info)
            resetLegend()


class sgis_pgTEST(object):

    def __init__(self, iface):
        self.iface = iface

    def run(self):

        cLayer = QgsProject.instance().mapLayersByName('jobs')[0]
        self.iface.setActiveLayer(cLayer)
        # self.get_credentials(cLayer)
        conns = self.getConnections()
        QgsMessageLog.logMessage('conns: ' + str(conns), 'sGIS', level=Qgis.Info)
        self.getSQL()

        resetLegend()

    def get_credentials(self, lyr):
        connInfo = QgsDataSourceUri(lyr.dataProvider().dataSourceUri()).connectionInfo()
        (success, user, passwd) = QgsCredentials.instance().get(connInfo, None, None)
        # Put the credentials back (for yourself and the provider), as QGIS removes it when you "get" it
        if success:
            QgsCredentials.instance().put(connInfo, user, passwd)
            QgsMessageLog.logMessage('user: ' + str(user) + ' | pass: ' + str(passwd), 'sGIS', level=Qgis.Info)

    def getSQL(self):
        base64_pw = dbPass
        base64_bytes = base64_pw.encode('ascii')
        pw_bytes = base64.b64decode(base64_bytes)
        pw = pw_bytes.decode('ascii')
        # QgsMessageLog.logMessage('user: postgres | pass: ' + str(pw), 'sGIS', level=Qgis.Info)

    def getConnections(self):
        s = QSettings()
        s.beginGroup("PostgreSQL/connections")
        currentConnections = s.childGroups()
        s.endGroup()
        return currentConnections

    def setConnection(self,conn):
        s = QSettings()
        s.beginGroup("PostgreSQL/connections/"+conn)
        currentKeys = s.childKeys()
        # print "keys: ", currentKeys
        QgsMessageLog.logMessage('keys: ' + str(currentKeys), 'sGIS', level=Qgis.Info)
        PSQLDatabase=s.value("database", "" )
        PSQLHost=s.value("host", "" )
        PSQLUsername=s.value("username", "" )
        PSQLPassword=s.value("password", "" )
        PSQLPort=s.value("port", "" )
        PSQLService=s.value("service", "" )
        s.endGroup()
        self.db = QSqlDatabase.addDatabase("QPSQL")
        self.db.setHostName(PSQLHost)
        self.db.setDatabaseName(PSQLDatabase)
        self.db.setUserName(PSQLUsername)
        self.db.setPassword(PSQLPassword)
        ok = self.db.open()
        if not ok:
            error = "Database Error: %s" % self.db.lastError().text()
        else:
            error=""


class sgis_bufferOwners(object):

    def __init__(self, iface, buff):

        self.iface = iface
        self.buffer = buff
        QgsMessageLog.logMessage(f'bufferDistance: {self.buffer}', 'sGIS', level=Qgis.Info)

    def initGui(self, buff):

        self.run(self.buffer)

    def run(self, buff):

        """Main entry for buffer-based owner selection."""
        QgsMessageLog.logMessage('Starting ABUTTER OWNER by specified BUFFER...', 'sGIS', level=Qgis.Info)
        self.iface.mapCanvas().selectionChanged.connect(self.select_changed)
        jobs_layer = self.get_layer_by_name('jobs')
        if not jobs_layer:
            QgsMessageLog.logMessage('Jobs layer not found.', 'sGIS', level=Qgis.Warning)
            return
        self.iface.setActiveLayer(jobs_layer)

        reply = QMessageBox.question(
            self.iface.mainWindow(),
            'Select Feature',
            'Click OK and choose the job feature to buffer. Owner Information will be collected for all lots within the buffer.',
            QMessageBox.Ok, QMessageBox.Cancel
        )
        if reply == QMessageBox.Ok:
            self.iface.actionSelect().trigger()
            self.bufferDistance = buff
        else:
            try:
                self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
            except Exception:
                pass
            self.iface.actionSelect().trigger()
            QgsMessageLog.logMessage('DEBUG: Owner Buffer Identification Canceled.', 'sGIS', level=Qgis.Info)
            return

    def select_changed(self):
        """Triggered when a feature is selected for buffering."""
        try:
            self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
            jobs_layer = self.get_layer_by_name('jobs')
            if not jobs_layer or not jobs_layer.selectedFeatures():
                QgsMessageLog.logMessage('No job feature selected.', 'sGIS', level=Qgis.Warning)
                return
            job_feat = jobs_layer.selectedFeatures()[0]
            jobNo = job_feat['job_no']
            jobFolders(jobNo)

            buffer_distance_ft = float(self.buffer) / 3.408  # Convert to feet
            QgsMessageLog.logMessage(f'Buffer distance (ft): {buffer_distance_ft}', 'sGIS', level=Qgis.Info)

            # Buffer the selected job feature
            buffer_layer = self.create_buffer_layer(jobs_layer, buffer_distance_ft)
            if not buffer_layer:
                return

            # Style buffer layer
            self.load_qml(buffer_layer, 'buffer.qml')

            # Create centroid of job buffer
            job_centroid_layer = self.create_centroid_layer(buffer_layer, 'tmp_jobCentroid', 'centroidsRedStar.qml')
            if not job_centroid_layer:
                return

            # Intersect buffer with parcels
            parcels_layer = self.get_layer_by_name('Parcels')
            if not parcels_layer:
                QgsMessageLog.logMessage('Parcels layer not found.', 'sGIS', level=Qgis.Warning)
                return
            intersect_layer = self.create_intersection_layer(buffer_layer, parcels_layer)
            if not intersect_layer:
                return
            self.load_qml(intersect_layer, 'bufferIntersect.qml')

            # Centroids of intersected parcels
            intersect_centroid_layer = self.create_centroid_layer(intersect_layer, 'tmp_centroids', 'centroidsWhite.qml')
            if not intersect_centroid_layer:
                return

            # Distance matrix between job centroid and intersected centroids
            distance_layer = self.create_distance_matrix(job_centroid_layer, intersect_centroid_layer)
            if not distance_layer:
                return

            # Join attributes by location (distance)
            final_layer = self.join_attributes_by_location(intersect_layer, distance_layer)
            if not final_layer:
                return
            self.load_qml(final_layer, 'bufferIntersect.qml')

            # Clean up fields and sort
            self.clean_and_sort_final_layer(final_layer)

            # Export to Excel
            self.export_to_excel(final_layer, jobNo, self.bufferDistance)

            # Remove temporary layers
            self.cleanup_layers([
                buffer_layer, job_centroid_layer, intersect_layer,
                intersect_centroid_layer, distance_layer, final_layer
            ])

            # Restore jobs layer as active
            jobs_layer = self.get_layer_by_name('jobs')
            if jobs_layer:
                self.iface.setActiveLayer(jobs_layer)

            QgsMessageLog.logMessage('DONE!', 'sGIS', level=Qgis.Info)
        except Exception as e:
            QgsMessageLog.logMessage(f'Exception in select_changed: {e}', 'sGIS', level=Qgis.Critical)

    def get_layer_by_name(self, name):
        layers = QgsProject.instance().mapLayersByName(name)
        return layers[0] if layers else None

    def create_buffer_layer(self, layer, distance):
        """Create a buffer around the selected feature."""
        fb = QgsProcessingFeedback()
        try:
            result = processing.run("native:buffer", {
                'SELECTED_FEATURES_ONLY': True,
                'FEATURE_LIMIT': -1,
                'INPUT': QgsProcessingFeatureSourceDefinition(layer.id(), selectedFeaturesOnly=True),
                'DISSOLVE': False,
                'DISTANCE': distance,
                'END_CAP_STYLE': 0,
                'JOIN_STYLE': 0,
                'MITER_LIMIT': 2,
                'SEGMENTS': 5,
                'OUTPUT': 'memory:tmp_buffered',
                'SEPARATE_DISJOINT': False
            }, feedback=fb)
            buffer_layer = result['OUTPUT']
            QgsProject.instance().addMapLayer(buffer_layer)
            return buffer_layer
        except Exception as e:
            QgsMessageLog.logMessage(f'Buffer creation failed: {e}', 'sGIS', level=Qgis.Critical)
            return None

    def create_centroid_layer(self, input_layer, name, qml_file):
        """Create centroid layer and style it."""
        fb = QgsProcessingFeedback()
        try:
            result = processing.run("native:centroids", {
                'INPUT': input_layer,
                'ALL_PARTS': False,
                'OUTPUT': f'memory:{name}'
            }, feedback=fb)
            centroid_layer = result['OUTPUT']
            QgsProject.instance().addMapLayer(centroid_layer)
            self.load_qml(centroid_layer, qml_file)
            return centroid_layer
        except Exception as e:
            QgsMessageLog.logMessage(f'Centroid creation failed: {e}', 'sGIS', level=Qgis.Critical)
            return None

    def create_intersection_layer(self, buffer_layer, parcels_layer):
        """Intersect buffer with parcels."""
        fb = QgsProcessingFeedback()
        try:
            result = processing.run("qgis:intersection", {
                'INPUT': buffer_layer,
                'INPUT_FIELDS': ['job_no', 'map_bk_lot'],
                'OUTPUT': 'memory:intersection',
                'OVERLAY': parcels_layer
            }, feedback=fb)
            intersect_layer = result['OUTPUT']
            QgsProject.instance().addMapLayer(intersect_layer)
            return intersect_layer
        except Exception as e:
            QgsMessageLog.logMessage(f'Intersection failed: {e}', 'sGIS', level=Qgis.Critical)
            return None

    def create_distance_matrix(self, input_layer, target_layer):
        """Create a distance matrix between two layers."""
        fb = QgsProcessingFeedback()
        try:
            result = processing.run("qgis:distancematrix", {
                'INPUT': input_layer,
                'INPUT_FIELD': QgsProperty.fromValue("objectid"),
                'TARGET': target_layer,
                'TARGET_FIELD': QgsProperty.fromValue("gid"),
                'MATRIX_TYPE': QgsProperty.fromValue(0),
                'NEAREST_POINTS': QgsProperty.fromValue(0),
                'OUTPUT': 'memory:tmp_distance'
            }, feedback=fb)
            distance_layer = result['OUTPUT']
            QgsProject.instance().addMapLayer(distance_layer)
            return distance_layer
        except Exception as e:
            QgsMessageLog.logMessage(f'Distance matrix failed: {e}', 'sGIS', level=Qgis.Critical)
            return None

    def join_attributes_by_location(self, input_layer, join_layer):
        """Join attributes by location (distance)."""
        fb = QgsProcessingFeedback()
        try:
            result = processing.run('native:joinattributesbylocation', {
                'DISCARD_NONMATCHING': True,
                'INPUT': input_layer,
                'JOIN': join_layer,
                'JOIN_FIELDS': ['Distance'],
                'METHOD': 1,
                'PREFIX': '',
                'OUTPUT': 'memory:FINAL_w_distance'
            }, feedback=fb)
            final_layer = result['OUTPUT']
            QgsProject.instance().addMapLayer(final_layer)
            return final_layer
        except Exception as e:
            QgsMessageLog.logMessage(f'Join attributes failed: {e}', 'sGIS', level=Qgis.Critical)
            return None

    def clean_and_sort_final_layer(self, layer):
        """Remove unwanted fields and sort by distance."""
        fieldnames_to_delete = [
            'map_bk_lot', 'gid', 'geocode', 'state_id', 'parent', 'type', 'fmupdorg', 'fmsrcorg',
            'fmupdat', 'globalid', 'created_by', 'created', 'last_edited_by', 'last_edited', 'cntycode',
            'lot_size', 'land_value', 'bldg_value', 'layer'
        ]
        with edit(layer):
            fields_to_delete = [
                layer.fields().indexFromName(f) for f in fieldnames_to_delete
                if layer.fields().indexFromName(f) != -1
            ]
            layer.dataProvider().deleteAttributes(fields_to_delete)
            # Rename map_bk_lot_2 to map_bk_lot if present
            idx = layer.fields().indexFromName('map_bk_lot_2')
            if idx != -1:
                layer.renameAttribute(idx, 'map_bk_lot')
        config = layer.attributeTableConfig()
        config.setSortExpression("Distance")
        config.setSortOrder(0)  # 0: ascending
        layer.setAttributeTableConfig(config)
        layer.updateFields()

    def export_to_excel(self, layer, jobNo, bufferDistance):
        """Export the final layer to Excel."""
        year = datetime.datetime.today().strftime('%Y')
        jobYear = '20' + jobNo[:2]
        if jobYear != year:
            year = jobYear
        path = os.path.join(jobsPath, year, jobNo)
        jipath = os.path.join(path, "Job_Info")
        filePath = os.path.join(jipath, f'{jobNo}_OwnershipWithinBuffer_{bufferDistance}ft.xlsx')
        QgsMessageLog.logMessage(f'output: {filePath}', 'sGIS', level=Qgis.Info)
        QgsVectorFileWriter.writeAsVectorFormat(layer, filePath, "utf-8", layer.crs(), 'xlsx')

    def cleanup_layers(self, layers):
        """Remove temporary layers from the project."""
        for lyr in layers:
            if lyr:
                QgsProject.instance().removeMapLayer(lyr.id())

    def load_qml(self, layer, qml_filename):
        """Load a QML style file for a layer."""
        qml_path = os.path.join(os.path.dirname(os.path.realpath(__file__)), 'qml', qml_filename)
        if os.path.exists(qml_path):
            layer.loadNamedStyle(qml_path)

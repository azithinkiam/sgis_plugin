#ABUTTERS
import processing
import time
from qgis.core import (
    QgsVectorLayer, QgsProject, QgsField, QgsProcessingFeedback, QgsProcessingContext,
    QgsMessageLog, Qgis, QgsFeatureRequest, QgsExpression
)
from PyQt5.QtCore import QVariant
from .sgis_utils import resetLegend

class sgis_abutters(object):
    newJob = 0
    selComp = 0
    multiFeat = 0
    count = 0

    def __init__(self, iface):
        self.iface = iface

    def run(self):
        self.set_abutters()

    def abutters_exist_for_job(self, job_no):
        abutters_layer = QgsProject.instance().mapLayersByName('abutters')[0]
        expr = QgsExpression(f'"referrerj" = \'{job_no}\'')
        request = QgsFeatureRequest(expr)
        abutters = [f for f in abutters_layer.getFeatures(request)]
        return len(abutters) > 0

    def set_abutters(self):
        # Get selected job feature
        jobs_layer = QgsProject.instance().mapLayersByName('jobs')[0]
        selected = jobs_layer.selectedFeatures()
        if not selected:
            QgsMessageLog.logMessage('No job feature selected.', 'sGIS', level=Qgis.Critical)
            return
        job_feat = selected[0]
        job_no = job_feat['job_no']

        # Check if abutters already exist for this job
        if self.abutters_exist_for_job(job_no):
            QgsMessageLog.logMessage(f"Abutters already exist for job {job_no}. Skipping creation.", 'sGIS', level=Qgis.Warning)
            return

        # Existing logic to create abutters
        self.iface.actionCopyFeatures().trigger()
        self.newJob = 0
        self.fields = self.iface.activeLayer().fields()

        self.tmpLayer = QgsVectorLayer('MultiPolygon?crs=EPSG:102683', 'tmp_buffer', 'memory')
        QgsProject.instance().addMapLayers([self.tmpLayer])
        self.iface.actionIdentify().trigger()
        self.vl = QgsProject.instance().mapLayersByName('tmp_buffer')[0]
        self.iface.setActiveLayer(self.vl)

        self.iface.actionToggleEditing().trigger()
        self.layerData = self.tmpLayer.dataProvider()
        self.layerData.addAttributes(self.fields)
        self.iface.activeLayer().commitChanges()

        self.iface.actionToggleEditing().trigger()
        self.iface.actionPasteFeatures().trigger()
        self.iface.activeLayer().commitChanges()

        lyr = self.iface.activeLayer()
        feat = self.iface.activeLayer().selectedFeatures()[0]

        buff = feat.geometry().buffer(35, 5)
        lyr.dataProvider().changeGeometryValues({feat.id(): buff})

        self.layerData = lyr.dataProvider()
        self.iface.actionToggleEditing().trigger()
        self.layerData.addAttributes([QgsField("referrer", QVariant.String)])
        self.layerData.addAttributes([QgsField("referrerj", QVariant.String)])
        self.layerData.addAttributes([QgsField("mailingaddress", QVariant.String)])
        self.layerData.addAttributes([QgsField("bookpage", QVariant.String)])
        self.iface.activeLayer().commitChanges()

        self.vl = QgsProject.instance().mapLayersByName('tmp_buffer')[0]
        self.iface.setActiveLayer(self.vl)

        lyr = self.iface.activeLayer()
        self.iface.actionToggleEditing().trigger()
        idx = self.layerData.fieldNameIndex('referrer')
        idx2 = self.layerData.fieldNameIndex('referrerj')
        idx3 = self.layerData.fieldNameIndex('objectid')

        feat = self.iface.activeLayer().selectedFeatures()[0]
        lyr.changeAttributeValue(feat.id(), idx, feat['sid'])
        lyr.changeAttributeValue(feat.id(), idx2, feat['job_no'])
        lyr.changeAttributeValue(feat.id(), idx3, feat['sid'])
        lyr.updateFields()
        start = time.time()
        QgsMessageLog.logMessage('START COMMIT...', 'sGIS', level=Qgis.Info)
        self.iface.activeLayer().commitChanges()
        QgsMessageLog.logMessage(f"Commit 0 took {time.time() - start:.2f} seconds", 'sGIS', level=Qgis.Info)

        referrer = feat['referrer']
        referrerJ = feat['job_no']

        self.iface.actionToggleEditing().trigger()
        field_ids = []
        fieldnames = {'objectid', 'map_bk_lot', 'town', 'county', 'prop_loc', 'referrer', 'referrerj', 'owner1',
                      'addressee', 'own_street1', 'own_street2', 'own_city', 'own_state', 'own_zip', 'locusaddress',
                      'mailingaddress', 'rawdeeds', 'formattedaddress', 'geocode', 'state_id'}

        for field in lyr.fields():
            if field.name() not in fieldnames:
                idx = self.layerData.fieldNameIndex(field.name())
                field_ids.append(idx)

        self.tmpLayer.updateFields()
        self.iface.activeLayer().commitChanges()

        layer1 = QgsProject.instance().mapLayersByName('Parcels')[0]
        layer2 = QgsProject.instance().mapLayersByName('tmp_buffer')[0]
        layer3 = QgsProject.instance().mapLayersByName('abutters')[0]

        self.fb = QgsProcessingFeedback()
        self.context = QgsProcessingContext
        
        start = time.time()
        QgsMessageLog.logMessage('START SBL...', 'sGIS', level=Qgis.Info)
        processing.run("native:selectbylocation", {
            'INPUT': layer1,
            'PREDICATE': [0],
            'INTERSECT': layer2, 'METHOD': 0}, feedback=self.fb)
        QgsMessageLog.logMessage('END SBL...', 'sGIS', level=Qgis.Info)
        QgsMessageLog.logMessage(f"SBL for {job_no} took {time.time() - start:.2f} seconds", 'sGIS', level=Qgis.Info)        
        self.iface.setActiveLayer(layer1)
        self.iface.actionCopyFeatures().trigger()
        self.iface.setActiveLayer(layer3)
        self.iface.actionToggleEditing().trigger()
        self.iface.actionPasteFeatures().trigger()
        start = time.time()
        self.iface.activeLayer().commitChanges()  # <-- Commit after pasting to abutters
        QgsMessageLog.logMessage(f"Commit #1 took {time.time() - start:.2f} seconds", 'sGIS', level=Qgis.Info)        
        cLayer = self.iface.activeLayer()
        self.iface.actionToggleEditing().trigger()
        for f in cLayer.selectedFeatures():
            self.layerData = self.iface.activeLayer().dataProvider()
            idx = self.layerData.fieldNameIndex('referrer')
            idx2 = self.layerData.fieldNameIndex('referrerj')

            if str(f['referrer']) == 'NULL':
                self.iface.activeLayer().changeAttributeValue(f.id(), idx, str(referrer), True)
            if str(f['referrerj']) == 'NULL':
                self.iface.activeLayer().changeAttributeValue(f.id(), idx2, str(referrerJ), True)
            if str(f['objectid']) == referrer:
                QgsMessageLog.logMessage('is this happening?...', 'sGIS', level=Qgis.Critical)
        
        start = time.time()
        self.iface.activeLayer().commitChanges()  # <-- Commit after attribute updates
        QgsMessageLog.logMessage(f"Commit #2 took {time.time() - start:.2f} seconds", 'sGIS', level=Qgis.Info)        

        # Remove tmp_buffer layer when done
        tmp_buffer_layers = QgsProject.instance().mapLayersByName('tmp_buffer')
        for tmp_layer in tmp_buffer_layers:
            QgsProject.instance().removeMapLayer(tmp_layer.id())

        self.vl = QgsProject.instance().mapLayersByName('Parcels')[0]
        self.iface.setActiveLayer(self.vl)
        self.iface.activeLayer().removeSelection()

        self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
        self.iface.setActiveLayer(self.vl)
        canvas = self.iface.mapCanvas()
        canvas.zoomToSelected(self.vl)

        ex = canvas.extent()
        ex.scale(2.0)
        canvas.setExtent(ex)
        canvas.refresh()
        self.iface.messageBar().clearWidgets()
        resetLegend()

        return

from qgis.PyQt.QtWidgets import QMessageBox
from ..core.sgis_abutters import sgis_abutters
from qgis.core import (
    QgsProject, QgsGeometry, QgsMessageLog, Qgis, QgsFeature, QgsFeatureRequest
)

class sgis_dev(object):
    def __init__(self, iface):
        self.iface = iface

    def run(self):
        QMessageBox.information(
            self.iface.mainWindow(),
            "sGIS | (DEV)", # Title
            "HOWZIT, BRUDDAH?" # Message
        )
        finder = AbutterFinder(self.iface)
        finder.run()

class AbutterFinder:
    def __init__(self, iface):
        self.iface = iface

    def get_selected_job(self):
        jobs_layer = QgsProject.instance().mapLayersByName('jobs')[0]
        selected = jobs_layer.selectedFeatures()
        if not selected:
            return None
        return selected[0]

    def find_abutter_parcels(self, buffer_distance=35):
        job_feat = self.get_selected_job()
        if not job_feat:
            QgsMessageLog.logMessage("No job feature selected.", 'sGIS', level=Qgis.Warning)
            return [], None, None, None

        parcels_layer = QgsProject.instance().mapLayersByName('parcels')[0]
        job_geom = job_feat.geometry()
        job_mbl = job_feat['map_bk_lot']
        job_number = job_feat['job_number']
        job_id = job_feat['job_id']
        buffer_geom = job_geom.buffer(buffer_distance, 5)

        abutter_parcels = []
        for parcel in parcels_layer.getFeatures():
            parcel_geom = parcel.geometry()
            parcel_mbl = parcel['map_bk_lot']
            # Exclude the job's own parcel
            if parcel_mbl == job_mbl:
                continue
            if buffer_geom.intersects(parcel_geom):
                abutter_parcels.append(parcel)

        QgsMessageLog.logMessage(
            f"Found {len(abutter_parcels)} abutter parcels within {buffer_distance} feet of job parcel {job_mbl}.",
            'sGIS', level=Qgis.Info
        )
        for abutter in abutter_parcels:
            QgsMessageLog.logMessage(
                f"Abutter map_bk_lot: {abutter['map_bk_lot']}",
                'sGIS', level=Qgis.Info
            )
        return abutter_parcels, job_number, job_mbl, job_id

    def copy_to_abutters(self, abutter_parcels, job_number, job_id):
        abutters_layer = QgsProject.instance().mapLayersByName('abutters')[0]
        abutters_layer.startEditing()
        referrerj_idx = abutters_layer.fields().indexFromName('referrerj')
        referrer_idx = abutters_layer.fields().indexFromName('referrer')

        abutters_fields = abutters_layer.fields()
        for parcel in abutter_parcels:
            new_feat = QgsFeature(abutters_fields)
            # Copy attributes by matching field names
            for field in abutters_fields:
                fname = field.name()
                if fname in parcel.fields().names():
                    new_feat.setAttribute(fname, parcel[fname])
            # Set referrerj to job_number and referrer to job_id
            new_feat.setAttribute(referrerj_idx, job_number)
            new_feat.setAttribute(referrer_idx, job_id)
            # Set geometry
            new_feat.setGeometry(parcel.geometry())
            abutters_layer.addFeature(new_feat)

        abutters_layer.commitChanges()
        QgsMessageLog.logMessage(
            f"Copied {len(abutter_parcels)} features to abutters layer and set referrerj = {job_number}, referrer = {job_id}.",
            'sGIS', level=Qgis.Info
        )

    def run(self):
        import time
        start = time.time()
        abutter_parcels, job_number, job_mbl, job_id = self.find_abutter_parcels(35)
        if abutter_parcels and job_number and job_id is not None:
            self.copy_to_abutters(abutter_parcels, job_number, job_id)
        end = time.time()
        QgsMessageLog.logMessage(
            f"Abutter parcel search and copy completed in {end - start:.2f} seconds.",'sGIS', level=Qgis.Info
        )


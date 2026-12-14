"""Manage the bundled BRS LiDAR dialog and its background task."""

from qgis.core import Qgis, QgsMessageLog, QgsProject, QgsVariantUtils, QgsVectorLayer
from qgis.PyQt.QtWidgets import QMessageBox


class LidarLauncher:
    def __init__(self, iface):
        self.iface = iface
        self.dialog = None

    def open(self):
        job_number = None
        layers = QgsProject.instance().mapLayersByName('jobs')
        if len(layers) == 1 and isinstance(layers[0], QgsVectorLayer) and layers[0].isValid():
            jobs = layers[0].selectedFeatures()
            if len(jobs) == 1 and layers[0].fields().lookupField('job_number') >= 0:
                value = jobs[0]['job_number']
                if not QgsVariantUtils.isNull(value) and str(value).strip():
                    job_number = str(value).strip()

        if self.dialog is None:
            from .lidar.dialog import BrsLidarDialog

            self.dialog = BrsLidarDialog(self.iface, parent=self.iface.mainWindow())
        if job_number and self.dialog.task is not None and self.dialog.ed_job_no.text() != job_number:
            message = 'The LiDAR pipeline is running for another job. Wait for it to finish before changing jobs.'
            QgsMessageLog.logMessage(message, 'sGIS', level=Qgis.Warning)
            QMessageBox.warning(self.iface.mainWindow(), 'BRS LiDAR Pipeline', message)
            return
        if job_number and self.dialog.task is None:
            self.dialog.ed_job_no.setText(job_number)
        self.dialog.show()
        self.dialog.raise_()
        self.dialog.activateWindow()

    def unload(self):
        if self.dialog is None:
            return
        dialog = self.dialog
        self.dialog = None
        if dialog.task is not None:
            task = dialog.task
            task.taskCompleted.connect(dialog.deleteLater)
            task.taskTerminated.connect(dialog.deleteLater)
            dialog.hide()
            task.cancel()
        else:
            dialog.close()
            dialog.deleteLater()

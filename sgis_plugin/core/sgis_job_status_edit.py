"""Manage status edits owned by the Edit Job workflow."""

from qgis.core import Qgis, QgsProject, QgsVectorLayer


class JobStatusEditSession:
    def __init__(self):
        project = QgsProject.instance()
        layers = project.mapLayersByName('job_status')
        if len(layers) != 1 or not isinstance(layers[0], QgsVectorLayer) or not layers[0].isValid():
            raise RuntimeError('Exactly one valid job_status layer is required to edit a job.')
        self.layer = layers[0]
        mode = project.transactionMode()
        if mode not in (Qgis.TransactionMode.Disabled, Qgis.TransactionMode.AutomaticGroups):
            raise RuntimeError('Edit Job does not support buffered transaction groups. Save or discard edits and use automatic groups or disabled transaction mode.')
        if mode == Qgis.TransactionMode.AutomaticGroups:
            editing = [layer.name() for layer in project.mapLayers().values()
                       if isinstance(layer, QgsVectorLayer) and layer.providerType() == 'postgres'
                       and layer.isEditable() and layer.isModified()]
            if editing:
                raise RuntimeError('Save or discard existing PostgreSQL edits before using Edit Job with automatic transaction groups: {}.'.format(', '.join(editing)))
        elif self.layer.isEditable():
            raise RuntimeError('Save or discard existing job_status edits before using Edit Job.')

    def finish(self, accepted):
        if not self.layer.isEditable():
            return
        if accepted:
            if not self.layer.commitChanges(True):
                raise RuntimeError('The job was saved, but job_status could not be saved: {}. '
                                   'Review the job_status edit session before retrying; contacts edits have not been saved by Edit Job.'.format(
                                       '; '.join(self.layer.commitErrors())))
        elif not self.layer.rollBack():
            raise RuntimeError('Could not discard the job_status edits. Review the job_status edit session.')

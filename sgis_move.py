"""Geometry-only relocation through the existing QGIS layer connection."""

from qgis.core import (
    Qgis, QgsCoordinateTransform, QgsCsException, QgsGeometry, QgsMessageLog, QgsProject,
    QgsVectorLayer, QgsWkbTypes,
)
from qgis.PyQt.QtWidgets import QMessageBox


def move_selected_geometry(iface, layer, source_id, destination):
    try:
        project = QgsProject.instance()
        if (not isinstance(layer, QgsVectorLayer) or not layer.isValid()
                or project.mapLayer(layer.id()) is not layer):
            raise RuntimeError('The source layer is no longer available.')
        if layer.isEditable():
            raise RuntimeError('Save or discard source-layer edits before moving a feature.')
        if not isinstance(destination, QgsVectorLayer) or not destination.isValid():
            raise RuntimeError('Select destination features on a valid vector layer.')
        parcels = project.mapLayersByName('parcels')
        if len(parcels) != 1 or destination.id() != parcels[0].id() or destination.id() == layer.id():
            raise RuntimeError('Select destination features on the parcels layer; only the job or supplemental can be updated.')
        features = destination.selectedFeatures()
        if not features:
            raise RuntimeError('Select at least one destination parcel.')
        source = layer.getFeature(source_id)
        if not source.isValid():
            raise RuntimeError('The source feature no longer exists.')
        if not layer.crs().isValid() or not destination.crs().isValid():
            raise RuntimeError('Source and destination layers must have valid coordinate systems.')
        transform = QgsCoordinateTransform(destination.crs(), layer.crs(), project)
        geometries = []
        for feature in features:
            geometry = QgsGeometry(feature.geometry())
            if geometry.isNull() or geometry.isEmpty():
                raise RuntimeError('A destination feature has no geometry.')
            if destination.crs() != layer.crs():
                if geometry.transform(transform) != Qgis.GeometryOperationResult.Success:
                    raise RuntimeError('Could not transform destination geometry.')
            if geometry.type() != QgsWkbTypes.geometryType(layer.wkbType()):
                raise RuntimeError('Destination geometry type must match the source layer.')
            geometries.append(geometry)
        geometry = QgsGeometry.unaryUnion(geometries)
        if geometry.isNull() or geometry.isEmpty() or not geometry.isGeosValid():
            raise RuntimeError('Destination features could not be combined into valid geometry.')
        if QgsWkbTypes.isMultiType(layer.wkbType()):
            if not geometry.convertToMultiType():
                raise RuntimeError('Could not create multipart destination geometry.')
        elif geometry.isMultipart():
            if len(geometry.asGeometryCollection()) != 1 or not geometry.convertToSingleType():
                raise RuntimeError('The source layer cannot store disconnected destination features.')
        if geometry.wkbType() != layer.wkbType():
            raise RuntimeError('Destination geometry dimensions do not match the source layer.')
        reply = QMessageBox.question(
            iface.mainWindow(), 'Move Feature',
            'Replace the source geometry with {} selected destination feature(s)?\n\n'
            'IDs, attributes and links are retained. Location fields, parcel links and abutters '
            'are not recalculated.'.format(len(features)),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel)
        if reply != QMessageBox.StandardButton.Yes:
            QgsMessageLog.logMessage('Geometry move cancelled.', 'sGIS', level=Qgis.Info)
            return
        if layer.isEditable() or not layer.startEditing():
            raise RuntimeError('Could not start source-layer editing; save or discard any existing edits.')
        layer.beginEditCommand('Move feature geometry')
        if not layer.changeGeometry(source_id, geometry, skipDefaultValue=True):
            layer.destroyEditCommand()
            if not layer.rollBack():
                raise RuntimeError('Geometry update failed and editing could not be rolled back. Review the layer edits.')
            raise RuntimeError('Could not update source geometry.')
        layer.endEditCommand()
        if not layer.commitChanges():
            raise RuntimeError('Could not save moved geometry: {}. Edits remain staged; review or discard them.'
                               .format('; '.join(layer.commitErrors())))
        iface.setActiveLayer(layer)
        layer.selectByIds([source_id])
        layer.triggerRepaint()
        QgsMessageLog.logMessage('Moved feature geometry in {}; feature ID and links retained.'.format(layer.name()),
                                 'sGIS', level=Qgis.Info)
        iface.messageBar().pushSuccess('Move Feature', 'Geometry moved. IDs, attributes and links retained.')
    except (RuntimeError, ValueError, QgsCsException) as error:
        QgsMessageLog.logMessage(str(error), 'sGIS', level=Qgis.Critical)
        QMessageBox.critical(iface.mainWindow(), 'Move Feature', str(error))

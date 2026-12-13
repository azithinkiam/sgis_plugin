"""Parcel-based relocation and dependent updates through QGIS connections."""

from qgis.core import (
    Qgis, QgsCoordinateTransform, QgsCsException, QgsDataSourceUri, QgsFeature, QgsGeometry, QgsMessageLog,
    QgsProject, QgsProviderConnectionException, QgsVariantUtils, QgsVectorLayer, QgsWkbTypes,
)
from qgis.PyQt.QtWidgets import QInputDialog, QMessageBox

from .sgis_abutters import (
    ensure_abutters_relation, generate_parcel_abutters, job_parcels_layer, parcel_gids,
    require_clean_postgres_edits, save_job_parcels, verified_job_parcel_features,
)
from .sgis_supplemental_links import save_supplemental_links, supplemental_link_connection, validate_supplemental_source


def _move_location_values(layer, moved, parcels, iface):
    from .sgis_jobs import job_boundary_names, job_centroid_lat_lon, job_measurements

    values = job_measurements(moved, layer)
    values['lat_lon'] = job_centroid_lat_lon(moved, layer)
    for target, field in (('town', 'TOWN'), ('county', 'COUNTY')):
        values[target] = job_boundary_names(
            moved, layer, 'Maine Towns and Townships (METWP24P)', field, target)
    values['state'] = 'ME'
    zip_field = 'zip' if layer.name() == 'jobs' else 'zipcode'
    values[zip_field] = job_boundary_names(
        moved, layer, 'Maine NG911 Addresses', 'ZIPCODE', zip_field,
        allow_no_match=True, allow_empty_values=True)
    addresses = set()
    for parcel in parcels:
        if parcel.fields().lookupField('locus_address') >= 0:
            address = parcel['locus_address']
            if not QgsVariantUtils.isNull(address) and str(address).strip():
                addresses.add(str(address).strip())
    if addresses:
        values['locus_addr'] = ', '.join(sorted(addresses, key=lambda address: (address.casefold(), address)))
    else:
        index = layer.fields().lookupField('locus_addr')
        if index < 0:
            raise RuntimeError('The {} layer is missing locus_addr.'.format(layer.name()))
        max_length = layer.fields().at(index).length()
        while True:
            address, accepted = QInputDialog.getText(
                iface.mainWindow(), 'Move Feature',
                'No destination parcel has a locus address. Enter a locus address:')
            if not accepted:
                return None
            address = address.strip()
            if not address:
                QMessageBox.warning(iface.mainWindow(), 'Move Feature',
                                    'Enter a nonempty locus address, or cancel the move.')
            elif max_length > 0 and len(address) > max_length:
                QMessageBox.warning(iface.mainWindow(), 'Move Feature',
                                    'The address exceeds the locus_addr field length.')
            else:
                values['locus_addr'] = address
                break
    labels = []
    for parcel in sorted(parcels, key=lambda feature: feature.id()):
        if parcel.fields().lookupField('map_bk_lot') < 0 or QgsVariantUtils.isNull(parcel['map_bk_lot']):
            raise RuntimeError('A destination parcel has no Map/Block/Lot value.')
        label = str(parcel['map_bk_lot']).strip()
        if not label:
            raise RuntimeError('A destination parcel has an empty Map/Block/Lot value.')
        labels.append(label)
    values['map_bk_lot'] = ','.join(labels)
    values['object_type'] = 'parcel'
    if values[zip_field] is None:
        QgsMessageLog.logMessage('No ZIP code found at the destination; the old ZIP will be cleared.',
                                 'sGIS', level=Qgis.Warning)
    converted = {}
    for name, value in values.items():
        index = layer.fields().lookupField(name)
        if index < 0:
            raise RuntimeError('The {} layer is missing {}.'.format(layer.name(), name))
        field = layer.fields().at(index)
        if isinstance(value, str) and field.length() > 0 and len(value) > field.length():
            raise RuntimeError('The calculated {} exceeds its field length.'.format(name))
        converted[name] = field.convertCompatible(value) if value is not None else None
    return converted


def move_selected_geometry(iface, layer, source_id, destination):
    status = 'Move not saved.'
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
        if layer.name() not in ('jobs', 'supplementals'):
            raise RuntimeError('Only a job or supplemental may be moved.')
        if layer.subsetString() or destination.subsetString():
            raise RuntimeError('Clear the source and parcels layer filters before moving.')
        require_clean_postgres_edits()
        source_gids = parcel_gids(destination, [feature.id() for feature in features])
        source = layer.getFeature(source_id)
        if not source.isValid():
            raise RuntimeError('The source feature no longer exists.')
        identity_fields = ('job_id', 'job_number') if layer.name() == 'jobs' else ('sid', 'supp_number', 'supp_type')
        if any(source.fields().lookupField(name) < 0 for name in identity_fields):
            raise RuntimeError('The source layer is missing record identity fields.')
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
        is_job = layer.name() == 'jobs'
        abutters = None
        if is_job:
            if source.fields().lookupField('job_id') < 0 or QgsVariantUtils.isNull(source['job_id']):
                raise RuntimeError('The source job has no saved job_id.')
            if source.fields().lookupField('job_number') < 0 or QgsVariantUtils.isNull(source['job_number']):
                raise RuntimeError('The source job has no job number.')
            links = job_parcels_layer(layer, require_composite_key=True)
            verified_job_parcel_features(layer, links, source['job_id'])
            matches = project.mapLayersByName('abutters')
            if len(matches) != 1 or not isinstance(matches[0], QgsVectorLayer) or not matches[0].isValid():
                raise RuntimeError('Exactly one valid abutters layer is required.')
            abutters = matches[0]
            if abutters.providerType() != 'postgres':
                raise RuntimeError('The abutters layer must use the jobs PostgreSQL database.')
            job_uri = QgsDataSourceUri(layer.dataProvider().dataSourceUri())
            abutter_uri = QgsDataSourceUri(abutters.dataProvider().dataSourceUri())
            if ((job_uri.host(), job_uri.port(), job_uri.database(), job_uri.service())
                    != (abutter_uri.host(), abutter_uri.port(), abutter_uri.database(), abutter_uri.service())):
                raise RuntimeError('Jobs and abutters must use the same PostgreSQL database.')
            if abutters.isEditable() or abutters.subsetString():
                raise RuntimeError('Clear the abutters filter and save or discard its edits before moving.')
            required = ('gid', 'job_id', 'parcel_id', 'referrer', 'referrerj')
            if any(abutters.fields().lookupField(name) < 0 for name in required) or not abutters.crs().isValid():
                raise RuntimeError('The abutters layer lacks required fields or a valid coordinate system.')
        else:
            if source.fields().lookupField('sid') < 0 or QgsVariantUtils.isNull(source['sid']):
                raise RuntimeError('The source supplemental has no saved sid.')
            validate_supplemental_source(layer, destination, 'parcels')
            supplemental_link_connection(layer, 'parcels')
        reply = QMessageBox.question(
            iface.mainWindow(), 'Move Feature',
            'Move to {} selected parcel(s) and recalculate location, Map/Block/Lot and measurements?\n\n'
            'IDs, numbers and contact links are retained; parcels are not edited. '
            '{}'.format(len(features), 'Source parcel links and abutters will be replaced for this job only.'
                        if is_job else 'Supplemental parcel links will be replaced; job links and abutters are not changed.'),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel)
        if reply != QMessageBox.StandardButton.Yes:
            QgsMessageLog.logMessage('Geometry move cancelled.', 'sGIS', level=Qgis.Info)
            return
        moved = QgsFeature(source)
        moved.setGeometry(geometry)
        values = _move_location_values(layer, moved, features, iface)
        if values is None:
            message = 'Move cancelled; no changes were saved.'
            QgsMessageLog.logMessage(message, 'sGIS', level=Qgis.Info)
            iface.messageBar().pushInfo('Move Feature', message)
            return
        require_clean_postgres_edits()
        if layer.isEditable() or not layer.startEditing():
            raise RuntimeError('Could not start source-layer editing; save or discard any existing edits.')
        layer.beginEditCommand('Move feature and update location')
        try:
            if not layer.changeGeometry(source_id, geometry, skipDefaultValue=True):
                raise RuntimeError('Could not update source geometry.')
            for name, value in values.items():
                index = layer.fields().lookupField(name)
                if index < 0 or not layer.changeAttributeValue(source_id, index, value, skipDefaultValues=True):
                    raise RuntimeError('Could not update {}.'.format(name))
        except Exception:
            layer.destroyEditCommand()
            if not layer.rollBack():
                raise RuntimeError('Move preparation failed and edits could not be rolled back. Review the source layer.')
            raise
        layer.endEditCommand()
        status = 'Move save attempted; review source-layer edits and the saved record before retrying.'
        if not layer.commitChanges():
            raise RuntimeError('Could not save moved geometry and location: {}. Edits remain staged; review or discard them.'
                               .format('; '.join(layer.commitErrors())))
        status = 'Geometry and location saved; dependent updates have not completed.'
        saved = layer.getFeature(source_id)
        if not saved.isValid() or not saved.geometry().equals(geometry):
            raise RuntimeError('The moved record geometry could not be verified after saving.')
        for name, value in values.items():
            actual = saved[name]
            matches = QgsVariantUtils.isNull(actual) if value is None else (
                not QgsVariantUtils.isNull(actual) and actual == value)
            if not matches:
                raise RuntimeError('The saved {} does not match the calculated destination value.'.format(name))
        for name in identity_fields:
            if saved[name] != source[name]:
                raise RuntimeError('The saved {} changed unexpectedly; review the moved record.'.format(name))
        iface.setActiveLayer(layer)
        layer.selectByIds([source_id])
        layer.triggerRepaint()
        if is_job:
            save_job_parcels(layer, saved, source_gids, replace=True)
            status = ('Geometry, location and parcel links saved; abutter regeneration has not completed. '
                      'Old abutters may have been removed; review the abutters layer before retrying.')
            ensure_abutters_relation(layer, abutters)
            count = generate_parcel_abutters(layer, saved, destination, abutters, source_gids,
                                             iface.mapCanvas(), replace=True)
            abutters.triggerRepaint()
            message = 'Job moved; location and parcel links updated; {} abutter(s) regenerated.'.format(count)
        else:
            status = ('Geometry and location saved; supplemental parcel links may not have been updated. '
                      'Review public.supplemental_parcels before retrying.')
            save_supplemental_links(layer, saved, 'parcels', source_gids, replace=True)
            message = 'Supplemental moved; location, measurements and parcel links updated.'
        QgsMessageLog.logMessage(message, 'sGIS', level=Qgis.Info)
        iface.messageBar().pushSuccess('Move Feature', message)
    except (RuntimeError, ValueError, QgsCsException, QgsProviderConnectionException) as error:
        message = '{} {}'.format(status, error)
        QgsMessageLog.logMessage(message, 'sGIS', level=Qgis.Critical)
        QMessageBox.critical(iface.mainWindow(), 'Move Feature', message)

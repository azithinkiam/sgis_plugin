import math
import os.path
import sys
import tempfile
from contextlib import contextmanager
from datetime import datetime
from functools import wraps
from time import perf_counter
import processing
import psycopg2
import os

from win32com import client

from qgis.PyQt.QtCore import QVariant, Qt, QTimer
from qgis.PyQt.QtGui import QIcon, QGuiApplication
from qgis.PyQt.QtSql import QSqlDatabase
from qgis.PyQt.QtWidgets import *

from processing.core.Processing import Processing
from qgis.gui import QgsFileWidget
from qgis.core import *

from .sgis_config import dbServer, dbPort, db, dbUser
from .sgis_utils import resetLegend
from .sgis_output_progress import output_progress, set_output_stage
from .form_initializers.sgis_supplemental_form import SUPPLEMENTAL_TYPES, configure_supplemental_form
from .sgis_abutters import (
    get_job_parcels, job_parcels_layer, parcel_gids, require_clean_postgres_edits, save_job_parcels,
    sgis_abutters,
)

SUPPLEMENTAL_TYPE_LABELS = {
    'Plan by Others (K)': 'K',
    'Document (D)': 'D',
    'Raster (R)': 'R',
    'Proposed / Design (P)': 'P',
    'Historical Map / 1857 County (H)': 'H',
    'Tax Maps (T)': 'T',
    'Map (M)': 'M',
    'Other (O)': 'O',
    'USGS QUADS (Q)': 'Q',
    'Folder (F)': 'F',
    'Bathymetric (B)': 'B',
}

if not hasattr(QMessageBox, "AcceptRole") and hasattr(QMessageBox, "ButtonRole"):
    QMessageBox.AcceptRole = QMessageBox.ButtonRole.AcceptRole
if not hasattr(QMessageBox, "RejectRole") and hasattr(QMessageBox, "ButtonRole"):
    QMessageBox.RejectRole = QMessageBox.ButtonRole.RejectRole


@contextmanager
def _job_step(stage):
    stage = 'Job creation: ' + stage
    set_output_stage(stage)
    started = perf_counter()
    completed = False
    QgsMessageLog.logMessage(stage + ' started.', 'sGIS', level=Qgis.Info)
    try:
        yield
        completed = True
    finally:
        QgsMessageLog.logMessage('{} took {:.2f} seconds{}.'.format(
            stage, perf_counter() - started, '' if completed else ' (interrupted)'),
            'sGIS', level=Qgis.Info)


def _job_creation(method):
    @wraps(method)
    def wrapped(self, *args, **kwargs):
        @output_progress('Creating job')
        def create(creator):
            with _job_step('total (including confirmation and form time)'):
                return method(creator, *args, **kwargs)
        return create(self)
    return wrapped


def _open_job_form(iface, layer, feature):
    with _job_step('job details and contacts form (waiting for user)'):
        return iface.openFeatureForm(layer, feature, False, True)


def log_road_job_stage(stage):
    set_output_stage('Job creation: ' + stage)
    message = 'Road job: {}'.format(stage)
    path = os.path.join(tempfile.gettempdir(), 'sgis_road_job_diagnostics.log')
    try:
        with open(path, 'a', encoding='utf-8') as log:
            log.write('{} {}\n'.format(datetime.now().isoformat(timespec='seconds'), message))
    except OSError as error:
        QgsMessageLog.logMessage('Could not write road job diagnostics to {}: {}'.format(path, error),
                                 'sGIS', level=Qgis.Warning)
    QgsMessageLog.logMessage(message, 'sGIS', level=Qgis.Info)


def job_centroid_lat_lon(feature, layer):
    if layer.fields().lookupField('lat_lon') < 0:
        raise RuntimeError('The job remains saved, but jobs has no lat_lon field. Reload the jobs layer and check its schema.')
    if not layer.crs().isValid():
        raise RuntimeError('The job remains saved, but the jobs coordinate system is invalid.')
    geometry = feature.geometry()
    if geometry.isEmpty():
        raise RuntimeError('The job remains saved, but its geometry is empty.')
    centroid = geometry.centroid()
    if centroid.isEmpty():
        raise RuntimeError('The job remains saved, but its centroid could not be calculated.')
    try:
        centroid.transform(QgsCoordinateTransform(layer.crs(), QgsCoordinateReferenceSystem('EPSG:4326'),
                                                  QgsProject.instance()))
    except QgsCsException as error:
        raise RuntimeError('The job remains saved, but its centroid could not be transformed to EPSG:4326: {}'.format(error)) from error
    point = centroid.asPoint()
    latitude, longitude = point.y(), point.x()
    if not math.isfinite(latitude) or not math.isfinite(longitude) or abs(latitude) > 90 or abs(longitude) > 180:
        raise RuntimeError('The job remains saved, but its transformed centroid is invalid.')

    def dms(value, positive, negative):
        hundredths = round(abs(value) * 360000)
        degrees, remainder = divmod(hundredths, 360000)
        minutes, seconds = divmod(remainder, 6000)
        hemisphere = negative if value < 0 else positive
        return '{}\N{DEGREE SIGN}{}\'{}"{}'.format(degrees, minutes, seconds / 100, hemisphere)

    value = '{}    {}'.format(dms(latitude, 'N', 'S'), dms(longitude, 'E', 'W'))
    field = layer.fields().at(layer.fields().lookupField('lat_lon'))
    if field.length() > 0 and len(value) > field.length():
        raise RuntimeError('The job remains saved, but lat_lon is too short for the calculated centroid.')
    return value


@_job_step('intersecting boundary/address lookup')
def job_boundary_names(feature, jobs, layer_name, name_field, target_field, allow_no_match=False,
                       allow_empty_values=False, return_names=False):
    matches = QgsProject.instance().mapLayersByName(layer_name)
    if len(matches) != 1 or not isinstance(matches[0], QgsVectorLayer) or not matches[0].isValid():
        raise RuntimeError('Cannot determine location: exactly one valid {} layer is required.'.format(layer_name))
    boundary = matches[0]
    if boundary.subsetString():
        raise RuntimeError('Cannot determine location: clear the filter on {}.'.format(layer_name))
    index = boundary.fields().lookupField(name_field)
    target_index = jobs.fields().lookupField(target_field)
    if index < 0 or target_index < 0:
        raise RuntimeError('Cannot determine location: {}.{} or {}.{} is missing.'.format(
            layer_name, name_field, jobs.name(), target_field))
    if not jobs.crs().isValid() or not boundary.crs().isValid():
        raise RuntimeError('Cannot determine location: the {} or {} coordinate system is invalid.'.format(jobs.name(), layer_name))
    geometry = QgsGeometry(feature.geometry())
    if geometry.isEmpty():
        raise RuntimeError('Cannot determine location: the feature geometry is empty.')
    try:
        geometry.transform(QgsCoordinateTransform(jobs.crs(), boundary.crs(), QgsProject.instance()))
    except QgsCsException as error:
        raise RuntimeError('Cannot determine location: geometry could not be transformed for {}: {}'.format(
            layer_name, error)) from error
    request = QgsFeatureRequest().setFilterRect(geometry.boundingBox()).setSubsetOfAttributes([index])
    names = set()
    missing_values = 0
    for candidate in boundary.getFeatures(request):
        candidate_geometry = candidate.geometry()
        if candidate_geometry.isEmpty():
            raise RuntimeError('Cannot determine location: {} contains an empty candidate geometry.'.format(layer_name))
        intersects = geometry.intersects(candidate_geometry)
        if geometry.lastError():
            raise RuntimeError('Cannot determine location: intersection with {} failed: {}'.format(
                layer_name, geometry.lastError()))
        if intersects:
            name = candidate[index]
            if QgsVariantUtils.isNull(name) or not str(name).strip():
                if allow_empty_values:
                    missing_values += 1
                    continue
                raise RuntimeError('Cannot determine location: an intersecting {} feature has no {}.'.format(
                    layer_name, name_field))
            names.add(str(name).strip())
    if missing_values:
        QgsMessageLog.logMessage('{} intersecting {} feature(s) have no {}; those values were omitted.'.format(
            missing_values, layer_name, name_field), 'sGIS', level=Qgis.Warning)
    if not names:
        if allow_no_match:
            return [] if return_names else None
        raise RuntimeError('Cannot determine location: no {} feature intersects the geometry.'.format(layer_name))
    ordered_names = sorted(names, key=lambda name: (name.casefold(), name))
    if return_names:
        return ordered_names
    value = ', '.join(ordered_names)
    field = jobs.fields().at(target_index)
    if field.length() > 0 and len(value) > field.length():
        raise RuntimeError('Cannot determine location: {}.{} is too short for all intersecting names: {}.'.format(
            jobs.name(), target_field, value))
    return value


def parcel_job_locus_address(feature, layer):
    QgsMessageLog.logMessage('Job creation: looking up Maine NG911 Addresses.', 'sGIS', level=Qgis.Info)
    value = job_boundary_names(feature, layer, 'Maine NG911 Addresses', 'ADDRESS', 'locus_addr',
                               allow_no_match=True)
    if value is None:
        QgsMessageLog.logMessage('No NG911 address intersects the parcel job; retaining its existing locus address.',
                                 'sGIS', level=Qgis.Warning)
    return value


@_job_step('locus address calculation and save')
def save_parcel_job_locus(feature, layer, value=None):
    if value is None:
        value = parcel_job_locus_address(feature, layer)
    if value is None:
        return feature
    index = layer.fields().lookupField('locus_addr')
    if index < 0:
        raise RuntimeError('The job remains saved, but jobs.locus_addr is missing.')
    field = layer.fields().at(index)
    if field.length() > 0 and len(value) > field.length():
        raise RuntimeError('The job remains saved, but the selected locus address exceeds the jobs field length.')
    if layer.isEditable() or not layer.startEditing():
        raise RuntimeError('The job remains saved, but an edit session for locus_addr could not be started.')
    if not layer.changeAttributeValue(feature.id(), layer.fields().lookupField('locus_addr'), value):
        if not layer.rollBack():
            raise RuntimeError('The job remains saved, but locus_addr could not be updated or edits discarded.')
        raise RuntimeError('The job remains saved, but locus_addr could not be updated.')
    if not layer.commitChanges():
        raise RuntimeError('The job remains saved, but locus_addr could not be saved: {}. Review the edit session before retrying.'.format(
            '; '.join(layer.commitErrors())))
    saved = layer.getFeature(feature.id())
    if not saved.isValid() or QgsVariantUtils.isNull(saved['locus_addr']) or str(saved['locus_addr']) != value:
        raise RuntimeError('The job remains saved, but its locus address could not be verified.')
    return saved


@_job_step('town, county, state and ZIP calculation and save')
def save_job_boundaries(feature, layer, road_job=False):
    values = {}
    for target, name, field in (('town', 'Maine Towns and Townships (METWP24P)', 'TOWN'),
                                ('county', 'Maine Towns and Townships (METWP24P)', 'COUNTY')):
        log = 'Looking up {} in {}.'.format(target, name)
        if road_job:
            log_road_job_stage(log)
        else:
            QgsMessageLog.logMessage('Job creation: ' + log, 'sGIS', level=Qgis.Info)
        values[target] = job_boundary_names(feature, layer, name, field, target)
    if road_job:
        log_road_job_stage('Looking up ZIP codes in Maine NG911 Addresses.')
    else:
        QgsMessageLog.logMessage('Job creation: looking up ZIP codes in Maine NG911 Addresses.',
                                 'sGIS', level=Qgis.Info)
    zip_code = job_boundary_names(feature, layer, 'Maine NG911 Addresses', 'ZIPCODE', 'zip',
                                  allow_no_match=True, allow_empty_values=True)
    if zip_code is None:
        QgsMessageLog.logMessage('No intersecting NG911 address has a ZIP code; retaining the existing job ZIP.',
                                 'sGIS', level=Qgis.Warning)
    else:
        values['zip'] = zip_code
    state_index = layer.fields().lookupField('state')
    if state_index < 0:
        raise RuntimeError('The job remains saved, but jobs.state is missing.')
    if 0 < layer.fields().at(state_index).length() < 2:
        raise RuntimeError('The job remains saved, but jobs.state is too short for ME.')
    values['state'] = 'ME'
    if layer.isEditable() or not layer.startEditing():
        raise RuntimeError('The job remains saved, but an edit session for town, county, state and ZIP could not be started.')
    for name, value in values.items():
        if not layer.changeAttributeValue(feature.id(), layer.fields().lookupField(name), value):
            if not layer.rollBack():
                raise RuntimeError('The job remains saved, but boundary values could not be updated or edits discarded.')
            raise RuntimeError('The job remains saved, but {} could not be updated.'.format(name))
    if not layer.commitChanges():
        raise RuntimeError('The job remains saved, but town, county, state and ZIP could not be saved: {}. Review the edit session before retrying.'.format(
            '; '.join(layer.commitErrors())))
    saved = layer.getFeature(feature.id())
    if not saved.isValid():
        raise RuntimeError('The job was saved, but could not be reloaded after updating its location.')
    for name, value in values.items():
        if QgsVariantUtils.isNull(saved[name]) or str(saved[name]) != value:
            raise RuntimeError('The job remains saved, but its stored {} does not match the boundary lookup.'.format(name))
    return saved


@_job_step('centroid calculation and save')
def save_job_centroid(feature, layer):
    value = job_centroid_lat_lon(feature, layer)
    if layer.isEditable() or not layer.startEditing():
        raise RuntimeError('The job remains saved, but an edit session for lat_lon could not be started.')
    if not layer.changeAttributeValue(feature.id(), layer.fields().lookupField('lat_lon'), value):
        if not layer.rollBack():
            raise RuntimeError('The job remains saved, but lat_lon could not be updated or its edit session discarded.')
        raise RuntimeError('The job remains saved, but lat_lon could not be updated.')
    if not layer.commitChanges():
        raise RuntimeError('The job remains saved, but lat_lon could not be saved: {}. Review the edit session before retrying.'.format(
            '; '.join(layer.commitErrors())))
    saved = layer.getFeature(feature.id())
    if not saved.isValid():
        raise RuntimeError('The job and lat_lon were saved, but the job could not be reloaded.')
    if QgsVariantUtils.isNull(saved['lat_lon']) or str(saved['lat_lon']) != value:
        raise RuntimeError('The job remains saved, but its stored lat_lon does not match the calculated centroid.')
    return saved


def job_measurements(feature, layer):
    crs = QgsCoordinateReferenceSystem('ESRI:102683')
    if not layer.crs().isValid() or not crs.isValid():
        raise RuntimeError('Cannot calculate measurements: the jobs or measurement coordinate system is invalid.')
    geometry = QgsGeometry(feature.geometry())
    if geometry.isEmpty() or QgsWkbTypes.geometryType(geometry.wkbType()) != QgsWkbTypes.PolygonGeometry:
        raise RuntimeError('Cannot calculate measurements for job feature {}: polygon geometry is missing.'.format(feature.id()))
    try:
        geometry.transform(QgsCoordinateTransform(layer.crs(), crs, QgsProject.instance()))
    except QgsCsException as error:
        raise RuntimeError('Cannot transform job feature {} for measurement: {}'.format(feature.id(), error)) from error
    area = geometry.area() / 43560.0
    perimeter = geometry.length()
    if not math.isfinite(area) or not math.isfinite(perimeter) or area <= 0 or perimeter <= 0:
        raise RuntimeError('Job feature {} has invalid area or perimeter.'.format(feature.id()))
    return {'area': format(area, '.2f'), 'perimeter': format(perimeter, '.2f')}


def supplemental_location_values(feature, layer, iface, multiple_parcels=False, already_saved=False):
    values = job_measurements(feature, layer)
    for target, source in (('town', 'TOWN'), ('county', 'COUNTY')):
        values[target] = job_boundary_names(feature, layer, 'Maine Towns and Townships (METWP24P)', source, target)
    values['state'] = 'ME'
    for target, source in (('zipcode', 'ZIPCODE'), ('locus_addr', 'ADDRESS')):
        value = job_boundary_names(feature, layer, 'Maine NG911 Addresses', source, target,
                                   allow_no_match=True, allow_empty_values=True,
                                   return_names=(target == 'locus_addr' and multiple_parcels))
        if target == 'locus_addr' and multiple_parcels:
            while True:
                address, accepted = QInputDialog.getItem(
                    iface.mainWindow(), 'Supplemental Locus Address',
                    'Select an intersecting address or enter a locus address:', [''] + value, 0, True)
                if not accepted:
                    status = 'The supplemental remains saved; review it before retrying.' if already_saved else 'No supplemental was saved.'
                    raise RuntimeError('Locus address selection cancelled. ' + status)
                address = address.strip()
                if not address:
                    QMessageBox.warning(iface.mainWindow(), 'Supplemental Locus Address',
                                        'Select or enter a nonempty locus address, or cancel.')
                    continue
                field = layer.fields().at(layer.fields().lookupField('locus_addr'))
                if field.length() > 0 and len(address) > field.length():
                    QMessageBox.warning(iface.mainWindow(), 'Supplemental Locus Address',
                                        'The address exceeds the locus_addr field length.')
                    continue
                value = address
                break
        if value is None:
            QgsMessageLog.logMessage('No intersecting NG911 address has {}; retaining the existing supplemental value.'.format(source),
                                     'sGIS', level=Qgis.Warning)
        else:
            values[target] = value
    return values


def save_supplemental_location(feature, layer, values):
    if layer.isEditable() or not layer.startEditing():
        raise RuntimeError('The supplemental remains saved, but its location edit session could not be started.')
    for name, value in values.items():
        index = layer.fields().lookupField(name)
        if index < 0 or not layer.changeAttributeValue(feature.id(), index, value, skipDefaultValues=True):
            if not layer.rollBack():
                raise RuntimeError('Could not update supplemental {} or discard its edit session.'.format(name))
            raise RuntimeError('The supplemental remains saved, but {} could not be updated.'.format(name))
    if not layer.commitChanges():
        raise RuntimeError('The supplemental remains saved, but its location could not be saved: {}. Review the edit session.'.format(
            '; '.join(layer.commitErrors())))
    saved = layer.getFeature(feature.id())
    if not saved.isValid():
        raise RuntimeError('The supplemental location was saved, but the record could not be reloaded.')
    for name, value in values.items():
        actual = saved[name]
        if QgsVariantUtils.isNull(actual) or (float(actual) != float(value) if name in ('area', 'perimeter') else str(actual) != str(value)):
            raise RuntimeError('The supplemental was saved, but its {} value could not be verified.'.format(name))
    return saved


def update_job_measurements(layer, features):
    fields = layer.fields()
    indices = {}
    for name in ('area', 'perimeter'):
        index = fields.lookupField(name)
        if index < 0:
            raise RuntimeError('The jobs layer is missing the {} field.'.format(name))
        indices[name] = index
    if layer.isEditable():
        raise RuntimeError('Save or discard jobs edits before calculating measurements.')
    require_clean_postgres_edits()
    measurements = []
    for feature in features:
        values = job_measurements(feature, layer)
        for name, value in values.items():
            field = fields.at(indices[name])
            if field.type() == QVariant.String and field.length() > 0 and len(value) > field.length():
                raise RuntimeError('Job feature {}: {} is too long for the {} field.'.format(feature.id(), value, name))
        measurements.append((feature.id(), values))
    if not measurements:
        raise RuntimeError('No jobs were found to measure.')
    if not layer.startEditing():
        raise RuntimeError('Could not start jobs editing to save measurements.')
    try:
        for feature_id, values in measurements:
            for name, value in values.items():
                if not layer.changeAttributeValue(feature_id, indices[name], value, skipDefaultValues=True):
                    raise RuntimeError('Could not update {} for job feature {}.'.format(name, feature_id))
            edited = layer.getFeature(feature_id)
            for name, value in values.items():
                if not edited.isValid() or QgsVariantUtils.isNull(edited[indices[name]]):
                    raise RuntimeError('Could not verify {} for job feature {}.'.format(name, feature_id))
                try:
                    stored = float(edited[indices[name]])
                except (TypeError, ValueError) as error:
                    raise RuntimeError('Invalid {} value for job feature {}.'.format(name, feature_id)) from error
                if not math.isfinite(stored) or abs(stored - float(value)) > 0.000001:
                    raise RuntimeError('The {} field cannot preserve the measurement for job feature {}.'.format(name, feature_id))
    except Exception:
        if not layer.rollBack():
            raise RuntimeError('Measurement update failed and the jobs edit session could not be discarded.')
        raise
    if not layer.commitChanges():
        raise RuntimeError('Could not save job measurements: {}. Review the jobs edit session and database before retrying.'.format(
            '; '.join(layer.commitErrors())))
    for feature_id, values in measurements:
        saved = layer.getFeature(feature_id)
        for name, value in values.items():
            if not saved.isValid() or QgsVariantUtils.isNull(saved[indices[name]]):
                raise RuntimeError('Measurements were saved, but {} for job feature {} could not be verified.'.format(name, feature_id))
            try:
                stored = float(saved[indices[name]])
            except (TypeError, ValueError) as error:
                raise RuntimeError('Measurements were saved, but {} for job feature {} is invalid.'.format(name, feature_id)) from error
            if not math.isfinite(stored) or abs(stored - float(value)) > 0.000001:
                raise RuntimeError('Measurements were saved, but {} for job feature {} does not match the calculation.'.format(name, feature_id))
    return len(measurements)


@_job_step('area and perimeter calculation and save')
def save_job_measurements(feature, layer):
    try:
        update_job_measurements(layer, [feature])
    except RuntimeError as error:
        raise RuntimeError('The job remains saved, but its measurements could not be updated: {}'.format(error)) from error
    saved = layer.getFeature(feature.id())
    if not saved.isValid():
        raise RuntimeError('The job was saved, but could not be reloaded after updating measurements.')
    return saved


def recalculate_existing_job_measurements():
    matches = QgsProject.instance().mapLayersByName('jobs')
    if len(matches) != 1 or not isinstance(matches[0], QgsVectorLayer) or not matches[0].isValid():
        raise RuntimeError('Exactly one valid jobs layer is required.')
    layer = matches[0]
    if layer.subsetString():
        raise RuntimeError('Clear the jobs layer filter before recalculating all jobs.')
    count = layer.featureCount()
    features = list(layer.getFeatures())
    if count < 0 or len(features) != count:
        raise RuntimeError('Could not verify that all jobs were retrieved; no measurements were changed.')
    updated = update_job_measurements(layer, features)
    QgsMessageLog.logMessage('Recalculated area and perimeter for {} jobs.'.format(updated), 'sGIS', level=Qgis.Info)
    return updated


def merge_parcel_features(target_layer, features, source_layer, parcel_ids, destination_layer):
    features = sorted(features, key=lambda feature: feature.id())
    if len(features) < 2 or len(features) != len(parcel_ids):
        raise RuntimeError('The pasted parcels do not match the selected parcels; cannot merge.')
    source_index = source_layer.fields().lookupField('map_bk_lot')
    target_index = target_layer.fields().lookupField('map_bk_lot')
    destination_index = destination_layer.fields().lookupField('map_bk_lot')
    if min(source_index, target_index, destination_index) < 0:
        raise RuntimeError('Cannot merge parcels because map_bk_lot is missing from a source or destination layer.')

    labels = []
    for parcel_id in sorted(parcel_ids):
        parcel = source_layer.getFeature(parcel_id)
        if not parcel.isValid():
            raise RuntimeError('A selected parcel could not be reloaded for merging.')
        value = parcel[source_index]
        if QgsVariantUtils.isNull(value) or not str(value).strip():
            raise RuntimeError('A selected parcel has no map_bk_lot value; parcels were not merged.')
        labels.append(str(value))
    merged_labels = ','.join(labels)
    for layer, index in ((target_layer, target_index), (destination_layer, destination_index)):
        field_length = layer.fields().at(index).length()
        if field_length > 0 and len(merged_labels) > field_length:
            raise RuntimeError('The combined map_bk_lot values exceed the {} field length.'.format(layer.name()))

    if any(not feature.hasGeometry() or feature.geometry().isEmpty() for feature in features):
        raise RuntimeError('Cannot merge parcels with missing or empty geometry.')
    geometry = QgsGeometry.unaryUnion([feature.geometry() for feature in features])
    if geometry.isNull() or geometry.isEmpty():
        raise RuntimeError('Could not merge parcel geometries: ' + geometry.lastError())
    if geometry.isMultipart() and not QgsWkbTypes.isMultiType(destination_layer.wkbType()):
        raise RuntimeError('The merged parcels have multiple parts, but {} requires single-part geometry.'.format(destination_layer.name()))
    if QgsWkbTypes.isMultiType(target_layer.wkbType()):
        geometry.convertToMultiType()
    elif geometry.isMultipart():
        raise RuntimeError('The merged parcels have multiple parts, but {} requires single-part geometry.'.format(target_layer.name()))

    target_layer.beginEditCommand('Merge parcels')
    try:
        target = features[0]
        if not target_layer.changeGeometry(target.id(), geometry):
            raise RuntimeError('Could not update the merged parcel geometry.')
        if not target_layer.changeAttributeValue(target.id(), target_index, merged_labels):
            raise RuntimeError('Could not update the merged map_bk_lot values.')
        for feature in features[1:]:
            if not target_layer.deleteFeature(feature.id()):
                raise RuntimeError('Could not remove a pasted parcel during merging.')
    except Exception:
        target_layer.destroyEditCommand()
        raise
    target_layer.endEditCommand()
    target_layer.selectByIds([target.id()])
    QgsMessageLog.logMessage('Merged {} parcels; map_bk_lot: {}.'.format(len(features), merged_labels),
                             'sGIS', level=Qgis.Info)


class sgis_newJob_ORIGINAL(object):
    newJob = 0
    selComp = 0
    multiFeat = 0
    count = 0

    def __init__(self, iface):
        # save reference to the QGIS interface
        self.iface = iface
        self.parcel_ids = set()
        self.restoring_parcel_selection = False

    def initGui(self):

        self.action = QAction("Create New Job", self.iface.mainWindow())
        self.action.triggered.connect(self.run)
        self.action.trigger()

    def run(self):

        self.vl = QgsProject.instance().mapLayersByName('parcels')[0]
        self.iface.setActiveLayer(self.vl)

        reply = QMessageBox.question(self.iface.mainWindow(), 'New Job',
                                     'Click OK and select the correct parcel for the new job.',
                                     QMessageBox.StandardButton.Ok, QMessageBox.StandardButton.Cancel)
        if reply == QMessageBox.StandardButton.Ok:
            if self.selComp == 1:
                return
            else:
                self.newJob = 0
                self.parcel_layer = self.vl
                self.parcel_ids.clear()
                for layer in QgsProject.instance().mapLayers().values():
                    if isinstance(layer, QgsVectorLayer):
                        layer.removeSelection()
                self.iface.mapCanvas().selectionChanged.connect(self.select_changed)
                self.newJob = 1
                QgsMessageLog.logMessage('Existing selections cleared; job creation starting...', 'sGIS', level=Qgis.Info)
                self.iface.actionSelect().trigger()

        else:
            QgsMessageLog.logMessage('Job creation cancelled before parcel selection.', 'sGIS', level=Qgis.Info)

    @_job_creation
    def select_changed(self, changed_layer=None):

        if (self.newJob == 0 or self.restoring_parcel_selection or
                (changed_layer is not None and changed_layer != self.parcel_layer)):
            return
        else:
            try:
                selected_ids = set(self.parcel_layer.selectedFeatureIds())
                new_ids = selected_ids - self.parcel_ids
                if not new_ids:
                    if self.parcel_ids and selected_ids != self.parcel_ids:
                        self.restoring_parcel_selection = True
                        try:
                            self.parcel_layer.selectByIds(list(self.parcel_ids))
                        finally:
                            self.restoring_parcel_selection = False
                    return
                self.parcel_ids.update(new_ids)
                if selected_ids != self.parcel_ids:
                    self.restoring_parcel_selection = True
                    try:
                        self.parcel_layer.selectByIds(list(self.parcel_ids))
                    finally:
                        self.restoring_parcel_selection = False
                parcel = self.parcel_layer.getFeature(next(iter(new_ids)))
                map_bk_lot = parcel["map_bk_lot"]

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
                msg.setText('{} has been selected. {} parcel(s) selected. Continue?'.format(
                    map_bk_lot, len(self.parcel_ids)))
                create = msg.addButton('Create Job', QMessageBox.AcceptRole)
                add = msg.addButton(' Select Additional Parcel(s) ', QMessageBox.AcceptRole)
                cancel = msg.addButton('Cancel', QMessageBox.RejectRole)
                msg.setDefaultButton(create)
                QGuiApplication.setOverrideCursor(Qt.CursorShape.ArrowCursor)
                msg.exec()
                msg.deleteLater()
                QGuiApplication.restoreOverrideCursor()

                if msg.clickedButton() is create:
                    self.newJob = 0
                    self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                    with _job_step('source parcel and database validation'):
                        jobs = QgsProject.instance().mapLayersByName('jobs')[0]
                        if jobs.isEditable():
                            raise RuntimeError('Save or discard the current jobs layer edits before creating a job.')
                        require_clean_postgres_edits()
                        job_parcels_layer(jobs)
                        source_gids = parcel_gids(self.parcel_layer, self.parcel_ids)
                    QgsMessageLog.logMessage('Job creation will begin for: ' + map_bk_lot,
                                             'sGIS', level=Qgis.Info)
                    self.vl = jobs
                    self.iface.setActiveLayer(self.vl)
                    with _job_step('parcel reprojection, defaults and feature insertion'):
                        if not self.parcel_layer.crs().isValid() or not jobs.crs().isValid():
                            raise RuntimeError('The parcels and jobs layers must have valid coordinate systems.')
                        transform = QgsCoordinateTransform(self.parcel_layer.crs(), jobs.crs(), QgsProject.instance())
                        generated_fields = set(jobs.primaryKeyAttributes())
                        generated_fields.update(jobs.fields().lookupField(name) for name in ('job_id', 'job_number'))
                        features = []
                        for parcel_id in sorted(self.parcel_ids):
                            parcel = self.parcel_layer.getFeature(parcel_id)
                            if not parcel.isValid() or not parcel.hasGeometry() or parcel.geometry().isEmpty():
                                raise RuntimeError('A selected parcel is missing or has empty geometry; the job was not created.')
                            geometry = QgsGeometry(parcel.geometry())
                            geometry.transform(transform)
                            parcel.setGeometry(geometry)
                            compatible = QgsVectorLayerUtils.makeFeatureCompatible(parcel, jobs)
                            if len(compatible) != 1:
                                raise RuntimeError('A selected parcel cannot be represented as one jobs feature; the job was not created.')
                            attributes = {index: value for index, value in enumerate(compatible[0].attributes())
                                          if index not in generated_fields and not QgsVariantUtils.isNull(value)}
                            features.append(QgsVectorLayerUtils.createFeature(jobs, compatible[0].geometry(), attributes))
                        if not self.vl.startEditing():
                            raise RuntimeError('Could not start editing the jobs layer.')
                        self.vl.beginEditCommand('Create job from selected parcels')
                        try:
                            for feature in features:
                                if not self.vl.addFeature(feature):
                                    raise RuntimeError('Could not add a selected parcel to jobs: {}.'.format(
                                        self.vl.dataProvider().lastError() or 'no provider details'))
                        except Exception:
                            self.vl.destroyEditCommand()
                            raise
                        self.vl.endEditCommand()
                        added_ids = list(self.vl.editBuffer().addedFeatures())
                        if len(added_ids) != len(self.parcel_ids):
                            raise RuntimeError('Expected {} new parcel feature(s), but found {}. '
                                               'Review or discard the jobs layer edits.'.format(
                                                   len(self.parcel_ids), len(added_ids)))
                    if len(added_ids) > 1:
                        self.vl.selectByIds(added_ids)
                        self.merge_parcels()

                    job = self.save_new_job()
                    try:
                        with _job_step('source parcel links database save'):
                            save_job_parcels(jobs, job, source_gids)
                    except Exception as e:
                        raise RuntimeError('The job was saved, but recording its source parcels {} failed: {}'.format(
                            sorted(source_gids), e)) from e
                    job = save_job_centroid(job, jobs)
                    job = save_job_measurements(job, jobs)
                    job = save_job_boundaries(job, jobs)
                    if len(self.parcel_ids) > 1:
                        addresses = job_boundary_names(job, jobs, 'Maine NG911 Addresses', 'ADDRESS', 'locus_addr',
                                                       allow_no_match=True, return_names=True)
                        while True:
                            with _job_step('locus address selection (waiting for user)'):
                                address, accepted = QInputDialog.getItem(
                                    self.iface.mainWindow(), 'Job Locus Address',
                                    'Select an intersecting address or enter a locus address:',
                                    [''] + addresses, 0, True)
                            if not accepted:
                                QMessageBox.warning(self.iface.mainWindow(), 'Job Locus Address',
                                                    'The job remains saved with its existing locus address. '
                                                    'Edit the job to set its locus address and generate abutters.')
                                return
                            address = address.strip()
                            if not address:
                                QMessageBox.warning(self.iface.mainWindow(), 'Job Locus Address',
                                                    'Select or enter a nonempty locus address, or cancel.')
                                continue
                            field = jobs.fields().at(jobs.fields().lookupField('locus_addr'))
                            if field.length() > 0 and len(address) > field.length():
                                QMessageBox.warning(self.iface.mainWindow(), 'Job Locus Address',
                                                    'The address exceeds the locus_addr field length.')
                                continue
                            job = save_parcel_job_locus(job, jobs, address)
                            break
                    else:
                        job = save_parcel_job_locus(job, jobs)
                    saved_job_id = job['job_id']
                    job_number = None
                    job_number_index = job.fields().lookupField('job_number')
                    if job_number_index < 0:
                        QgsMessageLog.logMessage(
                            'The job was saved, but job_number is unavailable. Jobs layer fields: {}; feature fields: {}.'.format(
                                ', '.join(self.vl.fields().names()), ', '.join(job.fields().names())),
                            'sGIS', level=Qgis.Warning)
                    else:
                        value = job[job_number_index]
                        if QgsVariantUtils.isNull(value) or not str(value).strip():
                            QgsMessageLog.logMessage('The job was saved, but no job number was returned.',
                                                     'sGIS', level=Qgis.Warning)
                        else:
                            job_number = str(value)
                            QgsMessageLog.logMessage('Job number {} has been created and saved.'.format(job_number),
                                                     'sGIS', level=Qgis.Info)
                    self.iface.actionIdentify().trigger()
                    if not self.vl.startEditing():
                        raise RuntimeError('The job was saved, but editing could not be restarted.')
                    layer = self.vl
                    cursor = QGuiApplication.overrideCursor()
                    if cursor is not None and cursor.shape() in (Qt.CursorShape.WaitCursor, Qt.CursorShape.BusyCursor):
                        QGuiApplication.setOverrideCursor(Qt.CursorShape.ArrowCursor)

                        def restore_cursor():
                            layer.editingStopped.disconnect(restore_cursor)
                            QGuiApplication.restoreOverrideCursor()

                        layer.editingStopped.connect(restore_cursor)
                    if _open_job_form(self.iface, layer, job):
                        if layer.isEditable():
                            with _job_step('final job edits database save'):
                                if not layer.commitChanges():
                                    raise RuntimeError('Could not save job edits: ' + '; '.join(layer.commitErrors()))
                            if job_number is not None:
                                QgsMessageLog.logMessage('Edits saved for job number {}.'.format(job_number),
                                                         'sGIS', level=Qgis.Info)
                            else:
                                QgsMessageLog.logMessage('Job edits were saved, but the job number is unavailable.',
                                                         'sGIS', level=Qgis.Warning)
                        self.iface.setActiveLayer(layer)
                        layer.selectByIds([job.id()])
                        selected = layer.selectedFeatures()
                        if len(selected) != 1 or selected[0]['job_id'] != saved_job_id:
                            raise RuntimeError('The saved job could not be identified after editing; '
                                               'abutters were not generated.')
                        with _job_step('saved source parcel links verification'):
                            actual_gids = get_job_parcels(layer, saved_job_id)
                            if actual_gids != source_gids:
                                raise RuntimeError('Job {} (job_id {}) was saved, but its source parcels changed: '
                                                   'expected {}, found {}. Check public.job_parcels before '
                                                   'generating abutters.'.format(
                                                       job_number, saved_job_id, sorted(source_gids), sorted(actual_gids)))
                        with _job_step('abutter generation'):
                            sgis_abutters(self.iface).run()
                    else:
                        if layer.isEditable() and not layer.rollBack():
                            raise RuntimeError('The job was saved, but editing could not be stopped.')
                        if job_number is not None:
                            QgsMessageLog.logMessage(
                                'Editing cancelled for job number {}; the created job remains saved.'.format(job_number),
                                'sGIS', level=Qgis.Info)
                        else:
                            QgsMessageLog.logMessage(
                                'Job editing cancelled; the created job remains saved, but its number is unavailable.',
                                'sGIS', level=Qgis.Warning)

                elif msg.clickedButton() is add:
                    self.iface.actionSelect().trigger()
                elif msg.clickedButton() is cancel:
                    self.newJob = 0
                    QgsMessageLog.logMessage('Job creation cancelled before the job was saved.', 'sGIS', level=Qgis.Info)
                    self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                    return

            except Exception as e:
                exc_type, exc_obj, exc_tb = sys.exc_info()
                fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
                QMessageBox.critical(self.iface.mainWindow(), "EXCEPTION",
                                     "Details: " + str(exc_type) + ' ' + str(fname) + ' ' + str(
                                         exc_tb.tb_lineno) + ' ' + str(e))
                return

    @_job_step('parcel geometry union and label concatenation')
    def merge_parcels(self):
        merge_parcel_features(self.vl, self.vl.selectedFeatures(), self.parcel_layer, self.parcel_ids, self.vl)

    @_job_step('initial job database save and reload')
    def save_new_job(self):
        added = self.vl.editBuffer().addedFeatures()
        if len(added) != 1:
            raise RuntimeError('Expected one new job after pasting or merging parcels; found {}. '
                               'The jobs layer remains editable so you can review or discard the changes.'.format(len(added)))
        self.vl.selectByIds(list(added))
        if not self.vl.commitChanges():
            raise RuntimeError('Could not save the new job: ' + '; '.join(self.vl.commitErrors()))
        saved = self.vl.selectedFeatures()
        if len(saved) != 1:
            raise RuntimeError('The job was saved, but the newly created feature could not be identified.')
        job = self.vl.getFeature(saved[0].id())
        if not job.isValid():
            raise RuntimeError('The job was saved, but the newly created feature could not be reloaded.')
        if job.fields().count() == 0 and len(job.attributes()) == self.vl.fields().count():
            job.setFields(self.vl.fields())
        return job

# sgis_newLPJob is also used for all supplemental creation.
class sgis_newLPJob(object):

    def __init__(self, iface, type, type2):
        # save reference to the QGIS interface
        self.iface = iface
        self.type = type
        self.type2 = type2
        self.created_job_id = None
        self.created_layer_id = None
        self.created_source = None
        self.contacts_edit_started = False
        self.road_selection_layer = None
        self.road_selection_ids = set()
        self.shared_line_type = None
        self.shared_line_name = ''

    def initGui(self, type, type2):

        self.run(type, type2)

    def run(self, sType, pType):

        if pType in ('P', 'LP') and sType != 'X':
            value = str(sType or '').strip()
            sType = SUPPLEMENTAL_TYPE_LABELS.get(value, value)
            if sType not in SUPPLEMENTAL_TYPES:
                QMessageBox.warning(self.iface.mainWindow(), 'New Supplemental',
                                    'Choose a supplemental type before continuing.')
                return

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
            QGuiApplication.setOverrideCursor(Qt.CursorShape.ArrowCursor)
            msg.exec()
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
                QGuiApplication.setOverrideCursor(Qt.CursorShape.ArrowCursor)
                msg.exec()
                msg.deleteLater()
                QGuiApplication.restoreOverrideCursor()

                if msg.clickedButton() is existing:
                    self.type = 'existing'
                    msg = QMessageBox()
                    msg.setWindowTitle('Select Existing Line/Polyline(s)')
                    try:
                        result = self.setLineSourceLayers(msg, self.type)
                    except RuntimeError as error:
                        QMessageBox.critical(self.iface.mainWindow(), 'Job creation failed', str(error))
                        return
                    # source layer has now been chosen
                    #QgsMessageLog.logMessage('RESULT: ' + str(result), 'sGIS', level=Qgis.Info)
                    if result:

                        reply = QMessageBox.question(self.iface.mainWindow(), 'Select Existing Line/Polyline',
                                                     'Click OK and select the correct line/polyline(s) for the new job.',
                                                     QMessageBox.StandardButton.Ok, QMessageBox.StandardButton.Cancel)
                        if reply == QMessageBox.StandardButton.Ok:
                           for a in self.iface.mainWindow().children():
                                if a.objectName() == 'mActionDeselectAll':
                                    a.trigger()
                                    layer = self.iface.activeLayer()
                                    if self.supp_type == 'X' and (layer.name() == 'Maine NG911 Roads' or self.shared_line_type):
                                        self.road_selection_layer = layer
                                        self.road_selection_ids.clear()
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
                    try:
                        result = self.setLineSourceLayers(msg, self.type)
                    except RuntimeError as error:
                        QMessageBox.critical(self.iface.mainWindow(), 'Job creation failed', str(error))
                        return

                    if result:

                        reply = QMessageBox.question(self.iface.mainWindow(), 'Draw New Line/Polyline',
                                                     'Click OK and draw the new line/polyline.',
                                                     QMessageBox.StandardButton.Ok, QMessageBox.StandardButton.Cancel)

                        if reply == QMessageBox.StandardButton.Ok:
                            if self.vl.isEditable():
                                QMessageBox.warning(self.iface.mainWindow(), 'New Job',
                                                    'Save or discard existing source layer edits before drawing.')
                                return
                            if self.shared_line_type:
                                name, accepted = QInputDialog.getText(
                                    self.iface.mainWindow(), 'New Line Feature',
                                    'Name for this {} (optional):'.format(self.shared_line_type))
                                if not accepted:
                                    return
                                self.shared_line_name = name.strip()
                                try:
                                    require_clean_postgres_edits()
                                except RuntimeError as error:
                                    QMessageBox.critical(self.iface.mainWindow(), 'Job creation failed', str(error))
                                    return
                                for action in self.iface.mainWindow().children():
                                    if action.objectName() == 'mActionDeselectAll':
                                        action.trigger()
                                if not self.vl.startEditing():
                                    QMessageBox.critical(self.iface.mainWindow(), 'New Job', 'Could not start editing the line layer.')
                                    return
                                add_feature = self.iface.mainWindow().findChild(QAction, 'mActionAddFeature')
                                if add_feature is None or not add_feature.isEnabled():
                                    if not self.vl.rollBack():
                                        QMessageBox.critical(self.iface.mainWindow(), 'New Job', 'The drawing tool is unavailable and line editing could not be stopped.')
                                    else:
                                        QMessageBox.critical(self.iface.mainWindow(), 'New Job', 'The drawing tool is unavailable for the line layer.')
                                    return
                                self.draw_layer = self.vl
                                self.original_line_defaults = {}
                                for field_name, value in (('feature_type', self.shared_line_type),
                                                          ('name', self.shared_line_name)):
                                    index = self.draw_layer.fields().lookupField(field_name)
                                    self.original_line_defaults[index] = self.draw_layer.defaultValueDefinition(index)
                                    self.draw_layer.setDefaultValueDefinition(
                                        index, QgsDefaultValue(QgsExpression.quotedString(value)))
                                config = self.draw_layer.editFormConfig()
                                self.original_form_suppression = config.suppress()
                                config.setSuppress(QgsEditFormConfig.SuppressOn)
                                self.draw_layer.setEditFormConfig(config)
                                self.draw_layer.featureAdded.connect(self.feature_added)
                                add_feature.trigger()
                                self.iface.mapCanvas().mapToolSet.connect(self.cancel_job_drawing)
                            else:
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
                                                 QMessageBox.StandardButton.Ok, QMessageBox.StandardButton.Cancel)

                    if self.supp_type == 'X':
                        self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
                        self.iface.setActiveLayer(self.vl)
                    else:
                        self.vl = QgsProject.instance().mapLayersByName('supplementals')[0]
                        self.iface.setActiveLayer(self.vl)

                    if reply == QMessageBox.StandardButton.Ok:
                        if self.vl.isEditable():
                            QMessageBox.warning(self.iface.mainWindow(), 'New Job',
                                                'Save or discard existing layer edits before drawing.')
                            return
                        if self.supp_type != 'X':
                            try:
                                configure_supplemental_form(self.vl)
                            except RuntimeError as error:
                                QMessageBox.critical(self.iface.mainWindow(), 'New Supplemental', str(error))
                                return
                        for a in self.iface.mainWindow().children():
                            if a.objectName() == 'mActionDeselectAll':
                                a.trigger()
                        if not self.vl.startEditing():
                            QMessageBox.warning(self.iface.mainWindow(), 'New Job',
                                                'Could not start editing the layer for drawing.')
                            return
                        add_feature = self.iface.mainWindow().findChild(QAction, 'mActionAddFeature')
                        if add_feature is None or not add_feature.isEnabled():
                            if not self.vl.rollBack():
                                QMessageBox.warning(self.iface.mainWindow(), 'New Job',
                                                    'The drawing tool is unavailable and editing could not be stopped.')
                            else:
                                QMessageBox.warning(self.iface.mainWindow(), 'New Job',
                                                    'The drawing tool is unavailable for this layer.')
                            return
                        self.draw_layer = self.vl
                        self.original_polygon_type_default = None
                        if self.supp_type != 'X':
                            index = self.draw_layer.fields().lookupField('supp_type')
                            self.original_polygon_type_default = (index, self.draw_layer.defaultValueDefinition(index))
                            self.draw_layer.setDefaultValueDefinition(
                                index, QgsDefaultValue(QgsExpression.quotedString(self.supp_type)))
                        config = self.draw_layer.editFormConfig()
                        self.original_form_suppression = config.suppress()
                        config.setSuppress(QgsEditFormConfig.SuppressOn)
                        self.draw_layer.setEditFormConfig(config)
                        self.vl.featureAdded.connect(self.feature_added)
                        add_feature.trigger()
                        self.iface.mapCanvas().mapToolSet.connect(self.cancel_job_drawing)
                        QgsMessageLog.logMessage('READY TO DRAW.', 'sGIS', level=Qgis.Info)
                    else:
                        QgsMessageLog.logMessage('DEBUG: Job creation cancelled before source selection.', 'sGIS', level=Qgis.Info)

            elif msg.clickedButton() is cancel:
                try:
                    self.iface.mapCanvas().selectionChanged.disconnect(self.feature_selected)
                except Exception:
                    pass

        elif pType == 'P':
            self.poly = 2
            self.vl = QgsProject.instance().mapLayersByName('parcels')[0]
            self.iface.setActiveLayer(self.vl)

            reply = QMessageBox.question(self.iface.mainWindow(), 'New Supplemental (Parcel-based)',
                                         'Click OK and select the correct parcel(s) for the new supplemental.',
                                         QMessageBox.StandardButton.Ok, QMessageBox.StandardButton.Cancel)
            if reply == QMessageBox.StandardButton.Ok:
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

    def restore_job_form(self, disconnect_signals=True):
        config = self.draw_layer.editFormConfig()
        config.setSuppress(self.original_form_suppression)
        self.draw_layer.setEditFormConfig(config)
        if self.shared_line_type and self.poly == 0:
            for index, default in self.original_line_defaults.items():
                self.draw_layer.setDefaultValueDefinition(index, default)
        if self.poly == 1 and self.original_polygon_type_default is not None:
            index, default = self.original_polygon_type_default
            self.draw_layer.setDefaultValueDefinition(index, default)
        if disconnect_signals:
            self.draw_layer.featureAdded.disconnect(self.feature_added)
            self.iface.mapCanvas().mapToolSet.disconnect(self.cancel_job_drawing)

    def cancel_job_drawing(self, new_tool, old_tool):
        self.restore_job_form()
        if ((self.shared_line_type and self.poly == 0) or (self.poly == 1 and self.supp_type != 'X')) and self.draw_layer.isEditable():
            if not self.draw_layer.rollBack():
                QMessageBox.critical(self.iface.mainWindow(), 'New Job', 'Could not discard the drawing edit session.')

    def finish_job_drawing(self):
        self.restore_job_form(disconnect_signals=False)
        self.iface.setActiveLayer(self.draw_layer)
        self.iface.actionIdentify().trigger()
        self.select_changed('new', self.poly, self.supp_type)

    def finish_shared_line_drawing(self, feature_id):
        layer = self.draw_layer
        try:
            feature = layer.getFeature(feature_id)
            if not feature.isValid() or feature['feature_type'] != self.shared_line_type or feature['name'] != self.shared_line_name:
                raise RuntimeError('The drawn line does not have the expected type and name. Review or discard the line edit session.')
            layer.selectByIds([feature_id])
            if not layer.commitChanges():
                raise RuntimeError('Could not save the new line: {}. Review the line edit session.'.format('; '.join(layer.commitErrors())))
            selected = layer.selectedFeatures()
            if len(selected) != 1 or not selected[0].isValid():
                raise RuntimeError('The line was saved but could not be identified. Check the line layer before retrying.')
            self.iface.setActiveLayer(layer)
            self.road_selection_layer = layer
            self.road_selection_ids = {selected[0].id()}
            self.iface.messageBar().pushInfo('New Line', 'The line was saved and remains available for other jobs, even if job creation is cancelled.')
            self.select_changed('existing', self.poly, self.supp_type)
        except Exception as error:
            QMessageBox.critical(self.iface.mainWindow(), 'Job creation failed', str(error))

    def feature_added(self, featureAdded):
        if self.poly == 0 and self.shared_line_type:
            self.restore_job_form()
            QTimer.singleShot(0, lambda: self.finish_shared_line_drawing(featureAdded))
        elif self.poly == 1:
            self.draw_layer.featureAdded.disconnect(self.feature_added)
            self.iface.mapCanvas().mapToolSet.disconnect(self.cancel_job_drawing)
            self.draw_layer.selectByIds([featureAdded])
            # Finish the QGIS add-feature command before restoring the form and committing.
            QTimer.singleShot(0, self.finish_job_drawing)
        else:
            layer = self.iface.activeLayer()
            layer.featureAdded.disconnect(self.feature_added)
            layer.selectByIds([featureAdded])
            self.select_changed('new', self.poly, self.supp_type)
        QgsMessageLog.logMessage('SELECTED: ' + str(featureAdded), 'sGIS', level=Qgis.Info)

    def feature_selected(self, changed_layer=None):
        if self.road_selection_layer is not None:
            if changed_layer is not None and changed_layer != self.road_selection_layer:
                return
            selected_ids = set(self.road_selection_layer.selectedFeatureIds())
            if not selected_ids:
                return
            self.iface.mapCanvas().selectionChanged.disconnect(self.feature_selected)
            self.road_selection_ids.update(selected_ids)
            if selected_ids != self.road_selection_ids:
                self.road_selection_layer.selectByIds(list(self.road_selection_ids))
        else:
            self.iface.mapCanvas().selectionChanged.disconnect(self.feature_selected)
        self.select_changed('existing', self.poly, self.supp_type)

    @_job_creation
    def select_changed(self, type, poly, supp):

        activeLayer = self.iface.activeLayer()
        aLayer = activeLayer.name()

        QgsMessageLog.logMessage('supp: ' + str(supp), 'sGIS', level=Qgis.Info)
        value = str(supp or '').strip()
        self.supp_type = SUPPLEMENTAL_TYPE_LABELS.get(value, value)
        if self.supp_type != 'X' and self.supp_type not in SUPPLEMENTAL_TYPES:
            QMessageBox.critical(self.iface.mainWindow(), 'Job creation failed',
                                 'The supplemental type is invalid: {}.'.format(value))
            return

        QgsMessageLog.logMessage('SUPP.: ' + str(supp), 'sGIS', level=Qgis.Info)
        QgsMessageLog.logMessage('SUPP. TYPE: ' + str(type) + ' | ' + str(self.supp_type), 'sGIS', level=Qgis.Info)
        try:
            selected = self.iface.activeLayer().selectedFeatures()
            if not selected:
                raise RuntimeError('No source feature is selected.')
            source = selected[0]
            self.supplemental_multiple_parcels = aLayer == 'parcels' and len(selected) > 1

            if self.shared_line_type and self.supp_type == 'X':
                names = set()
                for line_feature in selected:
                    if line_feature.fields().lookupField('id') < 0 or QgsVariantUtils.isNull(line_feature['id']):
                        raise RuntimeError('A selected line has no ID; the job was not created.')
                    if str(line_feature['feature_type']) != self.shared_line_type:
                        raise RuntimeError('A selected line has an unexpected feature type; the job was not created.')
                    value = line_feature['name']
                    if not QgsVariantUtils.isNull(value) and str(value).strip():
                        names.add(str(value).strip())
                self.street = ', '.join(sorted(names, key=lambda name: (name.casefold(), name))) if names else 'New {} Feature'.format(self.shared_line_type.title())
            elif aLayer == 'new_roads':
                streetname = 'New Road Feature'
                self.street = str(streetname)
            elif aLayer == 'Maine NG911 Roads':
                if self.supp_type == 'X':
                    names = set()
                    for road in selected:
                        if road.fields().lookupField('RDNAME') < 0 or QgsVariantUtils.isNull(road['RDNAME']):
                            raise RuntimeError('A selected road has no RDNAME; the job was not created.')
                        name = str(road['RDNAME']).strip()
                        if not name:
                            raise RuntimeError('A selected road has an empty RDNAME; the job was not created.')
                        names.add(name)
                    self.street = ', '.join(sorted(names, key=lambda name: (name.casefold(), name)))
                else:
                    number = source['SOURCE']
                    streetname = source['RDNAME']
                    self.street = str(str(number) + ' ' + str(streetname))
                    town = source['TOWN']
                    county = source['LCOUNTY']
                    map_bk_lot = source['MAP_LABEL']
                    zip = source['LZIPCODE']
            elif aLayer == 'parcels':
                self.street = 'New Polygon Feature'
                town = source["town"]
                county = source["county"]
                map_bk_lot = source["map_bk_lot"]
            elif aLayer == 'jobs':
                self.street = 'New Polygon Feature' if type == 'new' else source['job_number']
            elif aLayer == 'supplementals':
                self.street = 'New Polygon Feature'
            else:
                self.street = 'New Line Feature'

            if type == 'new':
                layerData = self.vl.dataProvider()
                idx = layerData.fieldNameIndex('supp_type')
                if self.supp_type != 'X' and (idx < 0 or not self.vl.changeAttributeValue(source.id(), idx, self.supp_type)):
                    raise RuntimeError('Could not assign the supplemental type. Review or discard the drawing edit session.')
                if self.supp_type == 'X' and idx >= 0:
                    self.vl.changeAttributeValue(source.id(), idx, self.supp_type)
                self.vl.updateFields()
                if self.supp_type == 'X' and poly == 1:
                    with _job_step('freehand job initial database save'):
                        if not self.vl.commitChanges():
                            raise RuntimeError('Could not save the new job: ' + '; '.join(self.vl.commitErrors()))
                    saved_jobs = self.vl.selectedFeatures()
                    if len(saved_jobs) != 1:
                        raise RuntimeError('Could not identify the newly saved job.')
                    self.created_job_id = saved_jobs[0].id()
                    self.created_layer_id = self.vl.id()
                else:
                    layer = self.iface.activeLayer()
                    if not layer.commitChanges():
                        raise RuntimeError('Could not save the new source feature: ' + '; '.join(layer.commitErrors()))
                    saved_source = layer.selectedFeatures()
                    if len(saved_source) != 1:
                        raise RuntimeError('The source feature was saved, but could not be identified.')
                    self.created_source = (layer.id(), saved_source[0].id())
                    if poly == 1:
                        self.created_job_id = saved_source[0].id()
                        self.created_layer_id = layer.id()

                try:
                    address = self.street
                    if poly == 2:
                        self.objectType = 'polygon'
                    elif poly == 1:
                        self.objectType = 'poly'
                    else:
                        self.objectType = 'line'

                    self.genJobFromLine()
                    self.updateJobGL()

                    self.launchForm()

                    result = self.active_edit()

                    if not result:
                        self.cancel_created_feature()
                        resetLegend()
                        return
                    QgsMessageLog.logMessage('Finalizing...', 'sGIS', level=Qgis.Info)
                    new_job = self.vl.selectedFeatures()[0]
                    job_num = self.created_number(new_job)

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

                    else:
                        self.cancel_created_feature()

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
                elif self.supp_type == 'X' and (aLayer == 'Maine NG911 Roads' or self.shared_line_type):
                    self.objectType = 'line_35ft' if self.shared_line_type in ('utility', 'easement') else 'road_35ft'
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
                            msg.exec()
                            msg.deleteLater()
                            QGuiApplication.restoreOverrideCursor()

                            if msg.clickedButton() is create:
                                self.genJobFromLine()
                                self.updateJobGL()
                                self.launchForm()
                                result = self.active_edit()

                                if not result:
                                    self.cancel_created_feature()
                                    resetLegend()
                                    return
                                QgsMessageLog.logMessage('Finalizing...', 'sGIS', level=Qgis.Info)

                                self.selectLastFeature(self.iface.activeLayer())
                                new_job = self.vl.selectedFeatures()[0]
                                job_num = self.created_number(new_job)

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
                                    self.cancel_created_feature()

                                resetLegend()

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
                                return

                        except Exception as e:
                            QMessageBox.critical(self.iface.mainWindow(), 'Job creation failed', str(e))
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
                        QGuiApplication.setOverrideCursor(Qt.CursorShape.ArrowCursor)
                        msg.exec()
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
                            if not result:
                                self.cancel_created_feature()
                                return

                            QgsMessageLog.logMessage('Finalizing...', 'sGIS', level=Qgis.Info)

                            self.selectLastFeature(self.iface.activeLayer())

                            new_job = self.vl.selectedFeatures()[0]
                            job_num = self.created_number(new_job)

                    # <EXISTING.LINE.JOB>
                    else:
                        msg = QMessageBox()
                        msg.setWindowTitle('New Line/Polyline Job')
                        if self.objectType in ('road_35ft', 'line_35ft') and self.supp_type == 'X':
                            label = self.shared_line_type or 'road'
                            msg.setText('{} {} feature(s) selected: {}. Continue?'.format(len(selected), label, address))
                            more_label = 'Select Additional Feature(s)'
                        else:
                            msg.setText(address + ' has been selected. Continue?')
                            more_label = 'Refine Selection'
                        create = msg.addButton('Create Job', QMessageBox.AcceptRole)
                        more = msg.addButton(more_label, QMessageBox.AcceptRole)
                        cancel = msg.addButton('Cancel', QMessageBox.RejectRole)
                        msg.setDefaultButton(create)
                        QGuiApplication.setOverrideCursor(Qt.CursorShape.ArrowCursor)
                        msg.exec()
                        msg.deleteLater()
                        QGuiApplication.restoreOverrideCursor()

                        if msg.clickedButton() is create:

                            if self.objectType in ('road_35ft', 'line_35ft') and self.supp_type == 'X':
                                log_road_job_stage('Create Job clicked; starting creation.')
                            self.genJobFromLine()
                            if self.objectType in ('road_35ft', 'line_35ft') and self.supp_type == 'X':
                                log_road_job_stage('Starting location and attribute updates.')
                            self.updateJobGL()
                            if self.objectType in ('road_35ft', 'line_35ft') and self.supp_type == 'X':
                                log_road_job_stage('Preparing the job form.')
                            self.launchForm()

                            result = self.active_edit()
                            if not result:
                                self.cancel_created_feature()
                                resetLegend()
                                return
                            QgsMessageLog.logMessage('Finalizing...', 'sGIS', level=Qgis.Info)

                            self.selectLastFeature(self.iface.activeLayer())
                            new_job = self.vl.selectedFeatures()[0]
                            job_num = self.created_number(new_job)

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
                                self.cancel_created_feature()

                            resetLegend()

                        elif msg.clickedButton() is more:
                            if self.objectType in ('road_35ft', 'line_35ft') and self.supp_type == 'X':
                                self.iface.actionSelectFreehand().trigger()
                                self.iface.mapCanvas().selectionChanged.connect(self.feature_selected)
                            else:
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

    @_job_step('source geometry preparation and feature creation')
    def genJobFromLine(self):

        # count features / merge if necessary.
        vLayer = self.iface.activeLayer()
        feats_count = vLayer.selectedFeatureCount()
        # QgsMessageLog.logMessage('XX FEATURE COUNT: ' + str(feats_count) + ' | ' + str(self.supp_type),
        #                          'sGIS', level=Qgis.Info)
        if self.objectType in ('road_35ft', 'line_35ft') and self.supp_type == 'X':
            self.create_road_job(vLayer)
        elif self.poly == 0:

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
            self.paste_created_feature(self.vl)
            layer2 = QgsProject.instance().mapLayersByName('output')[0]
            QgsProject.instance().removeMapLayer(layer2.id())

        elif self.poly == 2:
            parcels = vLayer
            parcel_ids = set(parcels.selectedFeatureIds())
            supplementals = QgsProject.instance().mapLayersByName('supplementals')[0]
            if not parcel_ids:
                raise RuntimeError('Select at least one parcel for the new supplemental.')
            if supplementals.isEditable():
                raise RuntimeError('Save or discard existing supplemental edits before creating a supplemental.')
            if not parcels.crs().isValid():
                raise RuntimeError('The parcels layer coordinate system is invalid.')

            self.iface.actionCopyFeatures().trigger()
            self.tmpLayer = QgsVectorLayer('MultiPolygon', 'tmp_merge', 'memory')
            self.tmpLayer.setCrs(parcels.crs())
            if not self.tmpLayer.isValid():
                raise RuntimeError('Could not create the temporary parcel merge layer.')
            QgsProject.instance().addMapLayer(self.tmpLayer)
            try:
                provider = self.tmpLayer.dataProvider()
                fields = [QgsField(field) for field in parcels.fields()]
                for field in fields:
                    if field.name() == 'map_bk_lot':
                        field.setLength(0)
                if not provider.addAttributes(fields):
                    raise RuntimeError('Could not copy parcel fields to the temporary merge layer.')
                self.tmpLayer.updateFields()
                if self.tmpLayer.fields().lookupField('supp_type') < 0:
                    if not provider.addAttributes([QgsField('supp_type', QVariant.String)]):
                        raise RuntimeError('Could not add the supplemental type field to the temporary merge layer.')
                    self.tmpLayer.updateFields()

                self.iface.setActiveLayer(self.tmpLayer)
                if not self.tmpLayer.startEditing():
                    raise RuntimeError('Could not start editing the temporary parcel merge layer.')
                self.iface.actionPasteFeatures().trigger()
                added_ids = list(self.tmpLayer.editBuffer().addedFeatures())
                if len(added_ids) != len(parcel_ids):
                    raise RuntimeError('Expected {} pasted parcel(s), but found {}; no supplemental was saved.'.format(
                        len(parcel_ids), len(added_ids)))
                self.tmpLayer.selectByIds(added_ids)
                if len(added_ids) > 1:
                    merge_parcel_features(self.tmpLayer, self.tmpLayer.selectedFeatures(), parcels, parcel_ids, supplementals)
                if not self.tmpLayer.commitChanges():
                    raise RuntimeError('Could not save the temporary parcel merge: ' + '; '.join(self.tmpLayer.commitErrors()))
                self.selectLastFeature(self.tmpLayer)
                self.vl = self.tmpLayer
                self.updateAttribute(self.tmpLayer.selectedFeatures()[0], 'supp_type', str(self.supp_type))
                self.iface.actionCopyFeatures().trigger()

                self.vl = supplementals
                self.iface.setActiveLayer(self.vl)
                self.paste_created_feature(self.vl)
            finally:
                if self.iface.activeLayer() == self.tmpLayer:
                    self.iface.setActiveLayer(parcels)
                QgsProject.instance().removeMapLayer(self.tmpLayer.id())

            self.iface.actionIdentify().trigger()

        else:
            # nothing to do - not a line
            pass

    @_job_step('line selection, corridor buffering and initial save')
    def create_road_job(self, roads):
        log_road_job_stage('Retrieving the selected roads.')
        selected = roads.selectedFeatures()
        if not selected:
            raise RuntimeError('Select at least one line feature for the new job.')
        line_ids = {int(feature['id']) for feature in selected} if self.shared_line_type else set()
        if self.shared_line_type and len(line_ids) != len(selected):
            raise RuntimeError('Selected line features must have distinct IDs.')
        log_road_job_stage('Preparing the corridor for {} line feature(s).'.format(len(selected)))
        jobs = QgsProject.instance().mapLayersByName('jobs')[0]
        if jobs.isEditable():
            raise RuntimeError('Save or discard existing jobs edits before creating a road job.')
        require_clean_postgres_edits()
        project = QgsProject.instance()
        buffer_crs = QgsCoordinateReferenceSystem('ESRI:102683')
        if not roads.crs().isValid() or not jobs.crs().isValid() or not buffer_crs.isValid():
            raise RuntimeError('The roads, jobs or buffer coordinate system is invalid.')
        with _job_step('line reprojection, union and 35-foot corridor buffer'):
            geometries = []
            transform = QgsCoordinateTransform(roads.crs(), buffer_crs, project)
            for road in selected:
                geometry = QgsGeometry(road.geometry())
                if geometry.isEmpty() or not geometry.isGeosValid():
                    raise RuntimeError('A selected road geometry is empty or invalid; the job was not created.')
                geometry.transform(transform)
                geometries.append(geometry)
            geometry = geometries[0] if len(geometries) == 1 else QgsGeometry.unaryUnion(geometries)
            if geometry.isNull() or geometry.isEmpty():
                raise RuntimeError('Could not merge the selected road geometries: ' + geometry.lastError())
            corridor = geometry.buffer(35, 32)
            if corridor.isEmpty() or not corridor.isGeosValid():
                raise RuntimeError('Could not create a valid 35-foot road corridor.')
            corridor.transform(QgsCoordinateTransform(buffer_crs, jobs.crs(), project))
            if QgsWkbTypes.isMultiType(jobs.wkbType()):
                corridor.convertToMultiType()
            elif corridor.isMultipart():
                raise RuntimeError('The road corridor is multipart but the jobs layer is single-part.')
        fields = jobs.fields()
        attrs = {}
        for name, value in (('object_type', self.objectType), ('locus_addr', self.street)):
            index = fields.lookupField(name)
            if index < 0:
                raise RuntimeError('The jobs layer is missing the {} field.'.format(name))
            if fields.at(index).length() > 0 and len(value) > fields.at(index).length():
                raise RuntimeError('The {} value exceeds the jobs field length.'.format(name))
            attrs[index] = value
        log_road_job_stage('Creating the jobs feature.')
        if not jobs.startEditing():
            raise RuntimeError('Could not start editing the jobs layer.')
        feature = QgsVectorLayerUtils.createFeature(jobs, corridor, attrs)
        if not jobs.addFeature(feature):
            error = jobs.dataProvider().lastError() or 'no provider details'
            if not jobs.rollBack():
                raise RuntimeError('Could not add the road job or discard its edit session: {}.'.format(error))
            raise RuntimeError('Could not add the road job: {}.'.format(error))
        jobs.selectByIds([feature.id()])
        log_road_job_stage('Saving the jobs feature.')
        with _job_step('corridor job initial database save'):
            if not jobs.commitChanges():
                raise RuntimeError('Could not save the road job: {}. Review the jobs edit session before retrying.'.format(
                    '; '.join(jobs.commitErrors())))
        log_road_job_stage('Saved; identifying the jobs feature.')
        saved = jobs.selectedFeatures()
        if len(saved) != 1 or not jobs.getFeature(saved[0].id()).isValid():
            raise RuntimeError('The road job was saved but could not be identified; check jobs before retrying.')
        self.created_layer_id = jobs.id()
        self.created_job_id = saved[0].id()
        self.vl = jobs
        self.iface.setActiveLayer(jobs)
        if line_ids:
            try:
                self.save_job_lines(jobs, saved[0], line_ids)
            except Exception as error:
                raise RuntimeError('The job and linework remain saved, but linking job {} to line IDs {} failed: {}. Check public.job_lines before retrying.'.format(
                    saved[0]['job_id'], sorted(line_ids), error)) from error

    @_job_step('source line links save and verification')
    def save_job_lines(self, jobs, job, line_ids):
        if jobs.providerType() != 'postgres' or QgsVariantUtils.isNull(job['job_id']):
            raise RuntimeError('A PostgreSQL jobs layer and saved job_id are required.')
        require_clean_postgres_edits()
        provider = QgsProviderRegistry.instance().providerMetadata('postgres')
        if provider is None:
            raise RuntimeError('The PostgreSQL provider is unavailable.')
        uri = QgsDataSourceUri(jobs.dataProvider().dataSourceUri())
        connection = provider.createConnection(uri.connectionInfo(False), {})
        if connection is None:
            raise RuntimeError('Could not connect to the jobs database.')
        job_id = int(job['job_id'])
        values = ', '.join('({}, {})'.format(job_id, line_id) for line_id in sorted(line_ids))
        inserted = connection.executeSql(
            'INSERT INTO public.job_lines (job_id, line_id) VALUES {} RETURNING line_id'.format(values))
        actual = {int(row[0]) for row in inserted}
        if actual != line_ids:
            raise RuntimeError('Expected line IDs {}, but inserted {}.'.format(sorted(line_ids), sorted(actual)))
        saved = connection.executeSql('SELECT line_id FROM public.job_lines WHERE job_id = {}'.format(job_id))
        actual = {int(row[0]) for row in saved}
        if actual != line_ids:
            raise RuntimeError('Expected saved line IDs {}, but found {}.'.format(sorted(line_ids), sorted(actual)))

    def paste_created_feature(self, layer):
        if layer.isEditable():
            raise RuntimeError('Save or discard existing edits on {} before creating a feature.'.format(layer.name()))
        if not layer.startEditing():
            raise RuntimeError('Could not start editing {}.'.format(layer.name()))
        self.iface.actionPasteFeatures().trigger()
        added = list(layer.editBuffer().addedFeatures())
        if len(added) != 1:
            raise RuntimeError('Expected one new feature in {}; found {}. Review or discard its edits.'.format(
                layer.name(), len(added)))
        layer.selectByIds(added)
        if not layer.commitChanges():
            raise RuntimeError('Could not save the new feature in {}: {}'.format(
                layer.name(), '; '.join(layer.commitErrors())))
        selected = layer.selectedFeatureIds()
        if len(selected) != 1:
            raise RuntimeError('The new feature in {} was saved but could not be identified.'.format(layer.name()))
        self.created_layer_id = layer.id()
        self.created_job_id = selected[0]

    @_job_step('job attribute preparation')
    def updateJobGL(self):

        if self.supp_type == 'X':
            self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
            self.iface.setActiveLayer(self.vl)

        else:
            self.vl = QgsProject.instance().mapLayersByName('supplementals')[0]
            self.iface.setActiveLayer(self.vl)

        self.selectLastFeature(self.vl)
        new_job = self.vl.selectedFeatures()[0]

        if self.supp_type != 'X':
            try:
                values = supplemental_location_values(
                    new_job, self.vl, self.iface,
                    multiple_parcels=getattr(self, 'supplemental_multiple_parcels', False), already_saved=True)
                values['object_type'] = self.objectType
                lat_lon = new_job['lat_lon']
                if not QgsVariantUtils.isNull(lat_lon) and str(lat_lon).strip():
                    try:
                        values['lat_lon'] = formatLL(lat_lon)
                    except (NameError, TypeError, ValueError) as error:
                        QgsMessageLog.logMessage('Could not format supplemental lat_lon: {}'.format(error),
                                                 'sGIS', level=Qgis.Warning)
                save_supplemental_location(new_job, self.vl, values)
            except (RuntimeError, ValueError, TypeError) as error:
                raise RuntimeError('The supplemental remains saved, but its location and measurements were not fully updated: {}'.format(error)) from error
            return 0

        lat_lonF = None
        if self.supp_type == 'X':
            if self.objectType in ('road_35ft', 'line_35ft'):
                log_road_job_stage('Calculating and saving the job centroid.')
            new_job = save_job_centroid(new_job, self.vl)
            if self.objectType in ('road_35ft', 'line_35ft'):
                log_road_job_stage('Calculating and saving job measurements.')
            new_job = save_job_measurements(new_job, self.vl)
        else:
            try:
                lat_lon0 = new_job['lat_lon']
                lat_lonF = formatLL(lat_lon0)
            except (KeyError, NameError, TypeError, ValueError) as e:
                QgsMessageLog.logMessage('Could not format lat_lon: {}'.format(e), 'sGIS', level=Qgis.Warning)

        if self.supp_type == 'X':
            new_job = save_job_boundaries(new_job, self.vl, road_job=self.objectType in ('road_35ft', 'line_35ft'))

        if self.supp_type == 'X':
            self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
            self.iface.setActiveLayer(self.vl)
            self.selectLastFeature(self.vl)
        else:
            self.vl = QgsProject.instance().mapLayersByName('supplementals')[0]
            self.iface.setActiveLayer(self.vl)
            self.selectLastFeature(self.vl)

        new_job = self.vl.selectedFeatures()[0]

        if lat_lonF is not None:
            self.updateAttribute(new_job, 'lat_lon', lat_lonF)

        self.updateAttribute(new_job, 'locus_addr', self.street)
        # self.updateAttribute(new_job, 'map_bk_lot', address)
        self.updateAttribute(new_job, 'object_type', self.objectType)

        return 0

    @_job_step('job form, validation and edits (including user time)')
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

        cursor = QGuiApplication.overrideCursor()
        wait_cursor = cursor is not None and cursor.shape() in (Qt.CursorShape.WaitCursor, Qt.CursorShape.BusyCursor)
        if wait_cursor:
            QGuiApplication.setOverrideCursor(Qt.CursorShape.ArrowCursor)
        try:
            if self.objectType in ('road_35ft', 'line_35ft') and self.supp_type == 'X':
                log_road_job_stage('Opening the job form.')
            result = _open_job_form(self.iface, self.iface.activeLayer(), f)
        finally:
            if wait_cursor:
                QGuiApplication.restoreOverrideCursor()
        if not result:
            QgsMessageLog.logMessage('DEBUG: active_edit cancelled.', 'sGIS', level=Qgis.Info)
            return 0

        if self.supp_type == 'X':
            if self.poly == 1 or self.objectType in ('road_35ft', 'line_35ft'):
                jobs = QgsProject.instance().mapLayersByName('jobs')[0]
                contacts = QgsProject.instance().mapLayersByName('contacts')[0]
                with _job_step('final job and contacts database saves'):
                    for layer in (jobs, contacts):
                        if layer.isEditable() and not layer.commitChanges():
                            raise RuntimeError('The job remains saved, but {} edits could not be saved: {}'.format(
                                layer.name(), '; '.join(layer.commitErrors())))
                self.contacts_edit_started = False
                if self.created_layer_id != jobs.id() or self.created_job_id is None:
                    raise RuntimeError('The saved job could not be identified; abutters were not generated.')
                saved_job = jobs.getFeature(self.created_job_id)
                if not saved_job.isValid():
                    raise RuntimeError('The saved job could not be identified; abutters were not generated.')
                expected_type = 'poly' if self.poly == 1 else self.objectType
                if str(saved_job['object_type']).strip().lower() != expected_type:
                    raise RuntimeError('The job remains saved, but its object_type is not {}; '
                                       'abutters were not generated. Correct the job type before retrying.'.format(
                                           expected_type))
                jobs.selectByIds([self.created_job_id])
                self.vl = jobs
                self.iface.setActiveLayer(jobs)
            QgsMessageLog.logMessage('START ABUTTERS...', 'sGIS', level=Qgis.Info)
            self.abutters_dialog = sgis_abutters(self.iface)
            try:
                with _job_step('abutter generation'):
                    self.abutters_dialog.run()
            except Exception as error:
                if self.objectType in ('road_35ft', 'line_35ft'):
                    raise RuntimeError('The corridor job remains saved, but abutter generation failed: {}. '
                                       'Select the saved job to retry.'.format(error)) from error
                raise
            QgsMessageLog.logMessage('END ABUTTERS...', 'sGIS', level=Qgis.Info)
        else:
            pass

        # if self.supp_type == 'X':
        #     self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
        #     self.iface.setActiveLayer(self.vl)
        # else:
        #     self.vl = QgsProject.instance().mapLayersByName('supplementals')[0]
        #     self.iface.setActiveLayer(self.vl)

        if self.iface.activeLayer().isEditable():
            if not self.iface.activeLayer().commitChanges():
                raise RuntimeError('Could not save edits: ' + '; '.join(self.iface.activeLayer().commitErrors()))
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
            QGuiApplication.setOverrideCursor(Qt.CursorShape.ArrowCursor)
            msg.exec()
            msg.deleteLater()
            QGuiApplication.restoreOverrideCursor()

            if msg.clickedButton() in (road, utility, easement):
                self.objectType = 'road' if msg.clickedButton() is road else ('utility' if msg.clickedButton() is utility else 'easement')
                use_shared = self.type == 'new' or self.objectType != 'road'
                if self.objectType == 'road' and self.type == 'existing':
                    source = QMessageBox(self.iface.mainWindow())
                    source.setWindowTitle('Road Source')
                    source.setText('Select roads from which layer?')
                    ng911 = source.addButton('Maine NG911 Roads', QMessageBox.AcceptRole)
                    saved = source.addButton('Saved New Roads', QMessageBox.AcceptRole)
                    source.addButton('Cancel', QMessageBox.RejectRole)
                    source.exec()
                    if source.clickedButton() is ng911:
                        use_shared = False
                    elif source.clickedButton() is saved:
                        use_shared = True
                    else:
                        return None
                if use_shared:
                    self.shared_line_type = self.objectType
                    self.vl = self.shared_line_layer(self.objectType)
                else:
                    layers = QgsProject.instance().mapLayersByName('Maine NG911 Roads')
                    if len(layers) != 1 or not isinstance(layers[0], QgsVectorLayer) or not layers[0].isValid():
                        raise RuntimeError('Exactly one valid Maine NG911 Roads layer is required.')
                    self.vl = layers[0]
                self.iface.setActiveLayer(self.vl)
                return self.objectType

            elif msg.clickedButton() is cancel:
                return None

    def shared_line_layer(self, feature_type):
        jobs_layers = QgsProject.instance().mapLayersByName('jobs')
        if len(jobs_layers) != 1 or not jobs_layers[0].isValid() or jobs_layers[0].providerType() != 'postgres':
            raise RuntimeError('Exactly one valid PostgreSQL jobs layer is required for shared lines.')
        jobs = jobs_layers[0]
        uri = QgsDataSourceUri(jobs.dataProvider().dataSourceUri())
        provider = QgsProviderRegistry.instance().providerMetadata('postgres')
        if provider is None:
            raise RuntimeError('The PostgreSQL provider is unavailable.')
        connection = provider.createConnection(uri.connectionInfo(False), {})
        if connection is None:
            raise RuntimeError('Could not connect to the jobs database.')
        try:
            connection.executeSql('SELECT job_id, line_id FROM public.job_lines LIMIT 0')
        except Exception as error:
            raise RuntimeError('Could not access public.job_lines. Run the shared line setup script and check permissions: {}'.format(error)) from error
        uri.setDataSource('public', 'line_features', 'geometry', "\"feature_type\" = '{}'".format(feature_type), 'id')
        uri.setWkbType(QgsWkbTypes.MultiLineString)
        layer_name = {'road': 'sGIS New Roads', 'utility': 'sGIS Utilities', 'easement': 'sGIS Easements'}[feature_type]
        layers = QgsProject.instance().mapLayersByName(layer_name)
        if layers:
            if len(layers) != 1 or not isinstance(layers[0], QgsVectorLayer) or not layers[0].isValid():
                raise RuntimeError('The {} layer is ambiguous or invalid.'.format(layer_name))
            existing_uri = QgsDataSourceUri(layers[0].dataProvider().dataSourceUri())
            if (layers[0].providerType() != 'postgres' or existing_uri.connectionInfo(False) != uri.connectionInfo(False)
                    or existing_uri.schema() != 'public' or existing_uri.table() != 'line_features'
                    or existing_uri.geometryColumn() != 'geometry' or existing_uri.keyColumn() != 'id'
                    or existing_uri.sql() != uri.sql()):
                raise RuntimeError('The {} layer does not match the expected shared line source and filter.'.format(layer_name))
            layer = layers[0]
        else:
            layer = QgsVectorLayer(uri.uri(False), layer_name, 'postgres')
            if not layer.isValid():
                raise RuntimeError('Could not open public.line_features. Run the shared line setup script and check permissions.')
        missing = [name for name in ('id', 'feature_type', 'name') if layer.fields().lookupField(name) < 0]
        if missing:
            raise RuntimeError('The shared line layer is missing fields: {}.'.format(', '.join(missing)))
        if QgsWkbTypes.geometryType(layer.wkbType()) != QgsWkbTypes.LineGeometry:
            raise RuntimeError('The {} layer does not have line geometry.'.format(layer_name))
        if not layers:
            QgsProject.instance().addMapLayer(layer)
        return layer

    def updateAttribute(self, job, attVar, attVal):
        layer = self.vl
        if self.objectType in ('road_35ft', 'line_35ft') and self.supp_type == 'X':
            log_road_job_stage('Saving {}.'.format(attVar))
        idx = layer.fields().lookupField(attVar)
        if idx < 0:
            raise RuntimeError('Cannot update {}: field {} is unavailable.'.format(layer.name(), attVar))
        if layer.isEditable() or not layer.startEditing():
            raise RuntimeError('Could not start a separate edit session on {} to update {}.'.format(
                layer.name(), attVar))
        if not layer.changeAttributeValue(job.id(), idx, attVal):
            if not layer.rollBack():
                raise RuntimeError('Could not update {} or discard edits on {}.'.format(attVar, layer.name()))
            raise RuntimeError('Could not update {} on {}.'.format(attVar, layer.name()))
        if not layer.commitChanges():
            raise RuntimeError('Could not save {} on {}: {}'.format(
                attVar, layer.name(), '; '.join(layer.commitErrors())))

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
            'END_CAP_STYLE': 0 if self.supp_type != 'X' else 2,
            'JOIN_STYLE': 0,
            'MITER_LIMIT': 2,
            'SEGMENTS': 32 if self.supp_type != 'X' else 5,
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
        self.fb = QgsProcessingFeedback()
        iLayer = 'jobs' if self.supp_type == 'X' else 'supplementals'
        output = processing.run("native:extractbylocation", {
            'INPUT': sInputLayer,
            'INTERSECT': QgsProcessingFeatureSourceDefinition(iLayer, True),
            'OUTPUT': 'memory:output',
            'PREDICATE': [0]}, feedback=self.fb)['OUTPUT']
        features = list(output.getFeatures(QgsFeatureRequest().setLimit(2)))
        if len(features) != 1:
            raise RuntimeError('Expected one matching feature in {}; found {}.'.format(sInputLayer, len(features)))
        value = features[0][sInputAttribute]
        if QgsVariantUtils.isNull(value):
            return None
        return str(value)

    @_job_step('form layer preparation')
    def launchForm(self):
        QgsMessageLog.logMessage('Launching form for editing...', 'sGIS', level=Qgis.Info)

        if self.supp_type == 'X':
            contacts = QgsProject.instance().mapLayersByName('contacts')[0]
            jobs = QgsProject.instance().mapLayersByName('jobs')[0]
            if jobs.isEditable() or contacts.isEditable():
                raise RuntimeError('Save or discard existing jobs and contacts edits before opening the job form.')
            self.vl = jobs
            self.iface.setActiveLayer(jobs)
            if not jobs.startEditing():
                raise RuntimeError('Could not start editing jobs.')
            if not contacts.isEditable() and not contacts.startEditing():
                if jobs.isEditable() and not jobs.rollBack():
                    raise RuntimeError('Could not start contacts editing or stop the jobs edit session.')
                raise RuntimeError('Could not start editing contacts.')
            self.contacts_edit_started = True
            if not jobs.isEditable():
                if contacts.isEditable() and not contacts.rollBack():
                    raise RuntimeError('Jobs editing stopped and the contacts edit session could not be stopped.')
                self.contacts_edit_started = False
                raise RuntimeError('The jobs edit session stopped while starting contacts editing.')
            self.iface.actionIdentify().trigger()
        else:
            self.vl = QgsProject.instance().mapLayersByName('supplementals')[0]
            self.iface.setActiveLayer(self.vl)
            if self.vl.isEditable() or not self.vl.startEditing():
                raise RuntimeError('Could not start a separate supplementals edit session.')

    def created_number(self, feature):
        field = 'job_number' if self.supp_type == 'X' else 'supp_number'
        index = feature.fields().lookupField(field)
        if index < 0 or QgsVariantUtils.isNull(feature[index]):
            QgsMessageLog.logMessage('The saved feature has no {} value.'.format(field), 'sGIS', level=Qgis.Warning)
            return '(unavailable)'
        return str(feature[index])

    def cancel_created_feature(self):
        layer = QgsProject.instance().mapLayer(self.created_layer_id) if self.created_layer_id else None
        if layer is None or self.created_job_id is None:
            raise RuntimeError('Cannot identify the created feature; no features were deleted.')
        if self.contacts_edit_started:
            contacts = QgsProject.instance().mapLayersByName('contacts')[0]
            if contacts.isEditable() and not contacts.rollBack():
                raise RuntimeError('Could not discard the contacts edit session.')
            self.contacts_edit_started = False
        if layer.isEditable() and not layer.rollBack():
            raise RuntimeError('Could not discard edits to the created feature.')
        if not layer.startEditing():
            raise RuntimeError('Could not start editing to remove the cancelled feature.')
        if not layer.deleteFeature(self.created_job_id):
            layer.rollBack()
            raise RuntimeError('Could not remove the cancelled feature.')
        if not layer.commitChanges():
            raise RuntimeError('Could not save removal of the cancelled feature: ' + '; '.join(layer.commitErrors()))
        if self.created_source and self.created_source != (self.created_layer_id, self.created_job_id):
            source = QgsProject.instance().mapLayer(self.created_source[0])
            if source is None or source.isEditable() or not source.startEditing():
                raise RuntimeError('The cancelled feature was removed, but its source could not be removed safely.')
            if not source.deleteFeature(self.created_source[1]):
                source.rollBack()
                raise RuntimeError('The cancelled feature was removed, but its source could not be removed.')
            if not source.commitChanges():
                raise RuntimeError('Could not save removal of the source feature: ' + '; '.join(source.commitErrors()))
        self.iface.setActiveLayer(layer)
        QgsMessageLog.logMessage('Creation cancelled; only the newly created feature was removed.', 'sGIS', level=Qgis.Info)

    def selectLastFeature(self, layer):

        if self.created_job_id is not None and layer.id() == self.created_layer_id:
            if not layer.getFeature(self.created_job_id).isValid():
                raise RuntimeError('The newly created feature could not be found.')
            layer.selectByIds([self.created_job_id])
            return

        selected = layer.selectedFeatureIds()
        if len(selected) == 1:
            return
        features = list(layer.getFeatures(QgsFeatureRequest().setLimit(2)))
        if len(features) != 1:
            raise RuntimeError('Cannot identify a unique feature in {}.'.format(layer.name()))
        layer.selectByIds([features[0].id()])


class sgis_editJob(object):

    def __init__(self, iface):
        self.iface = iface
        self.waiting_for_selection = False

    def initGui(self):

        self.action = QAction("Edit Job", self.iface.mainWindow())
        self.action.triggered.connect(self.run)
        self.action.trigger()

    def start_selection(self):
        self.iface.actionSelect().trigger()
        canvas = self.iface.mapCanvas()
        canvas.selectionChanged.connect(self.select_changed)
        canvas.mapToolSet.connect(self.stop_selection)
        self.waiting_for_selection = True

    def stop_selection(self, *args):
        if self.waiting_for_selection:
            self.waiting_for_selection = False
            canvas = self.iface.mapCanvas()
            canvas.selectionChanged.disconnect(self.select_changed)
            canvas.mapToolSet.disconnect(self.stop_selection)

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
            msg.exec()
            msg.deleteLater()
            if msg.clickedButton() is cont:
                self.start_selection()
            return
        else:
            parcel = self.iface.activeLayer().selectedFeatures()[0]
            jobNo = parcel["job_number"]

            msg = QMessageBox()
            msg.setWindowTitle('Selection')
            msg.setText(str(jobNo) + ' is selected.  Do you want to edit that selection or choose a '
                                           'new selection?')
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
                msg.setWindowTitle('Selection')
                msg.setText('Choose the job you wish to edit and click OK to proceed.')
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
                            QgsMessageLog.logMessage('Job editing starting...', 'sGIS', level=Qgis.Info)
                            self.start_selection()
                elif msg.clickedButton() is cancel:
                    QgsMessageLog.logMessage('DEBUG: Job editing cancelled.', 'sGIS', level=Qgis.Info)

            elif msg.clickedButton() is cancel:
                QgsMessageLog.logMessage('DEBUG: Job editing cancelled.', 'sGIS', level=Qgis.Info)

    def select_changed(self, changed_layer=None):
        if changed_layer is not None and changed_layer != self.vl:
            return
        if self.iface.activeLayer() != self.vl:
            return
        selected = self.vl.selectedFeatures()
        if not selected:
            return
        self.stop_selection()

        try:
            parcel = selected[0]
            jobNo = parcel["job_number"]

            msg = QMessageBox()
            msg.setWindowTitle('SOURCE Job')
            msg.setText('JobNo: ' + jobNo + ' has been selected. Continue?')
            edit = msg.addButton('Select Job', QMessageBox.AcceptRole)
            cancel = msg.addButton('Cancel', QMessageBox.RejectRole)
            msg.setDefaultButton(edit)
            QGuiApplication.setOverrideCursor(Qt.CursorShape.ArrowCursor)
            msg.exec()
            msg.deleteLater()
            QGuiApplication.restoreOverrideCursor()
            if msg.clickedButton() is edit:

                QgsMessageLog.logMessage('Launching form...', 'sGIS', level=Qgis.Info)
                contacts = QgsProject.instance().mapLayersByName('contacts')[0]
                for layer in (self.vl, contacts):
                    if not layer.isEditable() and not layer.startEditing():
                        raise RuntimeError('Could not start editing the {} layer.'.format(layer.name()))
                edited = self.active_edit(parcel.id())
                if edited:
                    if contacts.isEditable() and not contacts.commitChanges():
                        raise RuntimeError('Could not save contact changes: ' + '; '.join(contacts.commitErrors()))
                    QgsMessageLog.logMessage('JobNo:' + parcel["job_number"] + ' has been modified and saved.',
                                             'sGIS', level=Qgis.Info)

                self.iface.setActiveLayer(self.vl)
                self.iface.actionIdentify().trigger()
                resetLegend()

            elif msg.clickedButton() is cancel:
                QgsMessageLog.logMessage('DEBUG: Job editing cancelled.', 'sGIS', level=Qgis.Info)
                return
            else:
                    QgsMessageLog.logMessage('DEBUG: Job editing cancelled.', 'sGIS', level=Qgis.Info)
        except Exception as e:
            QgsMessageLog.logMessage('EXCEPTION: ' + str(e), 'sGIS', level=Qgis.Warning)
            QMessageBox.critical(self.iface.mainWindow(), 'Edit Job', str(e))

    def active_edit(self, feature_id):

        try:
            self.iface.setActiveLayer(self.vl)
            f = self.vl.getFeature(feature_id)
            if not f.isValid():
                raise RuntimeError('The selected job is no longer available for editing.')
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

            QGuiApplication.setOverrideCursor(Qt.CursorShape.ArrowCursor)
            try:
                accepted = self.iface.openFeatureForm(self.iface.activeLayer(), f, False, True)
            finally:
                QGuiApplication.restoreOverrideCursor()
            if not accepted:
                QgsMessageLog.logMessage('Job editing cancelled.', 'sGIS', level=Qgis.Info)
                return False
            QgsMessageLog.logMessage('llF: ' + lat_lon, 'sGIS', level=Qgis.Info)

            QgsMessageLog.logMessage('Saving changes...', 'sGIS', level=Qgis.Info)

        except Exception as e:
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            QMessageBox.critical(self.iface.mainWindow(), "EXCEPTION",
                                 "Details: " + str(exc_type) + ' ' + str(fname) + ' ' + str(
                                     exc_tb.tb_lineno) + ' ' + str(e))
            return

        self.iface.setActiveLayer(self.vl)
        if self.vl.isEditable() and not self.vl.commitChanges():
            QMessageBox.critical(self.iface.mainWindow(), 'Edit Job',
                                 'Could not save job changes: ' + '; '.join(self.vl.commitErrors()))
            return False
        return True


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
            job = self.iface.activeLayer().selectedFeatures()[0]
            jobNo = job["job_number"]
            msg = QMessageBox()
            msg.setWindowTitle('SELECT Job')
            msg.setText(str(jobNo) + ' is selected. Do you want to move that selection or choose a new selection?')
            cont = msg.addButton('Continue', QMessageBox.AcceptRole)
            new = msg.addButton('New Selection', QMessageBox.AcceptRole)
            cancel = msg.addButton('Cancel', QMessageBox.RejectRole)
            msg.setDefaultButton(cont)
            msg.exec()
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
                msg.exec()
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
            jobNo = job["job_number"]

            msg = QMessageBox()
            msg.setWindowTitle('SOURCE Job')
            msg.setText('JobNo: ' + jobNo + ' has been selected. Continue?')
            edit = msg.addButton('Select Job', QMessageBox.AcceptRole)
            cancel = msg.addButton('Cancel', QMessageBox.RejectRole)
            msg.setDefaultButton(edit)
            QGuiApplication.setOverrideCursor(Qt.CursorShape.ArrowCursor)
            msg.exec()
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
            self.job_number = self.oldF['job_number']
            self.featureType = self.oldF['object_type']
            self.attrs = self.oldF.attributes()

            QGuiApplication.setOverrideCursor(Qt.CursorShape.ArrowCursor)
            QGuiApplication.restoreOverrideCursor()
            QgsMessageLog.logMessage('SOURCE: ' + self.job_number + ' has been selected.', 'sGIS', level=Qgis.Info)

            self.vl = QgsProject.instance().mapLayersByName('parcels')[0]
            self.iface.setActiveLayer(self.vl)

            reply = QMessageBox.question(self.iface.mainWindow(), 'DESTINATION:',
                                         'Click OK and select the destination for the moved job.',
                                         QMessageBox.StandardButton.Ok, QMessageBox.StandardButton.Cancel)

            if reply == QMessageBox.StandardButton.Ok:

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
            QGuiApplication.setOverrideCursor(Qt.CursorShape.ArrowCursor)
            msg.exec()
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

                QgsMessageLog.logMessage('Moving a job without resetting the database sequence.',
                                         'sGIS', level=Qgis.Info)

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
            if self.vl.isEditable() or not self.vl.startEditing():
                raise RuntimeError('Save or discard existing jobs edits before moving a job.')
            self.iface.actionPasteFeatures().trigger()
            self.iface.mainWindow().findChild(QAction, 'mActionMergeFeatures').trigger()
            added = list(self.vl.editBuffer().addedFeatures())
            if len(added) != 1:
                raise RuntimeError('Expected one destination feature after merging; review or discard jobs edits.')
            self.vl.selectByIds(added)
            if not self.vl.commitChanges():
                raise RuntimeError('Could not save the destination feature: ' + '; '.join(self.vl.commitErrors()))
            saved = self.vl.selectedFeatures()
            if len(saved) != 1:
                raise RuntimeError('The destination feature was saved but could not be identified.')
            self.newF = saved[0]
            self.iface.messageBar().clearWidgets()

            job_no2 = self.newF['job_number']
            lat_lon = self.newF['lat_lon']
            job_id2 = self.newF['job_id']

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

                job_database_id = self.oldF['job_id']
                job_number = self.oldF['job_number']
                self.job_id = self.oldF.id()
                self.vl = QgsProject.instance().mapLayersByName('contacts')[0]
                self.iface.setActiveLayer(self.vl)
                dataProvider = self.vl.dataProvider()
                self.vl.setSubsetString("jobs_id = '{}' ".format(job_database_id))

                self.iface.activeLayer().selectAll()

                for c in self.vl.selectedFeatures():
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

                cursor.execute('DELETE FROM abutters WHERE referrerj = %s', (job_number,))
                connection.commit()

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



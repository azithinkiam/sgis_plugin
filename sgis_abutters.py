#ABUTTERS
import processing
import time
from qgis.core import (
    Qgis, QgsCoordinateReferenceSystem, QgsCoordinateTransform, QgsDataSourceUri,
    QgsExpression, QgsFeatureRequest, QgsField, QgsGeometry, QgsMessageLog, QgsProcessingContext,
    QgsProcessingFeedback, QgsProject, QgsProviderRegistry, QgsRelation, QgsVariantUtils,
    QgsVectorLayer, QgsVectorLayerUtils, QgsWkbTypes,
)
from qgis.gui import QgsRubberBand
from qgis.PyQt.QtCore import QVariant
from qgis.PyQt.QtGui import QColor
from .sgis_utils import resetLegend


def require_clean_postgres_edits():
    editing = [layer.name() for layer in QgsProject.instance().mapLayers().values()
               if isinstance(layer, QgsVectorLayer) and layer.providerType() == 'postgres' and layer.isEditable()]
    if editing:
        raise RuntimeError('Save or discard PostgreSQL layer edits before proceeding: {}.'.format(', '.join(editing)))


def job_parcels_layer(jobs, require_composite_key=False):
    if jobs.providerType() != 'postgres':
        raise RuntimeError('The jobs layer must use PostgreSQL to access public.job_parcels.')
    jobs_uri = QgsDataSourceUri(jobs.dataProvider().dataSourceUri())
    uri = QgsDataSourceUri(jobs_uri.connectionInfo(False))
    uri.setDataSource('public', 'job_parcels', '', '')
    layer = QgsVectorLayer(uri.uri(False), 'job_parcels', 'postgres')
    if not layer.isValid():
        raise RuntimeError('Could not open public.job_parcels using the jobs layer connection.')
    if any(layer.fields().indexFromName(name) < 0 for name in ('job_id', 'parcel_id')):
        raise RuntimeError('public.job_parcels must contain job_id and parcel_id fields.')
    if require_composite_key:
        key_fields = {layer.fields().at(index).name() for index in layer.primaryKeyAttributes()}
        if key_fields != {'job_id', 'parcel_id'}:
            raise RuntimeError('Cannot safely replace job parcel links: QGIS did not identify the '
                               '(job_id, parcel_id) composite primary key. Check public.job_parcels.')
    return layer


def parcel_gids(layer, feature_ids):
    if layer.fields().lookupField('gid') < 0:
        raise RuntimeError('The parcels layer has no gid field.')
    gids = set()
    for feature_id in feature_ids:
        parcel = layer.getFeature(feature_id)
        if not parcel.isValid() or QgsVariantUtils.isNull(parcel['gid']):
            raise RuntimeError('A selected parcel could not be reloaded or has no gid.')
        gids.add(int(parcel['gid']))
    if len(gids) != len(feature_ids) or not gids:
        raise RuntimeError('Selected parcels must have distinct, non-null gid values.')
    return gids


def verified_job_parcel_features(jobs, layer, job_id):
    expression = '"job_id" = {}'.format(int(job_id))
    features = list(layer.getFeatures(QgsFeatureRequest().setFilterExpression(expression)))
    if any(QgsVariantUtils.isNull(feature['parcel_id']) for feature in features):
        raise RuntimeError('Job {} has a source parcel link without a parcel ID; review public.job_parcels.'.format(job_id))
    layer_gids = [int(feature['parcel_id']) for feature in features]
    saved_gids = get_job_parcels(jobs, job_id)
    if len(layer_gids) != len(saved_gids) or set(layer_gids) != saved_gids:
        raise RuntimeError('Cannot safely replace source parcels for job {}: the QGIS layer sees {}, '
                           'but the database reports {}. Review public.job_parcels before retrying.'.format(
                               job_id, sorted(layer_gids), sorted(saved_gids)))
    return features


def save_job_parcels(jobs, job, gids, replace=False):
    if job.fields().lookupField('job_id') < 0 or QgsVariantUtils.isNull(job['job_id']):
        raise RuntimeError('The saved job has no job_id; source parcels were not recorded.')
    require_clean_postgres_edits()
    layer = job_parcels_layer(jobs, require_composite_key=replace)
    existing_gids = set()
    if replace:
        features = verified_job_parcel_features(jobs, layer, job['job_id'])
        if not layer.startEditing():
            raise RuntimeError('Could not start editing public.job_parcels.')
        existing_ids = []
        for feature in features:
            gid = int(feature['parcel_id'])
            if gid in gids and gid not in existing_gids:
                existing_gids.add(gid)
            else:
                existing_ids.append(feature.id())
        for feature_id in existing_ids:
            if not layer.deleteFeature(feature_id):
                if not layer.rollBack():
                    raise RuntimeError('Could not replace source parcel links or discard their edit session.')
                raise RuntimeError('Could not remove an old source parcel link; link edits were discarded.')
        if not layer.commitChanges():
            raise RuntimeError('Could not save old parcel-link removals for job {}: {}. '
                               'Review public.job_parcels before retrying.'.format(
                                   job['job_id'], '; '.join(layer.commitErrors())))
        remaining = get_job_parcels(jobs, job['job_id'])
        if remaining != existing_gids:
            raise RuntimeError('Old source parcel removal could not be verified for job {}: '
                               'expected {}, found {}. No new links were added; review public.job_parcels '
                               'and abutters before retrying.'.format(
                                   job['job_id'], sorted(existing_gids), sorted(remaining)))
        if not (set(gids) - existing_gids):
            QgsMessageLog.logMessage('Verified source parcel gids {} for job ID {}.'.format(
                sorted(existing_gids), job['job_id']), 'sGIS', level=Qgis.Info)
            return
    if not layer.startEditing():
        raise RuntimeError('Could not start editing public.job_parcels. Old links may already have been removed; '
                           'check the saved links before retrying.')
    for gid in sorted(set(gids) - existing_gids):
        feature = QgsVectorLayerUtils.createFeature(layer, attributes={
            layer.fields().indexFromName('job_id'): int(job['job_id']),
            layer.fields().indexFromName('parcel_id'): gid,
        })
        if not layer.addFeature(feature):
            if not layer.rollBack():
                raise RuntimeError('Could not add job parcels or discard the edit session.')
            raise RuntimeError('Could not add parcel {} to public.job_parcels.'.format(gid))
    if not layer.commitChanges():
        raise RuntimeError('Could not save source parcels for job {}: {}. The job remains saved; '
                           'check public.job_parcels before retrying.'.format(
                               job['job_id'], '; '.join(layer.commitErrors())))
    saved_gids = get_job_parcels(jobs, job['job_id'])
    if saved_gids != set(gids):
        raise RuntimeError('Job ID {} remains saved, but source parcel verification failed: expected {}, '
                           'found {} in public.job_parcels. Check the database before retrying.'.format(
                               job['job_id'], sorted(gids), sorted(saved_gids)))
    QgsMessageLog.logMessage('Verified source parcel gids {} for job ID {}.'.format(
        sorted(saved_gids), job['job_id']), 'sGIS', level=Qgis.Info)


def get_job_parcels(jobs, job_id):
    if jobs.providerType() != 'postgres':
        raise RuntimeError('The jobs layer must use PostgreSQL to access public.job_parcels.')
    provider = QgsProviderRegistry.instance().providerMetadata('postgres')
    if provider is None:
        raise RuntimeError('The PostgreSQL provider is unavailable; source parcels could not be read.')
    uri = QgsDataSourceUri(jobs.dataProvider().dataSourceUri())
    connection = provider.createConnection(uri.connectionInfo(False), {})
    if connection is None:
        raise RuntimeError('Could not open the jobs database to read source parcels.')
    rows = connection.executeSql(
        'SELECT parcel_id FROM public.job_parcels WHERE job_id = {}'.format(int(job_id)))
    return {int(row[0]) for row in rows}


def generate_parcel_abutters(jobs, job, parcels, abutters, source_gids, canvas,
                              add_missing=False, freehand=False, road_corridor=False, replace=False):
    if replace and add_missing:
        raise RuntimeError('Choose replacement or adding missing abutters, not both.')
    if not source_gids and not (freehand or road_corridor):
        raise RuntimeError('No source parcels are recorded for this job; abutters were not generated.')
    if parcels.subsetString() or abutters.subsetString():
        raise RuntimeError('Clear the parcels and abutters layer filters before generating abutters.')
    if abutters.isEditable():
        raise RuntimeError('Save or discard existing abutters edits before generating abutters.')
    required = ('gid', 'job_id', 'parcel_id', 'referrer', 'referrerj')
    missing = [name for name in required if abutters.fields().indexFromName(name) < 0]
    if missing:
        raise RuntimeError('The abutters layer is missing fields: {}.'.format(', '.join(missing)))
    job_id = int(job['job_id'])
    if QgsVariantUtils.isNull(job['job_number']) or not str(job['job_number']).strip():
        raise RuntimeError('The job has no job_number; abutters were not generated.')
    job_number = str(job['job_number'])
    expression = '"job_id" = {} OR ("job_id" IS NULL AND "referrerj" = {})'.format(
        job_id, QgsExpression.quotedValue(job_number))
    request = QgsFeatureRequest().setFilterExpression(expression)
    existing = abutters.getFeatures(request)
    existing_gids = set()
    replace_ids = []
    if replace:
        replace_ids = [feature.id() for feature in existing]
    elif add_missing:
        for feature in existing:
            if QgsVariantUtils.isNull(feature['parcel_id']):
                raise RuntimeError('Existing abutter gid {} for job {} has no parcel_id; '
                                   'reconcile it before adding missing abutters.'.format(
                                       feature['gid'], job_number))
            existing_gids.add(int(feature['parcel_id']))
    elif next(existing, None):
        QgsMessageLog.logMessage('Existing abutters for job {} were retained.'.format(job_number),
                                 'sGIS', level=Qgis.Info)
        return

    project = QgsProject.instance()
    buffer_crs = QgsCoordinateReferenceSystem('ESRI:102683')
    invalid_crs = [name for name, crs in (
        ('buffer (ESRI:102683)', buffer_crs), ('jobs layer', jobs.crs()),
        ('parcels layer', parcels.crs()), ('abutters layer', abutters.crs()),
    ) if not crs.isValid()]
    if invalid_crs:
        raise RuntimeError('Invalid coordinate system for {}; abutters were not generated.'.format(
            ', '.join(invalid_crs)))
    geometry = QgsGeometry(job.geometry())
    if geometry.isEmpty() or not geometry.isGeosValid():
        raise RuntimeError('The job geometry is empty or invalid; abutters were not generated.')
    geometry.transform(QgsCoordinateTransform(jobs.crs(), buffer_crs, project))
    buffer_geometry = geometry if road_corridor else geometry.buffer(35, 5)
    if buffer_geometry.isEmpty():
        raise RuntimeError('Could not prepare the abutter search geometry.')
    outline = QgsRubberBand(canvas, Qgis.GeometryType.Polygon)
    try:
        outline.setStrokeColor(QColor(255, 0, 0, 255))
        outline.setFillColor(QColor(255, 0, 0, 0))
        outline.setWidth(3)
        outline.setToGeometry(buffer_geometry, buffer_crs)
        canvas.viewport().repaint()
        return _save_parcel_abutters(project, buffer_crs, buffer_geometry, parcels, abutters,
                                     source_gids, existing_gids, job_id, job_number, replace_ids, replace)
    finally:
        canvas.scene().removeItem(outline)
        canvas.viewport().repaint()


def _save_parcel_abutters(project, buffer_crs, buffer_geometry, parcels, abutters,
                          source_gids, existing_gids, job_id, job_number, replace_ids=(), replace=False):
    buffer_geometry.transform(QgsCoordinateTransform(buffer_crs, parcels.crs(), project))
    to_abutters = QgsCoordinateTransform(parcels.crs(), abutters.crs(), project)
    field_names = set(parcels.fields().names())
    excluded = {'gid', 'job_id', 'parcel_id', 'referrer', 'referrerj'}
    candidates = []
    request = QgsFeatureRequest().setFilterRect(buffer_geometry.boundingBox())
    for parcel in parcels.getFeatures(request):
        if QgsVariantUtils.isNull(parcel['gid']):
            raise RuntimeError('A candidate parcel has no gid; abutters were not generated.')
        gid = int(parcel['gid'])
        if gid in source_gids or gid in existing_gids:
            continue
        parcel_geometry = parcel.geometry()
        if parcel_geometry.isEmpty() or not parcel_geometry.isGeosValid():
            raise RuntimeError('Parcel {} has empty or invalid geometry; abutters were not generated.'.format(gid))
        if not buffer_geometry.intersects(parcel_geometry):
            continue
        parcel_geometry.transform(to_abutters)
        if QgsWkbTypes.isMultiType(abutters.wkbType()):
            parcel_geometry.convertToMultiType()
        elif parcel_geometry.isMultipart():
            raise RuntimeError('Parcel {} is multipart but the abutters layer is single-part.'.format(gid))
        attrs = {field.name(): parcel[field.name()] for field in abutters.fields()
                 if field.name() in field_names and field.name() not in excluded}
        attrs.update({'job_id': job_id, 'parcel_id': gid,
                      'referrer': str(job_id), 'referrerj': job_number})
        candidates.append((gid, parcel_geometry, attrs))

    def verify_replacement():
        expression = '"job_id" = {} OR ("job_id" IS NULL AND "referrerj" = {})'.format(
            job_id, QgsExpression.quotedValue(job_number))
        saved = list(abutters.getFeatures(QgsFeatureRequest().setFilterExpression(expression)))
        expected = {gid for gid, _, _ in candidates}
        if (len(saved) != len(candidates)
                or any(QgsVariantUtils.isNull(feature['parcel_id']) for feature in saved)
                or {int(feature['parcel_id']) for feature in saved} != expected):
            raise RuntimeError('Replacement abutters for job {} could not be verified. '
                               'Review saved abutters before retrying.'.format(job_number))

    if not candidates and not replace_ids:
        if replace:
            verify_replacement()
        QgsMessageLog.logMessage('No missing abutters found for job {}.'.format(job_number), 'sGIS', level=Qgis.Info)
        return 0
    require_clean_postgres_edits()
    if not abutters.startEditing():
        raise RuntimeError('Could not start editing the abutters layer.')
    missing_after_edit = (set(candidates[0][2]) if candidates else excluded) - set(abutters.fields().names())
    if missing_after_edit:
        if not abutters.rollBack():
            raise RuntimeError('Abutter fields changed when editing started and the edit session could not be discarded.')
        raise RuntimeError('Abutter fields disappeared when editing started: {}. Abutter edits were discarded.'.format(
            ', '.join(sorted(missing_after_edit))))
    for feature_id in replace_ids:
        if not abutters.deleteFeature(feature_id):
            if not abutters.rollBack():
                raise RuntimeError('Could not replace old abutters or discard their edit session.')
            raise RuntimeError('Could not remove an old abutter; abutter edits were discarded.')
    if replace_ids:
        # QGIS commits additions before deletions; save removals first to avoid duplicate parcel links.
        if not abutters.commitChanges():
            raise RuntimeError('Could not save old abutter removal: {}. Review the abutters edit session.'.format(
                '; '.join(abutters.commitErrors())))
        if not candidates:
            verify_replacement()
            QgsMessageLog.logMessage('Removed old abutters for job {}; no new abutters found.'.format(job_number),
                                     'sGIS', level=Qgis.Info)
            abutters.triggerRepaint()
            return 0
        if not abutters.startEditing():
            raise RuntimeError('Old abutters were removed, but editing could not restart for replacement abutters.')
    for gid, parcel_geometry, attrs in candidates:
        indices = {index: attrs[field.name()] for index, field in enumerate(abutters.fields())
                   if field.name() in attrs}
        feature = QgsVectorLayerUtils.createFeature(abutters, parcel_geometry, indices)
        if not abutters.addFeature(feature):
            provider = abutters.dataProvider()
            can_add = bool(provider.capabilities() & Qgis.VectorProviderCapability.AddFeatures)
            details = ('provider allows adding features: {}; layer fields: {}; feature attributes: {}; '
                       'layer joins: {}; provider error: {}'.format(
                           can_add, len(abutters.fields()), len(feature.attributes()),
                           len(abutters.vectorJoins()), provider.lastError() or 'none reported'))
            if not abutters.rollBack():
                raise RuntimeError('Could not add abutter for parcel {} or discard the edit session: {}.'.format(
                    gid, details))
            raise RuntimeError('Could not add abutter for parcel {}: {}. Abutter edits were discarded.'.format(
                gid, details))
    if not abutters.commitChanges():
        raise RuntimeError('Could not save abutters for job {}: {}. Review the abutters edit session '
                           'and database before retrying.'.format(job_number, '; '.join(abutters.commitErrors())))
    if replace:
        verify_replacement()
    QgsMessageLog.logMessage('Saved {} abutter(s) for job {}.'.format(len(candidates), job_number),
                             'sGIS', level=Qgis.Info)
    return len(candidates)


def ensure_abutters_relation(jobs, abutters):
    manager = QgsProject.instance().relationManager()
    relation = manager.relation('sgis_job_abutters')
    if relation.isValid():
        if relation.referencedLayerId() != jobs.id() or relation.referencingLayerId() != abutters.id():
            raise RuntimeError('The existing sGIS job-abutters relation points to different layers.')
        return
    relation = QgsRelation()
    relation.setId('sgis_job_abutters')
    relation.setName('Job Abutters')
    relation.setReferencedLayer(jobs.id())
    relation.setReferencingLayer(abutters.id())
    relation.addFieldPair('job_id', 'job_id')
    if not relation.isValid():
        raise RuntimeError('Could not create the QGIS job-abutters relation on job_id.')
    manager.addRelation(relation)
    QgsMessageLog.logMessage('Added the Job Abutters relationship; save the QGIS project to retain it.',
                             'sGIS', level=Qgis.Info)


class sgis_abutters(object):
    newJob = 0
    selComp = 0
    multiFeat = 0
    count = 0

    def __init__(self, iface):
        self.iface = iface

    def run(self, add_missing=False):
        return self.set_abutters(add_missing=add_missing)

    def abutters_exist_for_job(self, job_id, job_number):
        abutters_layer = QgsProject.instance().mapLayersByName('abutters')[0]
        if abutters_layer.subsetString():
            raise RuntimeError('Clear the abutters layer filter before checking existing abutters.')
        expr = QgsExpression('"job_id" = {} OR ("job_id" IS NULL AND "referrerj" = {})'.format(
            int(job_id), QgsExpression.quotedValue(job_number)))
        return next(abutters_layer.getFeatures(QgsFeatureRequest(expr).setLimit(1)), None) is not None

    def set_abutters(self, add_missing=False):
        # Get selected job feature
        jobs_layer = QgsProject.instance().mapLayersByName('jobs')[0]
        selected = jobs_layer.selectedFeatures()
        if add_missing and len(selected) != 1:
            raise RuntimeError('Select exactly one job before generating abutters.')
        if not selected:
            QgsMessageLog.logMessage('No job feature selected.', 'sGIS', level=Qgis.Critical)
            return
        job_feat = selected[0]
        job_number = job_feat['job_number']
        source_gids = get_job_parcels(jobs_layer, job_feat['job_id'])
        job_type = str(job_feat['object_type']).strip().lower()
        freehand = job_type == 'poly'
        road_corridor = job_type in ('road_35ft', 'line_35ft')
        if (freehand or road_corridor) and source_gids:
            raise RuntimeError('Job {} is marked {} but has recorded source parcels. '
                               'Reconcile its object_type and source parcels before generating abutters.'.format(
                                   job_number, job_type))
        if source_gids or freehand or road_corridor:
            parcels = QgsProject.instance().mapLayersByName('parcels')[0]
            abutters = QgsProject.instance().mapLayersByName('abutters')[0]
            ensure_abutters_relation(jobs_layer, abutters)
            return generate_parcel_abutters(jobs_layer, job_feat, parcels, abutters, source_gids,
                                            self.iface.mapCanvas(), add_missing=add_missing,
                                            freehand=freehand, road_corridor=road_corridor)

        # Check if abutters already exist for this job
        if not add_missing and self.abutters_exist_for_job(job_feat['job_id'], job_number):
            QgsMessageLog.logMessage(f"Abutters already exist for job {job_number}. Skipping creation.", 'sGIS', level=Qgis.Warning)
            return

        message = (
            'No source parcels are recorded in public.job_parcels for job {} (job_id {}). '
            'Abutters were not generated. Record the correct source parcel gid values before retrying.'.format(
                job_number, job_feat['job_id']))
        if not add_missing:
            QgsMessageLog.logMessage(message, 'sGIS', level=Qgis.Critical)
            self.iface.messageBar().pushCritical('Abutters', message)
        raise RuntimeError(message)

    def legacy_set_abutters(self, job_feat, job_number):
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
        lyr.changeAttributeValue(feat.id(), idx, job_feat['job_id'])
        lyr.changeAttributeValue(feat.id(), idx2, feat['job_number'])
        lyr.changeAttributeValue(feat.id(), idx3, job_feat['job_id'])
        lyr.updateFields()
        start = time.time()
        QgsMessageLog.logMessage('START COMMIT...', 'sGIS', level=Qgis.Info)
        self.iface.activeLayer().commitChanges()
        QgsMessageLog.logMessage(f"Commit 0 took {time.time() - start:.2f} seconds", 'sGIS', level=Qgis.Info)

        referrer = job_feat['job_id']
        referrerJ = feat['job_number']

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

        layer1 = QgsProject.instance().mapLayersByName('parcels')[0]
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
        QgsMessageLog.logMessage(f"SBL for {job_number} took {time.time() - start:.2f} seconds", 'sGIS', level=Qgis.Info)        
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

        self.vl = QgsProject.instance().mapLayersByName('parcels')[0]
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

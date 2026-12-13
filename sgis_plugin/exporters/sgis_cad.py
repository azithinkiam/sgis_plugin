import os
import ezdxf
from ezdxf import bbox
from ezdxf.addons import Importer
import sys
import subprocess
import tempfile
from contextlib import contextmanager
from functools import wraps
from math import isfinite
from time import perf_counter

from qgis.PyQt.QtWidgets import QAction, QMessageBox, QDialog, QCheckBox
from qgis.PyQt.QtGui import QIcon, QFont, QGuiApplication, QColor
from qgis.PyQt.QtCore import Qt, QRectF, QVariant
from qgis.core import (
    QgsProject, QgsMessageLog, Qgis, QgsVectorLayer, QgsField, QgsVectorFileWriter,
    QgsCoordinateTransform, QgsCoordinateReferenceSystem, QgsWkbTypes, QgsProcessingFeedback,
    QgsProcessingContext, QgsGeometry, QgsSymbol, QgsSingleSymbolRenderer,
    QgsDataSourceUri, QgsFeatureRequest, QgsExpression, QgsFeature
)
from qgis import processing
from functools import partial

from ..core.sgis_utils import jobFolders, resetLegend
from ..gui.sgis_output_progress import output_progress, set_output_stage


@contextmanager
def _cad_step(stage):
    set_output_stage(stage)
    start = perf_counter()
    completed = False
    QgsMessageLog.logMessage('{} started'.format(stage), 'sGIS', level=Qgis.Info)
    try:
        yield
        completed = True
    finally:
        QgsMessageLog.logMessage('{} took {:.2f} seconds{}'.format(
            stage, perf_counter() - start, '' if completed else ' (interrupted)'),
            'sGIS', level=Qgis.Info)


def _cad_generation(method):
    @wraps(method)
    def wrapped(self, *args, **kwargs):
        @output_progress('Generating CAD outputs')
        def generate(exporter):
            exporter.created_outputs = []
            project = QgsProject.instance()
            selections = {layer.id(): list(layer.selectedFeatureIds())
                          for layer in project.mapLayers().values()
                          if isinstance(layer, QgsVectorLayer)
                          and layer.name() != 'ExtentPolyTemp'}
            active = exporter.iface.activeLayer()
            if active is not None and active.name() == 'ExtentPolyTemp':
                jobs = project.mapLayersByName('jobs')
                active = jobs[0] if jobs else None
            active_id = active.id() if active is not None else None
            try:
                with _cad_step('CAD generation total (including prompts)'):
                    return method(exporter, *args, **kwargs)
            finally:
                try:
                    with _cad_step('CAD map redraw and selection restoration'):
                        canvas = exporter.iface.mapCanvas()
                        canvas.clearCache()
                        canvas.refresh()
                        if active_id is not None:
                            layer = project.mapLayer(active_id)
                            if layer is not None:
                                exporter.iface.setActiveLayer(layer)
                        for layer_id, ids in selections.items():
                            layer = project.mapLayer(layer_id)
                            if layer is not None:
                                layer.selectByIds(ids)
                                layer.triggerRepaint()
                finally:
                    paths = [path for path in exporter.created_outputs if os.path.isfile(path)]
                    QgsMessageLog.logMessage('CAD files created: {}'.format(
                        '; '.join(paths) if paths else 'none'), 'sGIS', level=Qgis.Info)
        return generate(self)
    return wrapped


def _cad_convert(iface, command):
    command = command[:-2] + ['-select', 'Layer', '-dim', 'XY'] + command[-2:]
    with _cad_step('CAD DXF conversion: {}'.format(os.path.basename(command[-2]))):
        try:
            subprocess.run(command, check=True, stdin=subprocess.DEVNULL,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           text=True, errors='replace',
                           creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
        except subprocess.CalledProcessError as error:
            _cad_error(iface, 'CAD conversion failed: {}'.format(error.stderr.strip() or str(error)))
        except OSError as error:
            _cad_error(iface, 'Cannot start CAD conversion: {}'.format(error))
        if not os.path.isfile(command[-2]):
            _cad_error(iface, 'CAD conversion did not create {}.'.format(command[-2]))


def _cad_merge(exporter, filenames, destination):
    def audit(document, filename):
        result = document.audit()
        for fix in result.fixes:
            QgsMessageLog.logMessage('CAD audit repair in {}: {}'.format(filename, fix.message),
                                     'sGIS', level=Qgis.Warning)
        if result.errors:
            _cad_error(exporter.iface, 'Invalid DXF {}: {}'.format(filename, '; '.join(
                error.message for error in result.errors)))
        return result

    with _cad_step('CAD DXF merging'):
        base_dxf = ezdxf.new('R2013')
        base_dxf.units = 21  # US survey feet, matching ESRI:102684.
        expected_entities = 0
        for filename in filenames:
            with _cad_step('CAD importing {}'.format(os.path.basename(filename))):
                source = ezdxf.readfile(filename)
                audit(source, filename)
                expected_entities += len(source.modelspace())
                importer = Importer(source, base_dxf)
                importer.import_modelspace()
                importer.finalize()
        with _cad_step('CAD drawing audit and extent setup'):
            audit(base_dxf, destination)
            modelspace = base_dxf.modelspace()
            if not expected_entities or len(modelspace) != expected_entities:
                _cad_error(exporter.iface, 'CAD merge produced {} entities; expected {}. No intersecting geometry may be available; final file was not replaced.'.format(
                    len(modelspace), expected_entities))
            bounds = bbox.extents(modelspace)
            if not bounds.has_data or not all(isfinite(value) for point in (
                    bounds.extmin, bounds.extmax) for value in point):
                _cad_error(exporter.iface, 'CAD drawing has missing or nonfinite geometry extents; final file was not replaced.')
            modelspace.dxf.extmin = bounds.extmin
            modelspace.dxf.extmax = bounds.extmax
            base_dxf.set_modelspace_vport(
                max(bounds.size.x, bounds.size.y, 1.0) * 1.1,
                center=(bounds.center.x, bounds.center.y))
        with _cad_step('CAD saving and reopening {}'.format(os.path.basename(destination))):
            with tempfile.NamedTemporaryFile(suffix='.dxf', prefix='sgis_cad_',
                                             dir=os.path.dirname(destination), delete=False) as temporary:
                staged_path = temporary.name
            try:
                base_dxf.saveas(staged_path)
                saved = ezdxf.readfile(staged_path)
                result = audit(saved, staged_path)
                if result.fixes or len(saved.modelspace()) != expected_entities:
                    _cad_error(exporter.iface, 'Saved DXF did not pass the reopen check; final file was not replaced.')
                os.replace(staged_path, destination)
            finally:
                if os.path.isfile(staged_path):
                    try:
                        os.remove(staged_path)
                    except OSError as error:
                        QgsMessageLog.logMessage('CAD could not delete staging file {}: {}'.format(
                            staged_path, error), 'sGIS', level=Qgis.Warning)
        exporter.created_outputs.append(destination)


def _cad_vectors(exporter, sources, town, folder):
    filenames = []
    for key, stem in (('ae', 'aZone'), ('ve', 'veZone'), ('roads', 'rds'),
                      ('parcels', 'parcels'), ('hat', 'hat2015')):
        layer = sources.get(key)
        if layer is None:
            continue
        exporter.intersectALL(layer, town)
        count = exporter.iLayer.featureCount()
        QgsMessageLog.logMessage('CAD {}: {} intersecting features.'.format(stem, count),
                                 'sGIS', level=Qgis.Info)
        if count == 0:
            QgsMessageLog.logMessage('CAD skipping {}.dxf: no intersecting features; any older file is unchanged.'.format(
                stem), 'sGIS', level=Qgis.Warning)
            QgsProject.instance().removeMapLayer(exporter.iLayer.id())
            continue
        shapefile = os.path.join(folder, stem + '.shp')
        exporter.exportSHP(exporter.iLayer, shapefile)
        destination = os.path.join(folder, stem + '.dxf')
        _cad_convert(exporter.iface, ['ogr2ogr', '-f', 'DXF', destination, shapefile])
        exporter.created_outputs.append(destination)
        filenames.append(destination)
    return filenames


def _cad_slope(exporter, folder):
    raster = os.path.join(folder, 'midcoastSlope.tiff')
    polygons = os.path.join(folder, 'midcoastSlope.shp')
    final_polygons = os.path.join(folder, 'midcoastSlopeFINAL.shp')
    destination = os.path.join(folder, 'midcoastSlope.dxf')
    with _cad_step('CAD slope raster clipping'):
        exporter.exportTIFF(exporter.slopeLayer, raster)
    with _cad_step('CAD slope polygonization'):
        raster_layer = QgsProject.instance().mapLayersByName('tmp_slope')[0]
        exporter.polygonize(raster_layer, polygons)
    with _cad_step('CAD slope attribute preparation'):
        layer = QgsProject.instance().mapLayersByName('tmp_slopeSHP')[0]
        if layer.featureCount() == 0:
            QgsMessageLog.logMessage('CAD skipping midcoastSlope.dxf: no slope polygons; any older file is unchanged.',
                                     'sGIS', level=Qgis.Warning)
            QgsProject.instance().removeMapLayer(layer.id())
            return None
        provider = layer.dataProvider()
        if not provider.addAttributes([QgsField('Layer', QVariant.String)]):
            _cad_error(exporter.iface, 'Cannot add the slope CAD layer field.')
        layer.updateFields()
        index = layer.fields().lookupField('Layer')
        if not provider.changeAttributeValues({feature.id(): {index: 'GOV-GIS-SLOPE'}
                                               for feature in layer.getFeatures()}):
            _cad_error(exporter.iface, 'Cannot populate the slope CAD layer field.')
    exporter.exportSHP(layer, final_polygons)
    _cad_convert(exporter.iface, ['ogr2ogr', '-f', 'DXF', destination, final_polygons])
    exporter.created_outputs.append(destination)
    return destination


def _cad_layer_cleanup(exporter):
    with _cad_step('CAD temporary layer cleanup'):
        project = QgsProject.instance()
        project.removeMapLayer(exporter.layerOutput.id())
        exporter.iface.messageBar().clearWidgets()
        resetLegend()


_FEMA_ZONES_URL = 'https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer/28'
_HAT_URL = 'https://services1.arcgis.com/RbMX0mRVOFNTdLzd/ArcGIS/rest/services/MGS_Highest_Astronomical_Tide/FeatureServer/0'


def _cad_error(iface, message):
    QgsMessageLog.logMessage(message, 'sGIS', level=Qgis.Critical)
    iface.messageBar().pushCritical('CAD Export', message)
    raise RuntimeError(message)


def _cad_options(exporter, contours, parcels, ae, ve, hat, slope, roads):
    def checked(value):
        return value == Qt.CheckState.Checked or value == 2

    exporter.cV = 0
    if checked(contours):
        QgsMessageLog.logMessage('CAD contours are temporarily disabled; skipping contours.',
                                 'sGIS', level=Qgis.Warning)
    for name, value in (('pV', parcels), ('aeV', ae), ('veV', ve),
                        ('hV', hat), ('sV', slope), ('rdsV', roads)):
        setattr(exporter, name, 2 if checked(value) else 0)
    if not any((exporter.pV, exporter.aeV, exporter.veV, exporter.hV, exporter.sV, exporter.rdsV)):
        _cad_error(exporter.iface, 'Select at least one CAD output other than contours.')


@_cad_step('CAD source lookup and service downloads')
def _cad_sources(exporter, mask):
    sources = {}
    for key, enabled, name in (
            ('parcels', exporter.pV, 'parcels'),
            ('roads', exporter.rdsV, 'Maine NG911 Roads'),
            ('slope', exporter.sV, 'MidcoastSlopeGreaterThan20PctGreaterThan2AcMask')):
        if enabled:
            matches = QgsProject.instance().mapLayersByName(name)
            if len(matches) != 1 or not matches[0].isValid():
                _cad_error(exporter.iface, 'Exactly one valid {} layer is required.'.format(name))
            sources[key] = matches[0]

    for key, enabled, name, url, expression in (
            ('ae', exporter.aeV, 'FEMA A zones', _FEMA_ZONES_URL, '"FLD_ZONE" LIKE \'A%\''),
            ('ve', exporter.veV, 'FEMA VE zones', _FEMA_ZONES_URL, '"FLD_ZONE" = \'VE\''),
            ('hat', exporter.hV, 'Maine Highest Astronomical Tide', _HAT_URL, '')):
        if not enabled:
            continue
        set_output_stage('CAD downloading {}'.format(name))
        service_start = perf_counter()
        QgsMessageLog.logMessage('CAD querying {}: {}'.format(name, url), 'sGIS', level=Qgis.Info)
        service_crs = QgsCoordinateReferenceSystem('EPSG:4269')
        bounds = QgsCoordinateTransform(mask.crs(), service_crs, QgsProject.instance()).transformBoundingBox(mask.extent())
        uri = QgsDataSourceUri()
        uri.setParam('url', url)
        uri.setParam('crs', service_crs.authid())
        uri.setParam('bbox', ','.join(str(value) for value in (
            bounds.xMinimum(), bounds.yMinimum(), bounds.xMaximum(), bounds.yMaximum())))
        remote = QgsVectorLayer(uri.uri(False), name, 'arcgisfeatureserver')
        if not remote.isValid():
            _cad_error(exporter.iface, 'Cannot load vector service for {}: {}'.format(name, url))
        if expression and remote.fields().lookupField('FLD_ZONE') < 0:
            _cad_error(exporter.iface, 'FEMA Flood Hazard Zones is missing FLD_ZONE.')
        request = QgsFeatureRequest().setFilterRect(bounds)
        if expression:
            request.setFilterExpression(expression)
        local = remote.materialize(request)
        errors = remote.dataProvider().errors()
        if errors or not local.isValid():
            _cad_error(exporter.iface, 'Cannot retrieve {} features: {}'.format(name, '; '.join(errors)))
        sources[key] = processing.run('native:reprojectlayer', {
            'INPUT': local, 'TARGET_CRS': mask.crs(), 'OUTPUT': 'memory:'})['OUTPUT']
        QgsMessageLog.logMessage('CAD {}: {} nearby features; download and reprojection took {:.2f} seconds.'.format(
            name, local.featureCount(), perf_counter() - service_start), 'sGIS', level=Qgis.Info)
    return sources


def _cad_intersection(exporter, layer, town):
    previous_filter = layer.subsetString()
    field = {'parcels': 'town', 'Maine NG911 Roads': 'TOWN'}.get(layer.name())
    try:
        if field:
            expression = QgsExpression.createFieldEqualityExpression(field, town)
            if previous_filter:
                expression = '({}) AND ({})'.format(previous_filter, expression)
            if not layer.setSubsetString(expression):
                _cad_error(exporter.iface, 'Cannot filter {} for {}.'.format(layer.name(), town))
        with _cad_step('CAD intersection: {}'.format(layer.name())):
            result = processing.run('native:intersection', {
                'INPUT': layer, 'OVERLAY': exporter.layerOutput, 'OUTPUT': 'memory:'},
                feedback=QgsProcessingFeedback())['OUTPUT']
            result.setName('Intersection')
            QgsProject.instance().addMapLayer(result)
            exporter.iLayer = result
    finally:
        if field and not layer.setSubsetString(previous_filter):
            _cad_error(exporter.iface, 'Cannot restore the {} filter.'.format(layer.name()))


@_cad_step('CAD boundary conversion and shapefile writing')
def _cad_export_shp(exporter, layer, filename):
    project = QgsProject.instance()
    source = layer
    if layer.geometryType() == Qgis.GeometryType.Polygon:
        source = processing.run('native:polygonstolines', {
            'INPUT': layer, 'OUTPUT': 'memory:'})['OUTPUT']
    layer_index = source.fields().lookupField('Layer')
    if layer_index < 0:
        names = {'aZone': 'GOV-GIS-FEMA-AE', 'veZone': 'GOV-GIS-FEMA-VE',
                 'rds': 'GOV-GIS-ROADS', 'parcels': 'GOV-GIS-PARCELS',
                 'hat2015': 'GOV-GIS-HAT'}
        stem = os.path.splitext(os.path.basename(filename))[0]
        source = processing.run('native:fieldcalculator', {
            'INPUT': source, 'FIELD_NAME': 'Layer', 'FIELD_TYPE': 2,
            'FIELD_LENGTH': 80, 'FIELD_PRECISION': 0,
            'FORMULA': QgsExpression.quotedString(names.get(stem, stem)),
            'OUTPUT': 'memory:'})['OUTPUT']
        layer_index = source.fields().lookupField('Layer')
    target_crs = QgsCoordinateReferenceSystem('ESRI:102684')
    options = QgsVectorFileWriter.SaveVectorOptions()
    options.driverName = 'ESRI Shapefile'
    options.fileEncoding = 'UTF-8'
    options.attributes = [layer_index]
    options.overrideGeometryType = QgsWkbTypes.MultiLineString
    options.includeZ = False
    options.ct = QgsCoordinateTransform(source.crs(), target_crs, project)
    result = QgsVectorFileWriter.writeAsVectorFormatV3(
        source, filename, project.transformContext(), options)
    if result[0] != QgsVectorFileWriter.NoError:
        _cad_error(exporter.iface, 'Cannot write {}: {}'.format(filename, result[1]))
    project.removeMapLayer(layer.id())


class sgis_exportDXF(object):

    def __init__(self, iface, cV, pV, aeV, veV, hV, sV, rdsV):

        self.iface = iface
        self.cV = cV
        self.pV = pV
        self.aeV = aeV
        self.veV = veV
        self.hV = hV
        self.sV = sV
        self.rdsV = rdsV

    def initGui(self, cV, pV, aeV, veV, hV, sV, rdsV):

        self.run(cV, pV, aeV, veV, hV, sV, rdsV)

    def run(self, cV, pV, aeV, veV, hV, sV, rdsV):

        _cad_options(self, cV, pV, aeV, veV, hV, sV, rdsV)

        self.iface.mapCanvas().selectionChanged.connect(self.select_changed)
        self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
        self.iface.setActiveLayer(self.vl)
        aLayer = self.iface.activeLayer()
        feats_count = aLayer.selectedFeatureCount()

        if feats_count == 0:
            msg = QMessageBox()
            msg.setWindowTitle('Selection')
            msg.setText('Choose the correct job feature and click OK to proceed.')
            cont = msg.addButton('Continue', QMessageBox.AcceptRole)
            cancel = msg.addButton('Cancel', QMessageBox.RejectRole)
            msg.setDefaultButton(cont)
            msg.exec()
            msg.deleteLater()
            if msg.clickedButton() is cont:
                self.iface.actionSelect().trigger()
                
            else:
                QgsMessageLog.logMessage('DEBUG: exportDXF cancelled.', 'sGIS', level=Qgis.Info)
                try:
                    self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                except Exception as e:
                    pass
                return
        else:
            feat = self.iface.activeLayer().selectedFeatures()[0]
            jobNo = str(feat["job_number"])

            msg = QMessageBox()
            msg.setWindowTitle('Selection')
            msg.setText(str(jobNo) + ' is selected. Do you want to use that selection or choose a '
                                           'new selection?')
            cont = msg.addButton('Continue', QMessageBox.AcceptRole)
            new = msg.addButton('New Selection', QMessageBox.AcceptRole)
            cancel = msg.addButton('Cancel', QMessageBox.RejectRole)
            msg.setDefaultButton(cont)
            msg.exec()
            msg.deleteLater()

            if msg.clickedButton() is cont:
                try:
                    self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                except Exception as e:
                    pass
                self.select_changed()
            elif msg.clickedButton() is new:
                try:
                    self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                except Exception as e:
                    pass

                msg = QMessageBox()
                msg.setWindowTitle('Selection')
                msg.setText('Choose the correct job feature and click OK to proceed.')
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
                            self.iface.actionSelect().trigger()
                    try:
                        self.iface.mapCanvas().selectionChanged.connect(self.select_changed)
                    except Exception as e:
                        pass

                elif msg.clickedButton() is cancel:
                    try:
                        self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                    except Exception as e:
                        pass

            elif msg.clickedButton() is cancel:
                QgsMessageLog.logMessage('DEBUG: exportDXF cancelled.', 'sGIS', level=Qgis.Info)
                try:
                    self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                except Exception as e:
                    pass

        resetLegend()
        self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
        self.iface.setActiveLayer(self.vl)

    def select_changed(self):
        self._generate()

    @_cad_generation
    def _generate(self):

        try:
            self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
        except Exception as e:
            pass

        try:
            feat = self.iface.activeLayer().selectedFeatures()[0]
            jobNo = str(feat["job_number"])

            msg = QMessageBox()
            msg.setWindowTitle('SOURCE Job')
            msg.setText('JobNo: ' + jobNo + ' has been selected. Continue?')
            edit = msg.addButton('Select Job', QMessageBox.AcceptRole)
            cancel = msg.addButton('Cancel', QMessageBox.RejectRole)
            msg.setDefaultButton(edit)
            QGuiApplication.setOverrideCursor(Qt.CursorShape.ArrowCursor)
            try:
                msg.exec()
            finally:
                msg.deleteLater()
                QGuiApplication.restoreOverrideCursor()

            if msg.clickedButton() is edit:
                import datetime
                year = datetime.datetime.today().strftime('%Y')
                jobYear = '20' + jobNo[:2]

                if jobYear == year:
                    year = year
                else:
                    year = jobYear

                with _cad_step('CAD output folder preparation'):
                    path = jobFolders(jobNo, self.iface)
                if path is None:
                    return
                gispath = os.path.join(path, "GIS")

                town = str(feat["town"])

                self.iface.actionCopyFeatures().trigger()
                self.fields = self.iface.activeLayer().fields()

                self.tmpLayer = QgsVectorLayer('MultiPolygon?crs={}'.format(
                    self.iface.activeLayer().crs().authid()), 'tmp_buffer', 'memory')
                QgsProject.instance().addMapLayers([self.tmpLayer])
                self.iface.actionIdentify().trigger()
                self.vl = QgsProject.instance().mapLayersByName('tmp_buffer')[0]
                self.iface.setActiveLayer(self.vl)

                self.iface.actionToggleEditing()
                self.layerData = self.tmpLayer.dataProvider()
                self.layerData.addAttributes(self.fields)
                self.iface.activeLayer().commitChanges()

                self.iface.actionToggleEditing().trigger()
                self.iface.actionPasteFeatures().trigger()
                self.iface.activeLayer().commitChanges()

                self.bufferPOLY('tmp_buffer')

                self.layerOutput = self.outputLayer
                sources = _cad_sources(self, self.layerOutput)
                self.slopeLayer = sources.get('slope')

                filenames = _cad_vectors(self, sources, town, gispath)
                if self.sV == 2:
                    slope = _cad_slope(self, gispath)
                    if slope is not None:
                        filenames.append(slope)

                _cad_merge(self, filenames, os.path.join(gispath, 'CAD_merged.dxf'))
                _cad_layer_cleanup(self)

                try:
                    self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                except Exception as e:
                    pass
            else:
                self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                QgsMessageLog.logMessage('DEBUG: exportDXF cancelled.', 'sGIS', level=Qgis.Info)
                resetLegend()
                return

        except Exception as e:
            QgsMessageLog.logMessage('CAD export failed: {}'.format(e), 'sGIS', level=Qgis.Critical)
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            QMessageBox.critical(self.iface.mainWindow(), "EXCEPTION",
                                 "Details: " + str(exc_type) + ' ' + str(fname) + ' ' + str(
                                     exc_tb.tb_lineno) + ' ' + str(e))

    @_cad_step('CAD job buffer creation')
    def bufferPOLY(self, sInputLayer):

        # Processing.initialize()
        inputL = QgsProject.instance().mapLayersByName(sInputLayer)[0]

        self.fb = QgsProcessingFeedback()
        self.context = QgsProcessingContext
        self.outputLayer = processing.run("native:buffer", {
            'INPUT': sInputLayer,
            'DISSOLVE': False,
            'DISTANCE': 400,
            'END_CAP_STYLE': 2,
            'JOIN_STYLE': 0,
            'MITER_LIMIT': 2,
            'SEGMENTS': 10,
            'OUTPUT': 'memory:',
            'PREDICATE': [0]}, feedback=self.fb)['OUTPUT']

        try:
            QgsProject.instance().addMapLayer(self.outputLayer)
            self.iface.setActiveLayer(self.outputLayer)
            # self.selectLastFeature(self.outputLayer)
            layer = QgsProject.instance().mapLayersByName('tmp_buffer')[0]
            QgsProject.instance().removeMapLayer(layer.id())
            return 1

        except Exception as e:

            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            QMessageBox.critical(self.iface.mainWindow(), "EXCEPTION",
                                 "Details: " + str(exc_type) + ' ' + str(fname) + ' ' + str(
                                     exc_tb.tb_lineno) + ' ' + str(e))

    def exportTIFF(self, layer, filename):

        layerOutput = QgsProject.instance().mapLayersByName('output')[0]

        # Processing.initialize()
        self.fb = QgsProcessingFeedback()
        self.context = QgsProcessingContext

        self.outputLayer = processing.run("gdal:cliprasterbymasklayer", {
            'INPUT': layer,
            'KEEP_RESOLUTION': False,
            'MASK': layerOutput,
            'NODATA': 0, 'OPTIONS': '',
            'OUTPUT': filename,}, feedback=self.fb)['OUTPUT']

        # add raster layer to canvas
        self.iface.addRasterLayer(filename, "tmp_slope")

    def exportSHP(self, layer, filename):
        _cad_export_shp(self, layer, filename)

    def exportGeoJSON(self, layer, filename):

        extent = self.iface.mapCanvas().extent()
        context = QgsProject.instance().transformContext()

        options = QgsVectorFileWriter.SaveVectorOptions()
        options.driverName = "GeoJSON"
        options.fileEncoding = "UTF-8"
        options.overrideGeometryType=QgsWkbTypes.LineStringZ
        options.filterExtent = extent
        options.skipAttributeCreation = True
        options.forceMulti = False
        options.includeZ = True

        options.ct = QgsCoordinateTransform(layer.crs(), QgsCoordinateReferenceSystem.fromEpsgId(102684),
                                                 QgsProject.instance())
        QgsVectorFileWriter.writeAsVectorFormatV2(layer, filename, context, options)
        QgsProject.instance().removeMapLayer(layer.id())

    def multi2single(self, layer):

        # Processing.initialize()
        self.fb = QgsProcessingFeedback()
        self.context = QgsProcessingContext

        algSingle = processing.runAndLoadResults("qgis:multiparttosingleparts",
                                                 {'INPUT': layer, 'OUTPUT': 'TEMPORARY_OUTPUT'})


    def polygonize(self, layer, filename):

        # Processing.initialize()
        self.fb = QgsProcessingFeedback()
        self.context = QgsProcessingContext

        self.outputLayer = processing.run("gdal:polygonize", {
            'BAND': 1, 'EIGHT_CONNECTEDNESS': False, 'FIELD': 'DN',
            'INPUT': layer,
            'OUTPUT': filename,}, feedback=self.fb)['OUTPUT']

        l = QgsVectorLayer(filename, "tmp_slopeSHP", "ogr")
        QgsProject.instance().addMapLayer(l)
        QgsProject.instance().removeMapLayer(layer.id())

    def intersectCONTOURS(self, town):

        # Processing.initialize()
        layerOutput = QgsProject.instance().mapLayersByName('output')[0]
        self.fb = QgsProcessingFeedback()
        self.context = QgsProcessingContext
        if str(town) == 'Southport':
            self.vl = QgsProject.instance().mapLayersByName('3DContours2ft_Southport')[0]
            self.iface.setActiveLayer(self.vl)
        elif str(town) == 'Bath':
            self.vl = QgsProject.instance().mapLayersByName('3DContours2ft_Bath')[0]
            self.iface.setActiveLayer(self.vl)
        elif str(town) == 'Boothbay':
            self.vl = QgsProject.instance().mapLayersByName('3DContours2ft_Boothbay')[0]
            self.iface.setActiveLayer(self.vl)
        elif str(town) == 'Boothbay Harbor':
            self.vl = QgsProject.instance().mapLayersByName('3DContours2ft_Boothbay-Harbor')[0]
            self.iface.setActiveLayer(self.vl)
        elif str(town) == 'Bremen':
            self.vl = QgsProject.instance().mapLayersByName('3DContours2ft_Bremen')[0]
            self.iface.setActiveLayer(self.vl)
        elif str(town) == 'Bristol':
            self.vl = QgsProject.instance().mapLayersByName('3DContours2ft_Bristol')[0]
            self.iface.setActiveLayer(self.vl)
        elif str(town) == 'Damariscotta':
            self.vl = QgsProject.instance().mapLayersByName('3DContours2ft_Damariscotta')[0]
            self.iface.setActiveLayer(self.vl)
        elif str(town) == 'Edgecomb':
            self.vl = QgsProject.instance().mapLayersByName('3DContours2ft_Edgecomb')[0]
            self.iface.setActiveLayer(self.vl)
        elif str(town) == 'Friendship':
            self.vl = QgsProject.instance().mapLayersByName('3DContours_Friendship')[0]
            self.iface.setActiveLayer(self.vl)
        elif str(town) == 'Georgetown':
            self.vl = QgsProject.instance().mapLayersByName('3DContours2ft_Georgetown')[0]
            self.iface.setActiveLayer(self.vl)
        elif str(town) == 'Harpswell':
            self.vl = QgsProject.instance().mapLayersByName('3DContours2ft_Harpswell')[0]
            self.iface.setActiveLayer(self.vl)
        elif str(town) == 'Jefferson':
            self.vl = QgsProject.instance().mapLayersByName('3DContours2ft_Jefferson')[0]
            self.iface.setActiveLayer(self.vl)
        elif str(town) == 'Newcastle':
            self.vl = QgsProject.instance().mapLayersByName('3DContours2ft_Newcastle')[0]
            self.iface.setActiveLayer(self.vl)
        elif str(town) == 'Nobleboro':
            self.vl = QgsProject.instance().mapLayersByName('3DContours2ft_Nobleboro')[0]
            self.iface.setActiveLayer(self.vl)
        elif str(town) == 'Phippsburg':
            self.vl = QgsProject.instance().mapLayersByName('3DContours2ft_Phippsburg')[0]
            self.iface.setActiveLayer(self.vl)
        elif str(town) == 'South Bristol':
            self.vl = QgsProject.instance().mapLayersByName('3DContours2ft_South_Bristol')[0]
            self.iface.setActiveLayer(self.vl)
        elif str(town) == 'Waldoboro':
            self.vl = QgsProject.instance().mapLayersByName('3DContours2ft_Waldoboro')[0]
            self.iface.setActiveLayer(self.vl)
        elif str(town) == 'West Bath':
            self.vl = QgsProject.instance().mapLayersByName('3DContours2ft_West_Bath')[0]
            self.iface.setActiveLayer(self.vl)
        elif str(town) == 'Westport Island':
            self.vl = QgsProject.instance().mapLayersByName('3DContours2ft_Westport_Island')[0]
            self.iface.setActiveLayer(self.vl)
        elif str(town) == 'Wiscasset':
            self.vl = QgsProject.instance().mapLayersByName('3DContours2ft_Wiscasset')[0]
            self.iface.setActiveLayer(self.vl)
        elif str(town) == 'Woolwich':
            self.vl = QgsProject.instance().mapLayersByName('3DContours2ft_Woolwich')[0]
            self.iface.setActiveLayer(self.vl)
        else:
            return 'X'

        processing.runAndLoadResults("qgis:intersection",
                                     {'INPUT': self.vl,
                                      'OUTPUT': 'memory:tmp',
                                      'OVERLAY': layerOutput,
                                      }, feedback=self.fb)

    def intersectALL(self, inputLayer, town):
        _cad_intersection(self, inputLayer, town)


class sgis_exportCAD(object):

    def __init__(self, iface, cV, pV, aeV, veV, hV, sV, rdsV):

        self.iface = iface
        self.cV = cV
        self.pV = pV
        self.aeV = aeV
        self.veV = veV
        self.hV = hV
        self.sV = sV
        self.rdsV = rdsV

    def initGui(self, cV, pV, aeV, veV, hV, sV, rdsV):

        self.run(cV, pV, aeV, veV, hV, sV, rdsV)

    def run(self, cV, pV, aeV, veV, hV, sV, rdsV):

        _cad_options(self, cV, pV, aeV, veV, hV, sV, rdsV)

        self.iface.mapCanvas().selectionChanged.connect(self.select_changed)
        self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
        self.iface.setActiveLayer(self.vl)
        aLayer = self.iface.activeLayer()
        feats_count = aLayer.selectedFeatureCount()

        msg = QMessageBox()
        msg.setWindowTitle('User Export')
        msg.setText('Extents will be used for intersections.  Please ensure you have a job selected before continuing.  Click OK to proceed.')
        cont = msg.addButton('Continue', QMessageBox.AcceptRole)
        cancel = msg.addButton('Cancel', QMessageBox.RejectRole)
        msg.setDefaultButton(cont)
        msg.exec()
        msg.deleteLater()
        
        if msg.clickedButton() is cont:
        
          try:
            feat = self.iface.activeLayer().selectedFeatures()[0]
          except Exception as e:
            self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            QMessageBox.critical(self.iface.mainWindow(), "No Selection",
                                 "Please ensure that you have a job feature selected\nand attempt to "
                                 "generate the outputs again.\n\n"
                                 "Details: " + str(exc_type) + ' ' + str(fname) + ' ' + str(
                                     exc_tb.tb_lineno) + ' ' + str(e))
            return
                   
          jobNo = str(feat["job_number"])
          town = str(feat["town"])
          self.iface.actionSelect().trigger()
          ext = self.iface.mapCanvas().extent()
          ext_g = QgsGeometry.fromRect(ext)
          QgsMessageLog.logMessage('Using extents to create mask...', 'sGIS', level=Qgis.Info)

          mask = QgsVectorLayer('Polygon?crs={}'.format(
              self.iface.mapCanvas().mapSettings().destinationCrs().authid()), 'ExtentPolyTemp', 'memory')
          feature = QgsFeature()
          feature.setGeometry(ext_g)
          added, _ = mask.dataProvider().addFeatures([feature])
          if not added:
              _cad_error(self.iface, 'Could not create the CAD export extent mask.')
          mask.updateExtents()
          QgsProject.instance().addMapLayer(mask)

          sym = QgsSymbol.defaultSymbol(mask.geometryType())
          sym.setOpacity(1)
          s = sym.symbolLayers()[0]
          s.setColor(QColor("transparent"))
          s.setStrokeColor(QColor('fuchsia'))
          # s.setStrokeWidth(1)

          mask.setRenderer( QgsSingleSymbolRenderer( sym ) )
          mask.updateExtents()
          mask.triggerRepaint()
          
          self.vl = QgsProject.instance().mapLayersByName('ExtentPolyTemp')[0]
          self.iface.setActiveLayer(self.vl)
          self.vl.selectAll()
          feat = self.iface.activeLayer().selectedFeatures()[0]
          self.select_changed(jobNo, town)
          
        else:
            QgsMessageLog.logMessage('DEBUG: CAD Export (New) cancelled.', 'sGIS', level=Qgis.Info)
            try:
                self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
            except Exception as e:
                pass
            return
        
        resetLegend()
        
        # cleanupCAD.run(self)

    @_cad_generation
    def select_changed(self, jobNo, town):

        try:
            self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
        except Exception as e:
            pass

        import datetime
        year = datetime.datetime.today().strftime('%Y')
        jobYear = '20' + jobNo[:2]

        if jobYear == year:
            year = year
        else:
            year = jobYear

        with _cad_step('CAD output folder preparation'):
            path = jobFolders(jobNo, self.iface)
        if path is None:
            return
        gispath = os.path.join(path, "GIS")

        self.iface.actionCopyFeatures().trigger()
        self.fields = self.iface.activeLayer().fields()

        self.tmpLayer = self.vl
        self.iface.actionIdentify().trigger()

        self.bufferPOLY('ExtentPolyTemp')

        slopeTIFF = gispath + "\\midcoastSlope.tiff"
        slopeSHP = gispath + "\\midcoastSlope.shp"
        slopeSHPfinal = gispath + "\\midcoastSlopeFINAL.shp"
        slopeDXF = gispath + "\\midcoastSlope.dxf"

        self.layerOutput = self.outputLayer
        sources = _cad_sources(self, self.layerOutput)
        self.slopeLayer = sources.get('slope')

        filenames = _cad_vectors(self, sources, town, gispath)
        if self.sV == 2:
            slope = _cad_slope(self, gispath)
            if slope is not None:
                filenames.append(slope)

        _cad_merge(self, filenames, os.path.join(gispath, 'GIS_UserExport.dxf'))

        with _cad_step('CAD intermediate file cleanup'):
            for filename in filenames:
                stem = os.path.splitext(filename)[0]
                candidates = [filename] + [stem + extension for extension in (
                    '.shp', '.shx', '.dbf', '.prj', '.cpg', '.qix')]
                if filename == slopeDXF:
                    candidates.extend([slopeTIFF] + [os.path.splitext(path)[0] + extension
                        for path in (slopeSHP, slopeSHPfinal)
                        for extension in ('.shp', '.shx', '.dbf', '.prj', '.cpg', '.qix')])
                for candidate in dict.fromkeys(candidates):
                    if not os.path.isfile(candidate):
                        continue
                    try:
                        with _cad_step('CAD deleting {}'.format(os.path.basename(candidate))):
                            os.remove(candidate)
                    except OSError as error:
                        QgsMessageLog.logMessage('CAD could not delete {}: {}'.format(candidate, error),
                                                 'sGIS', level=Qgis.Warning)
            
        _cad_layer_cleanup(self)

        try:
            self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
        except Exception as e:
            pass
        resetLegend()
       
    @_cad_step('CAD extent buffer creation')
    def bufferPOLY(self, sInputLayer):

        # import Processing
        # Processing.initialize()
        inputL = QgsProject.instance().mapLayersByName(sInputLayer)[0]

        self.fb = QgsProcessingFeedback()
        self.context = QgsProcessingContext
        # QgsMessageLog.logMessage(sInputLayer, 'sGIS', level=Qgis.Info)
        self.outputLayer = processing.run("native:buffer", {
            'INPUT': sInputLayer,
            'DISSOLVE': False,
            'DISTANCE': 400,
            'END_CAP_STYLE': 2,
            'JOIN_STYLE': 0,
            'MITER_LIMIT': 2,
            'SEGMENTS': 10,
            'OUTPUT': 'memory:',
            'PREDICATE': [0]}, feedback=self.fb)['OUTPUT']

        try:
            QgsProject.instance().addMapLayer(self.outputLayer)
            self.iface.setActiveLayer(self.outputLayer)
            layer = QgsProject.instance().mapLayersByName('ExtentPolyTemp')[0]
            QgsProject.instance().removeMapLayer(layer.id())
            return 1

        except Exception as e:

            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            QMessageBox.critical(self.iface.mainWindow(), "EXCEPTION",
                                 "Details: " + str(exc_type) + ' ' + str(fname) + ' ' + str(
                                     exc_tb.tb_lineno) + ' ' + str(e))

    def exportTIFF(self, layer, filename):

        layerOutput = QgsProject.instance().mapLayersByName('output')[0]

        # Processing.initialize()
        self.fb = QgsProcessingFeedback()
        self.context = QgsProcessingContext

        self.outputLayer = processing.run("gdal:cliprasterbymasklayer", {
            'INPUT': layer,
            'KEEP_RESOLUTION': False,
            'MASK': layerOutput,
            'NODATA': 0, 'OPTIONS': '',
            'OUTPUT': filename,}, feedback=self.fb)['OUTPUT']

        # add raster layer to canvas
        self.iface.addRasterLayer(filename, "tmp_slope")

    def exportSHP(self, layer, filename):
        _cad_export_shp(self, layer, filename)

    def exportGeoJSON(self, layer, filename):

        extent = self.iface.mapCanvas().extent()
        context = QgsProject.instance().transformContext()

        options = QgsVectorFileWriter.SaveVectorOptions()
        options.driverName = "GeoJSON"
        options.fileEncoding = "UTF-8"
        options.overrideGeometryType=QgsWkbTypes.LineStringZ
        options.filterExtent = extent
        options.skipAttributeCreation = True
        options.forceMulti = False
        options.includeZ = True

        options.ct = QgsCoordinateTransform(layer.crs(), QgsCoordinateReferenceSystem.fromEpsgId(102684),
                                                 QgsProject.instance())
        QgsVectorFileWriter.writeAsVectorFormatV2(layer, filename, context, options)
        QgsProject.instance().removeMapLayer(layer.id())

    def multi2single(self, layer):

        # Processing.initialize()
        self.fb = QgsProcessingFeedback()
        self.context = QgsProcessingContext

        algSingle = processing.runAndLoadResults("qgis:multiparttosingleparts",
                                                 {'INPUT': layer, 'OUTPUT': 'TEMPORARY_OUTPUT'})

    def polygonize(self, layer, filename):

        # Processing.initialize()
        self.fb = QgsProcessingFeedback()
        self.context = QgsProcessingContext

        self.outputLayer = processing.run("gdal:polygonize", {
            'BAND': 1, 'EIGHT_CONNECTEDNESS': False, 'FIELD': 'DN',
            'INPUT': layer,
            'OUTPUT': filename,}, feedback=self.fb)['OUTPUT']

        l = QgsVectorLayer(filename, "tmp_slopeSHP", "ogr")
        QgsProject.instance().addMapLayer(l)
        QgsProject.instance().removeMapLayer(layer.id())

    def intersectCONTOURS(self, town):

        # Processing.initialize()
        QgsMessageLog.logMessage('CONTOUR TOWN: ' + town, 'sGIS', level=Qgis.Info)
        layerOutput = QgsProject.instance().mapLayersByName('output')[0]
        self.fb = QgsProcessingFeedback()
        self.context = QgsProcessingContext
        if str(town) == 'Southport':
            self.vl = QgsProject.instance().mapLayersByName('3DContours2ft_Southport')[0]
            self.iface.setActiveLayer(self.vl)
        elif str(town) == 'Bath':
            self.vl = QgsProject.instance().mapLayersByName('3DContours2ft_Bath')[0]
            self.iface.setActiveLayer(self.vl)
        elif str(town) == 'Boothbay':
            self.vl = QgsProject.instance().mapLayersByName('3DContours2ft_Boothbay')[0]
            self.iface.setActiveLayer(self.vl)
        elif str(town) == 'Boothbay Harbor':
            self.vl = QgsProject.instance().mapLayersByName('3DContours2ft_Boothbay-Harbor')[0]
            self.iface.setActiveLayer(self.vl)
        elif str(town) == 'Bremen':
            self.vl = QgsProject.instance().mapLayersByName('3DContours2ft_Bremen')[0]
            self.iface.setActiveLayer(self.vl)
        elif str(town) == 'Bristol':
            self.vl = QgsProject.instance().mapLayersByName('3DContours2ft_Bristol')[0]
            self.iface.setActiveLayer(self.vl)
        elif str(town) == 'Damariscotta':
            self.vl = QgsProject.instance().mapLayersByName('3DContours2ft_Damariscotta')[0]
            self.iface.setActiveLayer(self.vl)
        elif str(town) == 'Edgecomb':
            self.vl = QgsProject.instance().mapLayersByName('3DContours2ft_Edgecomb')[0]
            self.iface.setActiveLayer(self.vl)
        elif str(town) == 'Friendship':
            self.vl = QgsProject.instance().mapLayersByName('3DContours_Friendship')[0]
            self.iface.setActiveLayer(self.vl)
        elif str(town) == 'Georgetown':
            self.vl = QgsProject.instance().mapLayersByName('3DContours2ft_Georgetown')[0]
            self.iface.setActiveLayer(self.vl)
        elif str(town) == 'Harpswell':
            self.vl = QgsProject.instance().mapLayersByName('3DContours2ft_Harpswell')[0]
            self.iface.setActiveLayer(self.vl)
        elif str(town) == 'Jefferson':
            self.vl = QgsProject.instance().mapLayersByName('3DContours2ft_Jefferson')[0]
            self.iface.setActiveLayer(self.vl)
        elif str(town) == 'Newcastle':
            self.vl = QgsProject.instance().mapLayersByName('3DContours2ft_Newcastle')[0]
            self.iface.setActiveLayer(self.vl)
        elif str(town) == 'Nobleboro':
            self.vl = QgsProject.instance().mapLayersByName('3DContours2ft_Nobleboro')[0]
            self.iface.setActiveLayer(self.vl)
        elif str(town) == 'Phippsburg':
            self.vl = QgsProject.instance().mapLayersByName('3DContours2ft_Phippsburg')[0]
            self.iface.setActiveLayer(self.vl)
        elif str(town) == 'South Bristol':
            self.vl = QgsProject.instance().mapLayersByName('3DContours2ft_South_Bristol')[0]
            self.iface.setActiveLayer(self.vl)
        elif str(town) == 'Waldoboro':
            self.vl = QgsProject.instance().mapLayersByName('3DContours2ft_Waldoboro')[0]
            self.iface.setActiveLayer(self.vl)
        elif str(town) == 'West Bath':
            self.vl = QgsProject.instance().mapLayersByName('3DContours2ft_West_Bath')[0]
            self.iface.setActiveLayer(self.vl)
        elif str(town) == 'Westport Island':
            self.vl = QgsProject.instance().mapLayersByName('3DContours2ft_Westport_Island')[0]
            self.iface.setActiveLayer(self.vl)
        elif str(town) == 'Wiscasset':
            self.vl = QgsProject.instance().mapLayersByName('3DContours2ft_Wiscasset')[0]
            self.iface.setActiveLayer(self.vl)
        elif str(town) == 'Woolwich':
            self.vl = QgsProject.instance().mapLayersByName('3DContours2ft_Woolwich')[0]
            self.iface.setActiveLayer(self.vl)
        else:
            return 'X'

        processing.runAndLoadResults("qgis:intersection",
                                     {'INPUT': self.vl,
                                      'OUTPUT': 'memory:tmp',
                                      'OVERLAY': layerOutput,
                                      }, feedback=self.fb)

    def intersectALL(self, inputLayer, town):
        _cad_intersection(self, inputLayer, town)

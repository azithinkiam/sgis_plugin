import os
import ezdxf
from ezdxf.addons import Importer
import sys

from PyQt5.QtWidgets import QAction, QMessageBox, QDialog, QCheckBox
from PyQt5.QtGui import QIcon, QFont, QGuiApplication, QColor
from PyQt5.QtCore import Qt, QRectF, QVariant
from qgis.core import (
    QgsProject, QgsMessageLog, Qgis, QgsVectorLayer, QgsField, QgsVectorFileWriter,
    QgsCoordinateTransform, QgsCoordinateReferenceSystem, QgsWkbTypes, QgsProcessingFeedback,
    QgsProcessingContext, QgsGeometry, QgsSymbol, QgsSingleSymbolRenderer
)
from qgis import processing
from functools import partial

from .sgis_config import jobsPath
from .sgis_utils import jobFolders, resetLegend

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

        self.cV = cV
        self.pV = pV
        self.aeV = aeV
        self.veV = veV
        self.hV = hV
        self.sV = sV
        self.rdsV = rdsV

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
            msg.exec_()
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
            jobNo = str(feat["job_no"])

            msg = QMessageBox()
            msg.setWindowTitle('Selection')
            msg.setText(str(jobNo) + ' is selected. Do you want to use that selection or choose a '
                                           'new selection?')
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
                msg.exec_()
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

        QgsMessageLog.logMessage('DXF Generation Complete.', 'sGIS', level=Qgis.Info)
        resetLegend()
        self.vl = QgsProject.instance().mapLayersByName('jobs')[0]
        self.iface.setActiveLayer(self.vl)

    def select_changed(self):

        try:
            self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
        except Exception as e:
            pass

        try:
            feat = self.iface.activeLayer().selectedFeatures()[0]
            jobNo = str(feat["job_no"])

            msg = QMessageBox()
            msg.setWindowTitle('SOURCE Job')
            msg.setText('JobNo: ' + jobNo + ' has been selected. Continue?')
            edit = msg.addButton('Select Job', QMessageBox.AcceptRole)
            cancel = msg.addButton('Cancel', QMessageBox.RejectRole)
            msg.setDefaultButton(edit)
            QGuiApplication.setOverrideCursor(Qt.ArrowCursor)
            msg.exec_()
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

                path = os.path.join(jobsPath, year, jobNo)  # need to programattically grab year
                jobFolders(jobNo)
                gispath = os.path.join(path, "GIS")

                town = str(feat["town"])

                self.iface.actionCopyFeatures().trigger()
                self.fields = self.iface.activeLayer().fields()

                self.tmpLayer = QgsVectorLayer('MultiPolygon?crs=EPSG:102684', 'tmp_buffer', 'memory')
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

                contoursSHP = gispath + "\\contours.shp"
                contoursDXF = gispath + "\\contours.dxf"
                contoursGeoJSON = gispath + "\\contours.geojson"
                aZoneSHP = gispath + "\\aZone.shp"
                aZoneDXF = gispath + "\\aZone.dxf"
                veZoneSHP = gispath + "\\veZone.shp"
                veZoneDXF = gispath + "\\veZone.dxf"
                parcelsSHP = gispath + "\\parcels.shp"
                parcelsDXF = gispath + "\\parcels.dxf"
                hat2015SHP = gispath + "\\hat2015.shp"
                hat2015DXF = gispath + "\\hat2015.dxf"
                slopeTIFF = gispath + "\\midcoastSlope.tiff"
                slopeSHP = gispath + "\\midcoastSlope.shp"
                slopeSHPfinal = gispath + "\\midcoastSlopeFINAL.shp"
                slopeDXF = gispath + "\\midcoastSlope.dxf"
                rdsSHP = gispath + "\\rds.shp"
                rdsDXF = gispath + "\\rds.dxf"

                aZoneLayer = QgsProject.instance().mapLayersByName('S_Fld_Haz_Ar')[0]
                veZoneLayer = QgsProject.instance().mapLayersByName('S_Fld_Haz_Ar VE')[0]
                parcelsLayer = QgsProject.instance().mapLayersByName('Parcels')[0]
                hat2015Layer = QgsProject.instance().mapLayersByName('HAT_2015')[0]
                rdsLayer = QgsProject.instance().mapLayersByName('ng911rdss')[0]
                self.slopeLayer = \
                QgsProject.instance().mapLayersByName('MidcoastSlopeGreaterThan20PctGreaterThan2AcMask')[0]

                self.layerOutput = QgsProject.instance().mapLayersByName('output')[0]

                import subprocess

                filenames = []

                # NEED CLEAN EXIT IF UNSUPPORTED TOWN.
                if self.cV == 2:
                    self.intersectCONTOURS(town)
                    self.iLayer = QgsProject.instance().mapLayersByName('Intersection')[0]
                    self.multi2single(self.iLayer)
                    self.sLayer = QgsProject.instance().mapLayersByName('Single parts')[0]
                    self.exportGeoJSON(self.sLayer, contoursGeoJSON)
                    self.exportSHP(self.iLayer, contoursSHP)
                    command = ["ogr2ogr", "-skipfailures", "-f", "DXF", "-zField", """Elev_FT""", contoursDXF,
                               contoursSHP]
                    subprocess.check_call(command, stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
                    filenames.append(gispath + "\\contours.dxf")

                if self.aeV == 2:
                    self.intersectALL(aZoneLayer, town)
                    self.iLayer = QgsProject.instance().mapLayersByName('Intersection')[0]
                    self.exportSHP(self.iLayer, aZoneSHP)
                    command = ["ogr2ogr", "-skipfailures", "-f", "DXF", aZoneDXF, aZoneSHP]
                    subprocess.check_call(command, stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
                    filenames.append(gispath + "\\aZone.dxf")
                if self.veV == 2:
                    self.intersectALL(veZoneLayer, town)
                    self.iLayer = QgsProject.instance().mapLayersByName('Intersection')[0]
                    self.exportSHP(self.iLayer, veZoneSHP)
                    command = ["ogr2ogr", "-skipfailures", "-f", "DXF", veZoneDXF, veZoneSHP]
                    subprocess.check_call(command, stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
                    filenames.append(gispath + "\\veZone.dxf")
                if self.rdsV == 2:
                    self.intersectALL(rdsLayer, town)
                    self.iLayer = QgsProject.instance().mapLayersByName('Intersection')[0]
                    self.exportSHP(self.iLayer, rdsSHP)
                    command = ["ogr2ogr", "-skipfailures", "-f", "DXF", rdsDXF, rdsSHP]
                    subprocess.check_call(command, stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
                    filenames.append(gispath + "\\rds.dxf")
                if self.pV == 2:
                    self.intersectALL(parcelsLayer, town)
                    self.iLayer = QgsProject.instance().mapLayersByName('Intersection')[0]
                    self.exportSHP(self.iLayer, parcelsSHP)
                    command = ["ogr2ogr", "-skipfailures", "-f", "DXF", parcelsDXF, parcelsSHP]
                    subprocess.check_call(command, stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
                    filenames.append(gispath + "\\parcels.dxf")
                if self.hV == 2:
                    self.intersectALL(hat2015Layer, town)
                    self.iLayer = QgsProject.instance().mapLayersByName('Intersection')[0]
                    self.exportSHP(self.iLayer, hat2015SHP)
                    command = ["ogr2ogr", "-skipfailures", "-f", "DXF", hat2015DXF, hat2015SHP]
                    subprocess.check_call(command, stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
                    filenames.append(gispath + "\\hat2015.dxf")
                if self.sV == 2:
                    self.exportTIFF(self.slopeLayer, slopeTIFF)
                    layerSlope = QgsProject.instance().mapLayersByName('tmp_slope')[0]
                    self.polygonize(layerSlope, slopeSHP)
                    layerSlopeSHP = QgsProject.instance().mapLayersByName('tmp_slopeSHP')[0]
                    dataProvider = layerSlopeSHP.dataProvider()
                    dataProvider.addAttributes([QgsField("Layer", QVariant.String)])

                    for f in layerSlopeSHP.getFeatures():
                        self.iface.actionToggleEditing().trigger()
                        idx = dataProvider.fieldNameIndex('Layer')
                        layerSlopeSHP.changeAttributeValue(f.id(), idx, 'GOV-GIS-SLOPE')
                        layerSlopeSHP.updateFields()
                        self.iface.activeLayer().commitChanges()

                    self.tsLayer = QgsProject.instance().mapLayersByName('tmp_slopeSHP')[0]
                    self.exportSHP(self.tsLayer, slopeSHPfinal)
                    command = ["ogr2ogr", "-skipfailures", "-f", "DXF", slopeDXF, slopeSHPfinal]
                    subprocess.check_call(command, stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
                    filenames.append(gispath + "\\midcoastSlope.dxf")

                def merge(source, target):
                    importer = Importer(source, target)
                    importer.import_modelspace()
                    importer.finalize()

                base_dxf = ezdxf.readfile(filenames[0])

                for filename in filenames:
                    merge_dxf = ezdxf.readfile(filename)
                    QgsMessageLog.logMessage('filename: ' + '"' + str(filename) + '"', 'sGIS', level=Qgis.Info)
                    merge(merge_dxf, base_dxf)

                base_dxf.saveas(gispath + "\\CAD_merged.dxf")

                layer = QgsProject.instance().mapLayersByName('output')[0]
                QgsProject.instance().removeMapLayer(layer.id())
                self.iface.messageBar().clearWidgets()
                resetLegend()

                try:
                    layer = QgsProject.instance().mapLayersByName('Intersection')[0]
                    QgsProject.instance().removeMapLayer(layer.id())
                    resetLegend()
                except Exception as e:
                    resetLegend()
                    pass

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
            layer = QgsProject.instance().mapLayersByName('tmp_buffer')[0]
            QgsProject.instance().removeMapLayer(layer.id())
            self.iface.messageBar().clearWidgets()
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            QMessageBox.critical(self.iface.mainWindow(), "EXCEPTION",
                                 "Details: " + str(exc_type) + ' ' + str(fname) + ' ' + str(
                                     exc_tb.tb_lineno) + ' ' + str(e))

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

        extent = self.iface.mapCanvas().extent()
        context = QgsProject.instance().transformContext()

        options = QgsVectorFileWriter.SaveVectorOptions()
        options.driverName = "ESRI Shapefile"
        options.fileEncoding = "UTF-8"
        options.overrideGeometryType=QgsWkbTypes.MultiLineStringZ
        options.filterExtent = extent
        options.ct = QgsCoordinateTransform(layer.crs(), QgsCoordinateReferenceSystem.fromEpsgId(102684),
                                                 QgsProject.instance())
        QgsVectorFileWriter.writeAsVectorFormatV2(layer, filename, context, options)
        QgsProject.instance().removeMapLayer(layer.id())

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

        # Processing.initialize()
        self.fb = QgsProcessingFeedback()
        self.context = QgsProcessingContext
        self.vl = inputLayer
        outputLayer = QgsProject.instance().mapLayersByName('output')[0]

        if self.vl == QgsProject.instance().mapLayersByName('Parcels')[0]:
            self.vl.setSubsetString("town = '{}' ".format(town))

        if self.vl == QgsProject.instance().mapLayersByName('ng911rdss')[0]:
            self.vl.setSubsetString("TOWN = '{}' ".format(town))

        self.iface.setActiveLayer(self.vl)

        processing.runAndLoadResults("qgis:intersection",
                                     {'INPUT': self.vl,
                                      'OUTPUT': 'memory:tmp',
                                      'OVERLAY': outputLayer,
                                      }, feedback=self.fb)

        if self.vl == QgsProject.instance().mapLayersByName('Parcels')[0]:
            self.vl.setSubsetString("")

        if self.vl == QgsProject.instance().mapLayersByName('ng911rdss')[0]:
            self.vl.setSubsetString("")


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

        self.cV = cV
        self.pV = pV
        self.aeV = aeV
        self.veV = veV
        self.hV = hV
        self.sV = sV
        self.rdsV = rdsV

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
        msg.exec_()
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
                   
          jobNo = str(feat["job_no"])
          town = str(feat["town"])
          self.iface.actionSelect().trigger()
          p = QgsProject.instance()
          ext = self.iface.mapCanvas().extent()
          ext_g = QgsGeometry.fromRect(ext)
          QgsMessageLog.logMessage('Using extents to create mask...', 'sGIS', level=Qgis.Info)

          mask = QgsVectorLayer(f'?query=SELECT SetSRID(ST_GeomFromText(\'{ext_g.asWkt()}\'), {int(p.crs().authid().replace("ESRI:",""))})', 'ExtentPolyTemp', 'virtual')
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
        QgsMessageLog.logMessage('DXF Generation Complete, TempFiles Deleted...?', 'sGIS', level=Qgis.Info)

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

        path = os.path.join(jobsPath, year, jobNo)
        jobFolders(jobNo)
        gispath = os.path.join(path, "GIS")

        self.iface.actionCopyFeatures().trigger()
        self.fields = self.iface.activeLayer().fields()

        self.tmpLayer = self.vl
        self.iface.actionIdentify().trigger()

        self.bufferPOLY('ExtentPolyTemp')

        contoursSHP = gispath + "\\contours.shp"
        contoursDXF = gispath + "\\contours.dxf"
        contoursGeoJSON = gispath + "\\contours.geojson"
        aZoneSHP = gispath + "\\aZone.shp"
        aZoneDXF = gispath + "\\aZone.dxf"
        veZoneSHP = gispath + "\\veZone.shp"
        veZoneDXF = gispath + "\\veZone.dxf"
        parcelsSHP = gispath + "\\parcels.shp"
        parcelsDXF = gispath + "\\parcels.dxf"
        hat2015SHP = gispath + "\\hat2015.shp"
        hat2015DXF = gispath + "\\hat2015.dxf"
        slopeTIFF = gispath + "\\midcoastSlope.tiff"
        slopeSHP = gispath + "\\midcoastSlope.shp"
        slopeSHPfinal = gispath + "\\midcoastSlopeFINAL.shp"
        slopeDXF = gispath + "\\midcoastSlope.dxf"
        rdsSHP = gispath + "\\rds.shp"
        rdsDXF = gispath + "\\rds.dxf"

        aZoneLayer = QgsProject.instance().mapLayersByName('S_Fld_Haz_Ar')[0]
        veZoneLayer = QgsProject.instance().mapLayersByName('S_Fld_Haz_Ar VE')[0]
        parcelsLayer = QgsProject.instance().mapLayersByName('Parcels')[0]
        hat2015Layer = QgsProject.instance().mapLayersByName('HAT_2015')[0]
        rdsLayer = QgsProject.instance().mapLayersByName('ng911rdss')[0]
        self.slopeLayer = \
        QgsProject.instance().mapLayersByName('MidcoastSlopeGreaterThan20PctGreaterThan2AcMask')[0]

        self.layerOutput = QgsProject.instance().mapLayersByName('output')[0]

        import subprocess

        filenames = []

        if self.cV == 2:
            self.intersectCONTOURS(town)
            try:
              self.iLayer = QgsProject.instance().mapLayersByName('Intersection')[0]
              self.multi2single(self.iLayer)
              self.sLayer = QgsProject.instance().mapLayersByName('Single parts')[0]
              self.exportGeoJSON(self.sLayer, contoursGeoJSON)
              self.exportSHP(self.iLayer, contoursSHP)
              command = ["ogr2ogr", "-skipfailures", "-f", "DXF", "-zField", """Elev_FT""", contoursDXF,
                         contoursSHP]
              subprocess.check_call(command, stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
              filenames.append(gispath + "\\contours.dxf")
            except Exception as e:
                QgsMessageLog.logMessage('EXCEPTION: ' + str(e), 'sGIS', level=Qgis.Info)
                msg = QMessageBox()
                msg.setWindowTitle('CONTOURS UNAVAILABLE!')
                msg.setText('There are no contours available for this town.  Please try again without contours.')
                cont = msg.addButton('Continue', QMessageBox.AcceptRole)
                msg.setDefaultButton(cont)
                msg.exec_()
                msg.deleteLater()
                if msg.clickedButton() is cont:
                    self.iface.actionSelect().trigger()
                    layer = QgsProject.instance().mapLayersByName('output')[0]
                    QgsProject.instance().removeMapLayer(layer.id())
                    self.iface.messageBar().clearWidgets()
                    QgsMessageLog.logMessage('DEBUG: NO CONTOURS - Exiting...', 'sGIS', level=Qgis.Info)
                    try:
                        self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
                    except Exception as e:
                        pass
                    return
                    
                else:
                    return

        if self.aeV == 2:
            self.intersectALL(aZoneLayer, town)
            self.iLayer = QgsProject.instance().mapLayersByName('Intersection')[0]
            self.exportSHP(self.iLayer, aZoneSHP)
            command = ["ogr2ogr", "-skipfailures", "-f", "DXF", aZoneDXF, aZoneSHP]
            subprocess.check_call(command, stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
            filenames.append(gispath + "\\aZone.dxf")
        if self.veV == 2:
            self.intersectALL(veZoneLayer, town)
            self.iLayer = QgsProject.instance().mapLayersByName('Intersection')[0]
            self.exportSHP(self.iLayer, veZoneSHP)
            command = ["ogr2ogr", "-skipfailures", "-f", "DXF", veZoneDXF, veZoneSHP]
            subprocess.check_call(command, stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
            filenames.append(gispath + "\\veZone.dxf")
        if self.rdsV == 2:
            self.intersectALL(rdsLayer, town)
            self.iLayer = QgsProject.instance().mapLayersByName('Intersection')[0]
            self.exportSHP(self.iLayer, rdsSHP)
            command = ["ogr2ogr", "-skipfailures", "-f", "DXF", rdsDXF, rdsSHP]
            subprocess.check_call(command, stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
            filenames.append(gispath + "\\rds.dxf")
        if self.pV == 2:
            self.intersectALL(parcelsLayer, town)
            self.iLayer = QgsProject.instance().mapLayersByName('Intersection')[0]
            self.exportSHP(self.iLayer, parcelsSHP)
            command = ["ogr2ogr", "-skipfailures", "-f", "DXF", parcelsDXF, parcelsSHP]
            subprocess.check_call(command, stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
            filenames.append(gispath + "\\parcels.dxf")
        if self.hV == 2:
            self.intersectALL(hat2015Layer, town)
            self.iLayer = QgsProject.instance().mapLayersByName('Intersection')[0]
            self.exportSHP(self.iLayer, hat2015SHP)
            command = ["ogr2ogr", "-skipfailures", "-f", "DXF", hat2015DXF, hat2015SHP]
            subprocess.check_call(command, stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
            filenames.append(gispath + "\\hat2015.dxf")
        if self.sV == 2:
            self.exportTIFF(self.slopeLayer, slopeTIFF)
            layerSlope = QgsProject.instance().mapLayersByName('tmp_slope')[0]
            self.polygonize(layerSlope, slopeSHP)
            layerSlopeSHP = QgsProject.instance().mapLayersByName('tmp_slopeSHP')[0]
            dataProvider = layerSlopeSHP.dataProvider()
            dataProvider.addAttributes([QgsField("Layer", QVariant.String)])

            for f in layerSlopeSHP.getFeatures():
                self.iface.actionToggleEditing().trigger()
                idx = dataProvider.fieldNameIndex('Layer')
                layerSlopeSHP.changeAttributeValue(f.id(), idx, 'GOV-GIS-SLOPE')
                layerSlopeSHP.updateFields()
                self.iface.activeLayer().commitChanges()

            self.tsLayer = QgsProject.instance().mapLayersByName('tmp_slopeSHP')[0]
            self.exportSHP(self.tsLayer, slopeSHPfinal)
            command = ["ogr2ogr", "-skipfailures", "-f", "DXF", slopeDXF, slopeSHPfinal]
            subprocess.check_call(command, stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
            filenames.append(gispath + "\\midcoastSlope.dxf")

        def merge(source, target):
            importer = Importer(source, target)
            importer.import_modelspace()
            importer.finalize()

        base_dxf = ezdxf.readfile(filenames[0])

        for filename in filenames:
            merge_dxf = ezdxf.readfile(filename)
            QgsMessageLog.logMessage('filename: ' + '"' + str(filename) + '"', 'sGIS', level=Qgis.Info)
            merge(merge_dxf, base_dxf)

        base_dxf.saveas(gispath + "\\GIS_UserExport.dxf")
        
        path = os.path.join(jobsPath, year, jobNo) 
        gispath = os.path.join(path, "GIS")
        
        from pathlib import Path
        import time
        keep = ['GIS_UserExport.dxf','CAD_merged.dxf','contours.geojson']
        root = Path(gispath)
        
        for path in root.iterdir():
        
            try:
                if path.name not in keep:
                    path.unlink()
            except Exception as e:
        
                exc_type, exc_obj, exc_tb = sys.exc_info()
                fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
                QgsMessageLog.logMessage("File Deletion Error - Details: " + str(exc_type) + ' ' + str(fname) + ' ' + str(exc_tb.tb_lineno) + ' ' + str(e), 'sGIS', level=Qgis.Info)
            
        layer = QgsProject.instance().mapLayersByName('output')[0]
        QgsProject.instance().removeMapLayer(layer.id())
        self.iface.messageBar().clearWidgets()
        resetLegend()

        try:
            layer = QgsProject.instance().mapLayersByName('Intersection')[0]
            QgsProject.instance().removeMapLayer(layer.id())
            resetLegend()
        except Exception as e:
            resetLegend()
            pass

        try:
            self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
        except Exception as e:
            pass
        resetLegend()
       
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

        extent = self.iface.mapCanvas().extent()
        context = QgsProject.instance().transformContext()

        options = QgsVectorFileWriter.SaveVectorOptions()
        options.driverName = "ESRI Shapefile"
        options.fileEncoding = "UTF-8"
        options.overrideGeometryType=QgsWkbTypes.MultiLineStringZ
        options.filterExtent = extent
        options.ct = QgsCoordinateTransform(layer.crs(), QgsCoordinateReferenceSystem.fromEpsgId(102684),
                                                 QgsProject.instance())
        QgsVectorFileWriter.writeAsVectorFormatV2(layer, filename, context, options)
        QgsProject.instance().removeMapLayer(layer.id())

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

        # Processing.initialize()
        self.fb = QgsProcessingFeedback()
        self.context = QgsProcessingContext
        self.vl = inputLayer
        outputLayer = QgsProject.instance().mapLayersByName('output')[0]

        if self.vl == QgsProject.instance().mapLayersByName('Parcels')[0]:
            self.vl.setSubsetString("town = '{}' ".format(town))

        if self.vl == QgsProject.instance().mapLayersByName('ng911rdss')[0]:
            self.vl.setSubsetString("TOWN = '{}' ".format(town))

        self.iface.setActiveLayer(self.vl)

        processing.runAndLoadResults("qgis:intersection",
                                     {'INPUT': self.vl,
                                      'OUTPUT': 'memory:tmp',
                                      'OVERLAY': outputLayer,
                                      }, feedback=self.fb)

        if self.vl == QgsProject.instance().mapLayersByName('Parcels')[0]:
            self.vl.setSubsetString("")

        if self.vl == QgsProject.instance().mapLayersByName('ng911rdss')[0]:
            self.vl.setSubsetString("")

            

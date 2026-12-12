import datetime
import math
import os
import shutil
import subprocess
import sys

from qgis.PyQt.QtWidgets import QMessageBox
from qgis.core import QgsProject, QgsMessageLog, Qgis

from .sgis_config import wwwRootFolder, wwwURL, potreeConverter
from .sgis_utils import jobFolders, resetLegend

class sgis_ExportPotree:
    def __init__(self, iface, use_job_no, page_name, file_las, file_ply, file_obj, obj_x, obj_y, obj_z, obj_scale, obj_rotation, include_contours):
        """
        Initialize the Potree export class with all required parameters.
        """
        self.iface = iface
        self.use_job_no = use_job_no
        self.page_name = page_name
        self.file_las = file_las
        self.file_ply = file_ply
        self.file_obj = file_obj
        self.obj_x = obj_x
        self.obj_y = obj_y
        self.obj_z = obj_z
        self.obj_scale = obj_scale
        self.obj_rotation = self._parse_rotation(obj_rotation)
        self.include_contours = include_contours
        self.file_panos = 'YES'
        self.obj_params = []

    def _parse_rotation(self, rotation):
        """
        Convert rotation from degrees to radians. Returns 0.0 if conversion fails.
        """
        try:
            return float(rotation) * (math.pi / 180)
        except (TypeError, ValueError):
            QgsMessageLog.logMessage(f'Invalid rotation value: {rotation}. Setting to 0.0...', 'sGIS', level=Qgis.Info)
            return 0.0

    def init_gui(self, *args):
        """
        Entry point for GUI initialization. Triggers the export process.
        """
        self.run()

    def run(self):
        """
        Main workflow for Potree export. Handles selection, export, and post-processing.
        """
        QgsMessageLog.logMessage('Starting PotreeConverter.EXE...', 'sGIS', level=Qgis.Info)
        self.iface.mapCanvas().selectionChanged.connect(self.select_changed)
        self._set_active_layer()
        active_layer = self.iface.activeLayer()
        selected_count = active_layer.selectedFeatureCount()

        if selected_count == 0:
            if not self._prompt_selection():
                self._disconnect_selection()
                return
        else:
            if not self._prompt_export_or_new():
                self._disconnect_selection()
                return

        QgsMessageLog.logMessage('Potree Generation Complete.', 'sGIS', level=Qgis.Info)
        resetLegend()
        self._set_active_layer()

    def _set_active_layer(self):
        """
        Sets the active layer to the 'jobs' layer in the QGIS project.
        """
        jobs_layers = QgsProject.instance().mapLayersByName('jobs')
        if jobs_layers:
            self.vl = jobs_layers[0]
            self.iface.setActiveLayer(self.vl)

    def _disconnect_selection(self):
        """
        Disconnects the selectionChanged signal from the select_changed handler.
        """
        try:
            self.iface.mapCanvas().selectionChanged.disconnect(self.select_changed)
        except Exception:
            pass

    def _prompt_selection(self):
        """
        Prompts the user to select a job feature if none is selected.
        Returns True if the user chooses to continue, False otherwise.
        """
        msg = self._create_message_box(
            'Selection',
            'Choose the correct job feature and click OK to proceed.',
            ['Continue', 'Cancel']
        )
        if msg.clickedButton().text() == 'Continue':
            self.iface.actionSelect().trigger()
            return True
        return False

    def _prompt_export_or_new(self):
        """
        Prompts the user to confirm export or make a new selection.
        Returns True if export should proceed, False otherwise.
        """
        job = self.iface.activeLayer().selectedFeatures()[0]
        job_number = job["job_number"]
        msg = self._create_message_box(
            'SELECT Job',
            f'{job_number} is selected. Do you want to export that selection or choose again?',
            ['Continue', 'New Selection', 'Cancel']
        )
        clicked = msg.clickedButton().text()
        if clicked == 'Continue':
            self._disconnect_selection()
            self.select_changed()
            return True
        elif clicked == 'New Selection':
            self._disconnect_selection()
            return self._prompt_selection()
        return False

    def _create_message_box(self, title, text, buttons):
        """
        Creates and displays a QMessageBox with the given title, text, and buttons.
        Returns the QMessageBox instance.
        """
        msg = QMessageBox()
        msg.setWindowTitle(title)
        msg.setText(text)
        btn_objs = [msg.addButton(b, QMessageBox.AcceptRole if b != 'Cancel' else QMessageBox.RejectRole) for b in buttons]
        msg.setDefaultButton(btn_objs[0])
        msg.exec_()
        msg.deleteLater()
        return msg

    def select_changed(self):
        """
        Handles logic when the selection changes. Runs PotreeConverter and post-processing.
        """
        self._disconnect_selection()
        try:
            feat = self.iface.activeLayer().selectedFeatures()[0]
            job_number = str(feat["job_number"])
            year = datetime.datetime.today().strftime('%Y')
            job_year = '20' + job_number[:2]
            year = year if job_year == year else job_year

            if str(self.use_job_no) == 'True':
                self.page_name = job_number

            self.obj_params = [
                self.page_name,
                self.obj_x,
                self.obj_y,
                self.obj_z,
                self.obj_scale,
                self.obj_rotation
            ]
            QgsMessageLog.logMessage(f'.OBJ Params: {self.obj_params}', 'sGIS', level=Qgis.Info)

            path = jobFolders(job_number, self.iface)
            if path is None:
                return
            supath = os.path.join(path, "survey")
            gispath = os.path.join(path, "GIS")
            panopath = os.path.join(supath, "360Pano")

            self.str_obj_params = ','.join(str(p) for p in self.obj_params)

            QgsMessageLog.logMessage(f'fileLAS: {self.file_las}', 'sGIS', level=Qgis.Info)

            # Remove output directory if exists to avoid PotreeConverter errors
            output_dir = os.path.join(supath, "pointclouds", self.page_name)
            if os.path.exists(output_dir):
                try:
                    shutil.rmtree(output_dir)
                except Exception as e:
                    QgsMessageLog.logMessage(f'Failed to remove output dir: {output_dir} | {e}', 'sGIS', level=Qgis.Warning)

            command = [
                potreeConverter,
                self.file_las,
                "-o", supath,
                "-p", self.str_obj_params,
                "--overwrite"
            ]
            QgsMessageLog.logMessage(f'PotreeConverter command: {command}', 'sGIS', level=Qgis.Info)
            try:
                subprocess.check_call(command, stderr=subprocess.STDOUT, shell=False)
            except subprocess.CalledProcessError as e:
                QgsMessageLog.logMessage(f'PotreeConverter failed: {e}', 'sGIS', level=Qgis.Critical)
                QMessageBox.critical(self.iface.mainWindow(), "PotreeConverter Error", str(e))
                return

            self._handle_panos(supath, panopath)
            self._handle_ply(supath)
            self._handle_obj(supath)
            self._handle_contours(supath, gispath)

            self.pc_folder = os.path.join(supath, "pointclouds", self.page_name)
            self.html_file = os.path.join(supath, f"{self.page_name}.html")
            self.www_root_folder = wwwRootFolder
            self.www_pc_folder = os.path.join(self.www_root_folder, "pointclouds", self.page_name)
            self.www_url = f"{wwwURL}{self.page_name}.html"
            QgsMessageLog.logMessage(f'wwwRootFolder: {self.www_root_folder}', 'sGIS', level=Qgis.Info)
            QgsMessageLog.logMessage(f'url: {self.www_url}', 'sGIS', level=Qgis.Info)

            if os.path.exists(self.html_file):
                shutil.copy2(self.html_file, self.www_root_folder)
            else:
                QgsMessageLog.logMessage(f'HTML file not found: {self.html_file}', 'sGIS', level=Qgis.Warning)
            self._copy_pointclouds()

        except Exception as e:
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            QMessageBox.critical(
                self.iface.mainWindow(),
                "EXCEPTION",
                f"Details: {exc_type} {fname} {exc_tb.tb_lineno} {e}"
            )

    def _handle_panos(self, supath, panopath):
        """
        Handles copying of 360Pano files to the output directory.
        """
        pano_dest = os.path.join(supath, "pointclouds", self.page_name, "360Pano")
        if str(self.file_panos) == '':
            QgsMessageLog.logMessage('EXCLUDE PANOS', 'sGIS', level=Qgis.Info)
            return
        if os.path.exists(pano_dest):
            shutil.rmtree(pano_dest)
        if os.path.exists(panopath):
            shutil.copytree(panopath, pano_dest)
        else:
            os.makedirs(panopath, exist_ok=True)
            shutil.copytree(panopath, pano_dest)

    def _handle_ply(self, supath):
        """
        Handles copying of PLY file to the output directory.
        """
        if str(self.file_ply) == '':
            QgsMessageLog.logMessage('EXCLUDE .PLY', 'sGIS', level=Qgis.Info)
            return
        dest = os.path.join(supath, "pointclouds", self.page_name, f"{self.page_name}.ply")
        if os.path.exists(self.file_ply):
            QgsMessageLog.logMessage(f'filePLY: {self.file_ply}', 'sGIS', level=Qgis.Info)
            shutil.copy2(self.file_ply, dest)
        else:
            QgsMessageLog.logMessage(f'PLY file not found: {self.file_ply}', 'sGIS', level=Qgis.Warning)

    def _handle_obj(self, supath):
        """
        Handles copying of OBJ file to the output directory.
        """
        if str(self.file_obj) == '':
            QgsMessageLog.logMessage('EXCLUDE .OBJ', 'sGIS', level=Qgis.Info)
            return
        dest = os.path.join(supath, "pointclouds", self.page_name, f"{self.page_name}.obj")
        if os.path.exists(self.file_obj):
            QgsMessageLog.logMessage(f'fileOBJ: {self.file_obj}', 'sGIS', level=Qgis.Info)
            shutil.copy2(self.file_obj, dest)
        else:
            QgsMessageLog.logMessage(f'OBJ file not found: {self.file_obj}', 'sGIS', level=Qgis.Warning)

    def _handle_contours(self, supath, gispath):
        """
        Handles copying of contours GeoJSON file to the output directory.
        """
        if str(self.include_contours) == 'NO':
            QgsMessageLog.logMessage('EXCLUDE CONTOURS', 'sGIS', level=Qgis.Info)
            return
        file_geojson = os.path.join(gispath, "contours.geojson")
        dest = os.path.join(supath, "pointclouds", self.page_name, f"{self.page_name}.geojson")
        if os.path.exists(file_geojson):
            QgsMessageLog.logMessage(f'fileGeoJSON: {file_geojson}', 'sGIS', level=Qgis.Info)
            shutil.copy2(file_geojson, dest)
        else:
            QgsMessageLog.logMessage(f'GeoJSON file not found: {file_geojson}', 'sGIS', level=Qgis.Warning)

    def _copy_pointclouds(self):
        """
        Copies the pointclouds folder to the web root output directory.
        """
        if os.path.exists(self.pc_folder):
            if not os.path.exists(self.www_pc_folder):
                shutil.copytree(self.pc_folder, self.www_pc_folder)
            else:
                shutil.copytree(self.pc_folder, self.www_pc_folder, dirs_exist_ok=True)
        else:
            QgsMessageLog.logMessage(f'Pointcloud folder not found: {self.pc_folder}', 'sGIS', level=Qgis.Warning)

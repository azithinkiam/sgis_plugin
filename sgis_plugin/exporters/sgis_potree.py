import codecs
import datetime
import locale
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeoutError
from queue import Empty, Queue
from threading import Lock

from qgis.PyQt.QtWidgets import QMessageBox
from qgis.core import QgsApplication, QgsProject, QgsMessageLog, Qgis

from ..core.sgis_config import wwwRootFolder, wwwURL, potreeConverter
from ..core.sgis_utils import jobFolders, resetLegend
from ..gui.sgis_output_progress import OutputCancelled, output_cancel_event, output_progress, set_output_stage


def _potree_converter_path():
    prefix = QgsApplication.prefixPath()
    binary_dirs = (
        QgsApplication.applicationDirPath(),
        os.path.join(prefix, 'bin'),
        os.path.join(prefix, os.pardir, os.pardir, 'bin'),
    )
    candidates = [os.path.abspath(os.path.join(directory, *relative))
                  for directory in binary_dirs
                  for relative in (('converter', 'PotreeConverter.exe'), ('PotreeConverter.exe',))]
    if potreeConverter:
        candidates.append(os.path.abspath(os.path.expandvars(os.path.expanduser(potreeConverter))))
    candidates = list(dict.fromkeys(candidates))
    for path in candidates:
        if os.path.isfile(path):
            QgsMessageLog.logMessage('Using PotreeConverter: {}'.format(path), 'sGIS', level=Qgis.Info)
            return path
    raise RuntimeError('PotreeConverter.exe was not found. Install it in the running QGIS installation\'s '
                       'bin\\converter folder or configure potreeConverter. Searched: {}'.format('; '.join(candidates)))


def _potree_file_operation(stage, operation, *args, **kwargs):
    QgsMessageLog.logMessage('{}: {}'.format(stage, ' -> '.join(str(arg) for arg in args)),
                             'sGIS', level=Qgis.Info)
    set_output_stage(stage)
    cancel_event = output_cancel_event()
    copying = operation in (shutil.copy2, shutil.copytree)
    stats_lock = Lock()
    stats = {'total': None, 'copied': 0, 'started': None, 'file': ''}

    def check_cancelled():
        if cancel_event is not None and cancel_event.is_set():
            raise OutputCancelled()

    def copy_file(source, destination):
        check_cancelled()
        with stats_lock:
            stats['file'] = os.path.basename(source)
        if os.path.isdir(destination):
            destination = os.path.join(destination, os.path.basename(source))
        if os.path.exists(destination) and os.path.samefile(source, destination):
            raise shutil.SameFileError(f'{source} and {destination} are the same file')
        temporary = None
        try:
            with open(source, 'rb') as src:
                with tempfile.NamedTemporaryFile(dir=os.path.dirname(os.path.abspath(destination)),
                                                 prefix='.potree-', suffix='.tmp', delete=False) as dst:
                    temporary = dst.name
                    while True:
                        check_cancelled()
                        chunk = src.read(1024 * 1024)
                        if not chunk:
                            break
                        dst.write(chunk)
                        with stats_lock:
                            stats['copied'] += len(chunk)
            shutil.copystat(source, temporary)
            check_cancelled()
            os.replace(temporary, destination)
            temporary = None
        finally:
            if temporary is not None:
                os.remove(temporary)
        return destination

    def perform():
        check_cancelled()
        if copying:
            total = 0
            if operation is shutil.copy2:
                total = os.path.getsize(args[0])
            else:
                def scan_error(error):
                    raise error

                for root, directories, files in os.walk(args[0], onerror=scan_error, followlinks=True):
                    check_cancelled()
                    for filename in files:
                        check_cancelled()
                        total += os.path.getsize(os.path.join(root, filename))
            with stats_lock:
                stats['total'] = total
                stats['started'] = time.monotonic()
            check_cancelled()
        if operation is shutil.copy2:
            result = copy_file(*args, **kwargs)
        elif operation is shutil.copytree:
            result = operation(*args, copy_function=copy_file, **kwargs)
        else:
            result = operation(*args, **kwargs)
        check_cancelled()
        return result

    started = time.monotonic()
    with ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(perform)
        while True:
            try:
                result = future.result(timeout=0.2)
                break
            except FutureTimeoutError:
                if future.done():
                    result = future.result()
                    break
                if copying:
                    with stats_lock:
                        snapshot = stats.copy()
                    total = snapshot['total']
                    copied = snapshot['copied']
                    if total is None:
                        set_output_stage(stage + '\nCalculating copy size...')
                        continue
                    elapsed = max(time.monotonic() - snapshot['started'], 0.001)
                    rate = copied / elapsed
                    remaining = max(total - copied, 0)
                    if remaining == 0:
                        estimate = 'Finalizing'
                    elif elapsed < 1 or rate == 0:
                        estimate = 'ETA --:--'
                    else:
                        seconds = math.ceil(remaining / rate)
                        estimate = 'ETA {}:{:02d}'.format(seconds // 60, seconds % 60)
                    percentage = min(99, int(copied * 100 / total)) if total else 0
                    set_output_stage('{}\n{:.1f}/{:.1f} MB | {:.1f} MB/s | {}\n{}'.format(
                        stage, copied / (1024 * 1024), total / (1024 * 1024),
                        rate / (1024 * 1024), estimate, snapshot['file']), percentage=percentage)
                else:
                    set_output_stage('{} | elapsed {}s'.format(stage, int(time.monotonic() - started)))
    message = '{}: finished in {:.1f}s'.format(stage, time.monotonic() - started)
    QgsMessageLog.logMessage(message, 'sGIS', level=Qgis.Info)
    set_output_stage(message, percentage=100 if copying else None)
    check_cancelled()
    return result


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
        button = msg.clickedButton()
        if button is not None and button.text() == 'Continue':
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
        button = msg.clickedButton()
        clicked = button.text() if button is not None else None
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
        btn_objs = [msg.addButton(b, QMessageBox.ButtonRole.AcceptRole if b != 'Cancel'
                                  else QMessageBox.ButtonRole.RejectRole) for b in buttons]
        msg.setDefaultButton(btn_objs[0])
        msg.exec()
        msg.deleteLater()
        return msg

    @output_progress('Generating Potree: preparing job folders', cancellable=True)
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

            try:
                converter = _potree_converter_path()
            except RuntimeError as error:
                QgsMessageLog.logMessage(str(error), 'sGIS', level=Qgis.Critical)
                QMessageBox.critical(self.iface.mainWindow(), 'PotreeConverter Error', str(error))
                return

            if (not self.page_name or self.page_name in ('.', '..')
                    or any(char in self.page_name for char in '<>:"/\\|?*')
                    or self.page_name.endswith((' ', '.'))):
                raise RuntimeError('Potree page name must be a single valid folder name.')
            if not wwwRootFolder or not os.path.isdir(wwwRootFolder):
                raise RuntimeError(f'Potree web root is unavailable: {wwwRootFolder}')
            self.www_root_folder = os.path.realpath(wwwRootFolder)
            pointcloud_root = os.path.join(os.path.realpath(supath), 'pointclouds')
            self.pc_folder = os.path.join(pointcloud_root, self.page_name)
            if (os.path.normcase(os.path.dirname(os.path.realpath(self.pc_folder)))
                    != os.path.normcase(pointcloud_root)):
                raise RuntimeError(f'Potree output resolves outside its point-cloud folder: {self.pc_folder}')
            self.html_file = os.path.join(supath, f'{self.page_name}.html')
            self.www_pc_folder = os.path.join(self.www_root_folder, 'pointclouds', self.page_name)
            if os.path.normcase(os.path.realpath(supath)) == os.path.normcase(self.www_root_folder):
                raise RuntimeError('Potree web root must be separate from the job survey folder.')
            self.www_url = f'{wwwURL}{self.page_name}.html'
            QgsMessageLog.logMessage(f'Potree output: {supath}', 'sGIS', level=Qgis.Info)
            QgsMessageLog.logMessage(f'Potree publication destination: {self.www_root_folder}', 'sGIS', level=Qgis.Info)
            QgsMessageLog.logMessage(f'url: {self.www_url}', 'sGIS', level=Qgis.Info)

            if os.path.exists(self.pc_folder):
                _potree_file_operation('Potree: removing previous job-folder point-cloud output',
                                       shutil.rmtree, self.pc_folder)

            command = [
                converter,
                self.file_las,
                "-o", supath,
                "-p", self.str_obj_params,
                "--overwrite"
            ]
            QgsMessageLog.logMessage(f'PotreeConverter command: {command}', 'sGIS', level=Qgis.Info)
            try:
                self._run_converter(command)
            except (OSError, RuntimeError) as error:
                QgsMessageLog.logMessage(f'PotreeConverter failed: {error}', 'sGIS', level=Qgis.Critical)
                QMessageBox.critical(self.iface.mainWindow(), 'PotreeConverter Error', str(error))
                return

            set_output_stage('Potree: checking generated web output')
            if not os.path.isfile(self.html_file):
                raise RuntimeError(f'PotreeConverter did not create the HTML page: {self.html_file}')
            if not os.path.isdir(self.pc_folder):
                raise RuntimeError(f'PotreeConverter did not create the point-cloud folder: {self.pc_folder}')

            set_output_stage('Potree: preparing panoramic images')
            self._handle_panos(panopath)
            set_output_stage('Potree: preparing PLY file')
            self._handle_ply()
            set_output_stage('Potree: preparing OBJ file')
            self._handle_obj()
            set_output_stage('Potree: preparing contours')
            self._handle_contours(gispath)
            self._publish_output()
            QgsMessageLog.logMessage(f'Potree generation and publication complete: {self.www_url}',
                                     'sGIS', level=Qgis.Info)
            set_output_stage('Potree generation and publication complete')

        except OutputCancelled:
            message = ('Potree cancelled. Incomplete local output and files already copied may remain; '
                       'unfinished copies do not replace destination files. Rerun to complete publication.')
            QgsMessageLog.logMessage(message, 'sGIS', level=Qgis.Warning)
            self.iface.messageBar().pushWarning('Potree', message)
        except Exception as e:
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            QgsMessageLog.logMessage(f'Potree generation failed: {e}', 'sGIS', level=Qgis.Critical)
            QMessageBox.critical(
                self.iface.mainWindow(),
                "EXCEPTION",
                f"Details: {exc_type} {fname} {exc_tb.tb_lineno} {e}"
            )

    def _publish_output(self):
        source = os.path.normcase(os.path.realpath(self.pc_folder))
        destination = os.path.normcase(os.path.realpath(self.www_pc_folder))
        if (source == destination or destination.startswith(source + os.sep)
                or source.startswith(destination + os.sep)):
            raise RuntimeError('Potree local and published point-cloud folders must not overlap.')
        _potree_file_operation(
            f'Potree: copying point-cloud files to {self.www_pc_folder}',
            shutil.copytree, self.pc_folder, self.www_pc_folder, dirs_exist_ok=True)
        _potree_file_operation(
            f'Potree: copying HTML page to {self.www_root_folder}',
            shutil.copy2, self.html_file, self.www_root_folder)
        _potree_file_operation(
            'Potree: removing published job-folder point-cloud copy',
            shutil.rmtree, self.pc_folder)
        _potree_file_operation(
            'Potree: removing published job-folder HTML copy',
            os.remove, self.html_file)

    def _run_converter(self, command):
        @output_progress('PotreeConverter is running...')
        def convert(exporter):
            cancel_event = output_cancel_event()
            if cancel_event is not None and cancel_event.is_set():
                raise OutputCancelled()
            with subprocess.Popen(
                    command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT, shell=False,
                    creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0) as process:
                messages = Queue()
                started = last_output = time.monotonic()
                QgsMessageLog.logMessage(f'Converter started (PID {process.pid}).', 'sGIS', level=Qgis.Info)

                def read_output():
                    decoder = codecs.getincrementaldecoder(locale.getpreferredencoding(False))(errors='replace')
                    chunks = []
                    while True:
                        data = os.read(process.stdout.fileno(), 4096)
                        text = decoder.decode(data, final=not data)
                        if text:
                            chunks.append(text)
                            messages.put(text)
                        if not data:
                            break
                    process.wait()
                    return ''.join(chunks)

                pending = ''
                latest = 'Waiting for console output'
                stopped = False
                with ThreadPoolExecutor(max_workers=1) as executor:
                    future = executor.submit(read_output)
                    while True:
                        if cancel_event is not None and cancel_event.is_set() and not stopped:
                            if process.poll() is None:
                                process.kill()
                            stopped = True
                        try:
                            output = future.result(timeout=0.2)
                            finished = True
                        except FutureTimeoutError:
                            if future.done():
                                output = future.result()
                                finished = True
                            else:
                                finished = False
                        while True:
                            try:
                                text = messages.get_nowait()
                            except Empty:
                                break
                            last_output = time.monotonic()
                            pending += text
                            lines = re.split(r'[\r\n]', pending)
                            pending = lines.pop()
                            for line in lines:
                                if line.strip():
                                    latest = line.strip()
                            if pending.strip():
                                latest = pending.strip()
                        now = time.monotonic()
                        elapsed = int(now - started)
                        quiet = int(now - last_output)
                        state = 'exited' if finished else 'running'
                        set_output_stage('PotreeConverter {} | elapsed {}m {:02d}s | no new output for {}s\n{}'.format(
                            state, elapsed // 60, elapsed % 60, quiet, latest[-240:]))
                        if finished:
                            break
                QgsMessageLog.logMessage(f'Converter exited with code {process.returncode}.',
                                         'sGIS', level=Qgis.Info)
                if output.strip():
                    QgsMessageLog.logMessage('PotreeConverter: ' + output.strip(), 'sGIS', level=Qgis.Info)
                if cancel_event is not None and cancel_event.is_set():
                    raise OutputCancelled()
                if process.returncode:
                    raise RuntimeError('Exit code {}: {}'.format(
                        process.returncode, output.strip() or 'No converter diagnostics were returned.'))
        convert(self)

    def _handle_panos(self, panopath):
        """
        Handles copying of 360Pano files to the output directory.
        """
        pano_dest = os.path.join(self.pc_folder, "360Pano")
        if str(self.file_panos) == '':
            QgsMessageLog.logMessage('EXCLUDE PANOS', 'sGIS', level=Qgis.Info)
            return
        if os.path.exists(pano_dest):
            _potree_file_operation('Potree: cleaning panoramic image destination', shutil.rmtree, pano_dest)
        if not os.path.exists(panopath):
            os.makedirs(panopath, exist_ok=True)
        _potree_file_operation('Potree: copying panoramic images', shutil.copytree, panopath, pano_dest)

    def _handle_ply(self):
        """
        Handles copying of PLY file to the output directory.
        """
        if str(self.file_ply) == '':
            QgsMessageLog.logMessage('EXCLUDE .PLY', 'sGIS', level=Qgis.Info)
            return
        dest = os.path.join(self.pc_folder, f"{self.page_name}.ply")
        if os.path.exists(self.file_ply):
            QgsMessageLog.logMessage(f'filePLY: {self.file_ply}', 'sGIS', level=Qgis.Info)
            _potree_file_operation('Potree: copying PLY file', shutil.copy2, self.file_ply, dest)
        else:
            QgsMessageLog.logMessage(f'PLY file not found: {self.file_ply}', 'sGIS', level=Qgis.Warning)

    def _handle_obj(self):
        """
        Handles copying of OBJ file to the output directory.
        """
        if str(self.file_obj) == '':
            QgsMessageLog.logMessage('EXCLUDE .OBJ', 'sGIS', level=Qgis.Info)
            return
        dest = os.path.join(self.pc_folder, f"{self.page_name}.obj")
        if os.path.exists(self.file_obj):
            QgsMessageLog.logMessage(f'fileOBJ: {self.file_obj}', 'sGIS', level=Qgis.Info)
            _potree_file_operation('Potree: copying OBJ file', shutil.copy2, self.file_obj, dest)
        else:
            QgsMessageLog.logMessage(f'OBJ file not found: {self.file_obj}', 'sGIS', level=Qgis.Warning)

    def _handle_contours(self, gispath):
        """
        Handles copying of contours GeoJSON file to the output directory.
        """
        if str(self.include_contours) == 'NO':
            QgsMessageLog.logMessage('EXCLUDE CONTOURS', 'sGIS', level=Qgis.Info)
            return
        file_geojson = os.path.join(gispath, "contours.geojson")
        dest = os.path.join(self.pc_folder, f"{self.page_name}.geojson")
        if os.path.exists(file_geojson):
            QgsMessageLog.logMessage(f'fileGeoJSON: {file_geojson}', 'sGIS', level=Qgis.Info)
            _potree_file_operation('Potree: copying contours', shutil.copy2, file_geojson, dest)
        else:
            QgsMessageLog.logMessage(f'GeoJSON file not found: {file_geojson}', 'sGIS', level=Qgis.Warning)

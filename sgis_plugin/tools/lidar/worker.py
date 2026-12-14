import os
import glob
import time
import shutil
import subprocess
import tempfile
import threading
from dataclasses import dataclass, replace
from typing import List, Tuple, Optional

from qgis.core import QgsTask, QgsMessageLog, Qgis
from qgis.PyQt.QtCore import pyqtSignal


@dataclass
class PipelineConfig:
    work_dir: str
    job_no: str
    infile_base: str = "cloud_merged"
    infile_ext: str = ".las"
    lastools_bin: str = r"C:\lastools\bin"
    gdal_bin: str = ""
    aerial_classify_bat: str = r"S:\temp\lidar\aerial-classify.bat"

    tile_size: int = 40
    buffer_size: int = 20
    num_cores: int = 36
    min_elev: float = -5.0
    max_elev: float = 500.0

    enable_quality_report: bool = False
    thin_schedule: str = "1,4,16"

    enable_lasnoise: bool = True
    noise_step_xy: float = 2.0
    noise_step_z: float = 1.0
    noise_isolated: int = 3

    ground_step_above: str = "-town"
    ground_substep_above: str = "-fine"
    ground_step_below: str = "-archeology"
    ground_substep_below: str = "-hyper_fine"

    elev_cutoff: float = 10.0
    vert_buffer: float = 2.5

    enable_lasclassify: bool = False
    rugged_val: float = 0.45
    ground_offset_val: float = 2.0
    planar_val: float = 0.1
    classif_step_size: float = 1.25
    vert_units: str = "-elevation_feet"

    enable_aerial_classify: bool = True

    enable_dtm_rasters: bool = True
    enable_veg_bldg_rasters: bool = True
    dtm_step: float = 0.5
    veg_bldg_step: float = 1.0

    enable_contours: bool = True
    contour_interval: float = 1.0
    contour_elev_attr: str = "ELEV"

    export_final_las: bool = False
    cleanup_temp: bool = True

    @property
    def drop_z_above(self) -> float:
        return round(self.elev_cutoff + self.vert_buffer, 6)

    @property
    def drop_z_below(self) -> float:
        return round(self.elev_cutoff - self.vert_buffer, 6)

    def parsed_thin_steps(self) -> List[int]:
        steps = []
        for token in self.thin_schedule.split(","):
            token = token.strip()
            if token.isdigit() and int(token) > 0:
                steps.append(int(token))
        return steps if steps else [1, 4, 16]


def valid_job_number(job: str) -> bool:
    return (bool(job) and job not in ('.', '..') and not job.endswith(('.', ' '))
            and not any(c in job for c in '<>:"/\\|?*')
            and not any(ord(c) < 32 for c in job))


def _fmt_duration(seconds: float) -> str:
    if seconds < 60.0:
        return f"{seconds:.2f}s"
    mins, secs = divmod(seconds, 60.0)
    hrs, mins = divmod(int(mins), 60)
    if hrs > 0:
        return f"{hrs}h {mins:02d}m {secs:05.2f}s"
    return f"{mins}m {secs:05.2f}s"


def _fmt_size(num_bytes: int) -> str:
    size = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1024.0:
            return f"{size:.2f} {unit}"
        size /= 1024.0
    return f"{size:.2f} PB"


class BrsLidarTask(QgsTask):
    log_message = pyqtSignal(str, str)
    progress_detail = pyqtSignal(int, str)

    TEMP_DIRS = [
        "1_quality",
        "2_tiles_raw",
        "2_tiles_sorted",
        "2_tiles_denoised",
        "4_tiles_ground_low_above",
        "4_tiles_ground_low_below",
        "4_tiles_ground_thick_above",
        "4_tiles_ground_thick_below",
        "5_merged",
        "6_tiles_ground_thick_classified_above",
        "6_tiles_ground_thick_classified_below",
        "7_tiles_clipped_above",
        "7_tiles_clipped_below",
    ]

    def __init__(self, config: PipelineConfig):
        super().__init__(f"BRS LiDAR Pipeline ({config.job_no})", QgsTask.Flag.CanCancel)
        self.cfg = config
        self.error_message: str = ""
        self.output_files: List[str] = []
        self._cancel_event = threading.Event()
        self._proc_lock = threading.Lock()
        self._active_processes: List[subprocess.Popen] = []

    def cancel(self):
        self._cancel_event.set()
        self._kill_active_processes()
        super().cancel()

    def _is_cancelled(self) -> bool:
        return self._cancel_event.is_set() or self.isCanceled()

    def _register_proc(self, proc: subprocess.Popen):
        with self._proc_lock:
            self._active_processes.append(proc)

    def _unregister_proc(self, proc: subprocess.Popen):
        with self._proc_lock:
            if proc in self._active_processes:
                self._active_processes.remove(proc)

    def _kill_active_processes(self):
        with self._proc_lock:
            procs = list(self._active_processes)
        for proc in procs:
            if proc is None or proc.poll() is not None:
                continue
            try:
                if os.name == "nt":
                    startupinfo = subprocess.STARTUPINFO()
                    startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                    subprocess.run(
                        ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        startupinfo=startupinfo,
                        creationflags=subprocess.CREATE_NO_WINDOW,
                        timeout=5,
                    )
                else:
                    proc.terminate()
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass

    def _emit(self, msg: str, level: str = "INFO"):
        self.log_message.emit(msg, level)
        qgis_level = Qgis.Info
        if level == "WARN":
            qgis_level = Qgis.Warning
        elif level == "ERR":
            qgis_level = Qgis.Critical
        QgsMessageLog.logMessage(msg, "BRS LiDAR Pipeline", qgis_level)

    def _build_env(self) -> dict:
        env = os.environ.copy()
        extra_paths = []
        if self.cfg.lastools_bin and os.path.isdir(self.cfg.lastools_bin):
            extra_paths.append(self.cfg.lastools_bin)
        if self.cfg.gdal_bin and os.path.isdir(self.cfg.gdal_bin):
            extra_paths.append(self.cfg.gdal_bin)
        if extra_paths:
            env["PATH"] = os.pathsep.join(extra_paths) + os.pathsep + env.get("PATH", "")
        return env

    def _build_isolated_python_env(self, base_env: dict, script_dir: Optional[str]) -> dict:
        clean_env = base_env.copy()
        for var in ("PYTHONHOME", "PYTHONPATH", "PYTHONEXECUTABLE", "PYTHONUSERBASE"):
            clean_env.pop(var, None)
        if script_dir and os.path.isdir(script_dir):
            venv_scripts = os.path.join(script_dir, ".venv", "Scripts")
            if os.path.isdir(venv_scripts):
                clean_env["VIRTUAL_ENV"] = os.path.join(script_dir, ".venv")
                clean_env["PATH"] = venv_scripts + os.pathsep + clean_env.get("PATH", "")
        return clean_env

    def _resolve_exe(self, exe_name: str, env: dict) -> str:
        if os.path.isabs(exe_name) and os.path.isfile(exe_name):
            return exe_name

        stem, ext = os.path.splitext(exe_name)

        if os.name == "nt":
            if ext.lower() in (".exe", ".bat", ".cmd"):
                candidates = [exe_name]
            else:
                candidates = [f"{stem}.exe", f"{stem}.bat", exe_name]
                if stem.endswith("64"):
                    base32 = stem[:-2]
                    candidates.extend([f"{base32}.exe", f"{base32}.bat"])

            for search_dir in (self.cfg.lastools_bin, self.cfg.gdal_bin):
                if search_dir and os.path.isdir(search_dir):
                    for n in candidates:
                        p = os.path.join(search_dir, n)
                        if os.path.isfile(p):
                            return p
        else:
            candidates = [exe_name]
            if stem.endswith("64"):
                candidates.append(f"{stem[:-2]}{ext}")

        for n in candidates:
            found = shutil.which(n, path=env.get("PATH", ""))
            if found:
                return found
        return exe_name

    def _run_cmd(
        self,
        args: List[str],
        env: dict,
        label: str,
        prefix_tag: str = "",
        log_branch_timing: bool = False,
        cwd_override: Optional[str] = None,
        isolate_python: bool = False,
    ) -> bool:
        if self._is_cancelled():
            return False

        resolved = [self._resolve_exe(args[0], env)] + [str(a) for a in args[1:]]
        cmd_str = " ".join(f'"{a}"' if " " in a else a for a in resolved)
        tag = f"[{label}{(' ' + prefix_tag) if prefix_tag else ''}]"
        self._emit(f"{tag} {cmd_str}", "CMD")

        startupinfo = None
        creationflags = 0
        if os.name == "nt":
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            creationflags = subprocess.CREATE_NO_WINDOW

        run_cwd = cwd_override if (cwd_override and os.path.isdir(cwd_override)) else self.cfg.work_dir
        proc_env = self._build_isolated_python_env(env, run_cwd) if isolate_python else env

        launch_args = resolved
        if os.name == "nt" and resolved[0].lower().endswith((".bat", ".cmd")):
            launch_args = ["cmd.exe", "/c", *resolved]

        t0 = time.perf_counter()
        proc = None
        try:
            proc = subprocess.Popen(
                launch_args,
                cwd=run_cwd,
                env=proc_env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                startupinfo=startupinfo,
                creationflags=creationflags,
            )
            self._register_proc(proc)

            if self._is_cancelled():
                self._kill_active_processes()
                return False

            assert proc.stdout is not None
            line_indent = f"    [{prefix_tag}] " if prefix_tag else "    "
            for line in proc.stdout:
                if self._is_cancelled():
                    self._kill_active_processes()
                    return False
                clean_line = line.rstrip()
                if clean_line:
                    self._emit(f"{line_indent}{clean_line}", "INFO")

            rc = proc.wait()
            self._unregister_proc(proc)

            if self._is_cancelled():
                return False

            if rc != 0:
                err = f"Command failed (exit code {rc}): {os.path.basename(resolved[0])}"
                if not self.error_message:
                    self.error_message = err
                self._emit(err, "ERR")
                return False

            if log_branch_timing and prefix_tag:
                branch_elapsed = time.perf_counter() - t0
                self._emit(f"    [{prefix_tag}] Finished in {_fmt_duration(branch_elapsed)}", "SUCCESS")

            return True

        except FileNotFoundError:
            err = f"Executable not found: {args[0]}. Verify tool paths."
            if not self.error_message:
                self.error_message = err
            self._emit(err, "ERR")
            return False
        except Exception as exc:
            if self._is_cancelled():
                return False
            err = f"Error running {args[0]}: {exc}"
            if not self.error_message:
                self.error_message = err
            self._emit(err, "ERR")
            return False
        finally:
            if proc is not None:
                self._unregister_proc(proc)

    def _run_parallel_cmds(
        self, branches: List[Tuple[str, List[str]]], env: dict, label: str
    ) -> bool:
        if self._is_cancelled():
            return False

        results = [False] * len(branches)
        threads: List[threading.Thread] = []

        def _worker(idx: int, branch_name: str, cmd: List[str]):
            ok = self._run_cmd(cmd, env, label, prefix_tag=branch_name, log_branch_timing=True)
            results[idx] = ok
            if not ok and not self._is_cancelled():
                self._kill_active_processes()

        for i, (bname, bcmd) in enumerate(branches):
            t = threading.Thread(target=_worker, args=(i, bname, bcmd), daemon=True)
            threads.append(t)
            t.start()

        for t in threads:
            t.join()

        return all(results)

    def _find_classified_laz(self, fallback_laz: str, pre_existing_files: set) -> str:
        """Locate the *_classified.laz output produced by aerial-classify.bat, or fall back."""
        expected_classified = os.path.join(
            self.cfg.work_dir,
            f"{self.cfg.job_no}_Classified_SPC_UsFT_NAVD88_FINAL_classified.laz",
        )
        if os.path.isfile(expected_classified):
            return expected_classified

        candidates = []
        for name in os.listdir(self.cfg.work_dir):
            full_p = os.path.join(self.cfg.work_dir, name)
            if not os.path.isfile(full_p):
                continue
            low = name.lower()
            if low in pre_existing_files:
                continue
            if low.endswith("_classified.laz") or (
                low.endswith(".laz") and "classified" in low and full_p != fallback_laz
            ):
                candidates.append(full_p)

        if candidates:
            candidates.sort(key=lambda p: os.path.getmtime(p), reverse=True)
            return candidates[0]

        return fallback_laz

    def _prepare_workspace(self):
        self._emit("Preparing workspace directories...", "INFO")
        for prefix in ("1_*", "2_*", "3_*", "4_*", "5_*", "6_*", "7_*"):
            for folder in glob.glob(os.path.join(self.cfg.work_dir, prefix)):
                if os.path.isdir(folder):
                    shutil.rmtree(folder, ignore_errors=True)

        need_dtm = self.cfg.enable_dtm_rasters or self.cfg.enable_contours

        dirs = list(self.TEMP_DIRS)
        if not self.cfg.enable_quality_report and "1_quality" in dirs:
            dirs.remove("1_quality")
        if not self.cfg.enable_lasnoise and "2_tiles_denoised" in dirs:
            dirs.remove("2_tiles_denoised")
        if not need_dtm and "5_merged" in dirs:
            dirs.remove("5_merged")
        if not self.cfg.enable_lasclassify:
            for d in ("6_tiles_ground_thick_classified_above", "6_tiles_ground_thick_classified_below"):
                if d in dirs:
                    dirs.remove(d)

        for step_val in self.cfg.parsed_thin_steps():
            dirs.append(f"3_tiles_thinned_p05_step{step_val:02d}")

        for d in dirs:
            os.makedirs(os.path.join(self.cfg.work_dir, d), exist_ok=True)

    def _cleanup_workspace(self, pre_existing_files: set):
        self._emit("Running final cleanup of temporary folders and intermediate files...", "INFO")
        job = self.cfg.job_no
        in_file = f"{self.cfg.infile_base}{self.cfg.infile_ext}".lower()
        final_laz = f"{job}_Classified_SPC_UsFT_NAVD88_FINAL.laz".lower()

        keep_names = {in_file, final_laz} | pre_existing_files
        if self.cfg.export_final_las:
            keep_names.add(f"{job}_Classified_SPC_UsFT_NAVD88_FINAL.las".lower())

        # Remove intermediate raster merge file (<JOB_NO>_merged.laz)
        merged_ground_laz = os.path.join(self.cfg.work_dir, f"{job}_merged.laz")
        if os.path.isfile(merged_ground_laz) and os.path.basename(merged_ground_laz).lower() not in keep_names:
            try:
                os.remove(merged_ground_laz)
            except Exception as exc:
                self._emit(f"Could not delete {os.path.basename(merged_ground_laz)}: {exc}", "WARN")

        # Always remove individual and intermediate GDAL vegetation/building rasters
        temp_tifs = [
            "veg.tif",
            "bldg.tif",
            f"{job}_vegetation.tif",
            f"{job}_buildings.tif",
        ]
        # If DTM was only built to generate contours, clean up the temporary DTM TIF as well
        if self.cfg.enable_contours and not self.cfg.enable_dtm_rasters:
            temp_tifs.append(f"{job}_BRS_DTM_Classified.tif")

        for tf in temp_tifs:
            tf_path = os.path.join(self.cfg.work_dir, tf)
            if os.path.isfile(tf_path) and tf.lower() not in keep_names:
                try:
                    os.remove(tf_path)
                except Exception as exc:
                    self._emit(f"Could not delete {tf}: {exc}", "WARN")

        patterns = [
            "*.vrt",
            "*.lax",
            "*.kml",
            "*.tfw",
            "*.tif.aux.xml",
            "*above*.las",
            "*below*.las",
            f"{job}_Classified_SPC_UsFT_NAVD88.las",
        ]
        for pat in patterns:
            for match in glob.glob(os.path.join(self.cfg.work_dir, pat)):
                low = match.lower()
                if low.endswith(".laz"):
                    continue
                if os.path.basename(match).lower() in keep_names:
                    continue
                try:
                    if os.path.isfile(match):
                        os.remove(match)
                except Exception as exc:
                    self._emit(f"Could not delete {os.path.basename(match)}: {exc}", "WARN")

        for prefix in ("1_*", "2_*", "3_*", "4_*", "5_*", "6_*", "7_*"):
            for folder in glob.glob(os.path.join(self.cfg.work_dir, prefix)):
                if os.path.isdir(folder):
                    shutil.rmtree(folder, ignore_errors=True)

    def run(self) -> bool:
        input_dir = None
        try:
            if not valid_job_number(self.cfg.job_no):
                raise ValueError('The job number must be a valid file name.')
            source = os.path.abspath(os.path.join(
                self.cfg.work_dir, self.cfg.infile_base + self.cfg.infile_ext))
            if not os.path.isfile(source):
                raise FileNotFoundError(f"Input point cloud not found: {source}")
            workspace = tempfile.mkdtemp(prefix="BRS_LiDAR_", dir=os.path.dirname(source))
            input_dir = os.path.join(workspace, "input")
            os.mkdir(input_dir)
            staged_source = os.path.join(input_dir, os.path.basename(source))
            self._emit(f"Run workspace and outputs: {workspace}", "INFO")
            self._emit("Copying the source point cloud into the isolated workspace...", "INFO")
            with open(source, "rb") as source_file, open(staged_source, "xb") as staged_file:
                while True:
                    if self._is_cancelled():
                        self.error_message = "Canceled by user."
                        self._emit(self.error_message, "WARN")
                        return False
                    chunk = source_file.read(4 * 1024 * 1024)
                    if not chunk:
                        break
                    staged_file.write(chunk)
            base, ext = os.path.splitext(os.path.basename(source))
            self.cfg = replace(self.cfg, work_dir=workspace,
                               infile_base=os.path.join("input", base), infile_ext=ext)
            return self._execute_pipeline()
        except Exception as exc:
            self.error_message = f"Unexpected pipeline error: {exc}"
            self._emit(self.error_message, "ERR")
            return False
        finally:
            if input_dir and os.path.isdir(input_dir):
                try:
                    shutil.rmtree(input_dir)
                except OSError as exc:
                    self._emit(f"Could not remove staged input in {input_dir}: {exc}", "WARN")

    def _execute_pipeline(self) -> bool:
        pipeline_t0 = time.perf_counter()
        stage_timings: List[Tuple[str, float]] = []

        env = self._build_env()
        job = self.cfg.job_no
        in_file = f"{self.cfg.infile_base}{self.cfg.infile_ext}"
        in_path = os.path.join(self.cfg.work_dir, in_file)

        if not os.path.isfile(in_path):
            self.error_message = f"Input point cloud not found: {in_path}"
            self._emit(self.error_message, "ERR")
            return False

        pre_existing_files = {
            name.lower()
            for name in os.listdir(self.cfg.work_dir)
            if os.path.isfile(os.path.join(self.cfg.work_dir, name))
        }

        prep_t0 = time.perf_counter()
        self._prepare_workspace()
        stage_timings.append(("Workspace Setup", time.perf_counter() - prep_t0))

        final_laz = f"{job}_Classified_SPC_UsFT_NAVD88_FINAL.laz"
        final_las = f"{job}_Classified_SPC_UsFT_NAVD88_FINAL.las"
        final_laz_path = os.path.join(self.cfg.work_dir, final_laz)
        final_las_path = os.path.join(self.cfg.work_dir, final_las)

        total_cores = max(1, int(self.cfg.num_cores))
        half_cores = max(1, total_cores // 2)
        cores = str(total_cores)
        split_cores = str(half_cores)

        stages: List[Tuple[str, List[Tuple[str, List[str]]], Optional[str], bool]] = [
            ("Indexing input point cloud (lasindex64)", [("", ["lasindex64", "-i", in_file])], None, False),
        ]

        if self.cfg.enable_quality_report:
            stages.append(
                (
                    "Generating quality report (lasinfo64)",
                    [
                        (
                            "",
                            [
                                "lasinfo64",
                                "-i",
                                in_file,
                                "-merged",
                                "-cd",
                                "-histo",
                                "z",
                                "1",
                                "-histo",
                                "user_data",
                                "1",
                                "-histo",
                                "point_source",
                                "1",
                                "-v",
                                "-o",
                                os.path.join("1_quality", f"{job}_info.txt"),
                            ],
                        )
                    ],
                    None,
                    False,
                )
            )

        stages.extend([
            (
                "Tiling point cloud with buffer (lastile)",
                [
                    (
                        "",
                        [
                            "lastile",
                            "-i",
                            in_file,
                            "-set_classification",
                            "0",
                            "-drop_z_below",
                            str(self.cfg.min_elev),
                            "-drop_z_above",
                            str(self.cfg.max_elev),
                            "-tile_size",
                            str(self.cfg.tile_size),
                            "-cores",
                            cores,
                            "-buffer",
                            str(self.cfg.buffer_size),
                            "-flag_as_withheld",
                            "-odir",
                            "2_tiles_raw",
                            "-o",
                            "BRS.laz",
                        ],
                    )
                ],
                None,
                False,
            ),
            (
                "Sorting tiles (lassort)",
                [("", ["lassort", "-i", r"2_tiles_raw\*.laz", "-odir", "2_tiles_sorted", "-olaz", "-cores", cores])],
                None,
                False,
            ),
        ])

        if self.cfg.enable_lasnoise:
            stages.append(
                (
                    "Filtering isolated noise outliers (lasnoise)",
                    [
                        (
                            "",
                            [
                                "lasnoise",
                                "-i",
                                r"2_tiles_sorted\*.laz",
                                "-step_xy",
                                str(self.cfg.noise_step_xy),
                                "-step_z",
                                str(self.cfg.noise_step_z),
                                "-isolated",
                                str(self.cfg.noise_isolated),
                                "-remove_noise",
                                "-odir",
                                "2_tiles_denoised",
                                "-olaz",
                                "-cores",
                                cores,
                            ],
                        )
                    ],
                    None,
                    False,
                )
            )
            current_tile_glob = r"2_tiles_denoised\*.laz"
        else:
            current_tile_glob = r"2_tiles_sorted\*.laz"

        thin_steps = self.cfg.parsed_thin_steps()
        for pass_idx, step_val in enumerate(thin_steps, start=1):
            out_dir = f"3_tiles_thinned_p05_step{step_val:02d}"
            stages.append(
                (
                    f"Thinning Pass {pass_idx}/{len(thin_steps)} - step {step_val} (lasthin)",
                    [
                        (
                            "",
                            [
                                "lasthin",
                                "-i",
                                current_tile_glob,
                                "-step",
                                str(step_val),
                                "-percentile",
                                "5",
                                "20",
                                "-classify_as",
                                "8",
                                "-odir",
                                out_dir,
                                "-olaz",
                                "-cores",
                                cores,
                            ],
                        )
                    ],
                    None,
                    False,
                )
            )
            current_tile_glob = f"{out_dir}\\*.laz"

        stages.append(
            (
                f"Ground classification Above & Below concurrently (lasground_new, {split_cores}+{split_cores} cores)",
                [
                    (
                        "ABOVE",
                        [
                            "lasground_new",
                            "-i",
                            current_tile_glob,
                            "-ignore_class",
                            "0",
                            self.cfg.ground_step_above,
                            self.cfg.ground_substep_above,
                            "-drop_z_below",
                            str(self.cfg.drop_z_below),
                            "-compute_height",
                            "-odir",
                            "4_tiles_ground_low_above",
                            "-olaz",
                            "-target_elevation_feet",
                            "-cores",
                            split_cores,
                        ],
                    ),
                    (
                        "BELOW",
                        [
                            "lasground_new",
                            "-i",
                            current_tile_glob,
                            "-ignore_class",
                            "0",
                            self.cfg.ground_step_below,
                            self.cfg.ground_substep_below,
                            "-drop_z_above",
                            str(self.cfg.drop_z_above),
                            "-compute_height",
                            "-odir",
                            "4_tiles_ground_low_below",
                            "-olaz",
                            "-target_elevation_feet",
                            "-cores",
                            split_cores,
                        ],
                    ),
                ],
                None,
                False,
            )
        )

        height_args = ["-classify_between", "-0.05", "0.5", "2"]
        if self.cfg.enable_lasclassify:
            height_args.extend(["-classify_between", "1.5", "2.0", "8"])
        height_args.append("-do_not_store_in_user_data")

        stages.append(
            (
                f"Height thickening Above & Below concurrently (lasheight, {split_cores}+{split_cores} cores)",
                [
                    (
                        "ABOVE",
                        [
                            "lasheight",
                            "-i",
                            r"4_tiles_ground_low_above\*.laz",
                            *height_args,
                            "-odir",
                            "4_tiles_ground_thick_above",
                            "-olaz",
                            "-cores",
                            split_cores,
                        ],
                    ),
                    (
                        "BELOW",
                        [
                            "lasheight",
                            "-i",
                            r"4_tiles_ground_low_below\*.laz",
                            *height_args,
                            "-odir",
                            "4_tiles_ground_thick_below",
                            "-olaz",
                            "-cores",
                            split_cores,
                        ],
                    ),
                ],
                None,
                False,
            )
        )

        if self.cfg.enable_lasclassify:
            stages.append(
                (
                    f"Building & vegetation classification Above & Below concurrently (lasclassify, {split_cores}+{split_cores} cores)",
                    [
                        (
                            "ABOVE",
                            [
                                "lasclassify",
                                "-i",
                                r"4_tiles_ground_thick_above\*.laz",
                                self.cfg.vert_units,
                                "-step",
                                str(self.cfg.classif_step_size),
                                "-rugged",
                                str(self.cfg.rugged_val),
                                "-ground_offset",
                                str(self.cfg.ground_offset_val),
                                "-planar",
                                str(self.cfg.planar_val),
                                "-keep_overhang",
                                "-wide_gutters",
                                "-small_buildings",
                                "-odir",
                                "6_tiles_ground_thick_classified_above",
                                "-olaz",
                                "-cores",
                                split_cores,
                            ],
                        ),
                        (
                            "BELOW",
                            [
                                "lasclassify",
                                "-i",
                                r"4_tiles_ground_thick_below\*.laz",
                                self.cfg.vert_units,
                                "-step",
                                str(self.cfg.classif_step_size),
                                "-rugged",
                                str(self.cfg.rugged_val),
                                "-ground_offset",
                                str(self.cfg.ground_offset_val),
                                "-planar",
                                str(self.cfg.planar_val),
                                "-keep_overhang",
                                "-wide_gutters",
                                "-small_buildings",
                                "-odir",
                                "6_tiles_ground_thick_classified_below",
                                "-olaz",
                                "-cores",
                                split_cores,
                            ],
                        ),
                    ],
                    None,
                    False,
                )
            )
            clip_src_above = r"6_tiles_ground_thick_classified_above\*.laz"
            clip_src_below = r"6_tiles_ground_thick_classified_below\*.laz"
        else:
            clip_src_above = r"4_tiles_ground_thick_above\*.laz"
            clip_src_below = r"4_tiles_ground_thick_below\*.laz"

        stages.extend([
            (
                f"Stripping buffers & clipping Above & Below tiles concurrently (las2las, {split_cores}+{split_cores} cores)",
                [
                    (
                        "ABOVE",
                        [
                            "las2las",
                            "-i",
                            clip_src_above,
                            "-drop_withheld",
                            "-drop_z_below",
                            str(self.cfg.elev_cutoff),
                            "-odir",
                            "7_tiles_clipped_above",
                            "-olaz",
                            "-cores",
                            split_cores,
                        ],
                    ),
                    (
                        "BELOW",
                        [
                            "las2las",
                            "-i",
                            clip_src_below,
                            "-drop_withheld",
                            "-drop_z_above",
                            str(self.cfg.elev_cutoff),
                            "-odir",
                            "7_tiles_clipped_below",
                            "-olaz",
                            "-cores",
                            split_cores,
                        ],
                    ),
                ],
                None,
                False,
            ),
            (
                "Merging all clipped tiles directly into FINAL .laz (lasmerge)",
                [
                    (
                        "",
                        [
                            "lasmerge",
                            "-i",
                            r"7_tiles_clipped_above\*.laz",
                            r"7_tiles_clipped_below\*.laz",
                            "-o",
                            final_laz,
                        ],
                    )
                ],
                None,
                False,
            ),
        ])

        if self.cfg.enable_aerial_classify:
            bat_path = self.cfg.aerial_classify_bat
            bat_dir = os.path.dirname(bat_path) if os.path.isabs(bat_path) else None
            stages.append(
                (
                    "Running post-classification (aerial-classify.bat)",
                    [
                        (
                            "",
                            [
                                bat_path,
                                "classify",
                                final_laz_path,
                                "-o",
                                self.cfg.work_dir,
                            ],
                        )
                    ],
                    bat_dir,
                    True,
                )
            )

        need_dtm = self.cfg.enable_dtm_rasters or self.cfg.enable_contours
        raster_step_count = 0
        if need_dtm:
            raster_step_count += 3  # lasgrid, lasmerge64, blast2dem (DTM + optional Hillshade)
        if self.cfg.enable_contours:
            raster_step_count += 1  # gdal_contour
        if self.cfg.enable_veg_bldg_rasters:
            raster_step_count += 4  # parallel lasgrid64, gdalbuildvrt x2, gdal_translate x2, gdalwarp

        total_stages = len(stages) + raster_step_count + (1 if self.cfg.export_final_las else 0)
        current_step = 0

        for label, branch_cmds, cwd_override, isolate_python in stages:
            current_step += 1
            if self._is_cancelled():
                self.error_message = "Canceled by user."
                self._emit("Pipeline canceled by user.", "WARN")
                return False

            pct = int(((current_step - 1) / total_stages) * 100)
            self.setProgress(pct)
            self.progress_detail.emit(pct, f"Step {current_step}/{total_stages}: {label}")
            self._emit(f"--- Step {current_step}/{total_stages}: {label} ---", "INFO")

            stage_t0 = time.perf_counter()
            if len(branch_cmds) == 1:
                bname, bcmd = branch_cmds[0]
                ok = self._run_cmd(
                    bcmd,
                    env,
                    f"Step {current_step}/{total_stages}",
                    prefix_tag=bname,
                    cwd_override=cwd_override,
                    isolate_python=isolate_python,
                )
            else:
                ok = self._run_parallel_cmds(branch_cmds, env, f"Step {current_step}/{total_stages}")

            stage_elapsed = time.perf_counter() - stage_t0
            stage_timings.append((f"Step {current_step}/{total_stages}: {label}", stage_elapsed))

            if not ok:
                if self._is_cancelled() and not self.error_message:
                    self.error_message = "Canceled by user."
                    self._emit("Pipeline canceled by user.", "WARN")
                return False

            self._emit(f"[Step {current_step}/{total_stages}] Completed in {_fmt_duration(stage_elapsed)}", "SUCCESS")

        detected_laz_path = self._find_classified_laz(final_laz_path, pre_existing_files)
        has_post_classified_laz = (
            os.path.normcase(os.path.abspath(detected_laz_path))
            != os.path.normcase(os.path.abspath(final_laz_path))
            and os.path.isfile(detected_laz_path)
        )

        # Replace initial *_FINAL.laz with the post-classified file, dropping '_classified' from the final filename
        if has_post_classified_laz:
            try:
                os.replace(detected_laz_path, final_laz_path)
                self._emit(
                    f"Replaced {final_laz} with {os.path.basename(detected_laz_path)} (dropped _classified suffix).",
                    "INFO",
                )
            except Exception as exc:
                self._emit(f"Could not rename {os.path.basename(detected_laz_path)} to {final_laz}: {exc}", "WARN")

        active_laz_name = final_laz

        if self.cfg.export_final_las:
            current_step += 1
            if self._is_cancelled():
                self.error_message = "Canceled by user."
                self._emit("Pipeline canceled by user.", "WARN")
                return False

            las_label = f"Decompressing {active_laz_name} to uncompressed FINAL .las (las2las64)"
            pct = int(((current_step - 1) / total_stages) * 100)
            self.setProgress(pct)
            self.progress_detail.emit(pct, f"Step {current_step}/{total_stages}: {las_label}")
            self._emit(f"--- Step {current_step}/{total_stages}: {las_label} ---", "INFO")

            stage_t0 = time.perf_counter()
            ok = self._run_cmd(
                ["las2las64", "-i", active_laz_name, "-o", final_las],
                env,
                f"Step {current_step}/{total_stages}",
            )
            stage_elapsed = time.perf_counter() - stage_t0
            stage_timings.append((f"Step {current_step}/{total_stages}: {las_label}", stage_elapsed))

            if not ok:
                if self._is_cancelled() and not self.error_message:
                    self.error_message = "Canceled by user."
                    self._emit("Pipeline canceled by user.", "WARN")
                return False

            self._emit(f"[Step {current_step}/{total_stages}] Completed in {_fmt_duration(stage_elapsed)}", "SUCCESS")

        if raster_step_count > 0:
            self._emit(f"Generating GeoTIFF rasters / contours from: {active_laz_name}", "INFO")

            post_raster_stages: List[Tuple[str, List[Tuple[str, List[str]]]]] = []
            dtm_tif_name = f"{job}_BRS_DTM_Classified.tif"
            hillshade_tif_name = f"{job}_BRS_DTM_Hillshade_Classified.tif"

            if need_dtm:
                merged_ground_laz_name = f"{job}_merged.laz"
                dtm_branches: List[Tuple[str, List[str]]] = [
                    (
                        "DTM",
                        [
                            "blast2dem",
                            "-i",
                            merged_ground_laz_name,
                            "-step",
                            str(self.cfg.dtm_step),
                            "-kill",
                            "50",
                            "-light",
                            "1",
                            "1",
                            "1",
                            "-o",
                            dtm_tif_name,
                        ],
                    )
                ]
                if self.cfg.enable_dtm_rasters:
                    dtm_branches.insert(
                        0,
                        (
                            "HILLSHADE",
                            [
                                "blast2dem",
                                "-i",
                                merged_ground_laz_name,
                                "-step",
                                str(self.cfg.dtm_step),
                                "-kill",
                                "7",
                                "-light",
                                "1",
                                "1",
                                "1",
                                "-hillshade",
                                "-o",
                                hillshade_tif_name,
                            ],
                        ),
                    )

                dtm_label = (
                    "Generating DTM & DTM Hillshade GeoTIFFs concurrently (blast2dem)"
                    if self.cfg.enable_dtm_rasters
                    else "Generating Classified DTM GeoTIFF for contours (blast2dem)"
                )

                post_raster_stages.extend([
                    (
                        f"Gridding ground points (class 2) at {self.cfg.dtm_step} step (lasgrid)",
                        [
                            (
                                "",
                                [
                                    "lasgrid",
                                    "-i",
                                    active_laz_name,
                                    "-keep_class",
                                    "2",
                                    "-step",
                                    str(self.cfg.dtm_step),
                                    "-average",
                                    "-use_bb",
                                    "-odir",
                                    "5_merged",
                                    "-olaz",
                                ],
                            )
                        ],
                    ),
                    (
                        "Merging gridded ground tiles (lasmerge64)",
                        [
                            (
                                "",
                                [
                                    "lasmerge64",
                                    "-i",
                                    r"5_merged\*.laz",
                                    "-o",
                                    merged_ground_laz_name,
                                ],
                            )
                        ],
                    ),
                    (dtm_label, dtm_branches),
                ])

            if self.cfg.enable_contours:
                contour_geojson = f"{job}.geojson"
                interval_str = f"{self.cfg.contour_interval:g}"
                elev_attr = self.cfg.contour_elev_attr.strip() or "ELEV"
                post_raster_stages.append(
                    (
                        f"Generating 3D contours ({contour_geojson}) at {interval_str} interval (gdal_contour)",
                        [
                            (
                                "",
                                [
                                    "gdal_contour",
                                    "-3d",
                                    "-b",
                                    "1",
                                    "-a",
                                    elev_attr,
                                    "-i",
                                    interval_str,
                                    "-f",
                                    "GeoJSON",
                                    dtm_tif_name,
                                    contour_geojson,
                                ],
                            )
                        ],
                    )
                )

            if self.cfg.enable_veg_bldg_rasters:
                veg_tif = f"{job}_vegetation.tif"
                bldg_tif = f"{job}_buildings.tif"
                combo_tif = f"{job}_Classified_Vegetation_Buildings.tif"

                post_raster_stages.extend([
                    (
                        "Generating Vegetation (class 5) & Buildings (class 6) occupancy TIFs concurrently (lasgrid64)",
                        [
                            (
                                "VEG",
                                [
                                    "lasgrid64",
                                    "-i",
                                    active_laz_name,
                                    "-merged",
                                    "-keep_class",
                                    "5",
                                    "-step",
                                    str(self.cfg.veg_bldg_step),
                                    "-subcircle",
                                    "0.5",
                                    "-occupancy",
                                    "-fill",
                                    "1",
                                    "-false",
                                    "-use_bb",
                                    "-o",
                                    veg_tif,
                                ],
                            ),
                            (
                                "BLDG",
                                [
                                    "lasgrid64",
                                    "-i",
                                    active_laz_name,
                                    "-merged",
                                    "-keep_class",
                                    "6",
                                    "-step",
                                    str(self.cfg.veg_bldg_step),
                                    "-subcircle",
                                    "0.5",
                                    "-occupancy",
                                    "-fill",
                                    "1",
                                    "-gray",
                                    "-use_bb",
                                    "-o",
                                    bldg_tif,
                                ],
                            ),
                        ],
                    ),
                    (
                        "Building VRTs with white nodata mask (gdalbuildvrt)",
                        [
                            (
                                "VEG_VRT",
                                [
                                    "gdalbuildvrt",
                                    "-srcnodata",
                                    "255 255 255",
                                    "virtualimage_veg.vrt",
                                    veg_tif,
                                ],
                            ),
                            (
                                "BLDG_VRT",
                                [
                                    "gdalbuildvrt",
                                    "-srcnodata",
                                    "255 255 255",
                                    "virtualimage_bldg.vrt",
                                    bldg_tif,
                                ],
                            ),
                        ],
                    ),
                    (
                        "Translating VRTs to masked GeoTIFFs (gdal_translate)",
                        [
                            (
                                "VEG_TIF",
                                [
                                    "gdal_translate",
                                    "virtualimage_veg.vrt",
                                    "veg.tif",
                                ],
                            ),
                            (
                                "BLDG_TIF",
                                [
                                    "gdal_translate",
                                    "virtualimage_bldg.vrt",
                                    "bldg.tif",
                                ],
                            ),
                        ],
                    ),
                    (
                        f"Compositing Vegetation & Buildings GeoTIFF ({combo_tif}) (gdalwarp)",
                        [
                            (
                                "",
                                [
                                    "gdalwarp",
                                    "-overwrite",
                                    "-dstalpha",
                                    "veg.tif",
                                    "bldg.tif",
                                    combo_tif,
                                ],
                            )
                        ],
                    ),
                ])

            for label, branch_cmds in post_raster_stages:
                current_step += 1
                if self._is_cancelled():
                    self.error_message = "Canceled by user."
                    self._emit("Pipeline canceled by user.", "WARN")
                    return False

                pct = int(((current_step - 1) / total_stages) * 100)
                self.setProgress(pct)
                self.progress_detail.emit(pct, f"Step {current_step}/{total_stages}: {label}")
                self._emit(f"--- Step {current_step}/{total_stages}: {label} ---", "INFO")

                stage_t0 = time.perf_counter()
                if len(branch_cmds) == 1:
                    bname, bcmd = branch_cmds[0]
                    ok = self._run_cmd(
                        bcmd,
                        env,
                        f"Step {current_step}/{total_stages}",
                        prefix_tag=bname,
                    )
                else:
                    ok = self._run_parallel_cmds(branch_cmds, env, f"Step {current_step}/{total_stages}")

                stage_elapsed = time.perf_counter() - stage_t0
                stage_timings.append((f"Step {current_step}/{total_stages}: {label}", stage_elapsed))

                if not ok:
                    if self._is_cancelled() and not self.error_message:
                        self.error_message = "Canceled by user."
                        self._emit("Pipeline canceled by user.", "WARN")
                    return False

                self._emit(f"[Step {current_step}/{total_stages}] Completed in {_fmt_duration(stage_elapsed)}", "SUCCESS")

        if self.cfg.cleanup_temp:
            clean_t0 = time.perf_counter()
            self._cleanup_workspace(pre_existing_files)
            clean_elapsed = time.perf_counter() - clean_t0
            stage_timings.append(("Workspace Cleanup", clean_elapsed))
            self._emit(f"[Cleanup] Completed in {_fmt_duration(clean_elapsed)}", "SUCCESS")

        total_elapsed = time.perf_counter() - pipeline_t0
        self._emit("================ STEP TIMING SUMMARY =================", "INFO")
        for s_label, s_sec in stage_timings:
            pct_share = (s_sec / total_elapsed * 100.0) if total_elapsed > 0 else 0.0
            self._emit(f"  {_fmt_duration(s_sec):>10}  ({pct_share:4.1f}%)  |  {s_label}", "INFO")
        self._emit(f"  {'TOTAL':>10}  (100.0%)  |  {_fmt_duration(total_elapsed)}", "SUCCESS")
        self._emit("======================================================", "INFO")

        # Collect all newly produced output files (LAZ, LAS, GeoTIFF rasters, and GeoJSON contours)
        new_laz_paths = []
        new_tif_paths = []
        new_geojson_paths = []
        for name in sorted(os.listdir(self.cfg.work_dir)):
            full_p = os.path.join(self.cfg.work_dir, name)
            if not os.path.isfile(full_p):
                continue
            low = name.lower()
            if low == in_file.lower() or low in pre_existing_files:
                continue
            if low.endswith(".laz"):
                new_laz_paths.append(full_p)
            elif low.endswith(".tif"):
                new_tif_paths.append(full_p)
            elif low.endswith(".geojson"):
                new_geojson_paths.append(full_p)

        self.output_files = list(new_laz_paths) + list(new_tif_paths) + list(new_geojson_paths)
        if os.path.isfile(final_las_path):
            self.output_files.append(final_las_path)

        if self.output_files:
            self._emit("=================== OUTPUT SUMMARY ===================", "INFO")
            for out_p in new_laz_paths:
                out_name = os.path.basename(out_p)
                out_sz = os.path.getsize(out_p)
                tag = " [aerial-classify]" if has_post_classified_laz else " [ground-merged]"
                self._emit(f"  {out_name}: {_fmt_size(out_sz)}{tag}", "SUCCESS")

            for tif_p in new_tif_paths:
                tif_name = os.path.basename(tif_p)
                tif_sz = os.path.getsize(tif_p)
                self._emit(f"  {tif_name}: {_fmt_size(tif_sz)} [raster]", "SUCCESS")

            for gj_p in new_geojson_paths:
                gj_name = os.path.basename(gj_p)
                gj_sz = os.path.getsize(gj_p)
                self._emit(f"  {gj_name}: {_fmt_size(gj_sz)} [contours]", "SUCCESS")

            if self.cfg.export_final_las and os.path.isfile(final_las_path):
                las_sz = os.path.getsize(final_las_path)
                if new_laz_paths:
                    laz_sz = os.path.getsize(new_laz_paths[0])
                    ratio = (laz_sz / las_sz * 100.0) if las_sz > 0 else 0.0
                    saved = 100.0 - ratio
                    self._emit(f"  {final_las}: {_fmt_size(las_sz)}  (LAZ is {saved:.1f}% smaller)", "INFO")
                else:
                    self._emit(f"  {final_las}: {_fmt_size(las_sz)}", "INFO")
            self._emit("======================================================", "INFO")

        self.setProgress(100)
        self.progress_detail.emit(100, "Pipeline Complete")
        self._emit("BRS LiDAR Pipeline finished successfully.", "SUCCESS")
        return True

import os
import time
import traceback
from qgis.core import QgsApplication
from qgis.PyQt.QtCore import QTimer, Qt
from qgis.PyQt.QtGui import QTextCursor
from qgis.PyQt.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QComboBox,
    QSpinBox,
    QDoubleSpinBox,
    QCheckBox,
    QTabWidget,
    QWidget,
    QGroupBox,
    QTextEdit,
    QProgressBar,
    QFileDialog,
    QMessageBox,
    QFrame,
    QScrollArea,
    QSplitter,
)

from .worker import PipelineConfig, BrsLidarTask, valid_job_number


DARK_STYLESHEET = """
QDialog {
    background-color: #13151A;
    color: #E2E8F0;
    font-family: "Segoe UI", "Inter", sans-serif;
    font-size: 12px;
}
QFrame#HeaderBanner {
    background-color: #1B1F27;
    border: 1px solid #2A313D;
    border-radius: 8px;
}
QLabel#TitleLabel {
    color: #F8FAFC;
    font-size: 15px;
    font-weight: 700;
}
QLabel#SubtitleLabel {
    color: #94A3B8;
    font-size: 11px;
}
QLabel#CutoffBadge {
    background-color: #1E293B;
    color: #38BDF8;
    border: 1px solid #334155;
    border-radius: 5px;
    padding: 3px 8px;
    font-weight: 600;
    font-size: 11px;
}
QTabWidget::pane {
    border: 1px solid #2A313D;
    background-color: #181B22;
    border-radius: 6px;
    top: -1px;
}
QTabBar::tab {
    background-color: #13151A;
    color: #94A3B8;
    border: 1px solid #2A313D;
    border-bottom: none;
    padding: 7px 22px;
    min-width: 190px;
    margin-right: 3px;
    border-top-left-radius: 5px;
    border-top-right-radius: 5px;
    font-weight: 600;
    font-size: 12px;
}
QTabBar::tab:selected {
    background-color: #181B22;
    color: #38BDF8;
    border-color: #3B82F6;
}
QTabBar::tab:hover:!selected {
    color: #E2E8F0;
    background-color: #1E222B;
}
QScrollArea {
    border: none;
    background-color: transparent;
}
QScrollArea > QWidget > QWidget {
    background-color: transparent;
}
QGroupBox {
    background-color: #1E222B;
    border: 1px solid #2D3543;
    border-radius: 6px;
    margin-top: 10px;
    padding-top: 10px;
    font-weight: 600;
    font-size: 12px;
    color: #CBD5E1;
}
QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 10px;
    padding: 0 5px;
    color: #60A5FA;
}
QLabel {
    color: #CBD5E1;
    font-size: 12px;
}
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {
    background-color: #121419;
    color: #F1F5F9;
    border: 1px solid #333C4D;
    border-radius: 5px;
    padding: 3px 8px;
    min-height: 18px;
    font-size: 12px;
}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus {
    border: 1px solid #3B82F6;
}
QLineEdit:disabled, QComboBox:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled {
    background-color: #0E1014;
    color: #64748B;
    border-color: #232832;
}
QComboBox::drop-down {
    border: none;
    width: 20px;
}
QComboBox QAbstractItemView {
    background-color: #1B1F27;
    color: #F1F5F9;
    selection-background-color: #2563EB;
    border: 1px solid #334155;
}
QCheckBox {
    color: #E2E8F0;
    spacing: 6px;
    font-size: 12px;
}
QCheckBox::indicator {
    width: 14px;
    height: 14px;
    border-radius: 3px;
    border: 1px solid #475569;
    background-color: #121419;
}
QCheckBox::indicator:checked {
    background-color: #2563EB;
    border-color: #3B82F6;
}
QSplitter::handle {
    background-color: #2A313D;
    height: 4px;
    margin: 2px 0;
    border-radius: 2px;
}
QSplitter::handle:hover {
    background-color: #3B82F6;
}
QTextEdit#ConsoleOutput {
    background-color: #0D0F13;
    color: #CBD5E1;
    border: 1px solid #2A313D;
    border-radius: 6px;
    padding: 6px;
    font-family: "Consolas", "Cascadia Mono", "Courier New", monospace;
    font-size: 11px;
}
QProgressBar {
    background-color: #1E222B;
    border: 1px solid #2D3543;
    border-radius: 5px;
    text-align: center;
    color: #F8FAFC;
    font-weight: 600;
    font-size: 11px;
    height: 18px;
}
QProgressBar::chunk {
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #2563EB, stop:1 #38BDF8);
    border-radius: 4px;
}
QPushButton {
    background-color: #242934;
    color: #E2E8F0;
    border: 1px solid #374151;
    border-radius: 5px;
    padding: 5px 12px;
    font-weight: 600;
    font-size: 12px;
}
QPushButton:hover {
    background-color: #2E3544;
    border-color: #4B5563;
}
QPushButton:disabled {
    background-color: #181B22;
    color: #64748B;
    border-color: #232832;
}
QPushButton#RunButton {
    background-color: #2563EB;
    color: #FFFFFF;
    border: 1px solid #3B82F6;
    padding: 6px 16px;
}
QPushButton#RunButton:hover {
    background-color: #1D4ED8;
}
QPushButton#CancelButton {
    background-color: #991B1B;
    color: #FFFFFF;
    border: 1px solid #DC2626;
}
QPushButton#CancelButton:hover {
    background-color: #7F1D1D;
}
"""

GROUND_STEPS = ["-archeology", "-wilderness", "-nature", "-town", "-city", "-metro"]
GROUND_SUBSTEPS = ["-extra_coarse", "-coarse", "-fine", "-extra_fine", "-ultra_fine", "-hyper_fine"]
THIN_SCHEDULES = [
    ("3-Pass Fast (1 → 4 → 16)", "1,4,16"),
    ("3-Pass Tight Breaklines (1 → 4 → 8)", "1,4,8"),
    ("5-Pass Original (1 → 2 → 4 → 8 → 16)", "1,2,4,8,16"),
]


class BrsLidarDialog(QDialog):
    def __init__(self, iface, parent=None):
        super().__init__(parent)
        self.iface = iface
        self.task = None
        self.start_ts = None

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._update_elapsed)

        self.setWindowTitle("BRS LiDAR Classification Pipeline")
        self.setWindowFlags(
            self.windowFlags()
            | Qt.WindowType.WindowMaximizeButtonHint
            | Qt.WindowType.WindowMinimizeButtonHint
        )
        self.setSizeGripEnabled(True)
        self.setMinimumSize(680, 480)
        self.resize(820, 660)
        self.setStyleSheet(DARK_STYLESHEET)

        self._build_ui()
        self._connect_signals()
        self._update_cutoff_preview()
        self._toggle_noise_controls(self.chk_lasnoise.isChecked())
        self._toggle_classify_controls(self.chk_lasclassify.isChecked())
        self._toggle_aerial_controls(self.chk_aerial_classify.isChecked())
        self._toggle_raster_controls()
        self._toggle_contour_controls(self.chk_contours.isChecked())

    def _wrap_in_scroll(self, inner_widget: QWidget) -> QScrollArea:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(inner_widget)
        return scroll

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(10, 10, 10, 10)
        root.setSpacing(8)

        header = QFrame()
        header.setObjectName("HeaderBanner")
        h_layout = QHBoxLayout(header)
        h_layout.setContentsMargins(12, 7, 12, 7)

        title_box = QVBoxLayout()
        title_box.setSpacing(1)
        lbl_title = QLabel("BRS LiDAR Pipeline")
        lbl_title.setObjectName("TitleLabel")
        lbl_sub = QLabel(
            "LASnoise • Multi-Pass LASthin • Split-Elevation LASground • Aerial Classify • DTM/Hillshade/Veg/Bldg TIFs • 3D Contours"
        )
        lbl_sub.setObjectName("SubtitleLabel")
        title_box.addWidget(lbl_title)
        title_box.addWidget(lbl_sub)

        self.lbl_elapsed = QLabel("Elapsed: 00:00")
        self.lbl_elapsed.setObjectName("CutoffBadge")

        h_layout.addLayout(title_box, 1)
        h_layout.addWidget(self.lbl_elapsed)
        root.addWidget(header)

        splitter = QSplitter(Qt.Orientation.Vertical)
        splitter.setChildrenCollapsible(False)

        self.tabs = QTabWidget()
        self.tabs.setUsesScrollButtons(False)
        self.tabs.setElideMode(Qt.TextElideMode.ElideNone)
        self.tabs.tabBar().setExpanding(True)
        self.tabs.addTab(self._wrap_in_scroll(self._build_tab_job()), "1. Job & Ground Split")
        self.tabs.addTab(self._wrap_in_scroll(self._build_tab_params()), "2. Tiling, Noise & Classification")
        self.tabs.addTab(self._wrap_in_scroll(self._build_tab_env()), "3. Tool Paths & Output Options")
        splitter.addWidget(self.tabs)

        console_group = QGroupBox("Pipeline Execution Log")
        c_layout = QVBoxLayout(console_group)
        c_layout.setContentsMargins(8, 12, 8, 8)
        self.console = QTextEdit()
        self.console.setObjectName("ConsoleOutput")
        self.console.setReadOnly(True)
        self.console.setMinimumHeight(90)
        c_layout.addWidget(self.console)
        splitter.addWidget(console_group)

        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 2)
        root.addWidget(splitter, 1)

        status_row = QHBoxLayout()
        self.lbl_step = QLabel("Ready")
        self.lbl_step.setObjectName("SubtitleLabel")
        status_row.addWidget(self.lbl_step, 1)
        root.addLayout(status_row)

        self.progress = QProgressBar()
        self.progress.setValue(0)
        root.addWidget(self.progress)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)
        self.btn_clear_log = QPushButton("Clear Log")
        self.btn_cancel = QPushButton("Cancel Run")
        self.btn_cancel.setObjectName("CancelButton")
        self.btn_cancel.setEnabled(False)

        self.btn_run = QPushButton("Run Pipeline")
        self.btn_run.setObjectName("RunButton")

        btn_row.addWidget(self.btn_clear_log)
        btn_row.addStretch(1)
        btn_row.addWidget(self.btn_cancel)
        btn_row.addWidget(self.btn_run)
        root.addLayout(btn_row)

    def _build_tab_job(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)

        grp_job = QGroupBox("Project & Source Point Cloud")
        grid = QGridLayout(grp_job)
        grid.setContentsMargins(10, 12, 10, 10)
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(6)

        grid.addWidget(QLabel("Source File:"), 0, 0)
        self.ed_source_file = QLineEdit()
        self.ed_source_file.setPlaceholderText("Select source .las / .laz file (outputs in a new folder alongside it)...")
        self.btn_pick_las = QPushButton("Browse...")
        grid.addWidget(self.ed_source_file, 0, 1, 1, 2)
        grid.addWidget(self.btn_pick_las, 0, 3)

        grid.addWidget(QLabel("BRS Job #:"), 1, 0)
        self.ed_job_no = QLineEdit()
        self.ed_job_no.setPlaceholderText("e.g., 26-1042")
        grid.addWidget(self.ed_job_no, 1, 1, 1, 3)

        layout.addWidget(grp_job)

        grp_ground = QGroupBox("Split-Elevation Ground Classification (lasground_new)")
        g_grid = QGridLayout(grp_ground)
        g_grid.setContentsMargins(10, 12, 10, 10)
        g_grid.setHorizontalSpacing(8)
        g_grid.setVerticalSpacing(6)

        g_grid.addWidget(QLabel("Step (Above):"), 0, 0)
        self.cb_step_above = QComboBox()
        self.cb_step_above.addItems(GROUND_STEPS)
        self.cb_step_above.setCurrentText("-town")
        g_grid.addWidget(self.cb_step_above, 0, 1)

        g_grid.addWidget(QLabel("SubStep (Above):"), 0, 2)
        self.cb_substep_above = QComboBox()
        self.cb_substep_above.addItems(GROUND_SUBSTEPS)
        self.cb_substep_above.setCurrentText("-fine")
        g_grid.addWidget(self.cb_substep_above, 0, 3)

        g_grid.addWidget(QLabel("Step (Below):"), 1, 0)
        self.cb_step_below = QComboBox()
        self.cb_step_below.addItems(GROUND_STEPS)
        self.cb_step_below.setCurrentText("-archeology")
        g_grid.addWidget(self.cb_step_below, 1, 1)

        g_grid.addWidget(QLabel("SubStep (Below):"), 1, 2)
        self.cb_substep_below = QComboBox()
        self.cb_substep_below.addItems(GROUND_SUBSTEPS)
        self.cb_substep_below.setCurrentText("-hyper_fine")
        g_grid.addWidget(self.cb_substep_below, 1, 3)

        g_grid.addWidget(QLabel("Elev Cutoff (Z):"), 2, 0)
        self.sp_cutoff = QDoubleSpinBox()
        self.sp_cutoff.setRange(-10000.0, 50000.0)
        self.sp_cutoff.setDecimals(2)
        self.sp_cutoff.setValue(10.0)
        g_grid.addWidget(self.sp_cutoff, 2, 1)

        g_grid.addWidget(QLabel("Overlap Buffer:"), 2, 2)
        self.sp_vbuffer = QDoubleSpinBox()
        self.sp_vbuffer.setRange(0.0, 1000.0)
        self.sp_vbuffer.setDecimals(2)
        self.sp_vbuffer.setValue(2.5)
        g_grid.addWidget(self.sp_vbuffer, 2, 3)

        self.lbl_cutoff_calc = QLabel()
        self.lbl_cutoff_calc.setObjectName("CutoffBadge")
        self.lbl_cutoff_calc.setWordWrap(True)
        g_grid.addWidget(self.lbl_cutoff_calc, 3, 0, 1, 4)

        layout.addWidget(grp_ground)
        layout.addStretch(1)
        return tab

    def _build_tab_params(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)

        grp_tile = QGroupBox("Tiling & Elevation Bounds (lastile)")
        t_grid = QGridLayout(grp_tile)
        t_grid.setContentsMargins(10, 12, 10, 10)
        t_grid.setHorizontalSpacing(8)
        t_grid.setVerticalSpacing(6)

        t_grid.addWidget(QLabel("Tile Size:"), 0, 0)
        self.sp_tilesize = QSpinBox()
        self.sp_tilesize.setRange(5, 5000)
        self.sp_tilesize.setValue(40)
        t_grid.addWidget(self.sp_tilesize, 0, 1)

        t_grid.addWidget(QLabel("Tile Buffer:"), 0, 2)
        self.sp_buffer = QSpinBox()
        self.sp_buffer.setRange(0, 500)
        self.sp_buffer.setValue(20)
        t_grid.addWidget(self.sp_buffer, 0, 3)

        t_grid.addWidget(QLabel("CPU Cores:"), 0, 4)
        self.sp_cores = QSpinBox()
        self.sp_cores.setRange(1, 128)
        self.sp_cores.setValue(min(36, os.cpu_count() or 8))
        t_grid.addWidget(self.sp_cores, 0, 5)

        t_grid.addWidget(QLabel("Min Elev (Z):"), 1, 0)
        self.sp_min_elev = QDoubleSpinBox()
        self.sp_min_elev.setRange(-10000.0, 50000.0)
        self.sp_min_elev.setValue(-5.0)
        t_grid.addWidget(self.sp_min_elev, 1, 1)

        t_grid.addWidget(QLabel("Max Elev (Z):"), 1, 2)
        self.sp_max_elev = QDoubleSpinBox()
        self.sp_max_elev.setRange(-10000.0, 50000.0)
        self.sp_max_elev.setValue(500.0)
        t_grid.addWidget(self.sp_max_elev, 1, 3)

        layout.addWidget(grp_tile)

        grp_noise = QGroupBox("Noise Pre-Filter & Progressive Thinning (lasnoise / lasthin)")
        n_grid = QGridLayout(grp_noise)
        n_grid.setContentsMargins(10, 12, 10, 10)
        n_grid.setHorizontalSpacing(8)
        n_grid.setVerticalSpacing(6)

        self.chk_lasnoise = QCheckBox("Remove isolated noise outliers prior to 5th-percentile thinning")
        self.chk_lasnoise.setChecked(True)
        n_grid.addWidget(self.chk_lasnoise, 0, 0, 1, 6)

        n_grid.addWidget(QLabel("Step XY:"), 1, 0)
        self.sp_noise_xy = QDoubleSpinBox()
        self.sp_noise_xy.setRange(0.1, 100.0)
        self.sp_noise_xy.setDecimals(2)
        self.sp_noise_xy.setValue(2.0)
        n_grid.addWidget(self.sp_noise_xy, 1, 1)

        n_grid.addWidget(QLabel("Step Z:"), 1, 2)
        self.sp_noise_z = QDoubleSpinBox()
        self.sp_noise_z.setRange(0.1, 100.0)
        self.sp_noise_z.setDecimals(2)
        self.sp_noise_z.setValue(1.0)
        n_grid.addWidget(self.sp_noise_z, 1, 3)

        n_grid.addWidget(QLabel("Isolated Pts:"), 1, 4)
        self.sp_noise_isolated = QSpinBox()
        self.sp_noise_isolated.setRange(1, 50)
        self.sp_noise_isolated.setValue(3)
        n_grid.addWidget(self.sp_noise_isolated, 1, 5)

        n_grid.addWidget(QLabel("Thin Schedule:"), 2, 0)
        self.cb_thin_schedule = QComboBox()
        for label, sched in THIN_SCHEDULES:
            self.cb_thin_schedule.addItem(label, sched)
        n_grid.addWidget(self.cb_thin_schedule, 2, 1, 1, 5)

        layout.addWidget(grp_noise)

        grp_cls = QGroupBox("Optional Building & Vegetation Classification (lasclassify)")
        c_grid = QGridLayout(grp_cls)
        c_grid.setContentsMargins(10, 12, 10, 10)
        c_grid.setHorizontalSpacing(8)
        c_grid.setVerticalSpacing(6)

        self.chk_lasclassify = QCheckBox(
            "Classify buildings (class 6) & high vegetation (class 5) — uncheck for faster ground-only runs"
        )
        self.chk_lasclassify.setChecked(False)
        c_grid.addWidget(self.chk_lasclassify, 0, 0, 1, 6)

        c_grid.addWidget(QLabel("Step Size:"), 1, 0)
        self.sp_cls_step = QDoubleSpinBox()
        self.sp_cls_step.setRange(0.1, 50.0)
        self.sp_cls_step.setDecimals(2)
        self.sp_cls_step.setValue(1.25)
        c_grid.addWidget(self.sp_cls_step, 1, 1)

        c_grid.addWidget(QLabel("Rugged:"), 1, 2)
        self.sp_rugged = QDoubleSpinBox()
        self.sp_rugged.setRange(0.01, 10.0)
        self.sp_rugged.setDecimals(2)
        self.sp_rugged.setValue(0.45)
        c_grid.addWidget(self.sp_rugged, 1, 3)

        c_grid.addWidget(QLabel("Vert Units:"), 1, 4)
        self.cb_vert_units = QComboBox()
        self.cb_vert_units.addItems(["-elevation_feet", "-elevation_meters"])
        c_grid.addWidget(self.cb_vert_units, 1, 5)

        c_grid.addWidget(QLabel("Ground Offset:"), 2, 0)
        self.sp_ground_offset = QDoubleSpinBox()
        self.sp_ground_offset.setRange(0.1, 50.0)
        self.sp_ground_offset.setDecimals(2)
        self.sp_ground_offset.setValue(2.0)
        c_grid.addWidget(self.sp_ground_offset, 2, 1)

        c_grid.addWidget(QLabel("Planar:"), 2, 2)
        self.sp_planar = QDoubleSpinBox()
        self.sp_planar.setRange(0.01, 10.0)
        self.sp_planar.setDecimals(2)
        self.sp_planar.setValue(0.10)
        c_grid.addWidget(self.sp_planar, 2, 3)

        layout.addWidget(grp_cls)
        layout.addStretch(1)
        return tab

    def _build_tab_env(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)

        grp_paths = QGroupBox("Tool Paths & Post-Classification")
        p_grid = QGridLayout(grp_paths)
        p_grid.setContentsMargins(10, 12, 10, 10)
        p_grid.setHorizontalSpacing(8)
        p_grid.setVerticalSpacing(6)

        p_grid.addWidget(QLabel("LAStools bin:"), 0, 0)
        self.ed_lastools = QLineEdit(r"C:\lastools\bin")
        self.btn_browse_lastools = QPushButton("Browse...")
        p_grid.addWidget(self.ed_lastools, 0, 1)
        p_grid.addWidget(self.btn_browse_lastools, 0, 2)

        p_grid.addWidget(QLabel("GDAL bin (optional):"), 1, 0)
        self.ed_gdal_bin = QLineEdit()
        self.ed_gdal_bin.setPlaceholderText("Leave blank to use QGIS PATH (or e.g. C:\Legacy\OSGeo4W64\bin)")
        self.btn_browse_gdal = QPushButton("Browse...")
        p_grid.addWidget(self.ed_gdal_bin, 1, 1)
        p_grid.addWidget(self.btn_browse_gdal, 1, 2)

        self.chk_aerial_classify = QCheckBox(
            "Run aerial-classify.bat on final .laz (deletes initial .laz after *_classified.laz is created)"
        )
        self.chk_aerial_classify.setChecked(True)
        p_grid.addWidget(self.chk_aerial_classify, 2, 0, 1, 3)

        p_grid.addWidget(QLabel("Aerial Script:"), 3, 0)
        self.ed_aerial_bat = QLineEdit(r"S:\temp\lidar\aerial-classify.bat")
        self.btn_browse_aerial_bat = QPushButton("Browse...")
        p_grid.addWidget(self.ed_aerial_bat, 3, 1)
        p_grid.addWidget(self.btn_browse_aerial_bat, 3, 2)

        layout.addWidget(grp_paths)

        grp_rasters = QGroupBox("GeoTIFF Rasters & 3D Contours (from Final Classified LAZ)")
        r_grid = QGridLayout(grp_rasters)
        r_grid.setContentsMargins(10, 12, 10, 10)
        r_grid.setHorizontalSpacing(8)
        r_grid.setVerticalSpacing(6)

        self.chk_dtm_rasters = QCheckBox(
            "Generate Bare-Earth DTM & Hillshade TIFs (<JOB_NO>_BRS_DTM_Classified.tif & Hillshade)"
        )
        self.chk_dtm_rasters.setChecked(True)
        r_grid.addWidget(self.chk_dtm_rasters, 0, 0, 1, 4)

        self.chk_veg_bldg_rasters = QCheckBox(
            "Generate Vegetation & Buildings Composite TIF (<JOB_NO>_Classified_Vegetation_Buildings.tif)"
        )
        self.chk_veg_bldg_rasters.setChecked(True)
        r_grid.addWidget(self.chk_veg_bldg_rasters, 1, 0, 1, 4)

        r_grid.addWidget(QLabel("DTM Grid Step:"), 2, 0)
        self.sp_dtm_step = QDoubleSpinBox()
        self.sp_dtm_step.setRange(0.1, 100.0)
        self.sp_dtm_step.setDecimals(2)
        self.sp_dtm_step.setValue(0.5)
        r_grid.addWidget(self.sp_dtm_step, 2, 1)

        r_grid.addWidget(QLabel("Veg/Bldg Grid Step:"), 2, 2)
        self.sp_veg_bldg_step = QDoubleSpinBox()
        self.sp_veg_bldg_step.setRange(0.1, 100.0)
        self.sp_veg_bldg_step.setDecimals(2)
        self.sp_veg_bldg_step.setValue(1.0)
        r_grid.addWidget(self.sp_veg_bldg_step, 2, 3)

        self.chk_contours = QCheckBox(
            "Generate 3D GeoJSON Contours from Classified DTM (<JOB_NO>.geojson)"
        )
        self.chk_contours.setChecked(True)
        r_grid.addWidget(self.chk_contours, 3, 0, 1, 4)

        r_grid.addWidget(QLabel("Contour Interval:"), 4, 0)
        self.sp_contour_interval = QDoubleSpinBox()
        self.sp_contour_interval.setRange(0.1, 1000.0)
        self.sp_contour_interval.setDecimals(2)
        self.sp_contour_interval.setValue(1.0)
        r_grid.addWidget(self.sp_contour_interval, 4, 1)

        r_grid.addWidget(QLabel("Elevation Attribute:"), 4, 2)
        self.ed_contour_attr = QLineEdit("ELEV")
        self.ed_contour_attr.setPlaceholderText("ELEV")
        r_grid.addWidget(self.ed_contour_attr, 4, 3)

        layout.addWidget(grp_rasters)

        grp_opts = QGroupBox("Output Format, Reporting & Workspace Cleanup")
        o_layout = QVBoxLayout(grp_opts)
        o_layout.setContentsMargins(10, 12, 10, 10)
        o_layout.setSpacing(6)

        self.chk_export_las = QCheckBox(
            "Also export uncompressed .las copy (<JOB_NO>_Classified_SPC_UsFT_NAVD88_FINAL.las)"
        )
        self.chk_export_las.setChecked(False)
        o_layout.addWidget(self.chk_export_las)

        self.chk_quality = QCheckBox(
            "Generate initial quality report (lasinfo64; lasindex64 always runs)"
        )
        self.chk_quality.setChecked(False)
        o_layout.addWidget(self.chk_quality)

        self.chk_cleanup = QCheckBox(
            "Clean up intermediate folders (1_*–7_*), individual veg/bldg TIFs, and temporary files upon completion"
        )
        self.chk_cleanup.setChecked(True)
        o_layout.addWidget(self.chk_cleanup)

        layout.addWidget(grp_opts)
        layout.addStretch(1)
        return tab

    def _connect_signals(self):
        self.btn_pick_las.clicked.connect(self._browse_input_file)
        self.btn_browse_lastools.clicked.connect(lambda: self._browse_folder(self.ed_lastools))
        self.btn_browse_gdal.clicked.connect(lambda: self._browse_folder(self.ed_gdal_bin))
        self.btn_browse_aerial_bat.clicked.connect(self._browse_aerial_bat)

        self.sp_cutoff.valueChanged.connect(self._update_cutoff_preview)
        self.sp_vbuffer.valueChanged.connect(self._update_cutoff_preview)
        self.chk_lasnoise.toggled.connect(self._toggle_noise_controls)
        self.chk_lasclassify.toggled.connect(self._toggle_classify_controls)
        self.chk_aerial_classify.toggled.connect(self._toggle_aerial_controls)
        self.chk_dtm_rasters.toggled.connect(self._toggle_raster_controls)
        self.chk_veg_bldg_rasters.toggled.connect(self._toggle_raster_controls)
        self.chk_contours.toggled.connect(self._toggle_contour_controls)

        self.btn_clear_log.clicked.connect(self.console.clear)
        self.btn_run.clicked.connect(self._start_pipeline)
        self.btn_cancel.clicked.connect(self._cancel_pipeline)

    def _toggle_noise_controls(self, enabled: bool):
        self.sp_noise_xy.setEnabled(enabled)
        self.sp_noise_z.setEnabled(enabled)
        self.sp_noise_isolated.setEnabled(enabled)

    def _toggle_classify_controls(self, enabled: bool):
        self.sp_cls_step.setEnabled(enabled)
        self.sp_rugged.setEnabled(enabled)
        self.cb_vert_units.setEnabled(enabled)
        self.sp_ground_offset.setEnabled(enabled)
        self.sp_planar.setEnabled(enabled)

    def _toggle_aerial_controls(self, enabled: bool):
        self.ed_aerial_bat.setEnabled(enabled)
        self.btn_browse_aerial_bat.setEnabled(enabled)

    def _toggle_raster_controls(self):
        dtm_needed = self.chk_dtm_rasters.isChecked() or self.chk_contours.isChecked()
        vb_on = self.chk_veg_bldg_rasters.isChecked()
        self.sp_dtm_step.setEnabled(dtm_needed)
        self.sp_veg_bldg_step.setEnabled(vb_on)

    def _toggle_contour_controls(self, enabled: bool):
        self.sp_contour_interval.setEnabled(enabled)
        self.ed_contour_attr.setEnabled(enabled)
        self._toggle_raster_controls()

    def _update_cutoff_preview(self):
        cutoff = self.sp_cutoff.value()
        buf = self.sp_vbuffer.value()
        drop_below = cutoff - buf
        drop_above = cutoff + buf
        self.lbl_cutoff_calc.setText(
            f"Z Bounds → Above drops Z < {drop_below:.2f}  |  Below drops Z > {drop_above:.2f}  |  Merge splits at Z = {cutoff:.2f}"
        )

    def _browse_folder(self, line_edit: QLineEdit):
        folder = QFileDialog.getExistingDirectory(self, "Select Folder", line_edit.text())
        if folder:
            line_edit.setText(os.path.normpath(folder))

    def _browse_aerial_bat(self):
        start_dir = os.path.dirname(self.ed_aerial_bat.text().strip()) or ""
        path, _ = QFileDialog.getOpenFileName(
            self, "Select aerial-classify.bat", start_dir, "Batch Scripts (*.bat *.cmd);;All Files (*)"
        )
        if path:
            self.ed_aerial_bat.setText(os.path.normpath(path))

    def _browse_input_file(self):
        current_src = self.ed_source_file.text().strip()
        start_dir = os.path.dirname(current_src) if current_src else ""
        path, _ = QFileDialog.getOpenFileName(
            self, "Select Source LiDAR Point Cloud", start_dir, "LiDAR Files (*.las *.laz);;All Files (*)"
        )
        if path:
            self.ed_source_file.setText(os.path.normpath(path))

    def _append_log(self, text: str, level: str):
        colors = {
            "INFO": "#CBD5E1",
            "CMD": "#38BDF8",
            "WARN": "#FBBF24",
            "ERR": "#F87171",
            "SUCCESS": "#34D399",
        }
        color = colors.get(level, "#CBD5E1")
        escaped = (
            text.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
        )
        self.console.append(f'<span style="color:{color};">{escaped}</span>')
        cursor = self.console.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        self.console.setTextCursor(cursor)

    def _update_elapsed(self):
        if self.start_ts is None:
            return
        elapsed = int(time.time() - self.start_ts)
        mins, secs = divmod(elapsed, 60)
        hrs, mins = divmod(mins, 60)
        if hrs:
            self.lbl_elapsed.setText(f"Elapsed: {hrs:02d}:{mins:02d}:{secs:02d}")
        else:
            self.lbl_elapsed.setText(f"Elapsed: {mins:02d}:{secs:02d}")

    def _set_running_state(self, running: bool):
        self.btn_run.setEnabled(not running)
        self.btn_cancel.setEnabled(running)
        self.btn_cancel.setText("Cancel Run")
        self.tabs.setEnabled(not running)

    def _start_pipeline(self):
        try:
            source_path = os.path.normpath(self.ed_source_file.text().strip()) if self.ed_source_file.text().strip() else ""
            job_no = self.ed_job_no.text().strip()

            if not source_path or not os.path.isfile(source_path):
                QMessageBox.warning(self, "Missing Source File", "Please select a valid source .las or .laz file.")
                return
            if not job_no:
                QMessageBox.warning(self, "Missing Job Number", "Please enter a BRS job number.")
                return
            if not valid_job_number(job_no):
                QMessageBox.warning(self, "Invalid Job Number", "The job number must be a valid file name.")
                return

            work_dir = os.path.dirname(source_path)
            infile_base, infile_ext = os.path.splitext(os.path.basename(source_path))
            if not infile_ext:
                infile_ext = ".las"

            cfg = PipelineConfig(
                work_dir=work_dir,
                job_no=job_no,
                infile_base=infile_base,
                infile_ext=infile_ext,
                lastools_bin=self.ed_lastools.text().strip(),
                gdal_bin=self.ed_gdal_bin.text().strip(),
                aerial_classify_bat=self.ed_aerial_bat.text().strip(),
                tile_size=self.sp_tilesize.value(),
                buffer_size=self.sp_buffer.value(),
                num_cores=self.sp_cores.value(),
                min_elev=self.sp_min_elev.value(),
                max_elev=self.sp_max_elev.value(),
                enable_quality_report=self.chk_quality.isChecked(),
                thin_schedule=self.cb_thin_schedule.currentData() or "1,4,16",
                enable_lasnoise=self.chk_lasnoise.isChecked(),
                noise_step_xy=self.sp_noise_xy.value(),
                noise_step_z=self.sp_noise_z.value(),
                noise_isolated=self.sp_noise_isolated.value(),
                ground_step_above=self.cb_step_above.currentText(),
                ground_substep_above=self.cb_substep_above.currentText(),
                ground_step_below=self.cb_step_below.currentText(),
                ground_substep_below=self.cb_substep_below.currentText(),
                elev_cutoff=self.sp_cutoff.value(),
                vert_buffer=self.sp_vbuffer.value(),
                enable_lasclassify=self.chk_lasclassify.isChecked(),
                rugged_val=self.sp_rugged.value(),
                ground_offset_val=self.sp_ground_offset.value(),
                planar_val=self.sp_planar.value(),
                classif_step_size=self.sp_cls_step.value(),
                vert_units=self.cb_vert_units.currentText(),
                enable_aerial_classify=self.chk_aerial_classify.isChecked(),
                enable_dtm_rasters=self.chk_dtm_rasters.isChecked(),
                enable_veg_bldg_rasters=self.chk_veg_bldg_rasters.isChecked(),
                dtm_step=self.sp_dtm_step.value(),
                veg_bldg_step=self.sp_veg_bldg_step.value(),
                enable_contours=self.chk_contours.isChecked(),
                contour_interval=self.sp_contour_interval.value(),
                contour_elev_attr=self.ed_contour_attr.text().strip() or "ELEV",
                export_final_las=self.chk_export_las.isChecked(),
                cleanup_temp=self.chk_cleanup.isChecked(),
            )

            self.console.clear()
            self.progress.setValue(0)
            self._append_log(f"Starting BRS LiDAR Pipeline for Job {job_no}...", "INFO")
            self._append_log(f"Source file: {source_path}", "INFO")

            self._set_running_state(True)
            self.start_ts = time.time()
            self.timer.start(1000)

            self.task = BrsLidarTask(cfg)
            self.task.log_message.connect(self._append_log)
            self.task.progress_detail.connect(self._on_progress_detail)
            self.task.taskCompleted.connect(self._on_task_completed)
            self.task.taskTerminated.connect(self._on_task_terminated)

            QgsApplication.taskManager().addTask(self.task)
        except Exception as exc:
            self.timer.stop()
            self._set_running_state(False)
            err = f"Failed to start pipeline: {exc}"
            self.lbl_step.setText(err)
            self._append_log(err, "ERR")
            self._append_log(traceback.format_exc(), "ERR")

    def _cancel_pipeline(self):
        if self.task:
            self.btn_cancel.setEnabled(False)
            self.btn_cancel.setText("Canceling...")
            self.lbl_step.setText("Canceling active process...")
            self._append_log("Requesting cancellation and terminating active process tree...", "WARN")
            self.task.cancel()

    def _on_progress_detail(self, pct: int, label: str):
        self.progress.setValue(pct)
        self.lbl_step.setText(label)

    def _on_task_completed(self):
        self.timer.stop()
        self._set_running_state(False)
        self.lbl_step.setText("Completed successfully")
        self.task = None

    def _on_task_terminated(self):
        self.timer.stop()
        self._set_running_state(False)
        err = self.task.error_message if (self.task and self.task.error_message) else "Canceled by user."
        self.lbl_step.setText(f"Stopped: {err}")
        self.task = None

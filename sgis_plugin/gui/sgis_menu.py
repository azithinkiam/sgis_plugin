from builtins import object
from qgis.PyQt.QtCore import QCoreApplication, QTimer
from qgis.PyQt.QtWidgets import QAction, QMenu, QToolBar
from qgis.PyQt.QtGui import QIcon
from qgis.PyQt.QtXml import QDomDocument
import os
import zipfile

from .sgis_dialogs import *
from ..exporters.sgis_outputs import *
from ..exporters.sgis_cad import *
from ..core.sgis_jobs import *
from ..core.sgis_supps import *
from ..core.sgis_imports import *
from ..core.sgis_abutters import *
from .sgis_search import *
from ..core.sgis_utils import *
from ..tools.sgis_dev import *
from .sgis_job_folder_ui import select_jobs_root
from ..core.sgis_database import database_log_description, project_database_layer
from ..exporters.sgis_printMapTable import close_excel_session, sgis_printMapTable
from qgis.core import Qgis, QgsMessageLog, QgsProject, QgsMapLayer, QgsReadWriteContext

ICON_PATHS = {
    "create": "icons/create.svg",
    "print": "icons/print.svg",
    "face": "icons/face.svg",
    "yellow": "icons/yellow.svg",
    "label": "icons/label.svg",
    "maptable": "icons/maptable.svg",
    "user": "icons/user.svg",
    "mv": "icons/mv.svg",
    "edit": "icons/edit.svg",
    "search": "icons/search.svg",
    "util": "icons/util.svg",
    "freehand": "icons/freehand.svg",
    "buffers": "icons/buffers.svg"
}

def icon(name):
    from ..resource_paths import GUI_ROOT

    return QIcon(os.path.join(GUI_ROOT, ICON_PATHS[name]))

class sgis_menu(object):
    def __init__(self, iface):
        self.iface = iface
        self.sgis_menu = None
        self.sToolBar = None
        self.lidar_launcher = None

    def sgis_add_submenu(self, submenu):
        if self.sgis_menu is not None:
            self.sgis_menu.addMenu(submenu)
        else:
            self.iface.addPluginToMenu("&sgis", submenu.menuAction())

    def create_action(self, icon_name, text, slot):
        act = QAction(icon(icon_name), text, self.iface.mainWindow())
        act.triggered.connect(slot)
        return act

    def create_menu(self, icon_name, text, set_icon=True):
        m = QMenu(QCoreApplication.translate("sgis", text))
        if set_icon and icon_name:
            m.setIcon(icon(icon_name))
        return m

    def restore_saved_output_symbology(self):
        project = QgsProject.instance()
        layers = [layer for layer in project.mapLayers().values()
                  if layer.name() in ('jobs', 'abutters')]
        if not layers:
            return
        try:
            filename = project.fileName()
            if not filename:
                raise RuntimeError('Save the QGIS project before restoring saved symbology.')
            if filename.lower().endswith('.qgz'):
                with zipfile.ZipFile(filename) as archive:
                    entries = [name for name in archive.namelist()
                               if name.lower().endswith('.qgs')]
                    if len(entries) != 1:
                        raise RuntimeError('The project archive must contain one QGS project.')
                    contents = archive.read(entries[0])
            else:
                with open(filename, 'rb') as source:
                    contents = source.read()
            document = QDomDocument()
            result = document.setContent(contents)
            if not (result[0] if isinstance(result, tuple) else result):
                raise RuntimeError('Could not read the saved QGIS project XML.')
            saved_layers = {}
            nodes = document.elementsByTagName('maplayer')
            for index in range(nodes.count()):
                node = nodes.at(index).toElement()
                saved_layers[node.firstChildElement('id').text()] = node
            context = QgsReadWriteContext()
            context.setPathResolver(project.pathResolver())
            categories = (QgsMapLayer.StyleCategory.Symbology
                          | QgsMapLayer.StyleCategory.Labeling)
            for layer in layers:
                node = saved_layers.get(layer.id())
                if node is None:
                    message = '{} is not in the saved project; its style was retained.'.format(layer.name())
                    QgsMessageLog.logMessage(message, 'sGIS', level=Qgis.Warning)
                    self.iface.messageBar().pushWarning('Saved Symbology', message)
                    continue
                if not layer.readSymbology(node, '', context, categories):
                    raise RuntimeError('Could not restore saved symbology for {}.'.format(layer.name()))
                layer.triggerRepaint()
                self.iface.layerTreeView().refreshLayerSymbology(layer.id())
            self.iface.mapCanvas().refresh()
        except (OSError, zipfile.BadZipFile, RuntimeError) as error:
            QgsMessageLog.logMessage(str(error), 'sGIS', level=Qgis.Warning)
            self.iface.messageBar().pushWarning('Saved Symbology', str(error))

    def migrate_legacy_form_paths(self):
        from ..gui.form_initializers.sgis_contact_form import configure_contact_form
        from ..gui.form_initializers.sgis_job_form import configure_job_form
        from ..gui.form_initializers.sgis_supplemental_form import configure_supplemental_form
        from ..resource_paths import FORMS_ROOT, INITIALIZERS_ROOT

        for layer_name, configure, ui_name, initializer_name in (
            ('jobs', configure_job_form, 'jobs_custom.ui', 'sgis_job_form.py'),
            ('contacts', configure_contact_form, 'contacts_custom.ui', None),
            ('supplementals', configure_supplemental_form, 'supplemental_custom.ui', 'sgis_supplemental_form.py'),
        ):
            layers = QgsProject.instance().mapLayersByName(layer_name)
            if len(layers) != 1:
                continue
            layer = layers[0]
            config = layer.editFormConfig()
            configured_ui = QgsProject.instance().pathResolver().readPath(config.uiForm())
            configured_ui = os.path.normcase(os.path.abspath(configured_ui))
            expected_ui = os.path.normcase(os.path.join(FORMS_ROOT, ui_name))
            needs_migration = configured_ui != expected_ui

            if initializer_name:
                configured_init = QgsProject.instance().pathResolver().readPath(config.initFilePath())
                configured_init = os.path.normcase(os.path.abspath(configured_init))
                expected_init = os.path.normcase(os.path.join(INITIALIZERS_ROOT, initializer_name))
                needs_migration = needs_migration or configured_init != expected_init

            if not needs_migration:
                continue
            if layer.isEditable():
                QgsMessageLog.logMessage(
                    '{} form migration deferred until edits are saved or discarded.'.format(layer_name),
                    'sGIS', level=Qgis.Warning,
                )
                continue
            try:
                configure(layer)
                QgsMessageLog.logMessage(
                    '{} form paths migrated to the modular package layout.'.format(layer_name),
                    'sGIS', level=Qgis.Info,
                )
            except (RuntimeError, ValueError) as error:
                QgsMessageLog.logMessage(str(error), 'sGIS', level=Qgis.Warning)

    def initGui(self):
        try:
            layer = project_database_layer(self.iface.activeLayer())
            QgsMessageLog.logMessage(database_log_description(layer), 'sGIS', level=Qgis.Info)
        except RuntimeError as error:
            QgsMessageLog.logMessage(str(error), 'sGIS', level=Qgis.Warning)
        self.restore_saved_output_symbology()
        self.migrate_legacy_form_paths()
        # Prep
        self.prep_dialog = sgis_prep(self.iface)
        self.prep_dialog.initGui()

        # Main menu (no icon for text to show)
        self.sgis_menu = self.create_menu(None, "&surveyorGIS", set_icon=False)
        self.iface.mainWindow().menuBar().insertMenu(
            self.iface.firstRightStandardMenu().menuAction(), self.sgis_menu
        )

        # New menu and submenus
        self.new_menu = self.create_menu("create", "&New")
        self.sgis_add_submenu(self.new_menu)

        self.job_menu = self.create_menu("create", "&Job")
        self.new_menu.addMenu(self.job_menu)

        self.supp_menu = self.create_menu("create", "&Supplemental")
        self.new_menu.addMenu(self.supp_menu)

        # Job actions
        self.job_menu.addAction(self.create_action("create", "&Parcel-based", self.newJob))
        self.job_menu.addAction(self.create_action("create", "&Line/Freehand-based", self.newLPJob))

        # Supplemental actions
        self.supp_menu.addAction(self.create_action("create", "&Parcel-based", self.setSuppTypeP))
        self.supp_menu.addAction(self.create_action("create", "&Line/Freehand-based", self.setSuppType))

        # Output / PrintOuts submenu
        self.output_entry_menu = self.create_menu("print", "&Outputs / PrintOuts")
        self.job_menu.addMenu(self.output_entry_menu)
        self.output_entry_menu.addAction(self.create_action("face", "Print &Folder Face Label", self.printFolderLabel))
        self.output_entry_menu.addAction(self.create_action("yellow", "Print &YellowSheet", self.printYellowSheet))
        self.output_entry_menu.addAction(self.create_action("label", "Print Folder &Label", self.printFolderLabel2))
        self.output_entry_menu.addAction(self.create_action("maptable", "Print &MapTable", self.printMapTable))
        self.output_entry_menu.addAction(self.create_action("user", "Print &Contacts", self.printContacts))
        self.output_entry_menu.addAction(self.create_action("mv", "Print &MapView", self.printMapView))
        self.output_entry_menu.addAction(self.create_action("mv", "Print &SiteMap", self.printSiteMap))
        self.output_entry_menu.addAction(self.create_action("yellow", "&Generate CAD Outputs", self.CADexportOrig))
        self.output_entry_menu.addAction(self.create_action("util", "&Generate Potree Webpage", self.potreeExport))
        self.output_entry_menu.addAction(self.create_action("face", "&NEW - Generate ALL Outputs", self.printAllOutputs))

        # Edit and Delete menus
        self.edit_menu = self.create_menu("edit", "&Edit")
        self.sgis_add_submenu(self.edit_menu)
        self.edit_menu.addAction(self.create_action("edit", "&Edit Job", self.editJob))
        self.edit_menu.addAction(self.create_action("edit", "&Edit Supplemental", self.editSupp))

        self.delete_menu = self.create_menu("edit", "&Delete")
        self.sgis_add_submenu(self.delete_menu)
        self.delete_menu.addAction(self.create_action("edit", "&Delete Feature (Job/Supplemental)", self.deleteFeature))

        # Search menu
        self.search_menu = self.create_menu("search", "&Search")
        self.sgis_add_submenu(self.search_menu)
        self.search_action = self.create_action("search", "&Search by Value", self.search)
        self.search_menu.addAction(self.search_action)

        # Utilities menu
        self.util_menu = self.create_menu("util", "&Utilities")
        self.sgis_add_submenu(self.util_menu)
        self.util_menu.addAction(self.create_action("util", "Plugin Health Check", self.healthCheck))
        self.util_menu.addAction(self.create_action("util", "Set Jobs Root Folder", self.setJobsRoot))
        self.util_menu.addAction(self.create_action("util", "BRS LiDAR Pipeline", self.openLidarPipeline))
        self.util_menu.addAction(self.create_action("util", "Print &Estimates List", self.printEstimates))
        self.util_menu.addAction(self.create_action("util", "&MOVE Job", self.moveJob))
        self.util_menu.addAction(self.create_action("util", "M&OVE Supplemental", self.moveSupp))
        self.util_menu.addAction(self.create_action("freehand", "&Freehand Select/map_bk_lots to Clipboard", self.bulkExport))
        self.util_menu.addAction(self.create_action("buffers", "&Generate Abutter Owner Info Within Buffer (ft)", self.buffer))
        self.util_menu.addAction(self.create_action("buffers", "&Generate Abutters for Selected Job", self.abutters))
        self.util_menu.addAction(self.create_action("yellow", "&Generate CAD Outputs (NEW)", self.cadExportNEW))
        self.util_menu.addAction(self.create_action("yellow", "&DEV", self.dev))

        # # Prep action (added to toolbar only)
        # self.prep_action = self.create_action("create", "&Prep", self.prep)
        # self.sToolBar.addAction(self.prep_action)

    def unload(self):
        close_excel_session()
        if hasattr(self, 'editJob_dialog'):
            self.editJob_dialog.stop_selection()
        if self.lidar_launcher is not None:
            self.lidar_launcher.unload()
            self.lidar_launcher = None
        if self.sgis_menu is not None:
            self.iface.mainWindow().menuBar().removeAction(self.sgis_menu.menuAction())

    # Dialog/action methods
    def prep(self):
        self.prep_dialog = sgis_prep(self.iface)
        self.prep_dialog.initGui()

    def setJobsRoot(self):
        select_jobs_root(self.iface)

    def openLidarPipeline(self):
        if self.lidar_launcher is None:
            from ..tools.sgis_lidar import LidarLauncher

            self.lidar_launcher = LidarLauncher(self.iface)
        self.lidar_launcher.open()

    def healthCheck(self):
        from ..tools.sgis_health_check import HealthCheckDialog

        dialog = HealthCheckDialog(self.iface)
        QTimer.singleShot(0, dialog.run_checks)
        dialog.exec()

    def abutters(self):
        self.sgis_abutters = sgis_abutters(self.iface)
        try:
            count = self.sgis_abutters.run(add_missing=True)
        except RuntimeError as error:
            QgsMessageLog.logMessage(str(error), 'sGIS', level=Qgis.Critical)
            self.iface.messageBar().pushCritical('Abutters', str(error))
            return
        self.iface.messageBar().pushSuccess('Abutters',
                                            'Added {} missing abutter(s); existing abutters were retained.'.format(count))

    def dev(self):
        self.sgis_dev = sgis_dev(self.iface)
        self.sgis_dev.run()

    def buffer(self):
        self.buffer_dialog = sgis_buffer_dialog(self.iface)
        self.buffer_dialog.show()

    def moveJob(self):
        QgsMessageLog.logMessage('Launching moveJob utility...', 'sGIS', level=Qgis.Info)
        self.moveJob_dialog = sgis_moveJob(self.iface)
        self.moveJob_dialog.initGui()

    def moveSupp(self):
        QgsMessageLog.logMessage('Launching moveSupplemental utility...', 'sGIS', level=Qgis.Info)
        self.moveSupp_dialog = sgis_moveSupp(self.iface)
        self.moveSupp_dialog.initGui()

    def newJob(self):
        self.newJob_dialog = sgis_newJob_ORIGINAL(self.iface)
        self.newJob_dialog.initGui()

    def newLPJob(self):
        sType = 'X'
        pType = 'LP'
        QgsMessageLog.logMessage('Launching new LP job...', 'sGIS', level=Qgis.Info)
        self.newLPJob_dialog = sgis_newLPJob(self.iface, sType, pType)
        self.newLPJob_dialog.initGui(sType, pType)

    def deleteFeature(self):
        self.deleteFeature_dialog = sgis_deleteFeature(self.iface)
        self.deleteFeature_dialog.initGui()

    def editJob(self):
        QgsMessageLog.logMessage('Editing Existing Job...', 'sGIS', level=Qgis.Info)
        if hasattr(self, 'editJob_dialog'):
            self.editJob_dialog.stop_selection()
        self.editJob_dialog = sgis_editJob(self.iface)
        self.editJob_dialog.initGui()

    def editSupp(self):
        QgsMessageLog.logMessage('Editing Existing Supplemental...', 'sGIS', level=Qgis.Info)
        self.editSupp_dialog = sgis_editSupp(self.iface)
        self.editSupp_dialog.initGui()

    def search(self):
        QgsMessageLog.logMessage('Launching search...', 'sGIS', level=Qgis.Info)
        self.search_dialog = sgis_search(self.iface)
        self.search_dialog.run()

    def printFolderLabel(self):
        QgsMessageLog.logMessage('Generating Folder Face Label...', 'sGIS', level=Qgis.Info)
        self.printFolderLabel_dialog = sgis_printFolderLabel(self.iface)
        self.printFolderLabel_dialog.initGui()

    def printYellowSheet(self):
        QgsMessageLog.logMessage('Generating YellowSheet...', 'sGIS', level=Qgis.Info)
        self.printYellowSheet_dialog = sgis_printYellowSheet(self.iface)
        self.printYellowSheet_dialog.initGui()

    def printFolderLabel2(self):
        QgsMessageLog.logMessage('Generating Folder Label...', 'sGIS', level=Qgis.Info)
        self.label_dialog = sgis_label_dialog(self.iface)
        self.label_dialog.show()

    def printAllOutputs(self):
        QgsMessageLog.logMessage('ALL Outputs (Except Folder Label & CAD/Potree) will be generated...', 'sGIS', level=Qgis.Info)
        self.allOutputs_dialog = sgis_allOutputs(self.iface)
        self.allOutputs_dialog.run()

    def CADexportOrig(self):
        QgsMessageLog.logMessage('Launching (Orig) CAD Export Form...', 'sGIS', level=Qgis.Info)
        self.CADexportOrig_dialog = sgis_CADexportOrig_dialog(self.iface)
        self.CADexportOrig_dialog.show()

    def cadExportNEW(self):
        QgsMessageLog.logMessage('Launching (NEW) CAD Export Form...', 'sGIS', level=Qgis.Info)
        self.CADexportNEW_dialog = sgis_CADexportNEW_dialog(self.iface)
        self.CADexportNEW_dialog.show()

    def potreeExport(self):
        QgsMessageLog.logMessage('Launching Potree Export Form...', 'sGIS', level=Qgis.Info)
        self.potreeExport_dialog = sgis_potreeExport_dialog(self.iface)
        self.potreeExport_dialog.show()

    def setSuppType(self):
        QgsMessageLog.logMessage('Launching Supplmental Form...', 'sGIS', level=Qgis.Info)
        pType = 'LP'
        self.supp_dialog = sgis_supp_dialog(self.iface, pType)
        self.supp_dialog.show()

    def setSuppTypeP(self):
        QgsMessageLog.logMessage('Launching Supplmental Form...', 'sGIS', level=Qgis.Info)
        pType = 'P'
        self.supp_dialog = sgis_supp_dialog(self.iface, pType)
        self.supp_dialog.show()

    def printMapTable(self):
        QgsMessageLog.logMessage('Generating Map Table...', 'sGIS', level=Qgis.Info)
        self.mt_dialog = sgis_printMapTable(self.iface)
        self.mt_dialog.run()

    def printMapView(self):
        QgsMessageLog.logMessage('Generating Map View...', 'sGIS', level=Qgis.Info)
        self.mv_dialog = sgis_printMapView(self.iface)
        self.mv_dialog.initGui()

    def printEstimates(self):
        QgsMessageLog.logMessage('Generating Estimates...', 'sGIS', level=Qgis.Info)
        self.e_dialog = sgis_printEstimates(self.iface)
        self.e_dialog.initGui()

    def printContacts(self):
        QgsMessageLog.logMessage('Generating Contacts...', 'sGIS', level=Qgis.Info)
        self.c_dialog = sgis_printContacts(self.iface)
        self.c_dialog.initGui()

    def printSiteMap(self):
        QgsMessageLog.logMessage('Generating Site Map...', 'sGIS', level=Qgis.Info)
        self.mv_dialog = sgis_printSiteMap(self.iface)
        self.mv_dialog.initGui()

    def bulkExport(self):
        QgsMessageLog.logMessage('Launching Export...', 'sGIS', level=Qgis.Info)
        self.export_dialog = sgis_bulkMapExport(self.iface)
        self.export_dialog.run()
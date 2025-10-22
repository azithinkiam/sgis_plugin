from builtins import object
from PyQt5.QtCore import QCoreApplication
from PyQt5.QtWidgets import QAction, QMenu, QToolBar
from PyQt5.QtGui import QIcon
import os

from .sgis_dialogs import *
from .sgis_outputs import *
from .sgis_cad import *
from .sgis_plans import *
from .sgis_jobs import *
from .sgis_supps import *
from .sgis_imports import *
from .sgis_abutters import *
from .sgis_search import *
from .sgis_utils import *
from .sgis_dev import *
from .sgis_printMapTable import sgis_printMapTable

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
    return QIcon(os.path.join(os.path.dirname(__file__), ICON_PATHS[name]))

class sgis_menu(object):
    def __init__(self, iface):
        self.iface = iface
        self.sgis_menu = None
        self.sToolBar = None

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

    def initGui(self):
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

        self.plan_menu = self.create_menu("create", "&Plan")
        self.new_menu.addMenu(self.plan_menu)

        self.supp_menu = self.create_menu("create", "&Supplemental")
        self.new_menu.addMenu(self.supp_menu)

        # Job actions
        self.job_menu.addAction(self.create_action("create", "&Parcel-based", self.newJob))
        self.job_menu.addAction(self.create_action("create", "&Line/Freehand-based", self.newLPJob))

        # Plan actions
        self.plan_menu.addAction(self.create_action("create", "&Parcel-based", self.newPlan))
        self.plan_menu.addAction(self.create_action("create", "&Freehand", self.newFreehandPlan))

        # Supplemental actions
        self.supp_menu.addAction(self.create_action("create", "&Parcel-based", self.setSuppTypeP))
        self.supp_menu.addAction(self.create_action("create", "&Line/Freehand-based", self.setSuppType))

        # Output / PrintOuts submenu
        self.output_entry_menu = self.create_menu("print", "&Outputs / PrintOuts")
        self.job_menu.addMenu(self.output_entry_menu)
        self.output_entry_menu.addAction(self.create_action("face", "Print &Folder Face Label", self.printFolderLabel))
        self.output_entry_menu.addAction(self.create_action("yellow", "Print &YellowSheet", self.printYellowSheet))
        self.output_entry_menu.addAction(self.create_action("label", "Print Folder &Label", self.printFolderLabel))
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
        self.edit_menu.addAction(self.create_action("edit", "&Edit Plan", self.editPlan))

        self.delete_menu = self.create_menu("edit", "&Delete")
        self.sgis_add_submenu(self.delete_menu)
        self.delete_menu.addAction(self.create_action("edit", "&Delete Feature (Job/Plan/Supp)", self.deleteFeature))

        # Search menu
        self.search_menu = self.create_menu("search", "&Search")
        self.sgis_add_submenu(self.search_menu)
        self.search_action = self.create_action("search", "&Search by Value", self.search)
        self.search_menu.addAction(self.search_action)

        # Utilities menu
        self.util_menu = self.create_menu("util", "&Utilities")
        self.sgis_add_submenu(self.util_menu)
        self.util_menu.addAction(self.create_action("util", "Print &Estimates List", self.printEstimates))
        self.util_menu.addAction(self.create_action("util", "&MOVE Job", self.moveJob))
        self.util_menu.addAction(self.create_action("util", "&MOVE Plan", self.movePlan))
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
        if self.sgis_menu is not None:
            self.iface.mainWindow().menuBar().removeAction(self.sgis_menu.menuAction())

    # Dialog/action methods
    def prep(self):
        self.prep_dialog = sgis_prep(self.iface)
        self.prep_dialog.initGui()

    def abutters(self):
        self.sgis_abutters = sgis_abutters(self.iface)
        self.sgis_abutters.run()

    def dev(self):
        self.sgis_dev = sgis_dev(self.iface)
        self.sgis_dev.run()

    def buffer(self):
        self.buffer_dialog = sgis_buffer_dialog(self.iface)
        self.buffer_dialog.show()

    def newPlan(self):
        QgsMessageLog.logMessage('Launching new plan...', 'sGIS', level=Qgis.Info)
        self.newPlan_dialog = sgis_newPlan(self.iface)
        self.newPlan_dialog.initGui()

    def newFreehandPlan(self):
        QgsMessageLog.logMessage('Launching new freehand plan...', 'sGIS', level=Qgis.Info)
        self.newFreehandPlan_dialog = sgis_newFreehandPlan(self.iface)
        self.newFreehandPlan_dialog.initGui()

    def moveJob(self):
        QgsMessageLog.logMessage('Launching moveJob utility...', 'sGIS', level=Qgis.Info)
        self.moveJob_dialog = sgis_moveJob(self.iface)
        self.moveJob_dialog.initGui()

    def movePlan(self):
        QgsMessageLog.logMessage('Launching movePlan utility...', 'sGIS', level=Qgis.Info)
        self.movePlan_dialog = sgis_movePlan(self.iface)
        self.movePlan_dialog.initGui()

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
        self.editJob_dialog = sgis_editJob(self.iface)
        self.editJob_dialog.initGui()

    def editSupp(self):
        QgsMessageLog.logMessage('Editing Existing Supplemental...', 'sGIS', level=Qgis.Info)
        self.editSupp_dialog = sgis_editSupp(self.iface)
        self.editSupp_dialog.initGui()

    def editPlan(self):
        QgsMessageLog.logMessage('Editing Existing Plan...', 'sGIS', level=Qgis.Info)
        self.editPlan_dialog = sgis_editPlan(self.iface)
        self.editPlan_dialog.initGui()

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
import os
from qgis.PyQt.QtWidgets import QAction, QDialog, QMessageBox
from qgis.core import (
    QgsProject, QgsMessageLog, Qgis, QgsRelation,
    QgsEditorWidgetSetup, QgsEditFormConfig, QgsApplication
)
from qgis.PyQt.QtCore import QEventLoop

from .sgis_job_search import JobSearchDialog


class sgis_search(object):
    # Layer configuration: visible columns and QML files
    LAYER_CONFIGS = {
        'jobs': {
            'columns': (
                'job_number','rev_no', 'map_bk_lot', 'job_type','job_subtype','old_plan_no','job_desc','client_name','folder_name',
                'client_role','contact_type','contact_addr','client_name','locus_addr','town','planbook_page',
                'estimate','active','pins_set','date_recorded', 'recorded_by', 'completed', 'client_role', 'lat_lon', 'perimeter', 'area', 'county', 'state', 'lowtide', 'lowtide_hrs', 
                'zdistrict', 'hrs_fw_est', 'hrs_cad_est', 'hrs_rs_est', 'hrs_misc_est', 'hrs_fw_comp', 'hrs_cad_comp', 'hrs_rs_comp', 'hrs_misc_comp', 'date_requested', 'date_due', 'date_fw_sched'
            ),
            'qml': 'jobs_std.qml'
        },
        'supplementals': {
            'columns': (
                'supp_number','rev_no','job_type','map_bk_lot','old_plan_no','job_desc','client_name','folder_name',
                'client_role','contact_type','contact_addr','client_name','locus_addr','town','planbook_page',
                'estimate','active','pins_set','date_recorded','old_plan','job','folder_type','supp_type',
                'document_subtype','design_type','map_type','map_subtype','pls_no','author', 'completed'
            ),
            },
            'plans': {
            'columns': (
                'plan_no','map_bk_lot','name','address','town','county','job','date','surveyor',
                'plan_type','size_no'
            ),
            'qml': 'plans_std.qml'
        },
        'Maine NG911 Roads': {
            'columns': (
                'RDNAME','STREETNAME','PREDIR','SUFFIX','POSTDIR','TOWN','CITY','RCOUNTY','ROUTE_NUM','ONEWAY',
                'SPEED','RDCLASS'
            )
        },
        'parcels': {
            'columns': (
                'town', 'county', 'map_bk_lot','locus_address', 'owner1','rawdeeds', 'proplocnum', 'prop_loc'
            ),
            'qml': 'parcels.qml'
        },
        'parcels_aux': {
            'columns': (
                'town', 'county', 'map_bk_lot','locus_address', 'owner1','rawdeeds', 'proplocnum', 'prop_loc'
            )
        }
    }

    def __init__(self, iface):
        self.iface = iface

    def initGui(self):
        self.run()

    def run(self):
        QgsMessageLog.logMessage('Search initiated...', 'sGIS', level=Qgis.Info)
        vLayer = self.iface.activeLayer()
        if not vLayer:
            QgsMessageLog.logMessage('No active layer.', 'sGIS', level=Qgis.Warning)
            return

        layer_name = vLayer.name()
        if layer_name == 'jobs':
            try:
                self.job_search = JobSearchDialog(self.iface, vLayer)
                self.job_search.show()
            except RuntimeError as error:
                QgsMessageLog.logMessage('Job search could not be opened: {}'.format(error), 'sGIS', level=Qgis.Warning)
                QMessageBox.critical(self.iface.mainWindow(), 'Search Jobs', str(error))
            return
        config = self.LAYER_CONFIGS.get(layer_name)
        if config and 'columns' in config and layer_name != 'supplementals':
            self.hide_unlisted_columns(vLayer, config['columns'])

        # Special handling for jobs layer: kill relation first
        if layer_name == 'jobs':
            jobs_layer = self.get_layer_by_name('jobs')
            contacts_layer = self.get_layer_by_name('contacts')
            if jobs_layer and contacts_layer:
                self.killRelation(jobs_layer.id(), contacts_layer.id())

        original_form_config = vLayer.editFormConfig()
        try:
            QgsMessageLog.logMessage('Preparing search form...', 'sGIS', level=Qgis.Info)
            self.clear_form_config(vLayer)

            QgsMessageLog.logMessage('Launching search form...', 'sGIS', level=Qgis.Info)
            self.open_search()
            QgsMessageLog.logMessage('Search closed...', 'sGIS', level=Qgis.Info)

            from ..resource_paths import QML_ROOT

            base_dir = QML_ROOT
            if config:
                if 'qml' in config:
                    qmlPath = os.path.join(base_dir, config['qml'])
                    vLayer.loadNamedStyle(qmlPath)
        finally:
            vLayer.setEditFormConfig(original_form_config)
            if layer_name == 'jobs':
                jobs_layer = self.get_layer_by_name('jobs')
                contacts_layer = self.get_layer_by_name('contacts')
                if jobs_layer and contacts_layer:
                    self.setRelation(jobs_layer.id(), contacts_layer.id())
            self.iface.setActiveLayer(vLayer)

    def hide_unlisted_columns(self, vLayer, visible_columns):
        """Hide all columns in vLayer except those in visible_columns."""
        editor_widget_setup = QgsEditorWidgetSetup('Hidden', {})
        for field in vLayer.fields():
            if field.name() not in visible_columns:
                fieldIndex = vLayer.fields().indexFromName(field.name())
                vLayer.setEditorWidgetSetup(fieldIndex, editor_widget_setup)

    def clear_form_config(self, vLayer):
        """Disable form initialization while the search form is open."""
        formConfig = vLayer.editFormConfig()
        formConfig.setSuppress(QgsEditFormConfig.SuppressOff)
        formConfig.setInitFunction('')
        vLayer.setEditFormConfig(formConfig)

    def get_layer_by_name(self, name):
        """Return the first layer with the given name, or None if not found."""
        layers = QgsProject.instance().mapLayersByName(name)
        if not layers:
            QgsMessageLog.logMessage(f'Layer "{name}" not found.', 'sGIS', level=Qgis.Warning)
            return None
        return layers[0]

    def open_search(self):
        eMenu = self.iface.mainWindow()
        try:
            for a in eMenu.findChildren(QAction, 'mActionSelectByForm'):
                a.trigger()
        except Exception as e:
            QgsMessageLog.logMessage(f'Error triggering select by form: {e}', 'sGIS', level=Qgis.Warning)

        app = QgsApplication.instance()
        top_level_widgets = app.topLevelWidgets()
        for widget in top_level_widgets:
            if isinstance(widget, QDialog) and "Select Features" in widget.windowTitle():
                loop = QEventLoop()
                widget.destroyed.connect(loop.quit)
                loop.exec()
                break

    def setRelation(self, pLayer, cLayer):
        rel = QgsRelation()
        rel.setReferencingLayer(cLayer)
        rel.setReferencedLayer(pLayer)
        rel.addFieldPair('jobs_id', 'job_id')
        rel.setId('fk_jobs_contacts')
        rel.setName('Job Contacts')
        QgsProject.instance().relationManager().addRelation(rel)

    def killRelation(self, pLayer, cLayer):
        rel = QgsRelation()
        rel.setReferencingLayer(cLayer)
        rel.setReferencedLayer(pLayer)
        rel.addFieldPair('jobs_id', 'job_id')
        rel.setId('fk_jobs_contacts')
        rel.setName('Job Contacts')
        QgsProject.instance().relationManager().removeRelation(rel)
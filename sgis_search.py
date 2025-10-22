import os
from PyQt5.QtWidgets import QAction, QDialog
from qgis.core import (
    QgsProject, QgsMessageLog, Qgis, QgsRelation,
    QgsEditorWidgetSetup, QgsEditFormConfig, QgsApplication
)
from PyQt5.QtCore import QEventLoop

class sgis_search(object):
    # Layer configuration: visible columns, UI, Python, and QML files
    LAYER_CONFIGS = {
        'jobs': {
            'columns': (
                'job_no','rev_no', 'map_bk_lot', 'job_type','jobSubtype','old_plan_no','job_desc','client_name','folder_name',
                'client_role','contact_type','contact_addr','client_name','locus_addr','town','planbook_page',
                'estimate','active','pins_set','date_recorded', 'recorded_by', 'completed', 'client_role', 'lat_lon', 'sPerimeter', 'area', 'county', 'state', 'lowtide', 'lowtide_hrs', 
                'zdistrict', 'hrs_fw_est', 'hrs_cad_est', 'hrs_rs_est', 'hrs_misc_est', 'hrs_fw_comp', 'hrs_cad_comp', 'hrs_rs_comp', 'hrs_misc_comp', 'date_requested', 'date_due', 'date_fw_sched'
            ),
            'ui': 'jobs.ui',
            'py': 'jobs_init.py',
            'qml': 'jobs_std.qml',
            'subset': '"supp_type"=\'X\''
        },
        'supplementals': {
            'columns': (
                'job_no','rev_no','job_type','map_bk_lot','old_plan_no','job_desc','client_name','folder_name',
                'client_role','contact_type','contact_addr','client_name','locus_addr','town','planbook_page',
                'estimate','active','pins_set','date_recorded','old_plan','job','folder_type','supp_type',
                'document_subtype','design_type','map_type','map_subtype','pls_no','author', 'completed'
            ),
            'ui': 'supplementals.ui',
            'py': 'supplementals_init.py',
            'qml': 'supps_std.qml',
            'subset': '"supp_type"<>\'X\''
        },
        'plans': {
            'columns': (
                'plan_no','map_bk_lot','name','address','town','county','job','date','surveyor',
                'plan_type','size_no'
            ),
            'ui': 'plans.ui',
            'py': 'plans_init.py',
            'qml': 'plans_std.qml'
        },
        'ng911rdss': {
            'columns': (
                'RDNAME','STREETNAME','PREDIR','SUFFIX','POSTDIR','TOWN','CITY','RCOUNTY','ROUTE_NUM','ONEWAY',
                'SPEED','RDCLASS'
            )
        },
        'Parcels': {
            'columns': (
                'town', 'county', 'map_bk_lot','locus_address', 'owner1','rawdeeds', 'proplocnum', 'prop_loc'
            ),
            'qml': 'parcels.qml'
        },
        'parcels_aux': {
            'columns': (
                'town', 'county', 'map_bk_lot','locus_address', 'owner1','rawdeeds', 'proplocnum', 'prop_loc'
            )
        },
        'contacts': {
            'ui': 'contacts.ui',
            'py': 'contacts_init.py'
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
        config = self.LAYER_CONFIGS.get(layer_name)
        if config and 'columns' in config:
            self.hide_unlisted_columns(vLayer, config['columns'])

        # Special handling for jobs layer: kill relation first
        if layer_name == 'jobs':
            jobs_layer = self.get_layer_by_name('jobs')
            contacts_layer = self.get_layer_by_name('contacts')
            if jobs_layer and contacts_layer:
                self.killRelation(jobs_layer.id(), contacts_layer.id())

        QgsMessageLog.logMessage('Clear form config...', 'sGIS', level=Qgis.Info)
        self.clear_form_config(vLayer)

        QgsMessageLog.logMessage('Launching search form...', 'sGIS', level=Qgis.Info)
        self.open_search()
        QgsMessageLog.logMessage('Search closed...', 'sGIS', level=Qgis.Info)
        
        base_dir = os.path.dirname(os.path.realpath(__file__))

        # Only set up forms and styles for the original active layer
        if config:
            # Set UI and Python init if available
            if 'ui' in config and 'py' in config:
                fPath = os.path.join(base_dir, 'UI', config['ui'])
                pyPath = os.path.join(base_dir, 'UI', config['py'])
                form_config = vLayer.editFormConfig()
                form_config.setUiForm(fPath)
                form_config.setInitCodeSource(QgsEditFormConfig.CodeSourceFile)
                form_config.setInitFilePath(pyPath)
                vLayer.setEditFormConfig(form_config)
            # Set QML style if available
            if 'qml' in config:
                qmlPath = os.path.join(base_dir, 'QML', config['qml'])
                vLayer.loadNamedStyle(qmlPath)
            # Set subset string if available
            if 'subset' in config:
                vLayer.setSubsetString(config['subset'])

        # Set up relation for jobs/contacts if the active layer is jobs
        if layer_name == 'jobs':
            jobs_layer = self.get_layer_by_name('jobs')
            contacts_layer = self.get_layer_by_name('contacts')
            if jobs_layer and contacts_layer:
                self.setRelation(jobs_layer.id(), contacts_layer.id())

        # Restore original active layer (optional, since we never change it now)
        self.iface.setActiveLayer(vLayer)

    def hide_unlisted_columns(self, vLayer, visible_columns):
        """Hide all columns in vLayer except those in visible_columns."""
        editor_widget_setup = QgsEditorWidgetSetup('Hidden', {})
        for field in vLayer.fields():
            if field.name() not in visible_columns:
                fieldIndex = vLayer.fields().indexFromName(field.name())
                vLayer.setEditorWidgetSetup(fieldIndex, editor_widget_setup)

    def clear_form_config(self, vLayer):
        """Reset form config suppression for the given layer."""
        formConfig = vLayer.editFormConfig()
        formConfig.setSuppress(QgsEditFormConfig.SuppressOff)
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
                loop.exec_()
                break

    def setRelation(self, pLayer, cLayer):
        rel = QgsRelation()
        rel.setReferencingLayer(cLayer)
        rel.setReferencedLayer(pLayer)
        rel.addFieldPair('jobs_id', 'sid')
        rel.setId('fk_jobs_contacts')
        rel.setName('Job Contacts')
        QgsProject.instance().relationManager().addRelation(rel)

    def killRelation(self, pLayer, cLayer):
        rel = QgsRelation()
        rel.setReferencingLayer(cLayer)
        rel.setReferencedLayer(pLayer)
        rel.addFieldPair('jobs_id', 'sid')
        rel.setId('fk_jobs_contacts')
        rel.setName('Job Contacts')
        QgsProject.instance().relationManager().removeRelation(rel)
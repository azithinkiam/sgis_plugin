from qgis.core import (
    QgsProject, QgsFeatureRequest, QgsExpression, QgsProcessingFeedback, QgsProcessingContext, QgsMessageLog, Qgis
)
from qgis import processing
from .sgis_abutters import sgis_abutters


def _fixed_layer(layer, feedback, cache):
    key = layer.id()
    if key not in cache:
        result = processing.run('native:fixgeometries', {
            'INPUT': layer,
            'OUTPUT': 'memory:fixed'
        }, feedback=feedback)
        cache[key] = result['OUTPUT']
    return cache[key]


class sgis_abutterRelatedWorkFinder(object):
    def __init__(self, iface, geometry_cache=None):
        self.iface = iface
        self.fb = QgsProcessingFeedback()
        self.context = QgsProcessingContext()
        self.geometry_cache = {} if geometry_cache is None else geometry_cache

    def get_selected_job_feature(self):
        jobs_layer = QgsProject.instance().mapLayersByName('jobs')[0]
        self.iface.setActiveLayer(jobs_layer)
        selected = jobs_layer.selectedFeatures()
        if not selected:
            return None
        return selected[0]

    def get_abutters_for_job(self, job_number):
        abutters_layer = QgsProject.instance().mapLayersByName('abutters')[0]
        expr = QgsExpression(f'"referrerj" = \'{job_number}\'')
        request = QgsFeatureRequest(expr)
        abutters = [f for f in abutters_layer.getFeatures(request)]
        return abutters

    def fix_layer_geometries(self, layer):
        return _fixed_layer(layer, self.fb, self.geometry_cache)

    def intersect_abutter_with_layers(self, abutter_feat, layers_to_check):
        plan_nos = set()
        # Create a memory layer with just the abutter feature
        abutters_layer = QgsProject.instance().mapLayersByName('abutters')[0]
        abutter_mem = abutters_layer.materialize(QgsFeatureRequest(abutter_feat.id()))
        abutter_mem_fixed = self.fix_layer_geometries(abutter_mem)

        for lname, layer in layers_to_check.items():
            layer_fixed = self.fix_layer_geometries(layer)
            result = processing.run("native:intersection", {
                'INPUT': layer_fixed,
                'OVERLAY': abutter_mem_fixed,
                'OUTPUT': 'memory:related'
            }, feedback=self.fb)
            out_layer = result['OUTPUT']
            for f in out_layer.getFeatures():
                if 'plan_no' in out_layer.fields().names():
                    plan_no = f['plan_no']
                    if plan_no and str(plan_no) != 'NULL':
                        plan_nos.add(str(plan_no))
        return plan_nos

    def log_abutter_related_work(self):
        from qgis.core import QgsMessageLog, Qgis
        job_feat = self.get_selected_job_feature()
        if not job_feat:
            QgsMessageLog.logMessage('No job feature selected.', 'sGIS', level=Qgis.Warning)
            return

        # --- Log related work for the selected job feature ---
        jobs_layer = QgsProject.instance().mapLayersByName('jobs')[0]
        job_mem = jobs_layer.materialize(QgsFeatureRequest(job_feat.id()))
        job_mem_fixed = self.fix_layer_geometries(job_mem)

        layers_to_check = {
            'jobs': QgsProject.instance().mapLayersByName('jobs')[0],
            'supplementals': QgsProject.instance().mapLayersByName('supplementals')[0]
        }

        job_plan_nos = set()
        for lname, layer in layers_to_check.items():
            layer_fixed = self.fix_layer_geometries(layer)
            result = processing.run("native:intersection", {
                'INPUT': layer_fixed,
                'OVERLAY': job_mem_fixed,
                'OUTPUT': 'memory:related'
            }, feedback=self.fb)
            out_layer = result['OUTPUT']
            for f in out_layer.getFeatures():
                if 'plan_no' in out_layer.fields().names():
                    plan_no = f['plan_no']
                    if plan_no and str(plan_no) != 'NULL':
                        job_plan_nos.add(str(plan_no))
        job_number = job_feat['job_number']
        if job_plan_nos:
            plan_list = ', '.join(sorted(job_plan_nos))
            QgsMessageLog.logMessage(
                f"Job {job_number}: Related work: {plan_list}",
                'sGIS', level=Qgis.Info
            )
        else:
            QgsMessageLog.logMessage(
                f"Job {job_number}: No related work found.",
                'sGIS', level=Qgis.Info
            )

        # --- Continue with abutter related work as before ---
        abutters = self.get_abutters_for_job(job_number)
        if not abutters:
            QgsMessageLog.logMessage(f'No abutters found for job {job_number}.  We will create them now...', 'sGIS', level=Qgis.Info)
            getAbutters = sgis_abutters(self.iface)
            getAbutters.set_abutters()

        for abutter in abutters:
            plan_nos = self.intersect_abutter_with_layers(abutter, layers_to_check)
            mbl = abutter['map_bk_lot']
            if plan_nos:
                plan_list = ', '.join(sorted(plan_nos))
                QgsMessageLog.logMessage(
                    f"Abutter {mbl}: Related work: {plan_list}",
                    'sGIS', level=Qgis.Info
                )
            else:
                QgsMessageLog.logMessage(
                    f"Abutter {mbl}: No related work found.",
                    'sGIS', level=Qgis.Info
                )

    def get_abutter_related_work(self):
        """
        Returns a dictionary: {map_bk_lot: [plan_no, ...]} for the selected job and its abutters.
        Ignores abutters with map_bk_lot == 'NULL' or empty.
        """
        job_feat = self.get_selected_job_feature()
        if not job_feat:
            return {}

        jobs_layer = QgsProject.instance().mapLayersByName('jobs')[0]
        job_mem = jobs_layer.materialize(QgsFeatureRequest(job_feat.id()))
        job_mem_fixed = self.fix_layer_geometries(job_mem)

        layers_to_check = {
            'jobs': QgsProject.instance().mapLayersByName('jobs')[0],
            'supplementals': QgsProject.instance().mapLayersByName('supplementals')[0]
        }

        # Store results in a dict
        related_work_table = {}

        # --- Job feature ---
        job_plan_nos = set()
        for lname, layer in layers_to_check.items():
            layer_fixed = self.fix_layer_geometries(layer)
            result = processing.run("native:intersection", {
                'INPUT': layer_fixed,
                'OVERLAY': job_mem_fixed,
                'OUTPUT': 'memory:related'
            }, feedback=self.fb)
            out_layer = result['OUTPUT']
            for f in out_layer.getFeatures():
                if 'plan_no' in out_layer.fields().names():
                    plan_no = f['plan_no']
                    if plan_no and str(plan_no) != 'NULL':
                        job_plan_nos.add(str(plan_no))
        job_number = job_feat['job_number']
        job_mbl = job_feat['map_bk_lot']
        related_work_table[job_mbl] = sorted(job_plan_nos)

        # --- Abutters ---
        abutters = self.get_abutters_for_job(job_number)
        if not abutters:
            getAbutters = sgis_abutters(self.iface)
            getAbutters.set_abutters()
            abutters = self.get_abutters_for_job(job_number)

        for abutter in abutters:
            mbl = abutter['map_bk_lot']
            if not mbl or str(mbl).upper() == 'NULL':
                continue  # Ignore abutters with NULL or empty map_bk_lot
            plan_nos = self.intersect_abutter_with_layers(abutter, layers_to_check)
            related_work_table[mbl] = sorted(plan_nos)
        
        self.iface.setActiveLayer(jobs_layer)

        return related_work_table


class sgis_jobRelatedWorkFinder(object):
    def __init__(self, iface, geometry_cache=None):
        self.iface = iface
        self.fb = QgsProcessingFeedback()
        self.context = QgsProcessingContext()
        self.geometry_cache = {} if geometry_cache is None else geometry_cache

    def get_selected_job_feature(self):
        jobs_layer = QgsProject.instance().mapLayersByName('jobs')[0]
        self.iface.setActiveLayer(jobs_layer)
        selected = jobs_layer.selectedFeatures()
        if not selected:
            return None
        return selected[0]

    def fix_layer_geometries(self, layer):
        return _fixed_layer(layer, self.fb, self.geometry_cache)

    def get_job_related_work(self):
        """
        Returns a list of plan_no for the selected job feature only.
        """
        job_feat = self.get_selected_job_feature()
        if not job_feat:
            return []

        jobs_layer = QgsProject.instance().mapLayersByName('jobs')[0]
        job_mem = jobs_layer.materialize(QgsFeatureRequest(job_feat.id()))
        job_mem_fixed = self.fix_layer_geometries(job_mem)

        layers_to_check = {
            'jobs': QgsProject.instance().mapLayersByName('jobs')[0],
            'supplementals': QgsProject.instance().mapLayersByName('supplementals')[0]
        }

        job_plan_nos = set()
        for lname, layer in layers_to_check.items():
            layer_fixed = self.fix_layer_geometries(layer)
            result = processing.run("native:intersection", {
                'INPUT': layer_fixed,
                'OVERLAY': job_mem_fixed,
                'OUTPUT': 'memory:related'
            }, feedback=self.fb)
            out_layer = result['OUTPUT']
            for f in out_layer.getFeatures():
                if 'plan_no' in out_layer.fields().names():
                    plan_no = f['plan_no']
                    if plan_no and str(plan_no) != 'NULL':
                        job_plan_nos.add(str(plan_no))

        return sorted(job_plan_nos)
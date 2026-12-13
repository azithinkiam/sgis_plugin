"""Resolve database access from project layers without separate credentials."""

from qgis.core import QgsDataSourceUri, QgsProject, QgsVectorLayer


def project_database_layer(active_layer=None):
    def postgres(layer):
        return isinstance(layer, QgsVectorLayer) and layer.isValid() and layer.providerType() == 'postgres'

    if postgres(active_layer):
        return active_layer
    jobs = [layer for layer in QgsProject.instance().mapLayersByName('jobs') if postgres(layer)]
    if len(jobs) == 1:
        return jobs[0]
    layers = [layer for layer in QgsProject.instance().mapLayers().values() if postgres(layer)]
    if len(layers) == 1:
        return layers[0]
    raise RuntimeError('No unambiguous PostgreSQL layer connection is available. '
                       'Load the jobs layer or activate a valid PostgreSQL layer.')


def database_log_description(layer):
    uri = QgsDataSourceUri(layer.dataProvider().dataSourceUri())
    database = uri.database() or '(database resolved by service)'
    if uri.service():
        location = 'service {}'.format(uri.service())
    else:
        location = '{}:{}'.format(uri.host() or '(local/default host)', uri.port() or '5432')
    return 'QGIS database: {} @ {} | layer: {}'.format(database, location, layer.name())

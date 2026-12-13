"""Persist source parcel and shared-line links for saved supplementals."""

from qgis.core import QgsDataSourceUri, QgsProviderRegistry, QgsVariantUtils

from .sgis_abutters import require_clean_postgres_edits


_LINK_COLUMNS = {'parcels': ('supplemental_parcels', 'parcel_id'),
                 'lines': ('supplemental_lines', 'line_id')}


def validate_supplemental_source(layer, source, kind):
    if kind not in _LINK_COLUMNS:
        raise ValueError('Unsupported supplemental link type: {}'.format(kind))
    if layer.providerType() != 'postgres' or source.providerType() != 'postgres':
        raise RuntimeError('Supplementals and source features must use the same PostgreSQL database.')
    target_uri = QgsDataSourceUri(layer.dataProvider().dataSourceUri())
    source_uri = QgsDataSourceUri(source.dataProvider().dataSourceUri())
    database = lambda uri: (uri.host(), uri.port(), uri.database(), uri.service())
    expected_table = 'parcels' if kind == 'parcels' else 'line_features'
    if (database(target_uri) != database(source_uri) or source_uri.schema() != 'public'
            or source_uri.table() != expected_table):
        raise RuntimeError('Source features must come from public.{} in the supplementals database.'.format(expected_table))


def supplemental_link_connection(layer, kind):
    if kind not in _LINK_COLUMNS:
        raise ValueError('Unsupported supplemental link type: {}'.format(kind))
    if layer.providerType() != 'postgres':
        raise RuntimeError('The supplementals layer must use PostgreSQL to record source links.')
    require_clean_postgres_edits()
    provider = QgsProviderRegistry.instance().providerMetadata('postgres')
    if provider is None:
        raise RuntimeError('The PostgreSQL provider is unavailable.')
    uri = QgsDataSourceUri(layer.dataProvider().dataSourceUri())
    connection = provider.createConnection(uri.connectionInfo(False), {})
    if connection is None:
        raise RuntimeError('Could not connect to the supplementals database.')
    table, column = _LINK_COLUMNS[kind]
    connection.executeSql('SELECT supplemental_id, {} FROM public.{} LIMIT 0'.format(column, table))
    return connection


def save_supplemental_links(layer, supplemental, kind, source_ids, replace=False):
    if supplemental.fields().lookupField('sid') < 0 or QgsVariantUtils.isNull(supplemental['sid']):
        raise RuntimeError('The saved supplemental has no sid; source links were not recorded.')
    ids = {int(value) for value in source_ids}
    if not ids:
        raise RuntimeError('At least one source ID is required for supplemental links.')
    connection = supplemental_link_connection(layer, kind)
    table, column = _LINK_COLUMNS[kind]
    sid = int(supplemental['sid'])
    values = ', '.join('({}, {})'.format(sid, source_id) for source_id in sorted(ids))
    if replace:
        keep = ', '.join(str(source_id) for source_id in sorted(ids))
        sql = ('WITH removed AS (DELETE FROM public.{table} WHERE supplemental_id = {sid} '
               'AND {column} NOT IN ({keep})) '
               'INSERT INTO public.{table} (supplemental_id, {column}) VALUES {values} '
               'ON CONFLICT (supplemental_id, {column}) DO NOTHING').format(
                   table=table, sid=sid, column=column, keep=keep, values=values)
    else:
        sql = 'INSERT INTO public.{} (supplemental_id, {}) VALUES {}'.format(table, column, values)
    connection.executeSql(sql)
    rows = connection.executeSql('SELECT {} FROM public.{} WHERE supplemental_id = {}'.format(column, table, sid))
    actual = {int(row[0]) for row in rows}
    if actual != ids or len(rows) != len(ids):
        raise RuntimeError('Supplemental {} source links could not be verified: expected {}, found {} in public.{}. '
                           'Review the links before retrying.'.format(sid, sorted(ids), sorted(actual), table))

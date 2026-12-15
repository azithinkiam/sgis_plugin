"""Migrate saved project form paths to the current package layout."""

import os

from qgis.core import Qgis, QgsMessageLog, QgsProject

from ..resource_paths import FORMS_ROOT, INITIALIZERS_ROOT


def migrate_form_paths(iface):
    from .form_initializers.sgis_contact_form import configure_contact_form
    from .form_initializers.sgis_job_form import configure_job_form
    from .form_initializers.sgis_parcel_form import configure_parcel_form
    from .form_initializers.sgis_supplemental_form import configure_supplemental_form

    project = QgsProject.instance()
    resolver = project.pathResolver()

    def resolved(path):
        return os.path.normcase(os.path.abspath(resolver.readPath(path))) if path else ''

    def warning(message):
        QgsMessageLog.logMessage(message, 'sGIS', level=Qgis.Warning)
        iface.messageBar().pushWarning('Form Migration', message)

    specs = (
        ('jobs', configure_job_form, 'jobs_custom.ui', 'sgis_job_form.py'),
        ('contacts', configure_contact_form, 'contacts_custom.ui', None),
        ('supplementals', configure_supplemental_form, 'supplemental_custom.ui', 'sgis_supplemental_form.py'),
        ('parcels', configure_parcel_form, 'parcels_custom.ui', 'sgis_parcel_form.py'),
    )
    for layer_name, configure, ui_name, initializer in specs:
        layers = project.mapLayersByName(layer_name)
        if len(layers) != 1:
            continue
        layer = layers[0]
        config = layer.editFormConfig()
        current_ui = resolved(config.uiForm())
        current_init = resolved(config.initFilePath())
        if layer_name == 'parcels' and not (
                os.path.basename(current_ui).lower() == ui_name.lower()
                or os.path.basename(current_init).lower() == initializer.lower()):
            continue
        expected_ui = os.path.normcase(os.path.join(FORMS_ROOT, ui_name))
        expected_init = os.path.normcase(os.path.join(INITIALIZERS_ROOT, initializer)) if initializer else ''
        if current_ui == expected_ui and (not initializer or current_init == expected_init):
            continue
        if layer.isEditable():
            warning('{} form migration deferred: save or discard edits, then reload the project.'.format(layer_name))
            continue
        try:
            configure(layer)
        except (RuntimeError, ValueError, OSError) as error:
            warning('{} form migration failed: {}'.format(layer_name, error))
            continue
        QgsMessageLog.logMessage('{} form paths migrated to gui/forms.'.format(layer_name),
                                 'sGIS', level=Qgis.Info)

    for layer in project.mapLayersByName('plans'):
        config = layer.editFormConfig()
        old_path = resolver.readPath(config.uiForm()).replace('\\', '/').lower()
        if not old_path.endswith('/ui/plans.ui'):
            continue
        if layer.isEditable():
            warning('plans form migration deferred: save or discard edits, then reload the project.')
            continue
        ui_path = os.path.join(FORMS_ROOT, 'plans.ui')
        if not os.path.isfile(ui_path):
            warning('plans form migration failed: form not found: {}'.format(ui_path))
            continue
        config.setUiForm(ui_path)
        layer.setEditFormConfig(config)
        QgsMessageLog.logMessage('plans form path migrated to gui/forms.', 'sGIS', level=Qgis.Info)

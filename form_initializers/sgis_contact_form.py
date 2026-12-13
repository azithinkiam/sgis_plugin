import os

from qgis.core import Qgis, QgsEditorWidgetSetup


CONTACT_DETAIL_FIELDS = (
    ('contact_addr', 'Mailing Address'),
    ('phone_mobile', 'Mobile Phone'),
    ('phone_work', 'Work Phone'),
    ('extension', 'Work Extension'),
    ('phone_home', 'Home Phone'),
    ('email_secondary', 'Secondary Email'),
)
CONTACT_FIELDS = ('contact_id', 'contact_name', 'contact_role', 'email', 'phone') + tuple(
    name for name, _ in CONTACT_DETAIL_FIELDS)


def configure_contact_form(layer):
    if layer.isEditable():
        raise RuntimeError('Save or discard contacts layer edits before configuring the contact form.')
    missing = [name for name in CONTACT_FIELDS if layer.fields().lookupField(name) < 0]
    if missing:
        raise RuntimeError('The contacts layer is missing fields: {}. Review the YellowSheet migration and reload the layer fields.'.format(', '.join(missing)))
    ui_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'forms', 'contacts_custom.ui')
    if not os.path.isfile(ui_path):
        raise RuntimeError('Contact form not found: {}'.format(ui_path))
    config = layer.editFormConfig()
    config.setUiForm(ui_path)
    config.setLayout(Qgis.AttributeFormLayout.UiFile)
    config.setInitCodeSource(Qgis.AttributeFormPythonInitCodeSource.NoSource)
    config.setInitFunction('')
    config.setReadOnly(layer.fields().lookupField('contact_id'), True)
    for name in CONTACT_FIELDS:
        layer.setEditorWidgetSetup(layer.fields().lookupField(name), QgsEditorWidgetSetup(
            'TextEdit', {'IsMultiline': name == 'contact_addr'}))
    layer.setEditFormConfig(config)

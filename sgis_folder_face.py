"""Resolve the current job and contact data used by the folder-face label."""

from qgis.core import QgsExpression, QgsFeatureRequest, QgsProject, QgsVariantUtils, QgsVectorLayer


class FolderFaceNeedsEditing(RuntimeError):
    """The selected job needs its folder-label details corrected."""


def _layer(name, fields):
    layers = QgsProject.instance().mapLayersByName(name)
    if len(layers) != 1 or not isinstance(layers[0], QgsVectorLayer) or not layers[0].isValid():
        raise RuntimeError('Exactly one valid {} layer is required.'.format(name))
    layer = layers[0]
    if layer.subsetString():
        raise RuntimeError('Clear the {} layer filter before using folder labels.'.format(name))
    missing = [field for field in fields if layer.fields().lookupField(field) < 0]
    if missing:
        raise RuntimeError('The {} layer is missing fields: {}.'.format(name, ', '.join(missing)))
    return layer


def folder_face_contacts(job):
    fields = ('job_id', 'job_number', 'folder_contact_id', 'folder_type', 'job_type',
              'job_subtype', 'date_due', 'locus_addr', 'town', 'map_bk_lot')
    missing_fields = [name for name in fields if job.fields().lookupField(name) < 0]
    if missing_fields:
        raise RuntimeError('The jobs layer is missing fields: {}. Review the folder-label migration and reload the layer fields.'.format(', '.join(missing_fields)))
    missing = [name for name in fields if QgsVariantUtils.isNull(job[name]) or not str(job[name]).strip()]
    if missing:
        labels = ['Folder Name (select a linked job contact)' if name == 'folder_contact_id' else name
                  for name in missing]
        raise FolderFaceNeedsEditing('Complete the folder label fields before saving or generating a label: {}.'.format(', '.join(labels)))
    if str(job['date_due']) == '1900-01-01':
        raise FolderFaceNeedsEditing('Enter a valid due date for the folder label.')
    contacts = _layer('contacts', ('contact_id', 'contact_name'))
    links = _layer('job_contacts', ('job_id', 'contact_id', 'is_client'))
    contacts_by_id = {contact['contact_id']: contact for contact in contacts.getFeatures()}
    try:
        folder_contact_id = contacts.fields().field('contact_id').convertCompatible(job['folder_contact_id'])
    except ValueError as error:
        raise FolderFaceNeedsEditing('The Folder Name contact ID is invalid. Select a linked contact again.') from error
    selected = contacts_by_id.get(folder_contact_id)
    if selected is None or QgsVariantUtils.isNull(selected['contact_name']) or not str(selected['contact_name']).strip():
        raise FolderFaceNeedsEditing('Select an existing contact with a name for the folder label.')
    expression = '"job_id" = {}'.format(QgsExpression.quotedValue(job['job_id']))
    job_links = list(links.getFeatures(QgsFeatureRequest().setFilterExpression(expression)))
    if not any(link['contact_id'] == folder_contact_id for link in job_links):
        raise FolderFaceNeedsEditing('Select a linked job contact as the Folder Name. Use Link Existing to add a contact first.')
    primary = [link for link in job_links
               if not QgsVariantUtils.isNull(link['is_client']) and bool(link['is_client'])]
    if len(primary) != 1:
        raise FolderFaceNeedsEditing('Link a contact and select Set Primary before saving the job.')
    primary_contact = contacts_by_id.get(primary[0]['contact_id'])
    if (primary_contact is None or QgsVariantUtils.isNull(primary_contact['contact_name'])
            or not str(primary_contact['contact_name']).strip()):
        raise FolderFaceNeedsEditing('The primary contact is missing or has no name. Correct the job contact before saving.')
    return selected, primary_contact, primary[0]


def folder_face_details(job):
    folder_contact, primary_contact, _ = folder_face_contacts(job)
    return str(folder_contact['contact_name']).strip(), str(primary_contact['contact_name']).strip()

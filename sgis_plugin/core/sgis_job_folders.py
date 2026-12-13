"""Create the standard folders beneath a selected jobs root."""

import os
import shutil


def create_job_folders(root, job_number):
    if not os.path.isdir(root):
        raise ValueError('The selected jobs root is unavailable: {}'.format(root))
    if (not isinstance(job_number, str) or len(job_number) < 2
            or job_number in ('.', '..') or '/' in job_number or '\\' in job_number
            or ':' in job_number):
        raise ValueError('Invalid job number for folder creation: {!r}'.format(job_number))

    path = os.path.join(root, '20' + job_number[:2], job_number)
    for subfolder in ('Job_Info', 'dwg', 'From_Others', 'GIS', 'prints',
                      'survey', os.path.join('survey', '360Pano'), 'research'):
        os.makedirs(os.path.join(path, subfolder), exist_ok=True)

    from ..resource_paths import TOOLS360_ROOT

    source = os.path.join(TOOLS360_ROOT, 'coords.cmd')
    destination = os.path.join(path, 'survey', '360Pano', 'coords.cmd')
    if not os.path.exists(destination):
        shutil.copyfile(source, destination)
    return path

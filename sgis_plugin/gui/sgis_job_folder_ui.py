"""QGIS selection and creation of job output folders."""

import os

from qgis.PyQt.QtCore import QSettings
from qgis.PyQt.QtWidgets import QFileDialog, QMessageBox
from qgis.core import Qgis, QgsMessageLog

from ..core.sgis_job_folders import create_job_folders


JOBS_ROOT_SETTING = 'sGIS/jobsRoot'


def select_jobs_root(iface):
    settings = QSettings()
    current = settings.value(JOBS_ROOT_SETTING, '', type=str)
    initial = current if os.path.isdir(current) else ''
    root = QFileDialog.getExistingDirectory(iface.mainWindow(), 'Select jobs root folder', initial)
    if not root:
        QgsMessageLog.logMessage('Jobs root selection cancelled.', 'sGIS', level=Qgis.Info)
        return None
    if not os.path.isdir(root):
        message = 'The selected folder is unavailable: {}'.format(root)
        QgsMessageLog.logMessage(message, 'sGIS', level=Qgis.Critical)
        QMessageBox.critical(iface.mainWindow(), 'Jobs Root', message)
        return None
    settings.setValue(JOBS_ROOT_SETTING, os.path.normpath(root))
    settings.sync()
    if settings.status() != QSettings.Status.NoError:
        if current:
            settings.setValue(JOBS_ROOT_SETTING, current)
        else:
            settings.remove(JOBS_ROOT_SETTING)
        settings.sync()
        message = 'Could not save the selected jobs root in QGIS settings.'
        QgsMessageLog.logMessage(message, 'sGIS', level=Qgis.Critical)
        QMessageBox.critical(iface.mainWindow(), 'Jobs Root', message)
        return None
    QgsMessageLog.logMessage('Jobs root selected: {}'.format(root), 'sGIS', level=Qgis.Info)
    return os.path.normpath(root)


def get_jobs_root(iface):
    root = QSettings().value(JOBS_ROOT_SETTING, '', type=str)
    if root and os.path.isdir(root):
        return root
    if root:
        QMessageBox.warning(iface.mainWindow(), 'Jobs Root',
                            'The saved jobs root is unavailable. Select an available folder:\n{}'.format(root))
    return select_jobs_root(iface)


def jobFolders(jobNo, iface):
    root = get_jobs_root(iface)
    if not root:
        return None
    try:
        path = create_job_folders(root, jobNo)
    except (OSError, ValueError) as error:
        message = 'Could not create job folders: {}'.format(error)
        QgsMessageLog.logMessage(message, 'sGIS', level=Qgis.Critical)
        QMessageBox.critical(iface.mainWindow(), 'Job Folders', message)
        return None
    QgsMessageLog.logMessage('Job output folder: {}'.format(path), 'sGIS', level=Qgis.Info)
    return path

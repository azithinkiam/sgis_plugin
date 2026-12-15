"""Update the active profile's installed plugin from a local repository."""

from pathlib import Path

from qgis.PyQt.QtCore import QSettings
from qgis.PyQt.QtWidgets import QFileDialog, QMessageBox
from qgis.core import Qgis, QgsApplication, QgsMessageLog

from ..tools.sgis_repo_install import install, repository_source


REPOSITORY_SETTING = 'surveyorGIS/repositoryPath'


def report_update_error(iface, error):
    QgsMessageLog.logMessage(str(error), 'sGIS', level=Qgis.Warning)
    iface.messageBar().pushWarning(
        'Update Plugin from Repository',
        'Update failed. {} See the sGIS log for details.'.format(str(error).splitlines()[0]))


def update_from_repository(iface):
    parent = iface.mainWindow()
    settings = QSettings()
    initial = settings.value(REPOSITORY_SETTING, '', type=str)
    selected = QFileDialog.getExistingDirectory(parent, 'Select the sGIS repository or plugin folder', initial)
    if not selected:
        return
    repository = Path(selected)
    try:
        source = repository_source(repository)
    except (OSError, RuntimeError) as error:
        report_update_error(iface, error)
        return
    profile_path = QgsApplication.qgisSettingsDirPath()
    if not profile_path:
        report_update_error(iface, 'QGIS did not provide an active profile path.')
        return
    profile = Path(profile_path)
    destination = profile / 'python' / 'plugins' / 'sgis_plugin'
    result = QMessageBox.question(
        parent, 'Update Plugin from Repository',
        'Copy the current working tree from:\n{}\n\nTo the active profile:\n{}\n\n'
        'The existing plugin will be backed up and its config.json preserved. '
        'Reload the plugin immediately after the update; restart QGIS if the reload does not pick up all changes. '
        'Other local plugin files will remain only in the backup. Continue?'.format(source, destination),
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No)
    if result != QMessageBox.StandardButton.Yes:
        return
    try:
        installed, backup = install(source, profile)
    except (OSError, RuntimeError) as error:
        report_update_error(iface, error)
        return
    settings.setValue(REPOSITORY_SETTING, str(repository))
    settings.sync()
    message = 'Installed to {}.\nPrevious plugin backup: {}\n\nReload the plugin now. If changes do not take effect, restart QGIS.'.format(
        installed, backup if backup else 'None (new installation)')
    if settings.status() != QSettings.Status.NoError:
        message += '\nThe repository path could not be saved in QGIS settings.'
        QgsMessageLog.logMessage('Could not save repository path in QGIS settings.', 'sGIS', level=Qgis.Warning)
    QgsMessageLog.logMessage('Repository plugin update installed to {}.'.format(installed), 'sGIS', level=Qgis.Info)
    QMessageBox.information(parent, 'Update Plugin from Repository', message)

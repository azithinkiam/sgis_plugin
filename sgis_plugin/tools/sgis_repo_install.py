"""Safely stage and install a repository plugin into a QGIS profile."""

from pathlib import Path
import shutil
import tempfile
import uuid


REQUIRED_FILES = (
    '__init__.py', 'metadata.txt', 'config.example.json',
    'gui/form_initializers/__init__.py', 'gui/form_initializers/sgis_contact_form.py',
    'gui/form_initializers/sgis_job_form.py', 'gui/form_initializers/sgis_parcel_form.py',
    'gui/form_initializers/sgis_supplemental_form.py', 'gui/forms/jobs_custom.ui',
    'gui/forms/contacts_custom.ui', 'gui/forms/parcels_custom.ui', 'gui/forms/supplemental_custom.ui',
    'gui/forms/plans.ui',
)
EXCLUDED_DIR_NAMES = {'__pycache__', '.pytest_cache', 'legacy', 'tests', 'sql', '.git', '.github', '.vs'}
EXCLUDED_FILE_NAMES = {'Thumbs.db', 'config.json'}


def should_include(source, path):
    relative = path.relative_to(source)
    return (not any(part in EXCLUDED_DIR_NAMES for part in relative.parts[:-1])
            and path.name not in EXCLUDED_FILE_NAMES
            and path.suffix.lower() not in {'.pyc', '.pyo'})


def validate_source(source):
    source = Path(source).expanduser().resolve()
    missing = [name for name in REQUIRED_FILES if not (source / name).is_file()]
    if missing:
        raise RuntimeError('Repository plugin at {} is missing required files:\n{}'.format(
            source, '\n'.join(missing)))
    return source


def repository_source(selected):
    selected = Path(selected).expanduser().resolve()
    if (selected / 'metadata.txt').is_file() and (selected / '__init__.py').is_file():
        return validate_source(selected)
    return validate_source(selected / 'sgis_plugin')


def install(source, profile):
    source = validate_source(source)
    profile = Path(profile).expanduser().resolve()
    if not profile.is_dir():
        raise RuntimeError('QGIS profile directory does not exist: {}'.format(profile))
    plugins = profile / 'python' / 'plugins'
    destination = plugins / 'sgis_plugin'
    resolved_destination = destination.resolve()
    if source == resolved_destination or source in resolved_destination.parents or resolved_destination in source.parents:
        raise RuntimeError('The repository and destination plugin directories must not overlap.')
    if destination.is_symlink():
        raise RuntimeError('The destination plugin directory must not be a symbolic link.')
    if destination.exists() and (not destination.is_dir() or not (destination / 'metadata.txt').is_file()
                                 or not (destination / '__init__.py').is_file()):
        raise RuntimeError('The destination exists but is not a recognizable plugin directory: {}'.format(destination))
    plugins.mkdir(parents=True, exist_ok=True)
    backup = None
    with tempfile.TemporaryDirectory(prefix='.sgis-install-', dir=str(plugins)) as temporary:
        staged = Path(temporary) / 'sgis_plugin'
        staged.mkdir()
        for path in sorted(source.rglob('*')):
            if path.is_symlink():
                raise RuntimeError('Repository plugin contains a symbolic link: {}'.format(path))
            if path.is_file() and should_include(source, path):
                target = staged / path.relative_to(source)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, target)
        config = destination / 'config.json'
        if config.is_symlink():
            raise RuntimeError('The installed config.json must not be a symbolic link.')
        if config.exists():
            if not config.is_file():
                raise RuntimeError('The installed config.json is not a regular file.')
            shutil.copy2(config, staged / 'config.json')
        if destination.exists():
            backup_root = profile / 'sgis_plugin_backups'
            if backup_root.is_symlink():
                raise RuntimeError('The plugin backup directory must not be a symbolic link.')
            backup_root.mkdir(exist_ok=True)
            backup = backup_root / ('sgis_plugin-' + uuid.uuid4().hex)
            destination.rename(backup)
        try:
            staged.rename(destination)
        except OSError as error:
            if backup is not None:
                try:
                    backup.rename(destination)
                except OSError as restore_error:
                    raise RuntimeError('Installation failed: {}. Restore the previous plugin from {} manually: {}'.format(
                        error, backup, restore_error)) from error
                raise RuntimeError('Installation failed; the previous plugin was restored: {}'.format(error)) from error
            raise RuntimeError('Installation failed: {}'.format(error)) from error
    return destination, backup

#!/usr/bin/env python3
"""Install the current repository plugin into a QGIS profile while QGIS is closed."""

import argparse
import os
from pathlib import Path
import subprocess
import sys

from build_zip import PACKAGE_ROOT, package_version, repo_install


REQUIRED_FILES = repo_install.REQUIRED_FILES


def ensure_qgis_closed():
    if sys.platform != 'win32':
        raise RuntimeError('Automatic QGIS process detection is supported only on Windows.')
    result = subprocess.run(
        ['powershell.exe', '-NoProfile', '-NonInteractive', '-Command',
         "Get-Process -ErrorAction Stop | Where-Object { $_.ProcessName -match '^qgis(?:-.*)?$' } | Select-Object -ExpandProperty ProcessName"],
        capture_output=True, text=True, check=False)
    if result.returncode:
        raise RuntimeError('Could not check running QGIS processes: {}'.format(result.stderr.strip()))
    if result.stdout.strip():
        raise RuntimeError('Close all QGIS instances before installing. Running processes: {}'.format(
            ', '.join(result.stdout.splitlines())))


def install(profile):
    return repo_install.install(PACKAGE_ROOT, profile)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profile', type=Path, help='Full path to the QGIS profile directory (default: QGIS4 default profile)')
    parser.add_argument('--yes', action='store_true', help='Confirm QGIS is closed and install without prompting')
    args = parser.parse_args()
    profile = args.profile
    if profile is None:
        appdata = os.environ.get('APPDATA')
        if not appdata:
            parser.error('APPDATA is not set; specify --profile with the full QGIS profile path')
        profile = Path(appdata) / 'QGIS' / 'QGIS4' / 'profiles' / 'default'
    print('Repository plugin: {}'.format(PACKAGE_ROOT))
    print('QGIS profile: {}'.format(profile))
    print('Close all QGIS instances before continuing. The installed plugin will be backed up.')
    if not args.yes:
        try:
            answer = input('Is QGIS closed? Type YES to install: ')
        except EOFError:
            print('Installation cancelled: confirmation is required.', file=sys.stderr)
            return 1
        if answer.strip() != 'YES':
            print('Installation cancelled.')
            return 1
    try:
        ensure_qgis_closed()
        version = package_version()
        destination, backup = install(profile)
    except (OSError, RuntimeError) as error:
        print('Installation failed: {}'.format(error), file=sys.stderr)
        return 1
    print('Installed repository version {} to {}'.format(version, destination))
    if backup is not None:
        print('Previous plugin retained at {}'.format(backup))
    print('Start QGIS to load the updated plugin.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

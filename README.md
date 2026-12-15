# surveyorGIS (sgis_plugin v4.4.0.07)

surveyorGIS is a QGIS 4.4.0 desktop plugin for survey-project management, PostgreSQL/PostGIS workflows, mapping, and automated deliverables. It supports parcel and freehand jobs, road and line corridors, supplementals, abutters, custom Qt6 forms, project-folder organization, CAD exports, Excel/PDF packets, and Potree publishing.

## Key capabilities

- Create and move jobs and supplementals, including parcel, freehand, existing-road, utility, easement, and shared-line workflows. Moves use available destination parcel addresses; if none are available, the user must enter one or cancel before saving.
- Calculate ESRI:102683 measurements and WGS 84 centroids; resolve town, county, ZIP, locus address, and parcel associations.
- Generate 35-foot abutter buffers and related job parcels.
- Export FEMA/MGS CAD layers, Excel/PDF reports, map packets, folder labels, and Potree 3D sites.
- Configure dark Qt6 custom forms for jobs, contacts, and supplementals. The job form uses one wide **Job Details** tab with separate job, location, folder label, output, and contacts sections; notes and description editors are compact without limiting stored text.
- Yellow job-form labels identify missing required folder-label/output fields: Job Number, Folder Name, Folder Type, Job Type, and Job Subtype. Highlighting clears when a value is entered and returns if cleared. Set one linked contact as CLIENT; its button stops highlighting once a named CLIENT is selected. Revision Number, Due Date, Locus Address, Town, and Map/Block/Lot are optional.
- View all records linked to the current job in the job form's **Abutters** tab, including map/block/lot, owner, addressee, locus and mailing addresses, and book/page. The read-only table loads on opening the tab; **Refresh Abutters** picks up layer changes. One unfiltered `abutters` layer from the jobs database is required.
- Run read-only diagnostics through **surveyorGIS > Utilities > Plugin Health Check**.
- Run the bundled BRS LiDAR Pipeline from **surveyorGIS > Utilities > BRS LiDAR Pipeline**, with the selected job number prefilled when one job is selected.

## Requirements

- Windows and QGIS 4.0 or newer in the 4.x compatibility range.
- PostgreSQL/PostGIS access through QGIS project layers and authentication configurations.
- A licensed desktop Microsoft Excel installation for Excel-to-PDF workflows.
- Internet access for FEMA NFHL and MGS HAT CAD services.
- Optional local PotreeConverter.exe and 360Tools/ExifTool dependencies for 3D publishing.
- For LiDAR processing, install LAStools and applicable GDAL tools separately. No separate LiDAR QGIS plugin is required. Each run copies its source into a new workspace alongside it and leaves outputs there, so allow sufficient disk space for the copy and intermediates.

Database credentials are not stored in plugin configuration. Copy `sgis_plugin/config.example.json` to `sgis_plugin/config.json` and set only local organization, folder, URL, and tool paths.

Install Python dependencies with `python -m pip install -r requirements.txt` using the QGIS Python environment; see the [release instructions](docs/RELEASE_INSTRUCTIONS.md) for interpreter verification and non-Python prerequisites.

## Install the repository version for development

In QGIS, choose **surveyorGIS > Utilities > Update Plugin from Repository**, select the repository root (the folder containing `sgis_plugin`), and confirm the update. It copies the current working tree, including uncommitted changes, into the active QGIS profile; it does not pull from Git. Reload the plugin immediately afterward. If the reload does not pick up all changes, restart QGIS. If Windows reports locked files, close QGIS and use the command below instead.

The updater preserves the installed `config.json` and keeps a complete copy of the previous plugin under the profile's `sgis_plugin_backups` directory. Other local files remain in the backup rather than being copied to the new plugin.

An older installed plugin will not have this menu item. To install it initially, close QGIS, then run `python scripts\install_from_repo.py` from the repository root and type `YES` when prompted. This command installs into the QGIS 4 default profile; for another profile, pass its full path with `--profile "C:\path\to\profile"`. It checks for running QGIS processes. Use `--yes` only when QGIS is closed and confirmation is not interactive.

## Repository layout

- `sgis_plugin/core/`: spatial workflows, database access, jobs, supplementals, moves, and geometry utilities.
- `sgis_plugin/exporters/`: CAD, Excel, print, map-table, and Potree output.
- `sgis_plugin/gui/`: dialogs, custom forms, initializers, icons, QML styles, and compatibility UI files.
- `sgis_plugin/resources/`: Excel templates and 360 panorama helpers.
- `sgis_plugin/tools/`: developer utilities and health diagnostics.
- `sgis_plugin/tools/lidar/`: bundled copy of the BRS LiDAR dialog and worker; changes in the standalone LiDAR repository must be integrated here separately.
- `sql/`: reviewed PostgreSQL/PostGIS migrations and setup scripts.
- `tests/`: standard-library and QGIS integration tests.
- `legacy/`: archived pre-v4.4 code excluded from release packaging.
- `scripts/build_zip.py`: creates a clean QGIS-installable ZIP.

## Documentation

- [Plugin structure](docs/PLUGIN_STRUCTURE.md)
- [Database schema](docs/DATABASE-SCHEMA.md)
- [Change history](CHANGELOG.md)
- [Release instructions](docs/RELEASE_INSTRUCTIONS.md)
- [Next steps](docs/NEXT-STEPS.md)

Use the Plugin Health Check after installation and before running migrations or batch outputs. Back up PostgreSQL and save or discard QGIS edit sessions before schema changes or geometry moves.

# sGIS plugin: overview and file inventory

This document describes the working tree as inspected on 12 December 2026. Paths are relative to the plugin root. It inventories plugin files, including legacy files and compatibility copies; it excludes Git internals, Visual Studio state, Python bytecode caches, and other generated local state. Files in `legacy\` are retained for reference and may contain obsolete paths, APIs, schemas, or dependencies. A file's presence does not guarantee that it is currently reachable from a menu or compatible with the live QGIS project.

## Overview

sGIS is a QGIS plugin for survey-oriented GIS workflows. Its menus provide job and supplemental creation, editing and deletion; parcel and abutter operations; searching; and output/export tools. The plugin works with QGIS layers and, for several workflows, PostgreSQL/PostGIS tables. Windows and locally installed desktop Microsoft Excel are required for spreadsheet-to-PDF outputs; YellowSheet and MapTable conversions run Excel hidden. Other output operations depend on local files and external CAD tools, Potree, and ExifTool.

`__init__.py` loads `sgis_menu.py`, which constructs the menus and dispatches operations to the root modules. Most workflow modules remain in the root; `modules\` currently holds the specialized jobs search dialog. The active custom forms are in `forms\`, with their controllers and configuration helpers in `form_initializers\`. `UI\` retains older project-facing forms and custom-form compatibility copies. Layer styles are in `QML\`, database scripts in `sql\`, and tests in `tests\`.

### Important current-state notes

- Plan creation, editing, movement and deletion are no longer exposed in the active menus. Only plan data and compatibility files remain.
- The current job form is configured with `form_initializers\sgis_job_form.py`; the older job initializer is archived and not used by the plugin.
- The current supplemental form is configured with `form_initializers\sgis_supplemental_form.py`. No separate `sgis_supplemental_sample.py` module is present in this working tree.
- `metadata.txt` still reports version 3.40.1 and QGIS 3.0-4.0. This differs from active development and should be reconciled when preparing a release.
- `UI\jobs_custom.ui` and `UI\supplemental_custom.ui` are compatibility copies, not synchronized mirrors of `forms\`. Root compatibility imports are archived under `legacy\`; projects using their former paths need reconfiguration.
- Some QML styles use generated form layouts and may replace a layer's form configuration. Some saved projects may also retain obsolete form paths.
- Some SQL scripts are destructive or one-time migrations. Back up the database and verify the live schema before running them.

## Root files

- `.gitattributes` — Git attributes and text handling rules.
- `.gitignore` — Git ignore rules for local and generated files.
- `__init__.py` — QGIS plugin entry point; creates the menu controller.
- `config.json` — Local organization, path, and external-tool configuration; database credentials are not stored here.
- `GIS_templates.xlsx` — Shared Excel workbook template for other print and output workflows.
- `LICENSE.txt` — Plugin license text.
- `metadata.txt` — QGIS plugin identity, version, compatibility range, and project metadata.
- `PLUGIN_STRUCTURE.md` — This overview and per-file inventory.
- `README.md` — Setup, workflow guidance, migration cautions, and chronological change history.
- `sgis_abutters.py` — Abutter generation, source parcel associations, and related PostgreSQL edit checks.
- `sgis_cad.py` — CAD/DXF exports with FEMA/Maine HAT queries, progress, hidden conversions and stage/output logs; contours disabled.
- `sgis_config.py` — Reads `config.json` and exposes configuration values to other modules.
- `sgis_database.py` — Resolves QGIS project-layer database connections and safe startup log metadata.
- `sgis_dev.py` — Development utility and experimental abutter-finding code.
- `sgis_dialogs.py` — Dialog classes for labels, CAD, Potree, buffers, and supplemental type selection.
- `sgis_excel_templates.py` — Excel output template loading and saving helpers.
- `sgis_imports.py` — Spreadsheet-based job, plan, and supplemental import workflows.
- `sgis_health_check.py` — Read-only Utilities report for layers, forms, resources, folders, database connectivity and output prerequisites.
- `sgis_job_folder_ui.py` — Jobs-root selection, QGIS settings, and folder-creation notifications.
- `sgis_job_folders.py` — Creates missing job folders beneath the selected root.
- `sgis_jobs.py` — Job creation with staged progress/timings; editing, movement, geometry, location, parcel merge, and supplemental helpers.
- `sgis_menu.py` — Builds plugin menus and dispatches actions to workflow classes.
- `sgis_move.py` — Parcel-based relocation with recalculated location/measurements, replaced job parcel links and regenerated job abutters; retains record identity and contacts.
- `sgis_outputs.py` — Folder-face generation/shared validation, folder labels, yellow sheets, contacts/estimates, maps, and combined outputs.
- `sgis_output_progress.py` — Shared busy progress window and stage updates for jobs, CAD, and print outputs.
- `sgis_plans.py` — Legacy plan workflows retained as compatibility code; plan menu actions are not active.
- `sgis_potree.py` — Job-folder Potree generation, final web-root copies and live console/status progress.
- `sgis_printMapTable.py` — Builds and exports Excel/PDF map tables.
- `sgis_relatedwork.py` — Finds related work for jobs and abutters.
- `sgis_search.py` — Routes Search by Value to job-specific search or QGIS Select by Form.
- `sgis_supps.py` — Supplemental creation, editing, and movement workflows.
- `sgis_utils.py` — Shared utilities, deletion, buffering, folder handling, and other helpers.

## Active forms and initializers

### `forms\`

- `forms\jobs_custom.ui` — Dark job form with job details/address/Map/Block/Lot first, green CLIENT designation, location/geometry with synchronized displays, and Folder Face Label/YellowSheet tabs.
- `forms\contacts_custom.ui` — Current dark contact form with mailing address, phone and email details.
- `forms\sgis_buffer_form.ui` — Buffer-distance input dialog.
- `forms\sgis_cadOutputs_form.ui` — CAD export layer-selection dialog.
- `forms\sgis_contact_list.ui` — Contact list/data-entry form; current runtime use should be verified before removal.
- `forms\sgis_label_form.ui` — Label-stock selection dialog.
- `forms\sgis_potree_form.ui` — Potree export settings dialog.
- `forms\sgis_supp_pre_form.ui` — Supplemental type selection dialog.
- `forms\supplemental_custom.ui` — Current dark supplemental attribute form.

### `form_initializers\`

- `form_initializers\__init__.py` — Marks the initializer directory as a Python package.
- `form_initializers\sgis_job_form.py` — Configures the job form and controls its related-contact table and actions.
- `form_initializers\sgis_contact_form.py` — Configures the current contact form and defines shared contact-detail fields.
- `form_initializers\sgis_supplemental_form.py` — Configures type-dependent fields and dates; recognizes Qt/QGIS date editors directly or inside field wrappers.

### `modules\`

- `modules\__init__.py` — Marks the support-module directory as a Python package.
- `modules\sgis_job_search.py` — Dark job search dialog, including searches through related contacts.

## Project-facing UI files: `UI\`

- `UI\contacts.ui` — Older contact attribute form retained for project compatibility.
- `UI\jobs_custom.ui` — Compatibility copy of the custom job form; not automatically synchronized.
- `UI\plans.ui` — Older plan attribute form retained for project compatibility.
- `UI\supplemental_custom.ui` — Compatibility copy of the custom supplemental form; not automatically synchronized.
- `UI\images\haystack-rock-surf.jpg` — Image referenced by older forms.

## Layer styles: `QML\`

- `QML\abutters_print.qml` — Abutter layer print styling.
- `QML\abutters_std.qml` — Standard abutter layer styling.
- `QML\buffer.qml` — Buffer layer styling.
- `QML\bufferIntersect.qml` — Buffer intersection layer styling.
- `QML\centroidsRedStar.qml` — Red-star centroid styling.
- `QML\centroidsWhite.qml` — White centroid styling.
- `QML\contacts.qml` — Contact layer style and generated form configuration.
- `QML\jobs_print.qml` — Job print styling and associated layer settings.
- `QML\jobs_siteMap.qml` — Job site-map styling and associated layer settings.
- `QML\jobs_std.qml` — Standard job styling and associated layer settings.
- `QML\parcels.qml` — Parcel styling and layer configuration.
- `QML\parcels_aux.qml` — Auxiliary parcel styling and layer configuration.
- `QML\plans_std.qml` — Standard plan styling and generated form configuration.
- `QML\supps_std.qml` — Legacy supplemental styling and generated form configuration for an older schema.

## Icons and images: `icons\`

- `icons\buffers.svg` — Buffer action icon.
- `icons\create.png` — Raster create icon.
- `icons\create.svg` — Vector create/menu icon.
- `icons\de.svg` — Legacy or auxiliary vector icon; usage should be verified.
- `icons\edit.png` — Raster edit icon.
- `icons\edit.svg` — Vector edit/menu icon.
- `icons\face.svg` — Folder-face output icon.
- `icons\freehand.svg` — Freehand selection icon.
- `icons\label.svg` — Label output icon.
- `icons\lp.svg` — Line/polygon-related icon; usage should be verified.
- `icons\maptable.svg` — Map-table output icon.
- `icons\mv.svg` — Map-view/site-map output icon.
- `icons\print.svg` — Print/output menu icon.
- `icons\search.png` — Raster search icon.
- `icons\search.svg` — Vector search/menu icon.
- `icons\sgis_search.png` — Older sGIS search icon.
- `icons\sgis_select.png` — Older sGIS selection icon.
- `icons\sgis_voronoi.png` — sGIS icon used by existing dialog/output code.
- `icons\Thumbs.db` — Windows thumbnail cache retained in the tree.
- `icons\user.svg` — Contacts/user action icon.
- `icons\util.svg` — Utilities menu/action icon.
- `icons\yellow.svg` — Yellow-sheet/output icon.

## Database scripts: `sql\`

- `sql\add_job_folder_label_fields.sql` — Adds job folder-label fields and a contact foreign key.
- `sql\add_supplemental_zipcode.sql` — Adds supplemental ZIP storage.
- `sql\create_job_lines.sql` — Creates shared job line tables; rerunning replaces existing line data and links.
- `sql\create_supplementals.sql` — Creates the supplemental table; destructive to an existing table.
- `sql\migrate_supplemental_fields.sql` — One-time migration from the older supplemental schema.
- `sql\rename_supplemental_perimeter.sql` — Migration for the supplemental perimeter field name.
- `sql\update_supplemental_number_trigger.sql` — Reviews/updates supplemental numbering trigger references.

## Templates, tests and external helper

- `templates\folder_face.xlsx` — Excel folder-face layout; the plugin fills the `face` sheet.
- `templates\folder_label.xlsx` — Original seven-position folder-label sheet; separate from the folder face.
- `tests\test_excel_templates.py` — Folder-face template regression tests.
- `tests\test_job_folder_ui.py` — Jobs-root selection and persistence tests with QGIS stubs.
- `tests\test_job_folders.py` — Job folder creation tests.
- `tests\test_new_job_creation.py` — Unit tests for freehand and parcel-based job creation; run in a suitable QGIS/Python test environment.
- `360Tools\coords.cmd` — Runs ExifTool on JPEG images to generate a coordinates text file.

## Legacy archive

### `legacy\forms\`

- `legacy\forms\browserwidget.ui` — Older multi-page browser form.
- `legacy\forms\brs_createJob.ui` — Older job-creation form.
- `legacy\forms\brs_k.ui` — Older K-type form.
- `legacy\forms\brs_p.ui` — Older P-type form.
- `legacy\forms\cl.ui` — Older small Qt Designer dialog; purpose requires review.
- `legacy\forms\client.png` — Archived client image used by legacy form resources.
- `legacy\forms\ec.ui` — Older small Qt Designer dialog; purpose requires review.
- `legacy\forms\je.ui` — Older small Qt Designer dialog; purpose requires review.
- `legacy\forms\jobs.ui` — Older jobs attribute form.
- `legacy\forms\labels.ui` — Older label-related form.
- `legacy\forms\login_resources.qrc` — Archived Qt resource manifest referencing `client.png`.
- `legacy\forms\parcels_aux.ui` — Older auxiliary parcel form.
- `legacy\forms\sgis_buffer.ui` — Older buffer input form.
- `legacy\forms\sgis_contacts.ui` — Older contact attribute form.
- `legacy\forms\sgis_work.ui` — Older related-work data form.
- `legacy\forms\supplementals.ui` — Older supplemental form for a previous schema.
- `legacy\forms\images\haystack-rock-surf.jpg` — Archived image used by older forms.

### `legacy\form_initializers\`

- `legacy\form_initializers\contacts_init.py` — Older contact form initializer.
- `legacy\form_initializers\jobs_form_init.py` — Previous custom job form initializer with contact controls.
- `legacy\form_initializers\jobs_init.py` — Older job form initializer.
- `legacy\form_initializers\plans_init.py` — Older plan form initializer.
- `legacy\form_initializers\sgis_contacts_init.py` — Alternate older contact form initializer.
- `legacy\form_initializers\sgis_job_form.py` — Archived compatibility import for the current job initializer.
- `legacy\form_initializers\sgis_supplemental_form.py` — Archived compatibility import for the current supplemental initializer.
- `legacy\form_initializers\supplementals_init.py` — Older supplemental form initializer.

### `legacy\modules\`

- `legacy\modules\sgis_buffer.py` — Generated Python implementation of the older buffer dialog.
- `legacy\modules\sgis_dev.py.bak` — Backup of an older development module.
- `legacy\modules\sgis_dialogs.py` — Older monolithic dialogs/workflows module formerly under `icons\`.
- `legacy\modules\sgis_folder_face.py` — Archived validation module; active implementation is in `sgis_outputs.py`.
- `legacy\modules\sgis_job_search.py` — Archived compatibility import for the current job search module.
- `legacy\modules\sgis_menu.py` — Older menu module formerly under `icons\`.
- `legacy\modules\sgis_outputs.py.bak` — Backup of an older outputs module.

### `legacy\snippets\` and `legacy\tests\`

- `legacy\snippets\python` — Loose historical Python code snippets without a file extension.
- `legacy\tests\test.py` — Generated PyQt5 code from an older contacts form, not the current test suite.
- `legacy\tests\test.ui` — Older test-named Qt Designer dialog.

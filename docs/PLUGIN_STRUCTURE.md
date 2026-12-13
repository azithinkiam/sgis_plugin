# sGIS plugin: overview and file inventory

This document describes the modular working tree as reorganized for the v4.4.0 package layout.
It inventories plugin files, including legacy files and compatibility copies; it excludes Git internals, Visual Studio state, Python bytecode caches, and other generated local state. Files in `legacy\` are retained for reference and may contain obsolete paths, APIs, schemas, or dependencies. A file's presence does not guarantee that it is currently reachable from a menu or compatible with the live QGIS project.

### Important current-state notes

- Paths are relative to the repository root unless a section specifies otherwise; the distributable QGIS plugin is the nested `sgis_plugin\` directory.
- `sgis_plugin\metadata.txt` contains the plugin version and QGIS compatibility range. Increment its version by `.01` for each new version.
- Local settings belong in `sgis_plugin\config.json`, which is ignored by Git and excluded from release ZIPs. `config.example.json` is the included template; the configuration loader uses it when no local file exists.
- Saved projects can retain paths to the old root-level forms and initializers. Plugin startup attempts to reconfigure jobs, contacts, and supplementals; editable layers are deferred and other configurations may need manual review. Save the project after checking the forms. `gui\UI\` copies are not automatically synchronized with `gui\forms\`.
- Plan creation, editing, movement, and deletion are not exposed in the active menus. Some QML files contain generated form layouts and can replace a layer's form configuration.
- Some SQL scripts are destructive or one-time migrations. Back up the database and verify the live schema before running them.

## Repository-level files and directories

- `README.md` — High-level project overview.
- `CHANGELOG.md` — Development change history.
- `docs\NEXT-STEPS.md` — Improvement roadmap and proposed structure.
- `docs\RELEASE_INSTRUCTIONS.md` — Release and installation guidance.
- `docs\PLUGIN_STRUCTURE.md` — This inventory.
- `docs\DATABASE-SCHEMA.md` — Database schema documentation.
- `scripts\build_zip.py` — Builds the installable ZIP from `sgis_plugin\`, excluding local configuration, caches, tests, SQL, and legacy files.
- `.github\workflows\lint-and-package.yml` — Compile, test, and package workflow.
- `sql\`, `tests\`, and `legacy\` — Migrations, automated tests, and archived code; not part of the plugin package.
- `.gitattributes`, `.gitignore`, and `LICENSE.txt` — Repository attributes, ignore rules, and license.

## Runtime package: `sgis_plugin\`

Paths in this section are relative to `sgis_plugin\`.

- `__init__.py` — QGIS `classFactory()` entry point; loads `gui\sgis_menu.py`.
- `metadata.txt` — Plugin identity, version, and QGIS compatibility range.
- `config.example.json` — Template for local paths and settings.
- `resource_paths.py` — Shared paths to package-owned forms, styles, icons, templates, and helpers.

### `core\`

- `sgis_abutters.py` — Abutter generation, parcel associations, and PostgreSQL edit checks.
- `sgis_config.py` — Loads local or example configuration.
- `sgis_database.py` — Resolves QGIS project-layer database connections and safe log metadata.
- `sgis_imports.py` — Spreadsheet-based job, plan, and supplemental imports.
- `sgis_job_folders.py` — Creates job directories and copies the panorama helper.
- `sgis_jobs.py` — Job creation, geometry, measurements, and related helpers.
- `sgis_move.py` — Parcel-based job and supplemental relocation.
- `sgis_plans.py` — Retained plan workflow code; plan menu actions are inactive.
- `sgis_relatedwork.py` — Job and abutter related-work lookups.
- `sgis_supplemental_links.py` — Supplemental-to-parcel and shared-line associations.
- `sgis_supps.py` — Supplemental creation, editing, and movement workflows.
- `sgis_utils.py` — Shared utilities, deletion, buffering, and folder helpers.

### `exporters\`

- `sgis_cad.py` — CAD/DXF exports and FEMA/Maine HAT queries.
- `sgis_excel_templates.py` — Excel template loading and output saving.
- `sgis_outputs.py` — Folder face, labels, yellow sheets, contacts, maps, and combined outputs.
- `sgis_potree.py` — Potree generation and web publishing.
- `sgis_printMapTable.py` — Excel/PDF map-table generation.

### `gui\` and `tools\`

- `gui\sgis_dialogs.py` — Shared dialogs for outputs, buffers, and supplemental types.
- `gui\sgis_job_folder_ui.py` — Jobs-root selection and folder notifications.
- `gui\sgis_job_search.py` — Jobs and related-contacts search dialog.
- `gui\sgis_menu.py` — Plugin menus, lifecycle hooks, and action dispatch.
- `gui\sgis_output_progress.py` — Output progress and cancellation helpers.
- `gui\sgis_search.py` — Routes searches to the job dialog or QGIS forms.
- `tools\sgis_dev.py` — Developer utilities.
- `tools\sgis_health_check.py` — Read-only layer, form, resource, folder, and dependency checks.

Each Python subpackage includes an `__init__.py` package marker.

## Active forms and initializers

### `sgis_plugin\gui\forms\`

- `jobs_custom.ui`, `contacts_custom.ui`, `parcels_custom.ui`, and `supplemental_custom.ui` — Custom layer attribute forms.
- `sgis_buffer_form.ui` — Buffer-distance dialog.
- `sgis_cadOutputs_form.ui` — CAD export options.
- `sgis_contact_list.ui` — Contact list/data-entry form; verify runtime use before removal.
- `sgis_label_form.ui` — Label-stock selector.
- `sgis_potree_form.ui` — Potree export settings.
- `sgis_supp_pre_form.ui` — Supplemental type selector.

### `sgis_plugin\gui\form_initializers\`

- `sgis_job_form.py` — Configures the job form and related-contact controls.
- `sgis_contact_form.py` — Configures the contact form and shared contact fields.
- `sgis_parcel_form.py` — Configures the parcel form: parcel details first, followed by jobs linked through `job_parcels` and supplementals linked through `supplemental_parcels`. Attributes are read-only and standalone dialogs are sized to the available screen.
- `sgis_supplemental_form.py` — Configures supplemental fields, type-dependent visibility, and dates.

## Project-facing UI files: `sgis_plugin\gui\UI\`

Paths in this section are relative to `sgis_plugin\gui\`.

- `UI\contacts.ui` — Older contact attribute form retained for project compatibility.
- `UI\jobs_custom.ui` — Compatibility copy of the custom job form; not automatically synchronized.
- `UI\plans.ui` — Older plan attribute form retained for project compatibility.
- `UI\supplemental_custom.ui` — Compatibility copy of the custom supplemental form; not automatically synchronized.
- `UI\images\haystack-rock-surf.jpg` — Image referenced by older forms.

## Layer styles: `sgis_plugin\gui\QML\`

Paths in this section are relative to `sgis_plugin\gui\`.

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

## Icons and images: `sgis_plugin\gui\icons\`

Paths in this section are relative to `sgis_plugin\gui\`.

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
- `icons\user.svg` — Contacts/user action icon.
- `icons\util.svg` — Utilities menu/action icon.
- `icons\yellow.svg` — Yellow-sheet/output icon.

## Database scripts: `sql\`

- `sql\add_job_folder_label_fields.sql` — Adds job folder-label fields and a contact foreign key.
- `sql\add_job_yellowsheet_fields.sql` — Adds YellowSheet-related job and contact fields.
- `sql\add_supplemental_zipcode.sql` — Adds supplemental ZIP storage.
- `sql\create_job_lines.sql` — Creates shared job line tables; rerunning replaces existing line data and links.
- `sql\create_supplementals.sql` — Creates the supplemental table; destructive to an existing table.
- `sql\migrate_supplemental_fields.sql` — One-time migration from the older supplemental schema.
- `sql\rename_supplemental_perimeter.sql` — Migration for the supplemental perimeter field name.
- `sql\update_supplemental_number_trigger.sql` — Reviews/updates supplemental numbering trigger references.

## Templates, tests and external helper

- `sgis_plugin\resources\GIS_templates.xlsx` — Shared workbook for print and output workflows.
- `sgis_plugin\resources\templates\folder_face.xlsx` — Excel folder-face layout; the plugin fills the `face` sheet.
- `sgis_plugin\resources\templates\folder_label.xlsx` — Seven-position folder-label sheet.
- `sgis_plugin\resources\360Tools\coords.cmd` — Runs ExifTool on JPEG images to generate a coordinates text file.
- `tests\test_excel_templates.py` — Folder-face template regression tests.
- `tests\test_job_folder_ui.py` — Jobs-root selection and persistence tests with QGIS stubs.
- `tests\test_job_folders.py` — Job folder creation tests.
- `tests\test_new_job_creation.py` — Job-creation tests requiring QGIS Python.
- `tests\test_supplemental_links.py` — Supplemental association tests requiring QGIS Python.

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

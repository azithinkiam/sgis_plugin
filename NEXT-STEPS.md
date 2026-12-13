# `sgis_plugin` — Recommended Improvements Roadmap (v4.4.0+)

Because geometry edits are handled exclusively through controlled plugin workflows (creation, import, and `MOVE Job` / `MOVE Supplemental`), spatial measurements (`area`, `perimeter`, and `lat_lon`) remain cleanly centralized in Python (`ESRI:102683` and `WGS84`). The highest-value improvements focus on **relational parity, database integrity, batch reliability, and code cleanup**:

---

## 1. Relational Parity (`supplemental_parcels` & `supplemental_lines`)
* **Add `public.supplemental_parcels`:** Mirror `public.job_parcels` with a composite primary key `(supplemental_id, parcel_id)` referencing `supplementals(sid)` and `parcels(gid)` so parcel-based supplementals record their source parcels and display 1-to-many links directly on the `parcels` attribute form in QGIS.
* **Add `public.supplemental_lines`:** Mirror `public.job_lines` with `(supplemental_id, line_id)` referencing `supplementals(sid)` and `line_features(id)` so shared road, utility, and easement corridors retain full relational traceability.

## 2. Database Constraint Hardening
* **Prevent Duplicate Manual Abutters:** Add `UNIQUE NULLS NOT DISTINCT (job_id, parcel_id)` (PostgreSQL 15+) or a partial unique index on `public.abutters` to prevent duplicate abutter records when `parcel_id IS NULL`.
* **Enforce Linked Folder Contacts:** Add a composite foreign key `(job_id, folder_contact_id)` referencing `public.job_contacts(job_id, contact_id)` so a job's folder contact cannot drift from its linked job contacts.
* **Geometry Validity Checks:** Add `CHECK (geom IS NOT NULL AND ST_IsValid(geom) AND NOT ST_IsEmpty(geom))` constraints on `jobs`, `supplementals`, `parcels`, and `abutters` (matching `line_features`) to catch invalid geometries at save time before downstream buffers or CAD exports run.

## 3. Pre-Flight Validation for Batch Outputs & Moves
* **Upfront Batch Checks:** Run a fast pre-flight validation check before **Generate ALL Outputs** and **MOVE Job / MOVE Supplemental** to verify:
  * Core layers (`jobs`, `supplementals`, `parcels`, `abutters`, `contacts`, `job_contacts`) have no active filters or unsaved edit sessions.
  * Exactly one `is_client = true` contact and a valid linked `folder_contact_id` are assigned.
  * Target `<root>\20YY\<job_number>` folders exist or are writable before launching Excel COM or staging database updates.

## 4. Non-Blocking `QgsTask` Workers for Network Calls
* **Background REST & Health Checks:** Move live ArcGIS REST queries (FEMA NFHL and MGS HAT services in `sgis_cad.py`) and read-only network/database probes (`sgis_health_check.py`) onto `QgsTask` background workers, keeping `QgsVectorLayer` and PyQt6 UI updates on the main thread so QGIS stays responsive during slow network timeouts.

## 5. Module, Style & Packaging Cleanup
* **Rename Temporary Module Names:** Move `setup_supplementals_layer()` out of `sgis_supplemental_sample.py` into a permanent module path (e.g., `form_initializers/sgis_supplemental_setup.py`).
* **Update Legacy Styles:** Update `QML\supps_std.qml` to match the current `supp_number` and `zipcode` schema so reapplying styles never reverts field layouts.
* **Automate Release ZIP Builds:** Add `scripts/build_zip.py` (and untrack `icons/Thumbs.db` and local `config.json`) to produce clean, reproducible QGIS-installable `.zip` archives excluding `legacy/`, `tests/`, and `sql/`.


# `sgis_plugin` — Proposed Repository Structure (v4.4.0)

This document outlines the proposed modular repository structure for **surveyorGIS (`sgis_plugin`)**, separating runtime QGIS 4.4.0 plugin code from repository-level documentation, SQL migrations, automated tests, and legacy archives.

---

## Complete Directory Tree

```text
sgis_plugin/
├── .github/
│   └── workflows/
│       └── lint-and-package.yml              # CI linting & automated release ZIP builds
├── docs/
│   ├── PLUGIN_STRUCTURE.md                   # Architecture & module dependency reference
│   └── sgis-database-schema.md               # PostgreSQL/PostGIS schema & ER diagrams
├── scripts/
│   └── build_zip.py                          # Packages sgis_plugin/ for QGIS "Install from ZIP"
├── sgis_plugin/                              # Core QGIS plugin package (distributed in ZIP)
│   ├── core/                                 # Spatial workflows, measurements & DB layer
│   │   ├── __init__.py
│   │   ├── sgis_abutters.py                  # 35ft buffer abutter generation & parcel links
│   │   ├── sgis_config.py                    # Profile settings & config.json validation
│   │   ├── sgis_database.py                  # QGIS project-layer PostgreSQL resolver
│   │   ├── sgis_imports.py                   # External job & parcel attribute imports
│   │   ├── sgis_job_folders.py               # <root>\20YY\<job_number> directory scaffolding
│   │   ├── sgis_jobs.py                      # Parcel, freehand, road_35ft & line_35ft creation
│   │   ├── sgis_move.py                      # Geometry-only MOVE Job / MOVE Supplemental
│   │   ├── sgis_plans.py                     # Legacy plan data lookups
│   │   ├── sgis_relatedwork.py               # Spatial intersection lookups (jobs & supps)
│   │   ├── sgis_supps.py                     # Supplemental creation, merging & measurements
│   │   └── sgis_utils.py                     # Shared CRS (ESRI:102683 / WGS84) & geometry helpers
│   ├── exporters/                            # CAD, Excel, PDF & Potree output generators
│   │   ├── __init__.py
│   │   ├── sgis_cad.py                       # FEMA NFHL, MGS HAT & AutoCAD 2013 DXF exporter
│   │   ├── sgis_excel_templates.py           # openpyxl & isolated hidden Excel COM PDF renderer
│   │   ├── sgis_outputs.py                   # MapView, SiteMap, Folder Face & YellowSheet
│   │   ├── sgis_potree.py                    # PotreeConverter.exe & web directory publisher
│   │   └── sgis_printMapTable.py             # MapTable & abutter workbook/PDF generator
│   ├── gui/                                  # PyQt6 dialogs, custom forms & visual assets
│   │   ├── __init__.py
│   │   ├── form_initializers/                # Custom QGIS attribute form controllers
│   │   │   ├── __init__.py
│   │   │   ├── sgis_contact_form.py          # Contact form controller
│   │   │   ├── sgis_job_form.py              # 4-tab dark job form & contact-link controller
│   │   │   └── sgis_supplemental_form.py     # 2-tab dark supplemental form controller
│   │   ├── forms/                            # Active Qt Designer .ui files
│   │   │   ├── contacts_custom.ui            # Dark custom contact form
│   │   │   ├── jobs_custom.ui                # Dark 4-tab job & contacts form
│   │   │   ├── sgis_buffer_form.ui           # Buffer tool dialog
│   │   │   ├── sgis_cadOutputs_form.ui       # CAD export options dialog
│   │   │   ├── sgis_contact_list.ui          # Contact selection/linking dialog
│   │   │   ├── sgis_label_form.ui            # Label-stock offset selector dialog
│   │   │   ├── sgis_potree_form.ui           # Potree export options dialog
│   │   │   ├── sgis_supp_pre_form.ui         # Supplemental pre-creation type selector
│   │   │   └── supplemental_custom.ui        # Dark 2-tab supplemental form
│   │   ├── icons/                            # Toolbar & menu icons (21 active assets)
│   │   │   ├── buffers.svg
│   │   │   ├── create.png
│   │   │   ├── create.svg
│   │   │   ├── de.svg
│   │   │   ├── edit.png
│   │   │   ├── edit.svg
│   │   │   ├── face.svg
│   │   │   ├── freehand.svg
│   │   │   ├── label.svg
│   │   │   ├── lp.svg
│   │   │   ├── maptable.svg
│   │   │   ├── mv.svg
│   │   │   ├── print.svg
│   │   │   ├── search.png
│   │   │   ├── search.svg
│   │   │   ├── sgis_search.png
│   │   │   ├── sgis_select.png
│   │   │   ├── sgis_voronoi.png
│   │   │   ├── user.svg
│   │   │   ├── util.svg
│   │   │   └── yellow.svg
│   │   ├── QML/                              # Print symbology & layer style definitions
│   │   │   ├── abutters_print.qml
│   │   │   ├── abutters_std.qml
│   │   │   ├── buffer.qml
│   │   │   ├── bufferIntersect.qml
│   │   │   ├── centroidsRedStar.qml
│   │   │   ├── centroidsWhite.qml
│   │   │   ├── contacts.qml
│   │   │   ├── jobs_print.qml
│   │   │   ├── jobs_siteMap.qml
│   │   │   ├── jobs_std.qml
│   │   │   ├── parcels.qml
│   │   │   ├── parcels_aux.qml
│   │   │   ├── plans_std.qml
│   │   │   └── supps_std.qml
│   │   ├── UI/                               # Compatibility copies for existing QGIS projects
│   │   │   ├── images/
│   │   │   │   └── haystack-rock-surf.jpg
│   │   │   ├── contacts.ui
│   │   │   ├── jobs_custom.ui
│   │   │   ├── plans.ui
│   │   │   └── supplemental_custom.ui
│   │   ├── sgis_dialogs.py                   # Shared PyQt6 selection & confirmation dialogs
│   │   ├── sgis_job_folder_ui.py             # Job folder setup UI
│   │   ├── sgis_job_search.py                # Consolidated from modules/sgis_job_search.py
│   │   ├── sgis_menu.py                      # Main surveyorGIS toolbar, menus & lifecycle hooks
│   │   ├── sgis_output_progress.py           # Indeterminate & chunked file-copy progress bars
│   │   └── sgis_search.py                    # Layer search launcher
│   ├── resources/                            # Non-code runtime assets
│   │   ├── 360Tools/
│   │   │   └── coords.cmd                    # 360 panorama coordinate batch helper
│   │   └── templates/                        # Consolidated Excel workbook templates
│   │       ├── folder_face.xlsx
│   │       ├── folder_label.xlsx
│   │       └── GIS_templates.xlsx            # Moved from repo root
│   ├── tools/                                # Diagnostics & developer utilities
│   │   ├── __init__.py
│   │   ├── sgis_dev.py                       # Developer console helpers
│   │   └── sgis_health_check.py              # Read-only DB, GDAL & Excel COM diagnostics
│   ├── __init__.py                           # QGIS classFactory() entry point
│   ├── config.example.json                   # Sanitized template replacing tracked config.json
│   └── metadata.txt                          # QGIS plugin metadata (v4.4.0)
├── sql/                                      # Standalone PostgreSQL/PostGIS schema migrations
│   ├── add_job_folder_label_fields.sql
│   ├── add_job_yellowsheet_fields.sql
│   ├── add_supplemental_zipcode.sql
│   ├── create_job_lines.sql
│   ├── create_supplementals.sql              # Legacy/destructive — keep clearly documented
│   ├── migrate_supplemental_fields.sql       # Legacy — keep clearly documented
│   ├── rename_supplemental_perimeter.sql
│   └── update_supplemental_number_trigger.sql
├── tests/                                    # Automated unit & integration tests
│   ├── test_excel_templates.py
│   ├── test_job_folder_ui.py
│   ├── test_job_folders.py
│   └── test_new_job_creation.py
├── legacy/                                   # Excluded from release ZIPs (archived pre-v4.4 code)
│   ├── form_initializers/
│   │   ├── contacts_init.py
│   │   ├── jobs_form_init.py
│   │   ├── jobs_init.py
│   │   ├── plans_init.py
│   │   ├── sgis_contacts_init.py
│   │   ├── sgis_job_form.py
│   │   ├── sgis_supplemental_form.py
│   │   └── supplementals_init.py
│   ├── forms/
│   │   ├── images/
│   │   │   └── haystack-rock-surf.jpg
│   │   ├── browserwidget.ui
│   │   ├── brs_createJob.ui
│   │   ├── brs_k.ui
│   │   ├── brs_p.ui
│   │   ├── cl.ui
│   │   ├── client.png
│   │   ├── ec.ui
│   │   ├── je.ui
│   │   ├── jobs.ui
│   │   ├── labels.ui
│   │   ├── login_resources.qrc
│   │   ├── parcels_aux.ui
│   │   ├── sgis_buffer.ui
│   │   ├── sgis_contacts.ui
│   │   ├── sgis_work.ui
│   │   └── supplementals.ui
│   ├── modules/
│   │   ├── sgis_buffer.py
│   │   ├── sgis_dev.py.bak
│   │   ├── sgis_dialogs.py
│   │   ├── sgis_folder_face.py
│   │   ├── sgis_job_search.py
│   │   ├── sgis_menu.py
│   │   └── sgis_outputs.py.bak
│   ├── snippets/
│   │   └── python
│   └── tests/
│       ├── test.py
│       └── test.ui
├── .gitattributes
├── .gitignore                                # Add Thumbs.db, config.json, __pycache__, dist/
├── LICENSE.txt
└── README.md
```

---

## Module Responsibilities

| Subpackage / Directory | Purpose & Scope |
| :--- | :--- |
| **`sgis_plugin/core/`** | Database connection resolution (`sgis_database.py`), CRS/geometry utilities (`ESRI:102683` / `WGS84`), job and supplemental creation, geometry-only moves, 35-foot abutter buffer generation, and `<root>\20YY\<job_number>` folder scaffolding. |
| **`sgis_plugin/exporters/`** | Deliverable generation: FEMA NFHL / MGS HAT AutoCAD 2013 DXF exports (`sgis_cad.py`), `openpyxl` workbook population, isolated hidden Excel COM PDF rendering, `MapView`, `SiteMap`, `YellowSheet`, `MapTable`, and `PotreeConverter.exe` publishing. |
| **`sgis_plugin/gui/`** | PyQt6 dialogs, custom Qt Designer attribute forms (`forms/`), form controllers (`form_initializers/`), print/standard symbology (`QML/`), toolbar icons, and backwards-compatible `UI/` form paths. |
| **`sgis_plugin/resources/`** | Runtime non-Python assets, including consolidated Excel templates (`GIS_templates.xlsx`, `folder_face.xlsx`, `folder_label.xlsx`) and `360Tools/coords.cmd`. |

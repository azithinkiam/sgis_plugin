# surveyorGIS (`sgis_plugin` v4.4.0)

**surveyorGIS (`sgis_plugin` v4.4.0)** is an integrated QGIS desktop extension that centralizes land surveying project management, mapping, and deliverable production into a single automated workflow. Built on a centralized PostgreSQL/PostGIS database and connected to Maine statewide GIS data, it guides survey teams from initial job intake through final field and client deliverables—automatically tracking client contacts, calculating property measurements, identifying neighboring abutters, and organizing standardized project folders. With one-click export tools, the software eliminates repetitive manual drafting and data entry by generating ready-to-use AutoCAD drawings (complete with FEMA flood zones and tidal boundaries), formatted Excel-to-PDF job sheets, map packets, physical folder labels, and interactive 3D web point clouds.

---

## Technical Architecture & Capabilities

Built for **QGIS 4.4.0** (Qt6 / Python 3.12) and tailored to Maine cadastral and infrastructure layers, `sgis_plugin` combines spatial analysis with automated document and CAD generation:

* **Spatial Job & Supplemental Workflows:** Supports parcel-based, freehand, existing-road, and shared-line (`35ft` corridor) creation with automatic US survey feet (`ESRI:102683`) area/perimeter math, WGS 84 centroid calculation, municipal/ZIP assignment, and 35-foot buffer abutter generation.
* **Custom Qt6 Forms & Search:** Provides dark-themed multi-tab Qt Designer forms for jobs, contacts, and supplementals alongside a dedicated cross-table search tool (`jobs` and `job_contacts`).
* **Automated Deliverables:**
  * **CAD:** Queries live FEMA NFHL flood zones and Maine Geological Survey Highest Astronomical Tide (HAT) services to produce audited AutoCAD 2013 DXF drawings.
  * **Office & Print Packets:** Populates `openpyxl` templates and uses an isolated hidden Microsoft Excel COM session to render `YellowSheet`, `MapTable`, `MapView & Contacts`, `SiteMap`, and physical folder labels.
  * **3D Web Publishing:** Automates `PotreeConverter.exe` point-cloud generation and publishes interactive web viewers with 360° panoramas.

---

## Requirements & Database Connections

* **Platform & Office:** Requires Windows with a locally installed, licensed, and activated desktop version of Microsoft Excel accessible to the active Windows user account (Excel for the web and LibreOffice are not supported).
* **Authentication:** Database access relies on active QGIS project-layer PostgreSQL connections and QGIS authentication configurations (`authcfg`) rather than storing credentials in `config.json`.
* **Diagnostics:** Run **surveyorGIS > Utilities > Plugin Health Check** for a read-only audit of core layers, fields, custom forms, folders, templates, GDAL, Excel COM registration, and database connectivity (`SELECT 1`).

---

## Core Workflows & Outputs

* **Job & Supplemental Creation:**
  * Supports multi-parcel selection (automatically unioning geometries and concatenating `map_bk_lot`), freehand polygons, 35-foot existing-road corridors, and reusable shared road/utility/easement lines (`public.line_features` and `public.job_lines`).
  * Calculates area in acres (43,560 sq. US survey feet/acre) and perimeter in linear US survey feet (`ESRI:102683`), WGS 84 DMS centroids, and Maine town/county/ZIP attributes.
  * Automatically generates 35-foot parcel buffer abutters (`public.abutters`) and records source parcel links (`public.job_parcels`).
* **Moving Jobs & Supplementals:**
  * **Utilities > MOVE Job / MOVE Supplemental** relocates existing records onto selected destination parcels, recalculating geometry, measurements, location attributes, parcel associations, and job abutters in staged steps.
* **Project Folders & Print Deliverables:**
  * Scaffolds `<root>\20YY\<job_number>` folders (`Job_Info`, `GIS`, `dwg`, `From_Others`, `prints`, `research`, `survey\360Pano`).
  * Generates `MapView` (merged two-page PDF with dated Contacts sheet), `SiteMap`, `MapTable`, `YellowSheet`, `Folder Face` (`templates\folder_face.xlsx`), and 7-up `Folder Label` (`templates\folder_label.xlsx`) outputs.
* **CAD & Potree Exports:**
  * Exports audited 2D AutoCAD 2013 DXF drawings in US survey feet from buffered queries against FEMA NFHL (`MapServer/28`) and MGS HAT (`FeatureServer/0`).
  * Runs `PotreeConverter.exe` with live progress tracking and chunked file transfer to publish point clouds and 360° panoramas to `wwwRootFolder`.

---

## File Organization & Maintenance

* **Active UI & Controllers:** Current custom forms reside in `forms/` (`jobs_custom.ui`, `supplemental_custom.ui`, `contacts_custom.ui`) with PyQt6 controllers in `form_initializers/` and search dialogs in `modules/`.
* **SQL Migrations:** Versioned schema scripts are maintained in `sql/` (including folder-label fields, YellowSheet fields, supplemental ZIP restoration, shared line tables, and trigger updates).
* **Legacy Archives:** Pre-v4.4 forms, initializers, backups, and snippets are preserved under `legacy/` for reference and excluded from active runtime loading.

> *For full operational rules, console setup commands, and the 97-entry development changelog, see the sections below in `README.md`.*

## Requirements

- Windows with a locally installed, licensed and activated Microsoft Excel desktop application. Excel must be usable by the Windows account running QGIS; Excel for the web is not sufficient.
- Excel is required for spreadsheet-to-PDF rendering, including YellowSheet and MapTable. Workbook data is filled with `openpyxl`; PDF conversion runs Excel hidden in an isolated instance to preserve office formatting. LibreOffice is not required or used.

## Database connections

Database access uses QGIS project-layer connections and their authentication settings; `config.json` no longer stores database host, port, name, username or password. On plugin launch, sGIS logs database name and host/port (or service) from the active valid PostgreSQL layer, otherwise the unique valid jobs layer, otherwise the only valid PostgreSQL layer. If no unambiguous connection exists, it logs a warning rather than guessing. Passwords, usernames, authentication IDs and full connection strings are not logged. The unused root database-test utility has been removed; archived legacy code is not supported by the current configuration.

## Plugin health check

Use **surveyorGIS > Utilities > Plugin Health Check** for a read-only report of core layers/fields, active filters/edits, custom form configuration, jobs/report/estimate folders, form/style resources, Excel template worksheets, GDAL availability and Excel COM registration. The QGIS database connection (selected as described above) is probed with a read-only `SELECT 1` through the PostgreSQL provider, retaining QGIS authentication. Provider connection timeouts apply; credentials and connection errors are omitted from the report. **Run Checks** refreshes results; **Copy Report** copies them for troubleshooting. Review paths before sharing reports.

Checks do not repair forms, run migrations, change layers or files, launch Excel, or inspect Potree. Folder existence is not proof of write permission; database connectivity does not verify table permissions, project-layer connections or record integrity. Optional workflow dependencies may appear as warnings. Database/network checks can briefly block the dialog.

## CAD outputs

Both CAD exporters query vector features behind the map services; the displayed image layers do not need to be loaded. FEMA zones come from `https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer/28`: the A/AE option includes A-family zones (`FLD_ZONE LIKE 'A%'`), and VE includes `FLD_ZONE = 'VE'`. LiMWA lines are not part of either zone export. HAT comes from `https://services1.arcgis.com/RbMX0mRVOFNTdLzd/ArcGIS/rest/services/MGS_Highest_Astronomical_Tide/FeatureServer/0`. Internet access is required; service failures stop the export and are logged.

CAD generation displays a busy progress window with stage labels. The sGIS log records elapsed time for source downloads, buffering, intersections, boundary/shapefile writing, slope processing, DXF conversion, merging, saving and cleanup. External DXF conversions run without console windows; conversion errors are captured in the log. The final CAD log entry lists the full paths of the created final DXFs. Job-based export retains component DXFs; extent-based export removes only its named intermediate files, not unrelated GIS-folder contents. On completion or failure, CAD generation clears the map render cache and redraws without reloading providers, then reapplies the active source layer and saved feature selections. Avoiding provider reloads preserves selected feature IDs.

Merged CAD output uses a fresh AutoCAD 2013 DXF document in US survey feet, with geometry-derived drawing extents and an initial view centered on the output. Source and merged drawings are audited; a staged final file is reopened and its entity count checked before replacing the destination. Failed validation leaves any previous final file and intermediate DXFs intact. Audit repairs and errors are logged.

Queries are restricted to the buffered export area, then clipped using the existing workflow; no additional viewport filter is applied. Flood polygons become CAD boundary lines; HAT remains linework. CAD linework is exported in 2D to avoid missing-elevation sentinel values becoming invalid DXF coordinates. Components with no intersecting features are skipped and logged, leaving older files unchanged; only current nonempty components are merged. Nonfinite merged extents stop publication. DXF conversion exports only the supported `Layer` attribute for CAD layer names; service fields such as `GFID` are excluded without skipping geometry. Existing output filenames are retained, including `hat2015.dxf` for compatibility (its data now comes from the current HAT service). Contours are temporarily disabled. Parcels, roads and slope layers are required only when their respective options are checked. Choose at least one enabled output.

## Moving jobs and supplementals

**Utilities > MOVE Job / MOVE Supplemental** updates the existing record from one or more selected destination parcels, using parcel selection like new job creation. Parcel records are read only and never edited. Geometry is combined, transformed and validated; centroid, town, county, state, ZIP, Map/Block/Lot, area (acres) and perimeter (US survey feet) are recalculated. Locus addresses come from the selected parcels' `locus_address` values; distinct values are combined, and a missing value stops the move before saving. The record is marked parcel-based. A missing ZIP clears the old ZIP with a warning instead of retaining the old location. IDs, numbers, contact links and unrelated attributes are retained.

For **jobs**, destination parcel associations replace the old `job_parcels` set, and only that job's old abutters are dropped and regenerated using the existing 35-foot parcel buffer, excluding destination parcels. Link replacement requires QGIS to recognize the `(job_id, parcel_id)` composite primary key. Before saving the move and again before replacement, the editable link layer is checked against the saved links. Old links are removed and verified before missing new links are inserted and verified; a failure can leave an incomplete link set. Replacement abutter candidates are validated before deleting old abutters; old abutters are still removed when the new location has no neighbors. Other jobs' abutters are untouched. Supplemental moves do not modify job associations or job abutters (there is no supplemental-abutter relationship in this workflow).

Save/discard PostgreSQL edits and clear source/parcels/abutters filters first. Access uses QGIS-managed connections, without separate credentials, replacement source records, clipboard paste or temporary layers. Geometry/location, parcel associations, abutter deletion and abutter insertion save in separate stages, not one cross-layer transaction. Errors identify the completed stage; a later failure can leave a moved job with stale links or missing/old abutters. Review pending edits and saved data before retrying; failure is never reported as a successful move.

## Job creation

Job creation shows a shared busy progress bar during selected-feature processing, with stage labels for validation, geometry preparation, database saves, location calculations, forms and abutters. Parcel, freehand and line/road workflows use the same progress window; it closes on completion, cancellation or error and does not block map selection/drawing between callbacks. The sGIS log records step durations and callback totals in seconds. Form/address prompt timings include user interaction and are labeled accordingly; nested timings overlap. Synchronous work may briefly pause the bar animation.

For parcel-based jobs, existing selections are cleared before selecting parcels. Creation adds features directly using QGIS's feature API, not the asynchronous clipboard-paste dialog. Matching non-null parcel attributes are retained, geometries are transformed to the jobs CRS, and job identifiers/defaults are generated by QGIS and the database rather than copied from parcels. Choose additional parcels to add them to the selection; Create Job automatically unions the geometries and concatenates map_bk_lot values with commas. Other attributes are retained from one pasted parcel except `lat_lon`, `town`, `county`, `state`, and potentially `zip` and `locus_addr`; QGIS merge-dialog field policies are not applied. For multiple selected parcels, choose one intersecting `ADDRESS` from the unfiltered `Maine NG911 Addresses` layer or enter a locus address; the addresses are not concatenated. If the prompt is cancelled, the job remains saved with its existing locus address and abutters are not generated; edit the job and generate abutters afterward. For a single parcel, distinct intersecting addresses are still combined; if none intersect, the pasted parcel address is retained. Imported jobs retain their existing address-lookup behavior and use the imported address when no point intersects. Missing layers or fields, unnamed intersecting points, or an address too long for `locus_addr` stop creation after the job is saved; check the saved job before retrying. Jobs are saved before their edit form opens. The sGIS message log reports the job number when available and warns if it is missing. OK saves edits and stops editing; Cancel discards edits and stops editing without deleting the job. The active tool's cursor is retained unless an application wait cursor is active. Save or discard existing jobs layer edits before creating a parcel-based job.

Freehand jobs are saved before their edit form opens so the database-generated job number is available. Cancelling the form removes the newly created job. PostgreSQL sequence values are not restored when a job is removed or a transaction is rolled back.

When creating or importing a job, its geometry is measured in ESRI:102683 and `area` is saved in acres (43,560 square US survey feet per acre) and `perimeter` in linear US survey feet, both rounded to two decimal places. Existing jobs are not automatically changed; after backing up the database, clear the jobs layer filter and other PostgreSQL edits, reload the plugin, then run `from sgis_plugin.sgis_jobs import recalculate_existing_job_measurements; print(recalculate_existing_job_measurements())` in the QGIS Python Console to recalculate all existing jobs. Run it again if an earlier recalculation was used, because that version stored area in square feet or used `sPerimeter`. The operation validates every geometry before editing and reports errors rather than skipping jobs. Until it is run, old values may use different units, so the form and map table do not label measurement units. Measurements are calculated at creation or recalculation, not automatically after geometry edits.

When creating or importing a job, its geometry centroid is transformed to WGS 84 and saved in `lat_lon` as degrees, minutes, and seconds. The centroid is calculated during creation and is not automatically updated after geometry edits. The jobs layer must expose a `lat_lon` field long enough for the formatted value. Job `town` and `county` are calculated from the `TOWN` and `COUNTY` attributes of intersecting features in the unfiltered `Maine Towns and Townships (METWP24P)` layer. An intersecting Maine town sets `state` to `ME`. Job `zip` uses `ZIPCODE` values from intersecting points in the unfiltered `Maine NG911 Addresses` layer. Multiple distinct names or ZIP codes are sorted and separated by commas. Missing ZIP codes are omitted with a warning; if none are available, the existing job ZIP is retained, including a blank value. Missing layers, town or county names or matches, or insufficient field lengths stop creation after the job is saved; check the saved job before retrying. These values are not automatically recalculated after geometry edits.

For an existing-road job, use freehand selection to select one or more features from `Maine NG911 Roads`; choose Select Additional Feature(s) to add another selection. Every selected road must have a nonempty `RDNAME`. Selected centerlines are merged into one geometry and buffered by 35 US survey feet to form the job corridor; disconnected roads require a multipart jobs layer. Distinct road names are sorted and combined in `locus_addr`, which must be long enough to hold them. The job's `object_type` is `road_35ft`. The job is saved before the form opens; cancelling the form removes the created job. All parcels intersecting the corridor are abutters; no additional buffer is applied. Abutter generation uses the saved job geometry, so edits to that geometry also change the search area. If generation fails, the job remains saved and can be selected to retry. Road job stage diagnostics are appended to `sgis_road_job_diagnostics.log` in the system temporary directory (on Windows, open `%TEMP%` in File Explorer); this file can be read while QGIS is unresponsive.

To create a job from a new road, utility, or easement, first have an administrator run `sql\create_job_lines.sql` on the jobs database after a backup, and grant the QGIS database role the necessary table and sequence privileges. **Every run replaces both line tables and deletes all existing shared lines and job links; it also removes their grants. Existing jobs remain but lose these associations.** Reload the plugin, choose Line/Polyline, Draw New, and the feature type, enter an optional name, and draw the line. The line is saved for reuse before the job confirmation; it remains saved if job creation or editing is cancelled. Choose Select Existing to reuse saved utilities and easements; for roads, choose Saved New Roads rather than Maine NG911 Roads. Freehand-select one or more features and use Select Additional Feature(s) to add another selection. The plugin adds filtered `sGIS New Roads`, `sGIS Utilities`, and `sGIS Easements` layers when needed; save the QGIS project to retain them. Selected lines are linked to the saved job in `public.job_lines` and are not deleted when the job is cancelled. Shared road jobs use `road_35ft`; utility and easement jobs use `line_35ft`. Both use the same 35-foot corridor and abutter rules as existing roads. The combined nonempty names are used for `locus_addr`, or a generic feature name if none are named. If a link or later calculation fails, check the saved job and linework before retrying. Changing a shared line later does not automatically update existing job corridors.

Parcel-based jobs record source parcel `gid` values in `public.job_parcels` after the job is saved. When the form is accepted, abutters are generated directly from parcels intersecting a 35-US-survey-foot buffer in ESRI:102683. Parcel jobs exclude their recorded source parcels; freehand polygon jobs (`object_type` is `poly`) do not exclude any parcels. A job marked freehand, `road_35ft`, or `line_35ft` with recorded source parcels must be reconciled before generation. The search area appears as a temporary red map outline during generation and is removed when generation finishes or fails; no buffer layer is saved. New abutters store `job_id` and `parcel_id` and populate legacy reference fields. Automatic generation retains existing abutters without regenerating them. Generate Abutters for Selected Job requires exactly one selected job, retains existing abutters and adds missing parcels; existing abutters without `parcel_id` must be reconciled first to avoid duplicates. Clear parcel and abutter layer filters and save or discard PostgreSQL layer edits before generation. Save the QGIS project to retain the Job Abutters relationship. Other job types without recorded source parcels cannot generate new abutters until their source parcel associations are recorded. If recording source parcels fails, the job remains saved and must be reconciled before retrying.

The existing `public.supplementals` table was migrated and legacy columns were subsequently removed. **Do not rerun** `sql\create_supplementals.sql` (it deletes the table and its contents) or `sql\migrate_supplemental_fields.sql` (it requires the removed legacy columns). To restore ZIP storage, back up the database, save or discard QGIS edits, run `sql\add_supplemental_zipcode.sql`, and reload the supplemental layer fields. New supplementals obtain town and county from intersecting `Maine Towns and Townships (METWP24P)` features and ZIP and locus addresses from `Maine NG911 Addresses`. Distinct values are sorted and combined; when multiple parcels are selected, the user selects or enters one locus address instead. If no address or ZIP is found, the existing pasted value is retained and a warning is logged. Area in acres and perimeter in linear US survey feet are measured in ESRI:102683 and rounded to two decimals, as for jobs. Both source layers must be valid and unfiltered. Existing supplementals are not recalculated. The regular creation workflow saves the feature before these calculations; if they fail or address selection is cancelled, the supplemental remains saved and must be reviewed before retrying. Ambiguous historical PLS number/date values require manual review. The form uses `planbook_page` for deed and plan book/page and a separate `map_number`. Save or discard pending edits, restart QGIS to reload the plugin, then run `from sgis_plugin.sgis_supplemental_sample import setup_supplementals_layer; setup_supplementals_layer(iface)` in the QGIS Python Console and save the project. This configures `forms\supplemental_custom.ui`, a dark two-tab custom Qt Designer form. Its initializer manages field visibility and date-widget presentation; QGIS handles field editing without layer scans or form-wide synchronization. Hidden values are retained. Older supplemental and import workflows may still require integration with the new schema. Verify creation, form behavior and numbering in the live project.

Parcel-based supplementals automatically union multiple selected parcels and concatenate their `map_bk_lot` values with commas. Other pasted attributes come from one parcel; location and measurements are recalculated as described above. The destination must support the merged geometry and have enough space for the combined labels. Save or discard supplemental layer edits before creation.

To configure the replacement dark job form when needed, save or discard jobs edits, select the jobs layer, and run `from sgis_plugin.form_initializers.sgis_job_form import configure_job_form; configure_job_form(iface.activeLayer())` in the QGIS Python Console. This explicitly restores the custom UI layout from `forms\jobs_custom.ui`; save the QGIS project afterward. The initializer resolves the enclosing QGIS attribute form when QGIS supplies the inner Designer widget. During parcel pasting, QGIS may open its generated attribute-correction dialog with custom UIs disabled; that dialog keeps QGIS's controls, and custom contact validation runs on the final job-details form instead. Close existing job forms before reconfiguring and reopen afterward. The form covers the current jobs fields and shows related contacts from `contacts` and `job_contacts`. Role dropdowns allow existing roles from both layers or a new typed role; linking defaults to the chosen contact's default role. Create Contact saves the new contact and its job link together immediately in PostgreSQL, independently of the QGIS edit sessions; both remain saved if the job form is cancelled. Save or discard pending `contacts` and `job_contacts` edits before using Create Contact. Database defaults apply to other contact and link fields; QGIS layer default expressions do not. Open Contacts remains available to create or edit records separately. Link Existing, Set CLIENT, Edit Job Role and Unlink stage changes in the `job_contacts` edit session; save or discard those edits in QGIS. Cancelling the job form does not necessarily discard contact-link edits; shared transactions may save or discard layers together. Clear filters on both contact layers before managing links. The original form initializer `legacy\form_initializers\jobs_form_init.py` is not used by this replacement.

When the jobs layer is active, Search by Value opens a dedicated dark search window. Choose a jobs or contacts field and enter a case-insensitive partial or exact value; matching jobs are selected. Contact searches use the `job_contacts` layer to link `contacts.contact_id` to `jobs.job_id`. Suggestions are limited to 1,000 values, but searches are not. Existing jobs, contacts, and job_contacts layer filters still apply. The normal attribute form is unchanged. Other active layers continue to use their existing search form.

The supplemental number field is `supp_number`; jobs still use `job_number`. After renaming the database column, review the live `public.sgis_supplemental_number()` function: PostgreSQL does not automatically rewrite PL/pgSQL record-field references. If it still uses `NEW.job_number` or `OLD.job_number`, back up the database and review `sql\update_supplemental_number_trigger.sql` before running it. The script updates the existing function, not the table or sequences, and stops if other old-name references need manual review. Review dependent database objects and project-specific expressions, labels, styles, and other clients separately. Reload the supplemental layer's fields and rerun the form setup above, then save the project. The legacy `QML\supps_std.qml` and `legacy\forms\supplementals.ui` are not used by the current custom form and still reflect the old schema; do not apply them without updating them first.

## Job output folders

Print outputs use the selected job. If no single job is selected, click **OK** in the selection prompt, then click a job on the map. Confirm its job number with **Generate Output** to continue, choose **Select Another Job**, or **Cancel**. Press Esc or switch map tools to cancel map selection. Selection respects the jobs layer filter. **Generate ALL Outputs** waits for selection and confirmation before starting.

Print outputs show an on-screen busy progress bar with the current output or processing stage. Generate ALL Outputs reuses one progress window. It closes when the workflow returns, is cancelled through an existing prompt, or fails. The bar is indeterminate, not an estimated percentage; synchronous rendering can pause its animation. Exports cannot be interrupted from the progress window.

MapView and SiteMap load only print symbology, labels and rendering settings; print QML cannot replace attribute forms or field widgets. Both restore the original layer styles, copied form settings, selections, visibility and map extent after success, cancellation or failure. Cleanup clears jobs, parcels and abutters filters rather than restoring previous filters, and logs each cleared layer. Other layer filters are unchanged. MapView removes only its own temporary output layer. Cleanup does not apply standard styles or restore retired forms.

SiteMap enables the `IMAGERY` and `State Orthos` groups when present. Missing imagery groups produce a warning; generation continues with the available layers.

If an earlier output replaced the current jobs form, select the jobs layer, save or discard its edits, and run `from sgis_plugin.form_initializers.sgis_job_form import configure_job_form; configure_job_form(iface.activeLayer())` in the QGIS Python Console, then save the project. This reinstalls the plugin's current jobs form, not a different project-specific form.

MapView creates the dated Contacts workbook when missing, using the job's `job_contacts` links and current `contacts` fields. Existing workbooks are reused. Print Contacts uses the same generator. Clear filters on contacts and job_contacts before generation; missing linked records or required fields stop the output with an error. The final `<job>_MapView&Contacts_<date>.pdf` contains two pages: MapView first, Contacts second. Contacts are scaled to one printed page. If either source PDF is not one page, merging stops and intermediate files are retained.

MapView Contacts uses the same hidden Excel session as MapTable. Workbooks close immediately; Excel stays available for reuse and quits after two idle minutes, plugin unload or QGIS exit. This defers the shutdown delay rather than eliminating it; failed Excel conversions close the session immediately.

MapView logs per-step elapsed seconds to the **sGIS** message log: data lookup, contacts workbook check/generation, styles/filters, memory copy, layout setup, map PDF rendering, layout resource release, contacts Excel startup (when needed), workbook open/print setup/render/close, PDF merging, individual intermediate-file deletions and map-state restoration. Rendering resources are released before file cleanup. Failed deletions log the filename and do not prevent cleanup of the other files. Prompt wait times are logged separately; the total includes prompts. Each stage logs its start, and exceptions mark its timing as interrupted.

Loading or reloading the plugin reapplies jobs/abutters symbology and labels from the last saved QGIS project (`.qgs` or `.qgz`), matched by layer ID. Unsaved style changes on those layers are replaced; forms, filters and other layers are retained. Save intended styles before reloading, but do not save temporary print styles after a failed output. Missing saved layers or unreadable projects produce a warning.

The first job-specific output prompts you to browse to an existing jobs root. The selection is saved in the current QGIS profile and reused for later outputs. Change it with **surveyorGIS > Utilities > Set Jobs Root Folder**. The old `jobsPath` in `config.json` is not used for job outputs. If the saved root is unavailable, the plugin asks for another; cancelling stops the output. Select the root above the year folders, not an individual job folder.

The plugin creates missing folders under `<root>\20YY\<job_number>`, including `Job_Info`, `GIS`, `dwg`, `From_Others`, `prints`, `research` and `survey\360Pano`. Existing files are retained, including any existing `coords.cmd`. Estimates reports and Potree web publication still use their separate configured paths.

Potree export locates `PotreeConverter.exe` in the running QGIS installation's `bin\converter` or `bin` folder, then falls back to the configured `potreeConverter` path. The resolved executable is logged. If missing, export stops before removing existing point-cloud output and reports the searched paths. PotreeConverter must be installed separately if absent. Output is generated in the job's `survey` folder: `<page>.html` and `pointclouds\<page>`, with panoramas, PLY, OBJ and contours added there. After generation, the point-cloud folder is copied to the existing configured `wwwRootFolder` (updating existing files), followed by the HTML page. After both web copies succeed, the generated job-folder point-cloud folder and HTML page are deleted, with cleanup shown in progress. Original panoramas, LAS, PLY, OBJ and GIS sources are retained. Failed or cancelled publication skips this final cleanup; cancellation during cleanup may leave some local output. Previous job-folder point-cloud output is also removed before regeneration. The live page is not changed during conversion, but publication is not atomic and failed copies can leave partially updated web output. One busy progress window remains open through folder preparation, cleanup, conversion, supporting-file copies and final publication. Copy stages show the destination, current filename, bytes copied, transfer rate, percentage and estimated time remaining for that copy stage. The estimate uses average measured throughput after scanning the source size; it can fluctuate with network speed and excludes later stages. Finalization remains below 100% until the copy completes. Source/destination paths and completion times are logged in sGIS. File copies and cleanup run on a file-only worker so the bar remains responsive; the converter console is suppressed. The compact progress window shows only the current console message/status, elapsed time and time since the last output, without a scrolling history. Partial lines and carriage-return updates appear without waiting for a newline. Silence is reported explicitly; converter-side buffering can still delay messages, and the busy bar is not proof of processing progress. Full converter output is captured in the sGIS log; failures show the exit code and diagnostics. Conversion and cleanup remain indeterminate; only file copies show measured percentage completion. Potree's Cancel button (or Escape) stops the converter or cancels copying between 1 MB chunks. A copy uses a temporary file beside its destination and replaces the destination only when complete; cancellation removes the temporary file. Completed files remain, so cancelled publication can leave mixed old/new web output; rerun to finish. Cancellation during cleanup waits for the current deletion to finish, and blocked filesystem I/O must return before cancellation can complete. Other output workflows remain non-cancellable.

## Folder face output

Before using the updated job form or folder face, back up the jobs database, save or discard QGIS edits, review and run `sql\add_job_folder_label_fields.sql`, then reload the jobs layer fields. The script adds missing folder type, job type, `job_subtype`, due date, and folder contact columns; existing jobs are not populated. An existing `jobs."jobSubtype"` column is renamed to `job_subtype`; if both exist, reconcile them before running. Review dependent scripts, styles, expressions, and clients for the old name. The script adds a foreign key to `public.contacts.contact_id`. Check existing columns and permissions before running it. Select the jobs layer and rerun `from sgis_plugin.form_initializers.sgis_job_form import configure_job_form; configure_job_form(iface.activeLayer())` in the QGIS Python Console; save the project. Restart QGIS or reload the plugin first to load the updated Python code.

The job form tabs are ordered **Contacts and Job**, **Location and Geometry**, **Folder Face Label**, then **YellowSheet**. The **Folder Face Label** tab contains folder name, folder type, job type, subtype and due date. Its **Folder Name** selector lists only contacts linked to that job. Use **Link Existing** or **Create Contact** first; choices refresh after contact changes (or **Refresh**). Selecting a name updates a hidden, bound `folder_contact_id` editor so QGIS validation and saving receive the selected contact ID, not a separate `folder_name` text value. Validation converts the form's text ID to the contact key's type; refreshing preserves the selected name. After updating from older forms, rerun `configure_job_form` to configure this editor, then reopen the form. Unlinked folder contacts must be replaced before saving or generating a label. The selector is available in both current and compatibility job forms. Enter the folder type, job type, subtype and due date. Also provide the job number, locus address, town and map/book/lot. Job Details appears first with compact scrolling notes (48-64 px), followed by a compact scrolling contacts table (120-160 px) and a two-row action bar. Set CLIENT uses the standard button styling. The primary contact is designated **CLIENT**, shown first in bold green with a green name/email/phone summary. Use **Set CLIENT** (formerly Set Primary) before accepting the form; this still updates `job_contacts.is_client`, not the contact's job role. Missing or multiple clients are flagged in the summary. The folder name and primary contact can differ; the label prints the primary as `c/o` in that case. Folder names follow contact-name changes because the job stores the contact ID. Contact-link edits remain staged in `job_contacts`; save them in QGIS as described above. Existing job creation still saves the feature before opening its form to obtain its job number; the form requires these details on acceptance. This validation applies to the configured custom form, not direct database edits or other QGIS editing surfaces.

If folder-label details or a primary contact are missing, the output opens the selected job form. Complete and accept it to save the job and contact edits and continue generating the label. Save or discard existing edits and stop editing PostgreSQL layers before starting this correction to avoid committing unrelated transaction-group edits. Cancelling leaves any staged edits for you to save or discard. If a save fails, earlier layer changes may already be saved; review all edits before retrying. Schema and layer configuration errors must be resolved separately.

The folder face uses `templates\folder_face.xlsx`, a copy of the `face` worksheet from `GIS_templates.xlsx`. Edit its formatting in Excel, but keep the worksheet name `face` and the existing input cells (`A1`, `B1`, `A2`, `A3`, `A6`, `A7`, `A10`, `A12`, `A15`, and `A20`). The plugin saves a separate dated workbook in the job's `Job_Info` folder; it does not modify the template. Changes to the old workbook's `face` sheet no longer affect this output. Other outputs continue to use their existing templates. Check the generated workbook and its print preview after editing the template; `openpyxl` may not preserve every Excel feature.

## Folder label output

**Print Folder Label** is separate from **Print Folder Face Label**. It opens the original label-stock dialog: select how many of the seven labels have been used, then click **OK**. The output uses `templates\folder_label.xlsx` (`label` sheet), copied from the original workbook. Keep its page setup and two-line input positions at `A1/A2`, `A4/A5`, `A7/A8`, `A10/A11`, `A13/A14`, `A16/A17`, and `A19/A20`; stock positions fill from the bottom upward as before. Seven used labels requires a new sheet.

The first line prints the linked folder contact's name and map/lot; the second prints the locus address, town and job type. Current folder-contact validation applies. Output remains `<job_number>_FolderLabel_<date>.xlsx` in the job's `Job_Info` folder. The source template is not modified. Folder labels remain excluded from **Generate ALL Outputs**.

## YellowSheet output

Review and run `sql\add_job_yellowsheet_fields.sql` after the folder-label migration, then reload the jobs and contacts layer fields. Back up the database and save or discard QGIS edits first. The script adds nullable columns only; it does not populate them, change existing column types, or migrate legacy contact data.

- **Jobs:** `rev_no`, `lowtide` (boolean for new columns), `lowtide_hrs`, `zdistrict`, `date_recorded`, `recorded_by`, `planbook_page`, `job_desc`.
- **Contacts:** `contact_addr`, `phone_mobile`, `phone_home`, `phone_work`, `extension`, `email_secondary`. Mailing address and phone/email details come from the primary contact; mobile falls back to its existing `phone`, and primary email uses `email`. Job role uses the primary job-contact link, then the contact's default role.
- **Names:** use the linked folder-name contact and primary contact, not legacy jobs name columns. MapTable also resolves its heading and locus-row folder name through the linked folder contact; it does not require `jobs.folder_name`.
- **MapTable abutters:** only missing parcel abutters are added. Existing records and manual edits are retained, and all job abutters are printed. Clear parcels/abutters layer filters and save or discard abutters edits before printing.
- **Related work:** job and abutter lookups use jobs and supplementals only; the retired plans layer is excluded. MapTable repairs each source layer's geometry once per output and reuses it across both searches and all abutters. The temporary cache is not reused by later outputs; intersection rules and sorted results are unchanged.
- **PDF rendering:** `openpyxl` fills the workbooks without a visible application. MapTable's YellowSheet and MapTable PDF conversions reuse one isolated hidden Excel instance between batches; installed Excel is still required. After a successful batch, Excel stays available for two minutes of inactivity, then closes gracefully. It also closes on export failure, plugin unload or QGIS exit; idle shutdown still briefly occupies the QGIS main thread. Each workbook is opened read-only and closed after rendering, with macros, events, link updates and screen updates disabled. Formula calculation and print settings are retained. Existing Excel windows are not reused or closed. The sGIS log separates workbook generation, Excel startup, workbook opening, PDF rendering, workbook closing and Excel shutdown timings.
- **Date:** `date_due` replaces the received-date entry at the top; the duplicate due-date row is cleared in generated workbooks. No `date_requested` column is needed. The source template is unchanged.

Missing columns are reported before export; nullable optional values print blank. Rate cells remain blank as before. The current job form has a **YellowSheet** tab for these job fields, with a nullable low-tide checkbox and recording-date calendar. The current contact form includes mailing address, all phone numbers, extension and both emails; **Create Contact** in the job form also accepts these details. **Open Contacts** opens the contacts table; use its form view to edit an existing contact, save, then **Refresh** the job's contacts.

After applying the migration and reloading both layers' fields, restart QGIS, stop editing jobs and contacts, and run in the QGIS Python Console:

```python
from qgis.core import QgsProject
from sgis_plugin.form_initializers.sgis_job_form import configure_job_form
from sgis_plugin.form_initializers.sgis_contact_form import configure_contact_form
configure_job_form(QgsProject.instance().mapLayersByName('jobs')[0])
configure_contact_form(QgsProject.instance().mapLayersByName('contacts')[0])
```

Save the project to retain the form configuration. Only the current forms in `forms\` are updated; legacy and compatibility forms are unchanged. Review generated Excel formatting and print preview after reloading the plugin.

## File organization and compatibility

- `forms\` contains the current custom job, contact and supplemental forms and the plugin's existing dialog forms. `form_initializers\` contains their configuration helpers and the job/supplemental controllers. `modules\` contains the current jobs search dialog. Other plugin modules remain at the root; this is a staged reorganization, not a complete migration.
- The former root `sgis_job_form.py`, `sgis_supplemental_form.py`, and `sgis_job_search.py` compatibility imports are archived under `legacy\`. Projects still pointing to the former root initializer files must be reconfigured using the setup instructions above, then saved. `UI\jobs_custom.ui` and `UI\supplemental_custom.ui` remain as compatibility copies for existing project paths; they are not automatically synchronized with the copies in `forms\`.
- `legacy\tests\` holds the test-named form and generated PyQt5 code formerly in `UI\`. `legacy\modules\` holds older module copies, generated buffer code, and `.bak` backups. `legacy\snippets\python` holds the former root-level loose snippets. These files are retained for review, not loaded by the current plugin; external projects or scripts referring to their old locations will need updating. Archived code may contain obsolete paths and dependencies.
- `legacy\forms\` holds older job, supplemental and other unreferenced `UI\` forms, together with copies of their relative image and resource files. `legacy\form_initializers\` holds older initializers. Their previous `UI\` paths no longer exist. Projects using those paths must be reconfigured or updated explicitly; archived files may still contain obsolete absolute resource paths. `UI\contacts.ui`, `UI\plans.ui` and the current custom compatibility forms remain in `UI\`. The cleaned QML styles use generated form layouts; applying a full style may replace the layer's configured form. Saved projects may still contain old paths. `sgis_supplemental_sample.py` includes the currently documented setup function despite its name. `tests\test_new_job_creation.py` is a test suite, not disposable test data. No files have been deleted.

## Change history

Changes below are listed in the order they were made during this job-creation work. Append future changes instead of replacing earlier entries.

1. Save a newly created job before reopening its form so the database trigger can assign its number.
2. Track the pasted parcel job through saving rather than selecting the feature with the highest ID; keep the saved job when its edit form is cancelled.
3. Log successful job creation and saving, use the `job_Number` field for the parcel job number, and log cancellation.
4. Activate the Identify Features tool after job creation.
5. Clear the initial parcel selection, accumulate additional selected parcels, and merge them when creating the job.
6. Merge parcel geometries automatically and concatenate `map_bk_lot` values; retain other attributes from one parcel.
7. Rename standalone `Parcels` layer references to `parcels`.
8. Remove sequence rewinding from job moves, track newly pasted features through commit, and scope cancellation cleanup to workflow-created features and edit sessions. A move still creates a replacement job and consumes a sequence value; it does not preserve the original database feature identity.
9. Keep the active tool's native cursor during job editing unless an application wait cursor is active; temporarily replace a wait cursor with an arrow.
10. Ensure job-creation cancellation cleanup runs before looking up the job number, and use `job_Number` for job-creation logging.
11. Start layer editing before activating freehand polygon capture so the drawing tool remains active until the feature is saved.
12. Start the job form's edit sessions in an order that accommodates jobs and contacts entering edit mode together, and report attribute-save failures instead of silently continuing.
13. Use the jobs layer's `zip` field in job creation, job imports, and map-table output; preserve `zipcode` references for parcels and supplementals.
14. Rename the object type field from `objectType` to `object_type` in creation, job moves, and job and supplemental forms.
15. Rename `job_no` and `job_Number` field references to `job_number` in plugin code, forms, and styles. The corresponding database and layer fields must also be renamed separately.
16. Identify the temporary abutter buffer feature explicitly instead of assuming a paste selection, and report the underlying error location during job creation.
17. Undo change 16; the reported error occurred because the abutters layer did not yet exist.
18. Use the jobs layer's `id` instead of `sid` for abutters, contact relationships, job imports, outputs, and moves.
19. Correct the jobs identifier from `id` to `job_id` in those workflows and the jobs style and relationship metadata.
20. Record source parcel gids for new parcel jobs and generate linked abutter features directly, retaining existing abutters and legacy reference fields.
21. Stop clipboard-based abutter generation for jobs without recorded source parcels and report how to reconcile the missing associations.
22. Verify saved source-parcel associations and the job identity before generating abutters, reporting expected and actual parcel gids if verification fails.
23. Read source-parcel associations directly through the jobs layer's PostgreSQL connection rather than filtering a temporary composite-key layer.
24. Use ESRI:102683 for the abutter buffer and identify any invalid layer or buffer coordinate system in the error message.
25. Create abutter features using the active edit session's fields and report provider and field diagnostics when an insertion fails.
26. Show the abutter search buffer as a temporary outlined layer, including for jobs whose existing abutters are retained.
27. Increase the abutter search buffer to 45 US survey feet and stop creating the temporary buffer layer.
28. Display the search buffer as a temporary map outline during generation and remove it when generation finishes or fails.
29. Increase the abutter search buffer to 50 US survey feet.
30. Allow Generate Abutters for Selected Job to retain existing records and add missing parcel abutters, reporting records that need parcel identification.
31. Generate abutters for freehand polygon jobs using the same buffer, without excluding parcels.
32. Consolidate abutter generation and parcel association helpers into the existing abutters module.
33. Reduce the abutter search buffer to 35 US survey feet.
34. Use the QGIS layer name `Maine NG911 Roads` in job creation, CAD, output, and search workflows.
35. Create existing-road jobs as 35-foot road corridors and generate abutters from all intersecting parcels.
36. Remove the obsolete `supp_type` jobs-field requirement from existing-road creation.
37. Log existing-road job creation stages to help diagnose stalls.
38. Persist road job stage diagnostics to the temporary directory so they are readable if QGIS becomes unresponsive.
39. Calculate and save the WGS 84 centroid of a road-job polygon in `lat_lon`.
40. Calculate and save the job geometry centroid for other new and imported jobs as well.
41. Set new and imported job town and county from all intersecting Maine boundary features.
42. Use the `Maine ZIP Code Areas` layer for the line and freehand job ZIP lookup.
43. Use intersecting Maine NG911 address points for parcel-job locus addresses, retaining the existing address if none intersect.
44. Set new and imported job state to ME for intersecting Maine towns and combine all intersecting ZIP codes.
45. Use ZIP codes from intersecting Maine NG911 address points, retaining the existing job ZIP when none are available.
46. Get job county values from the intersecting town and township features.
47. Correct the town layer name to `Maine Towns and Townships (METWP24P)`.
48. Measure new jobs in square and linear US survey feet and provide an explicit existing-job recalculation.
49. Store and display job perimeter using `perimeter` instead of `sPerimeter`.
50. Calculate job area in acres, rounding area and perimeter to two decimal places.
51. Display job-form perimeter values to two decimal places without changing stored values merely by opening the form.
52. Format area and perimeter to two decimal places in the external job form initializer.
53. Allow freehand selection of multiple road features, merge their centerlines into one job corridor, and combine distinct road names.
54. Add a PostgreSQL/PostGIS setup script for a job-owned road, utility, and easement line table; plugin integration is not yet implemented.
55. Revise the unexecuted setup script to allow shared lines through a job-to-line link table; future integration will use a 35-foot corridor for each line type.
56. Create and reuse shared road, utility, and easement lines for 35-foot corridor jobs, link them to jobs, and generate corridor abutters.
57. Make the line-table setup script replace both tables on each run, deleting their contents and requiring grants to be reapplied.
58. Supply the shared line type and name before QGIS inserts a drawn feature, including with PostgreSQL transaction mode.
59. Prompt for one selected or manually entered locus address when creating a job from multiple parcels.
60. Draft a supplemental table and per-type numbering scheme; creation workflow and form integration remain incomplete.
61. Add a QGIS Console helper to configure the supplied supplemental form and create a sample from one selected parcel.
62. Use Qt 6 dialog APIs for parcel-based plan selection and disconnect its selection handler when the workflow finishes or is cancelled.
63. Remove the supplemental form's test type selector; continue updating the layout from the actual supplemental type.
64. Configure the supplemental helper to use the supplied v3 form and initializer.
65. Rename the supplemental perimeter field in the v3 form and provide a non-destructive database migration; apply `sql\rename_supplemental_perimeter.sql` and reload the layer before using the updated form.
66. Keep deed book/page and plan book/page in the shared `planbook_page` field. The broader supplemental unique-field redesign is still pending; the v3 form also currently reuses this field for map numbers.
67. Prepare a non-destructive supplemental field migration and a single QGIS-native, type-conditional form without a Python initializer; see the migration and setup instructions above.
68. Arrange the native supplemental form in two tabs and restore v3-inspired dark styling using a styling-only initializer.
69. Replace the native supplemental form with a custom Qt Designer form and visibility-only initializer; retain distinct field bindings and null dates.
70. Restore supplemental ZIP storage and calculate supplemental town, county, ZIP, locus address, area and perimeter using the same boundary, address and measurement rules as jobs.
71. Use the shared road, utility and easement line layers for supplemental line creation instead of requiring legacy `new_roads`, `utilities` or `easements` layers.
72. Suppress the initial freehand supplemental capture form, then save the feature and open its configured supplemental form for editing.
73. Configure the standard supplemental form before freehand capture, set its type before insertion, and defer form restoration until the capture command completes.
74. Refresh the supplemental form with scrollable sections and date-only calendar controls; the date clear button retains NULL support.
75. Initialize supplemental field visibility from the feature type and update it when the type selection changes.
76. Repack visible supplemental fields within each section as the type changes, preserving full-width fields and hiding empty sections.
77. Use `supp_number` for supplemental records while retaining `job_number` for jobs; provide a reviewable update for the numbering trigger.
78. Give newly created line-based supplemental buffers rounded ends and smoother curves; their existing 5-meter buffer distance is unchanged.
79. Remove plan creation, editing, moving and deletion from the plugin menus; retain jobs, supplementals and existing plan data.
80. Update supplemental and feature deletion dialogs and cursor overrides for Qt 6, and use `supp_number` when moving a selected supplemental.
81. Keep job edit selection handling scoped to the jobs layer and open the chosen job by feature ID; avoid toggling transaction-group layers out of editing.
82. Automatically merge selected supplemental parcels and concatenate their `map_bk_lot` values.
83. Use the Qt 6 event loop API when waiting for the search form.
84. Disable the layer's form initializer during Search by Value and restore its original form configuration afterward.
85. Stop applying the obsolete `supp_type` filter to jobs after Search by Value.
86. Add a dedicated dark jobs search for job and related contact fields without changing the attribute form.
87. Resolve contact search matches through `job_contacts` rather than an obsolete direct jobs reference.
88. Add a replacement job form for the current jobs schema, with a related contacts table and explicit setup action.
89. Verify contact-link foreign-key targets and committed job and contact records before staging a new link.
90. Preserve the selected job and contact IDs when creating links, including additional contacts for the same job.
91. Offer previous and custom contact roles when creating contacts or linking and editing job contacts.
92. Save a newly created contact and its job link together without committing unrelated QGIS edits.
93. Organize current custom forms and their initializers, retaining old project paths and flagging files for review.
94. Move identified archival test files, module copies, backups and snippets into categorized `legacy\` folders.
95. Archive the older job and supplemental forms and initializers; projects using their former paths need reconfiguration.
96. Archive remaining unreferenced older UI forms and associated scripts; retain contact, plan and custom compatibility paths.
97. Archive the former root compatibility imports and remove the job form setup menu action.

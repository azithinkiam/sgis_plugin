# surveyorGIS Changelog

Changes are listed newest first. Historical numbered headings identify individual changes, not release versions.

## 4.4.0.09
- Style the abutters preview with unlabeled parcel outlines and available Maine NG911 road context, highlighted subject and abutter labels, a north indicator and a feet scale for projected maps. Project layer styles are unchanged.
- Color the job status dropdown by tracker column, including pink for CAD, orange for Nick review, and yellow for invoicing. All status options have bullets; other columns default to blue.

## 4.4.0.08
- Display and edit linked `job_status.highlighted_col` in the job form, with uppercase status labels and dynamically populated choices.
- Save status edits when Edit Job is accepted and discard them on cancellation, protecting pre-existing edit sessions. Disabled mode and automatic transaction groups are supported; buffered groups are not.
- Speed up job form loading by avoiding duplicate refreshes and fetching only linked contacts.

## 4.4.0.07
- Migrate saved form paths to `gui\forms` on startup and project load, and archive the obsolete `gui\UI` folder. Save migrated projects after checking their forms.

## 4.4.0.06
- Bundle the BRS LiDAR Pipeline in sGIS, with a Utilities menu entry and selected-job number prefill; a separate LiDAR QGIS plugin is not required.
- Isolate each LiDAR run in its own folder alongside the source to protect existing files. LAStools and applicable GDAL tools remain external prerequisites.

## 4.4.0.05
- Fix parcel form tab labels and place parcel identification in the details tab; show linked jobs and supplementals in their respective tabs.

## 4.4.0.04
- Show all available parcel attributes in a scrollable, read-only details tab while retaining related-work tabs and fitting standalone forms to the screen.

## 4.4.0.03
- Use available destination parcel locus addresses during job and supplemental moves; prompt for an address when none are available, with cancellation before saving.

## 100
- Split the README into a high-level summary and separate changelog, and incremented the plugin version.

## 99
- Added startup migration and corrected console guidance for legacy custom-form UI and initializer paths.

## 98
- Reorganized runtime code into core, exporters, GUI, resources, and tools packages.

## 97
- Archive the former root compatibility imports and remove the job form setup menu action.

## 96
- Archive remaining unreferenced older UI forms and associated scripts; retain contact, plan and custom compatibility paths.

## 95
- Archive the older job and supplemental forms and initializers; projects using their former paths need reconfiguration.

## 94
- Move identified archival test files, module copies, backups and snippets into categorized `legacy\` folders.

## 93
- Organize current custom forms and their initializers, retaining old project paths and flagging files for review.

## 92
- Save a newly created contact and its job link together without committing unrelated QGIS edits.

## 91
- Offer previous and custom contact roles when creating contacts or linking and editing job contacts.

## 90
- Preserve the selected job and contact IDs when creating links, including additional contacts for the same job.

## 89
- Verify contact-link foreign-key targets and committed job and contact records before staging a new link.

## 88
- Add a replacement job form for the current jobs schema, with a related contacts table and explicit setup action.

## 87
- Resolve contact search matches through `job_contacts` rather than an obsolete direct jobs reference.

## 86
- Add a dedicated dark jobs search for job and related contact fields without changing the attribute form.

## 85
- Stop applying the obsolete `supp_type` filter to jobs after Search by Value.

## 84
- Disable the layer's form initializer during Search by Value and restore its original form configuration afterward.

## 83
- Use the Qt 6 event loop API when waiting for the search form.

## 82
- Automatically merge selected supplemental parcels and concatenate their `map_bk_lot` values.

## 81
- Keep job edit selection handling scoped to the jobs layer and open the chosen job by feature ID; avoid toggling transaction-group layers out of editing.

## 80
- Update supplemental and feature deletion dialogs and cursor overrides for Qt 6, and use `supp_number` when moving a selected supplemental.

## 79
- Remove plan creation, editing, moving and deletion from the plugin menus; retain jobs, supplementals and existing plan data.

## 78
- Give newly created line-based supplemental buffers rounded ends and smoother curves; their existing 5-meter buffer distance is unchanged.

## 77
- Use `supp_number` for supplemental records while retaining `job_number` for jobs; provide a reviewable update for the numbering trigger.

## 76
- Repack visible supplemental fields within each section as the type changes, preserving full-width fields and hiding empty sections.

## 75
- Initialize supplemental field visibility from the feature type and update it when the type selection changes.

## 74
- Refresh the supplemental form with scrollable sections and date-only calendar controls; the date clear button retains NULL support.

## 73
- Configure the standard supplemental form before freehand capture, set its type before insertion, and defer form restoration until the capture command completes.

## 72
- Suppress the initial freehand supplemental capture form, then save the feature and open its configured supplemental form for editing.

## 71
- Use the shared road, utility and easement line layers for supplemental line creation instead of requiring legacy `new_roads`, `utilities` or `easements` layers.

## 70
- Restore supplemental ZIP storage and calculate supplemental town, county, ZIP, locus address, area and perimeter using the same boundary, address and measurement rules as jobs.

## 69
- Replace the native supplemental form with a custom Qt Designer form and visibility-only initializer; retain distinct field bindings and null dates.

## 68
- Arrange the native supplemental form in two tabs and restore v3-inspired dark styling using a styling-only initializer.

## 67
- Prepare a non-destructive supplemental field migration and a single QGIS-native, type-conditional form without a Python initializer; see the migration and setup instructions above.

## 66
- Keep deed book/page and plan book/page in the shared `planbook_page` field. The broader supplemental unique-field redesign is still pending; the v3 form also currently reuses this field for map numbers.

## 65
- Rename the supplemental perimeter field in the v3 form and provide a non-destructive database migration; apply `sql\rename_supplemental_perimeter.sql` and reload the layer before using the updated form.

## 64
- Configure the supplemental helper to use the supplied v3 form and initializer.

## 63
- Remove the supplemental form's test type selector; continue updating the layout from the actual supplemental type.

## 62
- Use Qt 6 dialog APIs for parcel-based plan selection and disconnect its selection handler when the workflow finishes or is cancelled.

## 61
- Add a QGIS Console helper to configure the supplied supplemental form and create a sample from one selected parcel.

## 60
- Draft a supplemental table and per-type numbering scheme; creation workflow and form integration remain incomplete.

## 59
- Prompt for one selected or manually entered locus address when creating a job from multiple parcels.

## 58
- Supply the shared line type and name before QGIS inserts a drawn feature, including with PostgreSQL transaction mode.

## 57
- Make the line-table setup script replace both tables on each run, deleting their contents and requiring grants to be reapplied.

## 56
- Create and reuse shared road, utility, and easement lines for 35-foot corridor jobs, link them to jobs, and generate corridor abutters.

## 55
- Revise the unexecuted setup script to allow shared lines through a job-to-line link table; future integration will use a 35-foot corridor for each line type.

## 54
- Add a PostgreSQL/PostGIS setup script for a job-owned road, utility, and easement line table; plugin integration is not yet implemented.

## 53
- Allow freehand selection of multiple road features, merge their centerlines into one job corridor, and combine distinct road names.

## 52
- Format area and perimeter to two decimal places in the external job form initializer.

## 51
- Display job-form perimeter values to two decimal places without changing stored values merely by opening the form.

## 50
- Calculate job area in acres, rounding area and perimeter to two decimal places.

## 49
- Store and display job perimeter using `perimeter` instead of `sPerimeter`.

## 48
- Measure new jobs in square and linear US survey feet and provide an explicit existing-job recalculation.

## 47
- Correct the town layer name to `Maine Towns and Townships (METWP24P)`.

## 46
- Get job county values from the intersecting town and township features.

## 45
- Use ZIP codes from intersecting Maine NG911 address points, retaining the existing job ZIP when none are available.

## 44
- Set new and imported job state to ME for intersecting Maine towns and combine all intersecting ZIP codes.

## 43
- Use intersecting Maine NG911 address points for parcel-job locus addresses, retaining the existing address if none intersect.

## 42
- Use the `Maine ZIP Code Areas` layer for the line and freehand job ZIP lookup.

## 41
- Set new and imported job town and county from all intersecting Maine boundary features.

## 40
- Calculate and save the job geometry centroid for other new and imported jobs as well.

## 39
- Calculate and save the WGS 84 centroid of a road-job polygon in `lat_lon`.

## 38
- Persist road job stage diagnostics to the temporary directory so they are readable if QGIS becomes unresponsive.

## 37
- Log existing-road job creation stages to help diagnose stalls.

## 36
- Remove the obsolete `supp_type` jobs-field requirement from existing-road creation.

## 35
- Create existing-road jobs as 35-foot road corridors and generate abutters from all intersecting parcels.

## 34
- Use the QGIS layer name `Maine NG911 Roads` in job creation, CAD, output, and search workflows.

## 33
- Reduce the abutter search buffer to 35 US survey feet.

## 32
- Consolidate abutter generation and parcel association helpers into the existing abutters module.

## 31
- Generate abutters for freehand polygon jobs using the same buffer, without excluding parcels.

## 30
- Allow Generate Abutters for Selected Job to retain existing records and add missing parcel abutters, reporting records that need parcel identification.

## 29
- Increase the abutter search buffer to 50 US survey feet.

## 28
- Display the search buffer as a temporary map outline during generation and remove it when generation finishes or fails.

## 27
- Increase the abutter search buffer to 45 US survey feet and stop creating the temporary buffer layer.

## 26
- Show the abutter search buffer as a temporary outlined layer, including for jobs whose existing abutters are retained.

## 25
- Create abutter features using the active edit session's fields and report provider and field diagnostics when an insertion fails.

## 24
- Use ESRI:102683 for the abutter buffer and identify any invalid layer or buffer coordinate system in the error message.

## 23
- Read source-parcel associations directly through the jobs layer's PostgreSQL connection rather than filtering a temporary composite-key layer.

## 22
- Verify saved source-parcel associations and the job identity before generating abutters, reporting expected and actual parcel gids if verification fails.

## 21
- Stop clipboard-based abutter generation for jobs without recorded source parcels and report how to reconcile the missing associations.

## 20
- Record source parcel gids for new parcel jobs and generate linked abutter features directly, retaining existing abutters and legacy reference fields.

## 19
- Correct the jobs identifier from `id` to `job_id` in those workflows and the jobs style and relationship metadata.

## 18
- Use the jobs layer's `id` instead of `sid` for abutters, contact relationships, job imports, outputs, and moves.

## 17
- Undo change 16; the reported error occurred because the abutters layer did not yet exist.

## 16
- Identify the temporary abutter buffer feature explicitly instead of assuming a paste selection, and report the underlying error location during job creation.

## 15
- Rename `job_no` and `job_Number` field references to `job_number` in plugin code, forms, and styles. The corresponding database and layer fields must also be renamed separately.

## 14
- Rename the object type field from `objectType` to `object_type` in creation, job moves, and job and supplemental forms.

## 13
- Use the jobs layer's `zip` field in job creation, job imports, and map-table output; preserve `zipcode` references for parcels and supplementals.

## 12
- Start the job form's edit sessions in an order that accommodates jobs and contacts entering edit mode together, and report attribute-save failures instead of silently continuing.

## 11
- Start layer editing before activating freehand polygon capture so the drawing tool remains active until the feature is saved.

## 10
- Ensure job-creation cancellation cleanup runs before looking up the job number, and use `job_Number` for job-creation logging.

## 9
- Keep the active tool's native cursor during job editing unless an application wait cursor is active; temporarily replace a wait cursor with an arrow.

## 8
- Remove sequence rewinding from job moves, track newly pasted features through commit, and scope cancellation cleanup to workflow-created features and edit sessions. A move still creates a replacement job and consumes a sequence value; it does not preserve the original database feature identity.

## 7
- Rename standalone `Parcels` layer references to `parcels`.

## 6
- Merge parcel geometries automatically and concatenate `map_bk_lot` values; retain other attributes from one parcel.

## 5
- Clear the initial parcel selection, accumulate additional selected parcels, and merge them when creating the job.

## 4
- Activate the Identify Features tool after job creation.

## 3
- Log successful job creation and saving, use the `job_Number` field for the parcel job number, and log cancellation.

## 2
- Track the pasted parcel job through saving rather than selecting the feature with the highest ID; keep the saved job when its edit form is cancelled.

## 1
- Save a newly created job before reopening its form so the database trigger can assign its number.

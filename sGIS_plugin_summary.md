# sGIS Plugin — Detailed Feature Summary

## Overview
- **Plugin name:** sGIS_plugin
- **Version:** 3.40.1 (02DEC2024)
- **Platform:** QGIS (minimum 3.0, maximum 4.0)
- **Category:** Vector
- **Purpose:** A surveyor-focused QGIS productivity plugin for vector workflows, with custom forms, report/print output generation, CAD export, and job/plan/supplemental data management.

## High-Level Architecture
- **Entrypoint:** `__init__.py` (`classFactory` returns `sgis_menu`)
- **UI Orchestration:** `sgis_menu.py`
  - Builds the **surveyorGIS** top-level QGIS menu and hooks all user actions.
- **Feature Modules:**
  - Jobs: `sgis_jobs.py`
  - Plans: `sgis_plans.py`
  - Supplemental records: `sgis_supps.py`
  - Outputs/print workflows: `sgis_outputs.py`
  - CAD export: `sgis_cad.py`
  - Search: `sgis_search.py`
  - Imports: `sgis_imports.py`
  - Utilities/helpers: `sgis_utils.py`, `sgis_abutters.py`, `sgis_dev.py`, `sgis_potree.py`
- **UI Assets:** `.ui` forms in `UI/` and `forms/`, style templates in `QML/`, and spreadsheets/templates such as `GIS_templates.xlsx`.

## Configuration and Environment
- `sgis_config.py` loads settings from `config.json`.
- Important runtime settings include:
  - PostgreSQL/PostGIS connection info (`dbServer`, `dbPort`, `db`, `dbUser`, `dbPass`)
  - Job/report/output filesystem paths (`jobsPath`, `reportsPath`, `estimatesPath`)
  - Web and Potree settings (`wwwURL`, `wwwRootFolder`, `potreeConverter`)
- This indicates the plugin is tightly integrated with organization-specific infrastructure and naming conventions.

## Feature-by-Feature Breakdown

### 1) New Data Creation Workflows
From **New** menu:

#### 1.1 New Job (Parcel-based)
- Triggered by `newJob()` in `sgis_menu.py`.
- Uses `sgis_newJob_ORIGINAL` (`sgis_jobs.py`).
- Intended for standard parcel-centric job creation.

#### 1.2 New Job (Line/Freehand-based)
- Triggered by `newLPJob()`.
- Uses `sgis_newLPJob` (`sgis_jobs.py`) with LP-style parameters.
- Supports non-parcel workflows for line/freehand capture.

#### 1.3 New Plan (Parcel-based)
- Triggered by `newPlan()`.
- Uses `sgis_newPlan` (`sgis_plans.py`).
- Creates plan records tied to selected spatial/job context.

#### 1.4 New Plan (Freehand)
- Triggered by `newFreehandPlan()`.
- Uses `sgis_newFreehandPlan` (`sgis_plans.py`).
- Supports manually drawn/freehand planning geometry.

#### 1.5 New Supplemental (Parcel-based / Line-Freehand-based)
- Triggered via `setSuppTypeP()` and `setSuppType()`.
- Uses `sgis_supp_dialog` and `sgis_newParcelSupp` (`sgis_supps.py`).
- Supports supplemental records across parcel and LP/freehand contexts.

### 2) Edit and Delete Workflows
From **Edit** and **Delete** menus:

#### 2.1 Edit Job
- `editJob()` -> `sgis_editJob` (`sgis_jobs.py`).

#### 2.2 Edit Plan
- `editPlan()` -> `sgis_editPlan` (`sgis_plans.py`).

#### 2.3 Edit Supplemental
- `editSupp()` -> `sgis_editSupp` (`sgis_supps.py`).

#### 2.4 Delete Feature
- `deleteFeature()` -> `sgis_deleteFeature` (dialog layer).
- Deletes job/plan/supp features from managed layers.

### 3) Outputs / PrintOuts
From **Outputs / PrintOuts** submenu:

#### 3.1 Folder Face Label
- `printFolderLabel()` -> `sgis_printFolderLabel` (`sgis_outputs.py`).
- Produces label-oriented output for folder organization.

#### 3.2 YellowSheet
- `printYellowSheet()` -> `sgis_printYellowSheet`.
- Generates yellow-sheet style report output.

#### 3.3 Folder Label
- Alternate folder label action (same handler path).

#### 3.4 MapTable
- `printMapTable()` -> `sgis_printMapTable` (dedicated module/class).
- Produces tabular map documentation.

#### 3.5 Contacts Output
- `printContacts()` -> `sgis_printContacts`.
- Generates contact list/report artifacts.

#### 3.6 MapView Output
- `printMapView()` -> `sgis_printMapView`.
- Produces print/layout map views.

#### 3.7 SiteMap Output
- `printSiteMap()` -> `sgis_printSiteMap`.
- Generates site map deliverables.

#### 3.8 CAD Output (Original Workflow)
- `CADexportOrig()` -> `sgis_CADexportOrig_dialog`.
- Launches original CAD export interface.

#### 3.9 Potree Webpage Generation
- `potreeExport()` -> `sgis_potreeExport_dialog` and `sgis_ExportPotree` flow.
- Supports generation of Potree-oriented web content for point cloud visualization.

#### 3.10 Generate All Outputs
- `printAllOutputs()` -> `sgis_allOutputs`.
- Batch-generation path for multiple output types.

### 4) Search
From **Search** menu:

#### 4.1 Search by Value
- `search()` -> `sgis_search`.
- Provides value-based lookup over plugin-managed data.

### 5) Utilities
From **Utilities** menu:

#### 5.1 Print Estimates List
- Uses `printEstimates()` -> `sgis_printEstimates`.
- Produces estimate-related report output.

#### 5.2 Move Job / Plan / Supplemental
- `moveJob()`, `movePlan()`, `moveSupp()`.
- Uses `sgis_moveJob`, `sgis_movePlan`, `sgis_moveSupp`.
- Supports record relocation/reorganization operations.

#### 5.3 Freehand Select map_bk_lots to Clipboard
- `bulkExport()` -> `sgis_bulkMapExport`.
- Bulk extraction/copy utility for selected map-book-lot identifiers.

#### 5.4 Buffer-Based Abutter Owner Info
- `buffer()` -> buffer dialog path (`sgis_buffer_dialog` / utility methods).
- Calculates owner info within a specified buffer distance.

#### 5.5 Generate Abutters for Selected Job
- `abutters()` -> `sgis_abutters`.
- Produces abutter owner outputs for job-centric workflows.

#### 5.6 CAD Output (New Workflow)
- `cadExportNEW()` -> `sgis_CADexportNEW_dialog`.
- Newer CAD export path alongside legacy route.

#### 5.7 Dev Utility
- `dev()` -> `sgis_dev`.
- Internal/developer utility entry point.

## Data/Integration Characteristics
- Heavy use of QGIS APIs (`QgsProject`, layers, layouts, exporters, message logging).
- Uses PyQt forms and dialogs for user interactions.
- Uses spreadsheet manipulation (`openpyxl`) and PDF tools (`pypdf`), plus COM integrations (`win32com`) in workflow paths.
- Suggests report/document generation pipelines tied to local/network folders.

## Operational Notes
- The plugin logs startup and runtime status to QGIS logs.
- It assumes specific layer names and project context for many operations.
- It is optimized for a survey-production environment with repeatable templates and standardized outputs.

## Summary
sGIS is a comprehensive, production-oriented QGIS plugin focused on end-to-end surveyor workflows: creating and editing job/plan/supplemental records, searching operational data, generating multiple output/report formats, exporting CAD artifacts, and producing abutter/buffer analyses. Its strongest characteristic is menu-driven, role-specific tooling that combines GIS geometry handling with structured office deliverables.
# `sgis_plugin` Release & Installation Guide (v4.4.0)

This guide covers packaging `sgis_plugin` into a clean distributable `.zip` archive, preparing target workstations and the PostgreSQL/PostGIS database, and installing the plugin via QGIS's **Install from ZIP** workflow.

---

## Part 1: Preparing & Building the Release ZIP (Maintainer)

QGIS requires the `.zip` archive to contain a single top-level directory named `sgis_plugin/` with `__init__.py` and `metadata.txt` directly inside it. Non-runtime files (`legacy/`, `tests/`, `sql/`, `.git/`, `__pycache__/`, and local `config.json`) must be excluded.

### 1. Pre-Release Checklist
* Verify `version=4.4.0.08` and `qgisMinimumVersion=4.0` in `sgis_plugin/metadata.txt`.
* Ensure `config.example.json` is up to date and no local `config.json` with machine-specific paths is included in the build.
* Confirm all SQL migration scripts in `sql/` match the schema expected by the release.

### 2. Build the Release ZIP (PowerShell)
Run this from the repository root (`C:\Users\tim.schmaltz\appdata\Roaming\qgis\QGIS4\profiles\default\python\plugins\` or your Git working tree) to generate `sgis_plugin-4.4.0.08.zip`:

```powershell
$SourceDir = ".\sgis_plugin"
$StagingDir = "$env:TEMP\sgis_plugin_build\sgis_plugin"
$OutputZip = ".\dist\sgis_plugin-4.4.0.08.zip"

# Clean previous build artifacts
Remove-Item "$env:TEMP\sgis_plugin_build" -Recurse -Force -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Path $StagingDir -Force | Out-Null
New-Item -ItemType Directory -Path ".\dist" -Force | Out-Null

# Copy runtime files while excluding dev, cache, legacy, and local config files
$ExcludeDirs = @(".git", ".github", "__pycache__", "legacy", "tests", "sql", "docs", "scripts", "dist")
$ExcludeFiles = @("config.json", "Thumbs.db", ".gitignore", ".gitattributes")

Get-ChildItem -Path $SourceDir -Recurse | Where-Object {
    $relPath = $_.FullName.Substring((Resolve-Path $SourceDir).Path.Length + 1)
    $parts = $relPath.Split("\")
    $inExcludedDir = $false
    foreach ($p in $parts) {
        if ($ExcludeDirs -contains $p) { $inExcludedDir = $true; break }
    }
    -not $inExcludedDir -and ($ExcludeFiles -notcontains $_.Name) -and ($_.Extension -ne ".pyc")
} | ForEach-Object {
    $dest = Join-Path $StagingDir ($_.FullName.Substring((Resolve-Path $SourceDir).Path.Length + 1))
    if ($_.PSIsContainer) {
        New-Item -ItemType Directory -Path $dest -Force | Out-Null
    } else {
        New-Item -ItemType Directory -Path (Split-Path $dest) -Force | Out-Null
        Copy-Item $_.FullName -Destination $dest -Force
    }
}

# Create the ZIP archive
Remove-Item $OutputZip -Force -ErrorAction SilentlyContinue
Compress-Archive -Path $StagingDir -DestinationPath $OutputZip
Write-Host "Release archive created: $OutputZip"
```

---

## Part 2: Workstation & Database Prerequisites (Before Installing ZIP)

Complete these requirements on each target machine before installing the plugin ZIP.

### 1. Operating System & Desktop Applications
* **Windows** with **QGIS 4.4.0** (Qt6 / Python 3.12).
* **Microsoft Excel (Desktop):** Locally installed, licensed, and activated under the Windows user account running QGIS (required for hidden COM PDF rendering of `YellowSheet`, `MapTable`, and `Contacts`; Excel for the web and LibreOffice are not supported).
* **PotreeConverter (Optional — required for 3D web exports):** Place `PotreeConverter.exe` in the QGIS installation's `bin\converter\` or `bin\` directory, or configure its path in `config.json`.
* **LiDAR processing (optional):** The BRS LiDAR interface and worker are included in sGIS; install LAStools and configure its bin folder in the dialog. Raster and contour options also require GDAL tools. No separate LiDAR QGIS plugin is needed. Runs create an isolated output folder alongside the source and require space for an input copy and intermediates.

### 2. Python Dependencies in QGIS
Open the **OSGeo4W Shell** for the QGIS installation, change to the repository root, and verify that `python` is the interpreter used by QGIS before installing:

```bat
python -c "import sys; print(sys.executable)"
python -m pip install -r requirements.txt
```

Compare the executable with `import sys; print(sys.executable)` in the QGIS Python Console. QGIS, its Qt bindings, and Processing come from the QGIS installation, not this requirements file. `setuptools` provides `distutils` for the plugin's existing imports on Python 3.12. Packages are not version-pinned; validate updates in the target QGIS environment before deployment. An installed desktop Excel application remains necessary for COM-based PDF output.

Verify the imports inside the QGIS Python Console:

```python
import ezdxf, openpyxl, pypdf, pyperclip, win32com.client, distutils
from qgis import core, processing
print("Dependencies OK")
```

### 3. Database Migrations & QGIS Layer Authentication
* **Database Authentication:** Ensure the QGIS project has valid PostgreSQL/PostGIS layer connections (`jobs`, `job_status`, `supplementals`, `parcels`, `abutters`, `contacts`, `job_contacts`) configured using QGIS Authentication Manager (`authcfg`).
* **Job status:** Load an unfiltered `job_status` layer from the same database and schema as `jobs`, with `job_id` as its primary key and foreign key to `jobs` and a `highlighted_col` text field. The `job_status` table must already exist; no creation migration is included. See `docs/DATABASE-SCHEMA.md` for its expected columns. Edit Job supports disabled transaction mode and automatic transaction groups. For automatic groups, save or discard all PostgreSQL layer edit sessions first; buffered transaction groups are not supported.
* **Schema Migrations (New/Upgraded Databases Only):** Back up the PostgreSQL database first, then run the applicable scripts from `sql/` in order:
  1. `sql/add_job_folder_label_fields.sql`
  2. `sql/add_job_yellowsheet_fields.sql`
  3. `sql/add_supplemental_zipcode.sql`
  4. `sql/create_job_lines.sql` *(Warning: drops and recreates shared line tables—run only on initial setup, never on an active production table with saved lines).*
  5. Review and apply `sql/update_supplemental_number_trigger.sql` if `public.sgis_supplemental_number()` still references `job_number`.

---

## Part 3: Installing `sgis_plugin` via ZIP in QGIS

1. Open **QGIS 4.4.0** and load your surveyorGIS project (`.qgs` or `.qgz`).
2. Save or discard any pending layer edits across all PostgreSQL layers.
3. From the top menu, open **Plugins > Manage and Install Plugins...**.
4. Select the **Install from ZIP** tab on the left panel.
5. Click **`...`**, browse to `sgis_plugin-4.4.0.08.zip`, and click **Install Plugin**.
   * *Note:* If upgrading from an older version, accept the prompt to overwrite the existing plugin folder, then restart QGIS so all Qt6 widgets and module imports reload cleanly.
6. Confirm **surveyorGIS (`sgis_plugin`)** is checked in the **Installed** tab.

---

## Part 4: Post-Installation Configuration & Verification

### 1. Configure Local Paths (`config.json` & Jobs Root)
1. Navigate to the installed plugin directory:
   `%APPDATA%\QGIS\QGIS4\profiles\default\python\plugins\sgis_plugin\`
2. Copy `config.example.json` to `config.json` and update machine/network paths (such as `wwwRootFolder`, report/estimate paths, or `potreeConverter`).
3. In QGIS, set the job output root directory via **surveyorGIS > Utilities > Set Jobs Root Folder** (select the parent folder above the `20YY` year folders).

### 2. Bind Custom Attribute Forms (First-Time Setup or Schema Upgrade)
The plugin migrates existing form paths at startup and when a project opens. For first-time setup or manual repair, ensure no layers are in edit mode and run the following in the **QGIS Python Console**:

```python
from qgis.core import QgsProject
from sgis_plugin.gui.form_initializers.sgis_job_form import configure_job_form
from sgis_plugin.gui.form_initializers.sgis_contact_form import configure_contact_form
from sgis_plugin.gui.form_initializers.sgis_parcel_form import configure_parcel_form
from sgis_plugin.gui.form_initializers.sgis_supplemental_form import configure_supplemental_form

proj = QgsProject.instance()
configure_job_form(proj.mapLayersByName('jobs')[0])
configure_contact_form(proj.mapLayersByName('contacts')[0])
configure_parcel_form(proj.mapLayersByName('parcels')[0])
configure_supplemental_form(proj.mapLayersByName('supplementals')[0])
```

If migration is deferred, save or discard the layer edits and reload the project. Review any migration warnings, check the forms, and save the QGIS project (`Ctrl + S`) to persist the bindings.

### 3. Run Plugin Health Check
1. Open **surveyorGIS > Utilities > Plugin Health Check**.
2. Click **Run Checks** and confirm green/passing status for:
   * Core layers (`jobs`, `supplementals`, `parcels`, `abutters`, `contacts`, `job_contacts`) and reference layers (`Maine Towns and Townships (METWP24P)`, `Maine NG911 Roads`, `Maine NG911 Addresses`).
   * Read-only PostgreSQL connectivity (`SELECT 1`).
   * Excel template worksheets (`GIS_templates.xlsx`, `folder_face.xlsx`, `folder_label.xlsx`).
   * GDAL availability and Microsoft Excel COM registration.

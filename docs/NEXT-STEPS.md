# `sgis_plugin` — Recommended Improvements Roadmap (v4.4.0+)

Because geometry edits are handled exclusively through controlled plugin workflows (creation, import, and `MOVE Job` / `MOVE Supplemental`), spatial measurements (`area`, `perimeter`, and `lat_lon`) remain cleanly centralized in Python (`ESRI:102683` and `WGS84`). The highest-value improvements focus on **relational parity, database integrity, batch reliability, and code cleanup**:

---

## 1.  Pre-Flight Validation for Batch Outputs & Moves
* **Upfront Batch Checks:** Run a fast pre-flight validation check before **Generate ALL Outputs** and **MOVE Job / MOVE Supplemental** to verify:
  * Core layers (`jobs`, `supplementals`, `parcels`, `abutters`, `contacts`, `job_contacts`) have no active filters or unsaved edit sessions.
  * Exactly one `is_client = true` contact and a valid linked `folder_contact_id` are assigned.
  * Target `<root>\20YY\<job_number>` folders exist or are writable before launching Excel COM or staging database updates.

## 2. Non-Blocking `QgsTask` Workers for Network Calls
* **Background REST & Health Checks:** Move live ArcGIS REST queries (FEMA NFHL and MGS HAT services in `sgis_cad.py`) and read-only network/database probes (`sgis_health_check.py`) onto `QgsTask` background workers, keeping `QgsVectorLayer` and PyQt6 UI updates on the main thread so QGIS stays responsive during slow network timeouts.

## 3. Module, Style & Packaging Cleanup
* **Rename Temporary Module Names:** Move `setup_supplementals_layer()` out of `sgis_supplemental_sample.py` into a permanent module path (e.g., `form_initializers/sgis_supplemental_setup.py`).
* **Update Legacy Styles:** Update `QML\supps_std.qml` to match the current `supp_number` and `zipcode` schema so reapplying styles never reverts field layouts.
* **Automate Release ZIP Builds:** Add `scripts/build_zip.py` (and untrack `icons/Thumbs.db` and local `config.json`) to produce clean, reproducible QGIS-installable `.zip` archives excluding `legacy/`, `tests/`, and `sql/`.

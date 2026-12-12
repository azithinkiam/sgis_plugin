from decimal import Decimal, InvalidOperation

from qgis.PyQt.QtCore import Qt, QTimer, QSignalBlocker, QLocale
from qgis.PyQt.QtGui import QColor, QBrush, QFont, QDoubleValidator
from qgis.PyQt.QtWidgets import (
    QLineEdit,
    QPlainTextEdit,
    QTextEdit,
    QLabel,
    QDialogButtonBox,
    QTableWidget,
    QTableWidgetItem,
    QPushButton,
    QHeaderView,
    QDialog,
    QFormLayout,
    QComboBox,
    QCheckBox,
    QMessageBox,
)
from qgis.core import QgsProject, QgsFeatureRequest, QgsFeature, QgsMessageLog, Qgis, NULL
from qgis.utils import iface


def format_measurement(widget, display_only):
    text = widget.text().strip()
    if not text or text.upper() == 'NULL':
        return
    try:
        value = Decimal(text)
        if not value.is_finite():
            raise InvalidOperation
        formatted = format(value, '.2f')
    except InvalidOperation:
        QgsMessageLog.logMessage('Cannot format job {}: invalid numeric value.'.format(widget.objectName()),
                                 'sGIS', level=Qgis.Warning)
        return
    if text != formatted:
        if display_only:
            blocker = QSignalBlocker(widget)
            widget.setText(formatted)
            del blocker
        else:
            widget.setText(formatted)


def form_open(dialog, layer, feature):
    def is_null_token(val):
        if val is None or val == NULL:
            return True
        s = str(val).strip().strip("()").strip().upper()
        return s in ("", "NULL", "NONE", "N/A")

    def clean_str(val):
        if is_null_token(val):
            return ""
        return str(val).strip()

    job_number_edit = dialog.findChild(QLineEdit, "job_number")
    locus_addr_edit = dialog.findChild(QLineEdit, "locus_addr")
    state_id_edit = dialog.findChild(QLineEdit, "state_id")
    map_bk_lot_edit = dialog.findChild(QLineEdit, "map_bk_lot")
    status_combo = dialog.findChild(QComboBox, "status")
    notes_edit = dialog.findChild(QPlainTextEdit, "notes") or dialog.findChild(QTextEdit, "notes")
    client_summary_lbl = dialog.findChild(QLabel, "lbl_client_summary")
    for name in ("area", "perimeter"):
        widget = dialog.findChild(QLineEdit, name)
        if widget is None:
            QgsMessageLog.logMessage('Job form is missing the {} field widget.'.format(name), 'sGIS', level=Qgis.Warning)
            continue
        validator = QDoubleValidator(widget)
        validator.setDecimals(2)
        validator.setNotation(QDoubleValidator.Notation.StandardNotation)
        validator.setLocale(QLocale.c())
        widget.setValidator(validator)
        widget.textChanged.connect(lambda _text, w=widget: format_measurement(w, True) if not w.hasFocus() else None)
        widget.editingFinished.connect(lambda w=widget: format_measurement(w, False) if w.isModified() else None)
        format_measurement(widget, True)
    tbl = dialog.findChild(QTableWidget, "tbl_job_contacts")
    btn_add = dialog.findChild(QPushButton, "btn_add_contact")
    btn_create = dialog.findChild(QPushButton, "btn_create_contact")
    btn_edit_contact = dialog.findChild(QPushButton, "btn_edit_contact")
    btn_set_client = dialog.findChild(QPushButton, "btn_set_client")
    btn_edit_roles = dialog.findChild(QPushButton, "btn_edit_roles")
    btn_remove = dialog.findChild(QPushButton, "btn_remove_contact")
    banner = dialog.findChild(QLabel, "lbl_validation_banner")
    button_box = dialog.findChild(QDialogButtonBox, "buttonBox")

    ok_enum = getattr(QDialogButtonBox, "StandardButton", QDialogButtonBox).Ok
    cancel_enum = getattr(QDialogButtonBox, "StandardButton", QDialogButtonBox).Cancel
    ok_btn = button_box.button(ok_enum) if button_box else None

    field_names = feature.fields().names() if feature and feature.fields() else []
    raw_job_id = feature["job_id"] if "job_id" in field_names else None
    current_job_id = raw_job_id if isinstance(raw_job_id, int) else None
    current_job_num = clean_str(feature["job_number"]) if "job_number" in field_names else ""
    current_locus_addr = clean_str(feature["locus_addr"]) if "locus_addr" in field_names else ""
    current_state_id = clean_str(feature["state_id"]) if "state_id" in field_names else ""
    current_map_bk_lot = clean_str(feature["map_bk_lot"]) if "map_bk_lot" in field_names else ""
    current_status = clean_str(feature["status"]) if "status" in field_names else ""
    current_notes = clean_str(feature["notes"]) if "notes" in field_names else ""
    sq = chr(39)

    state = {"syncing": False, "last_synced_status": "__INIT__"}

    def commit_form_values():
        if state["syncing"] or not layer:
            return
        state["syncing"] = True
        try:
            # 1. Explicitly sync job_number, locus_addr, state_id, map_bk_lot, notes to dialog & layer buffer
            text_bindings = [
                ("job_number", job_number_edit),
                ("locus_addr", locus_addr_edit),
                ("state_id", state_id_edit),
                ("map_bk_lot", map_bk_lot_edit),
            ]
            for fname, widget in text_bindings:
                if widget and fname in field_names:
                    val = clean_str(widget.text())
                    new_val = val if val else None
                    if hasattr(dialog, "changeAttribute"):
                        dialog.changeAttribute(fname, new_val)
                    if layer.isEditable() and feature and feature.isValid():
                        idx = layer.fields().indexOf(fname)
                        if idx != -1:
                            layer.changeAttributeValue(feature.id(), idx, new_val)

            if notes_edit and "notes" in field_names:
                nval = clean_str(notes_edit.toPlainText())
                new_notes = nval if nval else None
                if hasattr(dialog, "changeAttribute"):
                    dialog.changeAttribute("notes", new_notes)
                if layer.isEditable() and feature and feature.isValid():
                    idx = layer.fields().indexOf("notes")
                    if idx != -1:
                        layer.changeAttributeValue(feature.id(), idx, new_notes)

            # 2. Explicitly sync editable status combo
            if status_combo and "status" in field_names:
                raw_txt = status_combo.currentText()
                if raw_txt == "" or not is_null_token(raw_txt):
                    val = clean_str(raw_txt)
                    new_val = val if val else None
                    state["last_synced_status"] = new_val
                    if hasattr(dialog, "changeAttribute"):
                        dialog.changeAttribute("status", new_val)
                    if layer.isEditable() and feature and feature.isValid():
                        idx = layer.fields().indexOf("status")
                        if idx != -1:
                            layer.changeAttributeValue(feature.id(), idx, new_val)
        finally:
            state["syncing"] = False

    def populate_status_combo(preserve_current=True):
        if not status_combo:
            return
        existing_txt = clean_str(status_combo.currentText()) if preserve_current else current_status
        target_val = existing_txt if existing_txt else current_status

        status_combo.blockSignals(True)
        try:
            status_combo.setEditable(True)
            insert_enum = getattr(QComboBox, "InsertPolicy", QComboBox)
            status_combo.setInsertPolicy(insert_enum.NoInsert)

            statuses = set()
            if "status" in field_names:
                for jf in layer.getFeatures():
                    st = clean_str(jf["status"])
                    if st:
                        statuses.add(st)

            sorted_statuses = sorted(statuses, key=lambda s: s.lower())
            status_combo.clear()
            status_combo.addItem("")
            for st in sorted_statuses:
                status_combo.addItem(st)
            if target_val and target_val not in sorted_statuses:
                status_combo.addItem(target_val)

            status_combo.setCurrentText(target_val)
            le = status_combo.lineEdit()
            if le:
                le.setMaxLength(50)
                le.setPlaceholderText("Select or type status (Optional)")
                if is_null_token(le.text()):
                    le.setText(target_val)
        finally:
            status_combo.blockSignals(False)

    populate_status_combo(preserve_current=False)

    def scrub_null_on_lineedit(widget, fallback=""):
        if not widget:
            return
        txt = widget.text()
        if txt != "" and is_null_token(txt):
            widget.blockSignals(True)
            widget.setText(fallback)
            widget.blockSignals(False)

    def scrub_null_on_combo(widget, fallback=""):
        if not widget:
            return
        widget.blockSignals(True)
        try:
            widget.setEditable(True)
            for i in range(widget.count() - 1, -1, -1):
                item_txt = widget.itemText(i)
                if item_txt != "" and is_null_token(item_txt):
                    widget.removeItem(i)
            if widget.currentText() != "" and is_null_token(widget.currentText()):
                widget.setCurrentText(fallback)
            le = widget.lineEdit()
            if le:
                le.setMaxLength(50)
                le.setPlaceholderText("Select or type status (Optional)")
                if le.text() != "" and is_null_token(le.text()):
                    le.setText(fallback)
        finally:
            widget.blockSignals(False)

    def scrub_null_on_textedit(widget, fallback=""):
        if not widget:
            return
        txt = widget.toPlainText()
        if txt != "" and is_null_token(txt):
            widget.blockSignals(True)
            widget.setPlainText(fallback)
            widget.blockSignals(False)

    def clear_job_null_text():
        scrub_null_on_lineedit(job_number_edit, current_job_num)
        scrub_null_on_lineedit(locus_addr_edit, current_locus_addr)
        scrub_null_on_lineedit(state_id_edit, current_state_id)
        scrub_null_on_lineedit(map_bk_lot_edit, current_map_bk_lot)
        scrub_null_on_combo(status_combo, current_status)
        scrub_null_on_textedit(notes_edit, current_notes)

    if job_number_edit:
        job_number_edit.textChanged.connect(lambda *_: scrub_null_on_lineedit(job_number_edit, ""))
        job_number_edit.editingFinished.connect(commit_form_values)
    if locus_addr_edit:
        locus_addr_edit.textChanged.connect(lambda *_: scrub_null_on_lineedit(locus_addr_edit, ""))
        locus_addr_edit.editingFinished.connect(commit_form_values)
    if state_id_edit:
        state_id_edit.textChanged.connect(lambda *_: scrub_null_on_lineedit(state_id_edit, ""))
        state_id_edit.editingFinished.connect(commit_form_values)
    if map_bk_lot_edit:
        map_bk_lot_edit.textChanged.connect(lambda *_: scrub_null_on_lineedit(map_bk_lot_edit, ""))
        map_bk_lot_edit.editingFinished.connect(commit_form_values)
    if status_combo:
        status_combo.activated.connect(lambda *_: (scrub_null_on_combo(status_combo, ""), commit_form_values()))
        if status_combo.lineEdit():
            status_combo.lineEdit().textEdited.connect(lambda *_: scrub_null_on_combo(status_combo, ""))
            status_combo.lineEdit().editingFinished.connect(commit_form_values)
    if notes_edit:
        notes_edit.textChanged.connect(lambda *_: scrub_null_on_textedit(notes_edit, ""))

    if ok_btn:
        ok_btn.clicked.connect(commit_form_values)
    if hasattr(dialog, "accepted"):
        dialog.accepted.connect(commit_form_values)

    def on_layer_edit_mode_changed():
        try:
            populate_status_combo(preserve_current=True)
            clear_job_null_text()
            QTimer.singleShot(0, clear_job_null_text)
        except RuntimeError:
            pass

    def cleanup_edit_signals(*_):
        if layer:
            try:
                layer.editingStarted.disconnect(on_layer_edit_mode_changed)
            except Exception:
                pass
            try:
                layer.editingStopped.disconnect(on_layer_edit_mode_changed)
            except Exception:
                pass

    if layer:
        layer.editingStarted.connect(on_layer_edit_mode_changed)
        layer.editingStopped.connect(on_layer_edit_mode_changed)
        dialog.destroyed.connect(cleanup_edit_signals)

    clear_job_null_text()
    QTimer.singleShot(0, clear_job_null_text)

    if tbl:
        tbl.setColumnCount(5)
        tbl.setHorizontalHeaderLabels(["Client", "Name", "Job Role", "Email", "Phone"])
        header = tbl.horizontalHeader()
        resize_enum = getattr(QHeaderView, "ResizeMode", QHeaderView)
        header.setSectionResizeMode(0, resize_enum.ResizeToContents)
        header.setSectionResizeMode(1, resize_enum.Stretch)
        header.setSectionResizeMode(2, resize_enum.ResizeToContents)
        header.setSectionResizeMode(3, resize_enum.Stretch)
        header.setSectionResizeMode(4, resize_enum.ResizeToContents)

    def get_layer(name):
        matches = QgsProject.instance().mapLayersByName(name)
        return matches[0] if matches else None

    def set_banner(message, is_error=False):
        if not banner:
            return
        border_color = "#f85149" if is_error else "#3fb950"
        text_color = "#ffa198" if is_error else "#c9d1d9"
        banner.setStyleSheet(
            f"background-color: #21262d; border-left: 4px solid {border_color}; "
            f"border-radius: 4px; padding: 8px 12px; color: {text_color};"
        )
        banner.setText(message)

    def collect_distinct_roles():
        c_layer = get_layer("contacts")
        jc_layer = get_layer("job_contacts")
        job_roles = set()

        if c_layer:
            for cf in c_layer.getFeatures():
                r = clean_str(cf["contact_role"])
                if r:
                    job_roles.add(r)

        if jc_layer:
            for jcf in jc_layer.getFeatures():
                jr = clean_str(jcf["contact_role"])
                if jr:
                    job_roles.add(jr)

        return sorted(job_roles, key=lambda s: s.lower())

    def make_editable_role_combo(parent_dlg, items, current_val="", max_len=50, placeholder=""):
        cmb = QComboBox(parent_dlg)
        cmb.setEditable(True)
        insert_enum = getattr(QComboBox, "InsertPolicy", QComboBox)
        cmb.setInsertPolicy(insert_enum.NoInsert)
        cmb.addItem("")
        for item in items:
            cmb.addItem(item)
        if current_val and current_val not in items:
            cmb.addItem(current_val)
        cmb.setCurrentText(current_val or "")
        if cmb.lineEdit():
            cmb.lineEdit().setMaxLength(max_len)
            if placeholder:
                cmb.lineEdit().setPlaceholderText(placeholder)
        return cmb

    def refresh_contacts_ui():
        jc_layer = get_layer("job_contacts")
        c_layer = get_layer("contacts")

        if tbl:
            tbl.setRowCount(0)

        if current_job_id is None:
            if client_summary_lbl:
                client_summary_lbl.setStyleSheet(
                    "background-color: #0d1117; border: 1px solid #30363d; "
                    "border-radius: 4px; padding: 4px 8px; color: #c9d1d9;"
                )
                client_summary_lbl.setText("Save this new job first to assign, create, or edit contacts.")
            for b in (btn_add, btn_create, btn_edit_contact, btn_set_client, btn_edit_roles, btn_remove):
                if b:
                    b.setEnabled(False)
            return

        for b in (btn_add, btn_create, btn_edit_contact, btn_set_client, btn_edit_roles, btn_remove):
            if b:
                b.setEnabled(True)

        if not jc_layer or not c_layer:
            if client_summary_lbl:
                client_summary_lbl.setText("Error: contacts or job_contacts layer missing from project.")
            return

        contacts_map = {}
        for cf in c_layer.getFeatures():
            cid = cf["contact_id"]
            contacts_map[cid] = {
                "name": clean_str(cf["contact_name"]),
                "default_role": clean_str(cf["contact_role"]),
                "email": clean_str(cf["email"]),
                "phone": clean_str(cf["phone"]),
            }

        req = QgsFeatureRequest().setFilterExpression(f'"job_id" = {current_job_id}')
        rows = list(jc_layer.getFeatures(req))
        rows.sort(
            key=lambda f: (
                0 if bool(f["is_client"]) else 1,
                contacts_map.get(f["contact_id"], {}).get("name", "").lower(),
            )
        )

        client_found = None
        user_role_enum = getattr(Qt, "ItemDataRole", Qt).UserRole
        client_bg_brush = QBrush(QColor("#163322"))
        client_fg_brush = QBrush(QColor("#56d364"))
        client_font = QFont()
        client_font.setBold(True)

        for row_idx, jcf in enumerate(rows):
            cid = jcf["contact_id"]
            cinfo = contacts_map.get(cid, {"name": f"ID #{cid}", "default_role": "", "email": "", "phone": ""})
            is_cli = bool(jcf["is_client"])
            j_role = clean_str(jcf["contact_role"])

            if is_cli:
                client_found = (cinfo, j_role)

            if tbl:
                tbl.insertRow(row_idx)
                item_cli = QTableWidgetItem("CLIENT" if is_cli else "")
                item_cli.setData(user_role_enum, cid)
                item_name = QTableWidgetItem(cinfo["name"])
                item_jrole = QTableWidgetItem(j_role or cinfo["default_role"])
                item_email = QTableWidgetItem(cinfo["email"])
                item_phone = QTableWidgetItem(cinfo["phone"])

                row_items = [item_cli, item_name, item_jrole, item_email, item_phone]
                if is_cli:
                    for itm in row_items:
                        itm.setBackground(client_bg_brush)
                        itm.setForeground(client_fg_brush)
                        itm.setFont(client_font)

                for col_i, itm in enumerate(row_items):
                    tbl.setItem(row_idx, col_i, itm)

        if client_summary_lbl:
            if client_found:
                cinfo, j_role = client_found
                role_txt = j_role or cinfo["default_role"] or "Client"
                email_txt = cinfo["email"] if cinfo["email"] else "No email"
                phone_txt = cinfo["phone"] if cinfo["phone"] else "No phone"
                client_summary_lbl.setStyleSheet(
                    "background-color: #163322; border: 1px solid #2ea043; "
                    "border-left: 4px solid #3fb950; border-radius: 4px; "
                    "padding: 4px 8px; color: #56d364;"
                )
                client_summary_lbl.setText(
                    f"<b>PRIMARY CLIENT: {cinfo['name']}</b> &nbsp;|&nbsp; Role: {role_txt} "
                    f"&nbsp;&bull;&nbsp; Email: {email_txt} &nbsp;&bull;&nbsp; Phone: {phone_txt}"
                )
            else:
                client_summary_lbl.setStyleSheet(
                    "background-color: #0d1117; border: 1px solid #30363d; "
                    "border-radius: 4px; padding: 4px 8px; color: #c9d1d9;"
                )
                client_summary_lbl.setText("Primary Client: No primary client designated (is_client = true) for this job.")

    def selected_contact_id():
        if not tbl or tbl.currentRow() < 0:
            return None
        user_role_enum = getattr(Qt, "ItemDataRole", Qt).UserRole
        item = tbl.item(tbl.currentRow(), 0)
        return item.data(user_role_enum) if item else None

    def commit_layer_edits(target_layer):
        if target_layer.isEditable():
            if not target_layer.commitChanges():
                errs = chr(10).join(target_layer.commitErrors())
                target_layer.rollBack()
                QMessageBox.critical(dialog, "Database Error", f"Failed to save changes:{chr(10)}{errs}")
                return False
        return True

    def on_add_contact():
        jc_layer = get_layer("job_contacts")
        c_layer = get_layer("contacts")
        if not jc_layer or not c_layer or current_job_id is None:
            return

        existing_req = QgsFeatureRequest().setFilterExpression(f'"job_id" = {current_job_id}')
        assigned_ids = {f["contact_id"] for f in jc_layer.getFeatures(existing_req)}

        available = []
        for cf in c_layer.getFeatures():
            if cf["contact_id"] not in assigned_ids:
                available.append((cf["contact_id"], clean_str(cf["contact_name"]), clean_str(cf["contact_role"])))
        available.sort(key=lambda x: x[1].lower())

        if not available:
            QMessageBox.information(
                dialog,
                "All Contacts Assigned",
                "Every existing contact is already linked to this job. Click '+ Create New' to add someone new.",
            )
            return

        job_roles = collect_distinct_roles()

        dlg = QDialog(dialog)
        dlg.setWindowTitle("Assign Existing Contact to Job")
        dlg.setStyleSheet(dialog.styleSheet())
        dlg.setMinimumWidth(450)
        lay = QFormLayout(dlg)

        cmb_contact = QComboBox(dlg)
        for cid, cname, crole in available:
            cmb_contact.addItem(f"{cname} ({crole})", cid)

        chk_client = QCheckBox("Set as Primary Client (replaces existing client if checked)", dlg)
        chk_client.setStyleSheet("color: #c9d1d9;")

        cmb_jrole = make_editable_role_combo(
            dlg, job_roles, current_val=available[0][2], max_len=50, placeholder="Select or type job role..."
        )

        def sync_default_role():
            idx = cmb_contact.currentIndex()
            if 0 <= idx < len(available):
                cmb_jrole.setCurrentText(available[idx][2])

        cmb_contact.currentIndexChanged.connect(sync_default_role)

        lay.addRow("Contact:", cmb_contact)
        lay.addRow("", chk_client)
        lay.addRow("Job Role:", cmb_jrole)

        btns = QDialogButtonBox(ok_enum | cancel_enum, dlg)
        btns.accepted.connect(dlg.accept)
        btns.rejected.connect(dlg.reject)
        lay.addRow(btns)

        exec_fn = getattr(dlg, "exec", getattr(dlg, "exec_", None))
        if exec_fn and exec_fn():
            chosen_cid = cmb_contact.currentData()
            make_client = chk_client.isChecked()
            jrole_val = cmb_jrole.currentText().strip() or None

            jc_layer.startEditing()
            if make_client:
                for f in jc_layer.getFeatures(existing_req):
                    if bool(f["is_client"]):
                        jc_layer.changeAttributeValue(f.id(), jc_layer.fields().indexOf("is_client"), False)

            new_feat = QgsFeature(jc_layer.fields())
            new_feat["job_id"] = current_job_id
            new_feat["contact_id"] = chosen_cid
            new_feat["is_client"] = make_client
            new_feat["contact_role"] = jrole_val
            jc_layer.addFeature(new_feat)

            if commit_layer_edits(jc_layer):
                refresh_contacts_ui()
                validate_form()

    def on_create_contact():
        jc_layer = get_layer("job_contacts")
        c_layer = get_layer("contacts")
        if not jc_layer or not c_layer or current_job_id is None:
            return

        existing_cids = {cf["contact_id"] for cf in c_layer.getFeatures() if isinstance(cf["contact_id"], int)}
        new_c_feat = QgsFeature(c_layer.fields())

        was_editable = c_layer.isEditable()
        if not was_editable:
            c_layer.startEditing()

        accepted = iface.openFeatureForm(c_layer, new_c_feat, False)
        if not accepted:
            if not was_editable and c_layer.isEditable():
                c_layer.rollBack()
            return

        c_layer.addFeature(new_c_feat)
        if not commit_layer_edits(c_layer):
            return

        saved_contact = None
        entered_name = clean_str(new_c_feat["contact_name"])
        if entered_name:
            escaped = entered_name.replace(sq, sq + sq)
            lookup_req = QgsFeatureRequest().setFilterExpression(f'"contact_name" = {sq}{escaped}{sq}')
            saved_contact = next(c_layer.getFeatures(lookup_req), None)

        if not saved_contact:
            for cf in c_layer.getFeatures():
                cid = cf["contact_id"]
                if isinstance(cid, int) and cid not in existing_cids:
                    saved_contact = cf
                    break

        if not saved_contact:
            QMessageBox.warning(dialog, "Lookup Warning", "Contact was saved, but could not retrieve new contact_id.")
            return

        new_cid = saved_contact["contact_id"]
        default_role = clean_str(saved_contact["contact_role"])

        existing_req = QgsFeatureRequest().setFilterExpression(f'"job_id" = {current_job_id}')
        has_client = any(bool(f["is_client"]) for f in jc_layer.getFeatures(existing_req))
        job_roles = collect_distinct_roles()

        link_dlg = QDialog(dialog)
        link_dlg.setWindowTitle(f"Link {clean_str(saved_contact['contact_name'])} to Job")
        link_dlg.setStyleSheet(dialog.styleSheet())
        link_dlg.setMinimumWidth(430)
        lay = QFormLayout(link_dlg)

        chk_client = QCheckBox("Set as Primary Client for this job", link_dlg)
        chk_client.setStyleSheet("color: #c9d1d9;")
        chk_client.setChecked(not has_client)

        cmb_jrole = make_editable_role_combo(
            link_dlg,
            job_roles,
            current_val=default_role[:50],
            max_len=50,
            placeholder="Select or type job role...",
        )

        lay.addRow("", chk_client)
        lay.addRow("Job Role:", cmb_jrole)

        btns = QDialogButtonBox(ok_enum | cancel_enum, link_dlg)
        btns.accepted.connect(link_dlg.accept)
        btns.rejected.connect(link_dlg.reject)
        lay.addRow(btns)

        exec_fn = getattr(link_dlg, "exec", getattr(link_dlg, "exec_", None))
        make_client = chk_client.isChecked()
        jrole_val = default_role[:50] or None

        if exec_fn and exec_fn():
            make_client = chk_client.isChecked()
            jrole_val = cmb_jrole.currentText().strip() or None

        jc_layer.startEditing()
        if make_client:
            for f in jc_layer.getFeatures(existing_req):
                if bool(f["is_client"]):
                    jc_layer.changeAttributeValue(f.id(), jc_layer.fields().indexOf("is_client"), False)

        new_jc = QgsFeature(jc_layer.fields())
        new_jc["job_id"] = current_job_id
        new_jc["contact_id"] = new_cid
        new_jc["is_client"] = make_client
        new_jc["contact_role"] = jrole_val
        jc_layer.addFeature(new_jc)

        if commit_layer_edits(jc_layer):
            refresh_contacts_ui()
            validate_form()

    def on_edit_contact():
        cid = selected_contact_id()
        c_layer = get_layer("contacts")
        if cid is None or not c_layer:
            QMessageBox.information(dialog, "Select a Contact", "Select a contact row in the table first.")
            return

        req = QgsFeatureRequest().setFilterExpression(f'"contact_id" = {cid}')
        target_contact = next(c_layer.getFeatures(req), None)
        if not target_contact:
            QMessageBox.warning(dialog, "Not Found", f"Contact ID #{cid} could not be found in public.contacts.")
            return

        was_editable = c_layer.isEditable()
        if not was_editable:
            c_layer.startEditing()

        accepted = iface.openFeatureForm(c_layer, target_contact, False)
        if accepted:
            commit_layer_edits(c_layer)
        elif not was_editable and c_layer.isEditable():
            c_layer.rollBack()

        refresh_contacts_ui()
        validate_form()

    def on_set_client():
        cid = selected_contact_id()
        jc_layer = get_layer("job_contacts")
        if cid is None or not jc_layer or current_job_id is None:
            QMessageBox.information(dialog, "Select a Contact", "Select a contact row in the table first.")
            return

        req = QgsFeatureRequest().setFilterExpression(f'"job_id" = {current_job_id}')
        idx_cli = jc_layer.fields().indexOf("is_client")
        jc_layer.startEditing()
        for f in jc_layer.getFeatures(req):
            jc_layer.changeAttributeValue(f.id(), idx_cli, f["contact_id"] == cid)

        if commit_layer_edits(jc_layer):
            refresh_contacts_ui()
            validate_form()

    def on_edit_roles():
        cid = selected_contact_id()
        jc_layer = get_layer("job_contacts")
        if cid is None or not jc_layer or current_job_id is None:
            QMessageBox.information(dialog, "Select a Contact", "Select a contact row in the table first.")
            return

        req = QgsFeatureRequest().setFilterExpression(f'"job_id" = {current_job_id} AND "contact_id" = {cid}')
        target_feat = next(jc_layer.getFeatures(req), None)
        if not target_feat:
            return

        job_roles = collect_distinct_roles()

        dlg = QDialog(dialog)
        dlg.setWindowTitle("Edit Job Role")
        dlg.setStyleSheet(dialog.styleSheet())
        dlg.setMinimumWidth(420)
        lay = QFormLayout(dlg)

        cmb_jrole = make_editable_role_combo(
            dlg, job_roles, current_val=clean_str(target_feat["contact_role"]), max_len=50, placeholder="Select or type job role..."
        )
        lay.addRow("Job Role:", cmb_jrole)

        btns = QDialogButtonBox(ok_enum | cancel_enum, dlg)
        btns.accepted.connect(dlg.accept)
        btns.rejected.connect(dlg.reject)
        lay.addRow(btns)

        exec_fn = getattr(dlg, "exec", getattr(dlg, "exec_", None))
        if exec_fn and exec_fn():
            jc_layer.startEditing()
            jc_layer.changeAttributeValue(
                target_feat.id(),
                jc_layer.fields().indexOf("contact_role"),
                cmb_jrole.currentText().strip() or None,
            )
            if commit_layer_edits(jc_layer):
                refresh_contacts_ui()

    def on_remove_contact():
        cid = selected_contact_id()
        jc_layer = get_layer("job_contacts")
        if cid is None or not jc_layer or current_job_id is None:
            QMessageBox.information(dialog, "Select a Contact", "Select a contact row in the table first.")
            return

        req = QgsFeatureRequest().setFilterExpression(f'"job_id" = {current_job_id} AND "contact_id" = {cid}')
        target_feat = next(jc_layer.getFeatures(req), None)
        if not target_feat:
            return

        jc_layer.startEditing()
        jc_layer.deleteFeature(target_feat.id())
        if commit_layer_edits(jc_layer):
            refresh_contacts_ui()
            validate_form()

    def validate_form():
        val = clean_str(job_number_edit.text()) if job_number_edit else ""
        if not val:
            set_banner("Validation Error: job_number is required (NOT NULL).", is_error=True)
            if ok_btn:
                ok_btn.setEnabled(False)
            return

        escaped = val.replace(sq, sq + sq)
        expr = f'"job_number" = {sq}{escaped}{sq}'
        req = QgsFeatureRequest().setFilterExpression(expr)
        for feat in layer.getFeatures(req):
            if feat["job_id"] != current_job_id:
                set_banner(f"Validation Error: Job Number {sq}{val}{sq} already exists (UNIQUE).", is_error=True)
                if ok_btn:
                    ok_btn.setEnabled(False)
                return

        count = tbl.rowCount() if tbl else 0
        set_banner(f"Valid: Job Number is unique. {count} contact(s) linked to this job.", is_error=False)
        if ok_btn:
            ok_btn.setEnabled(True)

    if btn_add:
        btn_add.clicked.connect(on_add_contact)
    if btn_create:
        btn_create.clicked.connect(on_create_contact)
    if btn_edit_contact:
        btn_edit_contact.clicked.connect(on_edit_contact)
    if btn_set_client:
        btn_set_client.clicked.connect(on_set_client)
    if btn_edit_roles:
        btn_edit_roles.clicked.connect(on_edit_roles)
    if btn_remove:
        btn_remove.clicked.connect(on_remove_contact)
    if tbl:
        tbl.cellDoubleClicked.connect(lambda *_: on_edit_contact())
    if job_number_edit:
        job_number_edit.textChanged.connect(validate_form)

    refresh_contacts_ui()
    validate_form()

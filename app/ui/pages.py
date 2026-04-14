from __future__ import annotations

from pathlib import Path
import csv
import json

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QFileDialog,
    QMessageBox,
    QComboBox,
    QScrollArea,
    QFormLayout,
    QLineEdit,
    QCheckBox,
    QSpinBox,
    QTextEdit,
    QTableWidget,
    QTableWidgetItem,
    QDialog,
    QListWidget,
    QListWidgetItem,
    QInputDialog,
)

from app.core.struct_builder import (
    load_profile,
    expected_size,
    generate_c_struct,
    ProfileError,
    validate_profile_data,
)
from app.core.serializer import serialize_data
from app.core.deserializer import deserialize_data


def _list_profiles(profiles_dir: Path) -> list[Path]:
    return sorted(profiles_dir.glob("*.json"))


class ProfileManagerDialog(QDialog):
    def __init__(self, profiles_dir: Path, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.profiles_dir = profiles_dir
        self.setWindowTitle("Profile Manager")
        self.resize(860, 560)

        root = QVBoxLayout(self)
        top = QHBoxLayout()
        left = QVBoxLayout()
        right = QVBoxLayout()

        self.list_widget = QListWidget()
        self.list_widget.currentItemChanged.connect(self._on_profile_selected)
        self.editor = QTextEdit()
        self.editor.setPlaceholderText("Konten JSON profile")

        left.addWidget(QLabel("Daftar Profile"))
        left.addWidget(self.list_widget)

        row_actions = QHBoxLayout()
        btn_new = QPushButton("New")
        btn_save = QPushButton("Save")
        btn_delete = QPushButton("Delete")
        btn_new.clicked.connect(self._create_profile)
        btn_save.clicked.connect(self._save_profile)
        btn_delete.clicked.connect(self._delete_profile)
        row_actions.addWidget(btn_new)
        row_actions.addWidget(btn_save)
        row_actions.addWidget(btn_delete)
        row_actions.addStretch()

        right.addWidget(QLabel("JSON Editor"))
        right.addWidget(self.editor, stretch=1)
        right.addLayout(row_actions)

        top.addLayout(left, stretch=1)
        top.addLayout(right, stretch=2)
        root.addLayout(top)

        self._reload_list()

    def _reload_list(self) -> None:
        self.list_widget.clear()
        for profile in _list_profiles(self.profiles_dir):
            item = QListWidgetItem(profile.name)
            item.setData(Qt.UserRole, str(profile))
            self.list_widget.addItem(item)
        if self.list_widget.count() > 0:
            self.list_widget.setCurrentRow(0)
        else:
            self.editor.clear()

    def _on_profile_selected(self, item: QListWidgetItem | None) -> None:
        if not item:
            self.editor.clear()
            return
        path = Path(item.data(Qt.UserRole))
        try:
            self.editor.setText(path.read_text(encoding="utf-8"))
        except Exception as exc:
            QMessageBox.critical(self, "Error", f"Gagal membaca profile:\n{exc}")

    def _create_profile(self) -> None:
        name, ok = QInputDialog.getText(
            self, "Profile Baru", "Nama profile (tanpa .json):", text="NewProfile"
        )
        if not ok or not name.strip():
            return
        file_name = f"{name.strip()}.json"
        target = self.profiles_dir / file_name
        if target.exists():
            QMessageBox.warning(self, "Peringatan", "Profile sudah ada.")
            return

        template = {
            "name": name.strip(),
            "endianness": "little",
            "fields": [{"name": "example", "type": "char", "length": 16}],
        }
        try:
            target.write_text(json.dumps(template, indent=2), encoding="utf-8")
        except Exception as exc:
            QMessageBox.critical(self, "Error", f"Gagal membuat profile:\n{exc}")
            return
        self._reload_list()
        QMessageBox.information(self, "Sukses", f"Profile dibuat: {file_name}")

    def _save_profile(self) -> None:
        item = self.list_widget.currentItem()
        if not item:
            QMessageBox.warning(self, "Peringatan", "Pilih profile terlebih dahulu.")
            return
        raw_text = self.editor.toPlainText().strip()
        if not raw_text:
            QMessageBox.warning(self, "Peringatan", "Editor JSON tidak boleh kosong.")
            return
        try:
            parsed = json.loads(raw_text)
            validate_profile_data(parsed)
        except Exception as exc:
            QMessageBox.critical(self, "Validasi Gagal", str(exc))
            return

        target = Path(item.data(Qt.UserRole))
        try:
            target.write_text(json.dumps(parsed, indent=2), encoding="utf-8")
        except Exception as exc:
            QMessageBox.critical(self, "Error", f"Gagal menyimpan profile:\n{exc}")
            return
        QMessageBox.information(self, "Sukses", f"Profile tersimpan:\n{target.name}")
        self._reload_list()

    def _delete_profile(self) -> None:
        item = self.list_widget.currentItem()
        if not item:
            QMessageBox.warning(self, "Peringatan", "Pilih profile terlebih dahulu.")
            return
        target = Path(item.data(Qt.UserRole))
        answer = QMessageBox.question(
            self, "Konfirmasi", f"Hapus profile '{target.name}'?"
        )
        if answer != QMessageBox.Yes:
            return
        try:
            target.unlink(missing_ok=False)
        except Exception as exc:
            QMessageBox.critical(self, "Error", f"Gagal menghapus profile:\n{exc}")
            return
        self._reload_list()
        QMessageBox.information(self, "Sukses", "Profile berhasil dihapus.")


class _ProfileFormMixin:
    def __init__(self) -> None:
        self.current_profile: dict | None = None
        self.field_widgets: dict[str, QWidget] = {}

    def _build_input_widget(self, field) -> QWidget:
        if field.type == "char":
            line = QLineEdit()
            line.setMaxLength(field.length)
            line.setPlaceholderText(f"Maks {field.length} karakter")
            return line
        if field.type == "bool":
            return QCheckBox("True/1")
        if field.type == "uint8":
            spin = QSpinBox()
            spin.setRange(0, 255)
            return spin
        if field.type == "int32":
            spin = QSpinBox()
            spin.setRange(-(2**31), 2**31 - 1)
            return spin
        raise ProfileError(f"Tipe field tidak didukung: {field.type}")

    def _clear_form(self, form_layout: QFormLayout) -> None:
        while form_layout.rowCount() > 0:
            form_layout.removeRow(0)
        self.field_widgets.clear()

    def _render_form(self, form_layout: QFormLayout) -> None:
        if not self.current_profile:
            self._clear_form(form_layout)
            return

        self._clear_form(form_layout)
        for field in self.current_profile["fields"]:
            widget = self._build_input_widget(field)
            self.field_widgets[field.name] = widget
            form_layout.addRow(QLabel(field.name), widget)

        self._wire_dhcp_logic()
        self._wire_live_preview()

    def _wire_dhcp_logic(self) -> None:
        dhcp = self.field_widgets.get("dhcp")
        if not isinstance(dhcp, QCheckBox):
            return
        dhcp.toggled.connect(self._toggle_ip_fields)
        self._toggle_ip_fields(dhcp.isChecked())

    def _toggle_ip_fields(self, enabled_by_dhcp: bool) -> None:
        for name in ("ip", "gateway", "subnet"):
            widget = self.field_widgets.get(name)
            if widget is not None:
                widget.setEnabled(not enabled_by_dhcp)

    def _collect_values(self) -> dict:
        result: dict = {}
        for field in self.current_profile["fields"]:
            widget = self.field_widgets[field.name]
            if isinstance(widget, QLineEdit):
                result[field.name] = widget.text()
            elif isinstance(widget, QCheckBox):
                result[field.name] = widget.isChecked()
            elif isinstance(widget, QSpinBox):
                result[field.name] = widget.value()
            else:
                raise ProfileError(f"Widget untuk field '{field.name}' tidak dikenali.")
        return result

    def _wire_live_preview(self) -> None:
        callback = getattr(self, "_update_live_preview", None)
        if callback is None:
            return
        for widget in self.field_widgets.values():
            if isinstance(widget, QLineEdit):
                widget.textChanged.connect(callback)
            elif isinstance(widget, QCheckBox):
                widget.toggled.connect(callback)
            elif isinstance(widget, QSpinBox):
                widget.valueChanged.connect(callback)


class CreateBinaryPage(QWidget, _ProfileFormMixin):
    def __init__(self, profiles_dir: str, on_back) -> None:
        QWidget.__init__(self)
        _ProfileFormMixin.__init__(self)
        self.profiles_dir = Path(profiles_dir)
        self.on_back = on_back

        root = QVBoxLayout(self)
        root.setSpacing(12)

        header = QHBoxLayout()
        self.profile_combo = QComboBox()
        self.profile_combo.currentIndexChanged.connect(self._on_profile_changed)
        btn_refresh = QPushButton("Refresh Profile")
        btn_refresh.clicked.connect(self.reload_profiles)
        btn_manage = QPushButton("Manage Profile")
        btn_manage.clicked.connect(self._open_profile_manager)
        btn_back = QPushButton("Back")
        btn_back.clicked.connect(self.on_back)
        header.addWidget(QLabel("Profile"))
        header.addWidget(self.profile_combo, stretch=1)
        header.addWidget(btn_refresh)
        header.addWidget(btn_manage)
        header.addWidget(btn_back)

        self.size_info = QLabel("-")

        self.form_layout = QFormLayout()
        form_container = QWidget()
        form_container.setLayout(self.form_layout)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(form_container)

        self.hex_preview = QTextEdit()
        self.hex_preview.setReadOnly(True)
        self.hex_preview.setPlaceholderText("HEX preview akan muncul setelah serialisasi.")
        self.hex_preview.setMinimumHeight(180)
        self.hex_preview.setMaximumHeight(180)

        self.c_struct_preview = QTextEdit()
        self.c_struct_preview.setReadOnly(True)
        self.c_struct_preview.setMinimumHeight(180)
        self.c_struct_preview.setMaximumHeight(180)

        btn_save = QPushButton("Serialize & Save .bin")
        btn_save.setMinimumHeight(38)
        btn_save.clicked.connect(self._save_binary)

        root.addLayout(header)
        root.addWidget(self.size_info)
        root.addWidget(scroll, stretch=1)

        preview_row = QHBoxLayout()
        left_preview = QVBoxLayout()
        right_preview = QVBoxLayout()
        left_preview.addWidget(QLabel("C struct preview"))
        left_preview.addWidget(self.c_struct_preview)
        right_preview.addWidget(QLabel("HEX preview"))
        right_preview.addWidget(self.hex_preview)
        preview_row.addLayout(left_preview, stretch=1)
        preview_row.addLayout(right_preview, stretch=1)
        root.addLayout(preview_row)
        root.addWidget(btn_save)

        self.reload_profiles()

    def _open_profile_manager(self) -> None:
        dialog = ProfileManagerDialog(self.profiles_dir, self)
        dialog.exec()
        self.reload_profiles()

    def reload_profiles(self) -> None:
        self.profile_combo.blockSignals(True)
        self.profile_combo.clear()
        for profile in _list_profiles(self.profiles_dir):
            self.profile_combo.addItem(profile.name, str(profile))
        self.profile_combo.blockSignals(False)
        self._on_profile_changed()

    def _on_profile_changed(self) -> None:
        path = self.profile_combo.currentData()
        if not path:
            self.current_profile = None
            self._render_form(self.form_layout)
            self.size_info.setText("Tidak ada profile.")
            self.c_struct_preview.clear()
            return

        try:
            self.current_profile = load_profile(path)
            size = expected_size(self.current_profile)
            self.size_info.setText(f"Expected binary size: {size} bytes")
            self.c_struct_preview.setText(generate_c_struct(self.current_profile))
            self._render_form(self.form_layout)
            self._update_live_preview()
        except Exception as exc:
            QMessageBox.critical(self, "Profile Error", str(exc))

    def _update_live_preview(self, *_args) -> None:
        if not self.current_profile:
            self.hex_preview.clear()
            return
        try:
            values = self._collect_values()
            binary = serialize_data(self.current_profile, values)
            self.hex_preview.setText(binary.hex(" ", 1))
        except Exception as exc:
            self.hex_preview.setText(f"Menunggu input valid: {exc}")

    def _save_binary(self) -> None:
        if not self.current_profile:
            QMessageBox.warning(self, "Peringatan", "Pilih profile terlebih dahulu.")
            return
        try:
            values = self._collect_values()
            binary = serialize_data(self.current_profile, values)
        except Exception as exc:
            QMessageBox.critical(self, "Validasi Gagal", str(exc))
            return

        self.hex_preview.setText(binary.hex(" ", 1))

        path, _ = QFileDialog.getSaveFileName(
            self,
            "Simpan Binary File",
            "config.bin",
            "Binary Files (*.bin);;All Files (*)",
        )
        if not path:
            return

        try:
            Path(path).write_bytes(binary)
        except Exception as exc:
            QMessageBox.critical(self, "Gagal Menyimpan", str(exc))
            return
        QMessageBox.information(self, "Sukses", f"Binary berhasil disimpan:\n{path}")


class ReadBinaryPage(QWidget, _ProfileFormMixin):
    def __init__(self, profiles_dir: str, on_back) -> None:
        QWidget.__init__(self)
        _ProfileFormMixin.__init__(self)
        self.profiles_dir = Path(profiles_dir)
        self.on_back = on_back
        self.binary_path: Path | None = None
        self.current_result: list[dict] = []
        self.current_profile_result: dict = {}
        self.current_text_result: list[dict] = []
        self.raw_data: bytes = b""

        root = QVBoxLayout(self)
        root.setSpacing(12)

        top = QHBoxLayout()
        self.file_label = QLabel("Belum memilih file.")
        btn_open_file = QPushButton("Pilih .bin")
        btn_open_file.clicked.connect(self._pick_file)
        btn_back = QPushButton("Back")
        btn_back.clicked.connect(self.on_back)
        top.addWidget(self.file_label, stretch=1)
        top.addWidget(btn_open_file)
        top.addWidget(btn_back)

        self.size_info = QLabel("-")
        self.table = QTableWidget(0, 2)
        self.table.setHorizontalHeaderLabels(["Field", "Value"])
        self.table.horizontalHeader().setStretchLastSection(True)

        self.hex_preview = QTextEdit()
        self.hex_preview.setReadOnly(True)
        self.hex_preview.setMinimumHeight(220)
        self.hex_preview.setMaximumHeight(220)

        self.chk_decode_profile = QCheckBox("Decode sebagai struct (profile)")
        self.chk_decode_profile.setToolTip(
            "Centang hanya untuk file .bin yang memang mengikuti schema profile (mis. config.bin). "
            "Untuk log.bin / file generik, biarkan tidak dicentang."
        )

        buttons = QHBoxLayout()
        btn_decode = QPushButton("Decode")
        btn_decode.clicked.connect(self._decode)
        btn_export_csv = QPushButton("Export CSV")
        btn_export_csv.clicked.connect(self._export_csv)
        buttons.addWidget(btn_decode)
        buttons.addWidget(btn_export_csv)
        buttons.addStretch()

        root.addLayout(top)
        root.addWidget(self.size_info)
        root.addWidget(QLabel("HEX preview"))
        root.addWidget(self.hex_preview)
        root.addWidget(self.chk_decode_profile)
        root.addLayout(buttons)
        root.addWidget(QLabel("Human-readable preview"))
        root.addWidget(self.table, stretch=1)

        self.size_info.setText("Pilih file .bin untuk melihat HEX.")

    def _pick_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Pilih Binary File", "", "Binary Files (*.bin);;All Files (*)"
        )
        if not path:
            return
        self.binary_path = Path(path)
        self.file_label.setText(str(self.binary_path))
        try:
            self.raw_data = self.binary_path.read_bytes()
        except Exception as exc:
            QMessageBox.critical(self, "Gagal Membaca File", str(exc))
            return
        self.size_info.setText(f"Ukuran file: {len(self.raw_data)} bytes")
        self.hex_preview.setText(self.raw_data.hex(" ", 1))
        self.current_result = []
        self.current_profile_result = {}
        self.current_text_result = []
        self.table.setColumnCount(2)
        self.table.setHorizontalHeaderLabels(["Field", "Value"])
        self.table.setRowCount(0)

    def _decode(self) -> None:
        if not self.binary_path or not self.raw_data:
            QMessageBox.warning(self, "Peringatan", "Silakan pilih file .bin terlebih dahulu.")
            return

        try:
            if self.chk_decode_profile.isChecked():
                matched_profile, decoded = self._try_decode_with_profiles(self.raw_data)
                if matched_profile:
                    self.current_profile_result = decoded
                    self.current_result = []
                    self.current_text_result = []
                    self.size_info.setText(
                        f"Ukuran file: {len(self.raw_data)} bytes | Profile: {matched_profile}"
                    )
                    self._render_profile_result(decoded)
                    return
                QMessageBox.warning(
                    self,
                    "Profile",
                    "Tidak ada profile yang ukurannya cocok dengan file ini. "
                    "Decode sebagai teks / byte view.",
                )
            self.current_profile_result = {}
            text_rows = self._decode_text_lines(self.raw_data)
            if text_rows:
                self.current_result = []
                self.current_text_result = text_rows
                self.size_info.setText(
                    f"Ukuran file: {len(self.raw_data)} bytes | Mode decode: Text/Logger"
                )
                self._render_text_result()
                return
            self.current_text_result = []
            self.current_result = self._decode_human_readable(self.raw_data)
        except Exception as exc:
            QMessageBox.critical(self, "Decode Gagal", str(exc))
            return

        self.size_info.setText(
            f"Ukuran file: {len(self.raw_data)} bytes | Mode decode: Universal byte view"
        )
        self._render_universal_result()

    def _try_decode_with_profiles(self, data: bytes) -> tuple[str | None, dict]:
        for profile_path in _list_profiles(self.profiles_dir):
            try:
                profile = load_profile(profile_path)
                if expected_size(profile) != len(data):
                    continue
                decoded = deserialize_data(profile, data)
                return profile["name"], decoded
            except Exception:
                continue
        return None, {}

    def _render_profile_result(self, decoded: dict) -> None:
        self.table.setColumnCount(2)
        self.table.setHorizontalHeaderLabels(["Field", "Value"])
        self.table.setRowCount(0)
        for key, value in decoded.items():
            row = self.table.rowCount()
            self.table.insertRow(row)
            self.table.setItem(row, 0, QTableWidgetItem(str(key)))
            self.table.setItem(row, 1, QTableWidgetItem(str(value)))

    def _render_universal_result(self) -> None:
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["Offset", "HEX", "UInt8", "Int32 LE", "ASCII"])
        self.table.setRowCount(0)
        for row_data in self.current_result:
            row = self.table.rowCount()
            self.table.insertRow(row)
            self.table.setItem(row, 0, QTableWidgetItem(str(row_data["offset"])))
            self.table.setItem(row, 1, QTableWidgetItem(str(row_data["hex"])))
            self.table.setItem(row, 2, QTableWidgetItem(str(row_data["uint8"])))
            self.table.setItem(row, 3, QTableWidgetItem(str(row_data["int32_le"])))
            self.table.setItem(row, 4, QTableWidgetItem(str(row_data["ascii"])))

    def _render_text_result(self) -> None:
        self.table.setColumnCount(2)
        self.table.setHorizontalHeaderLabels(["Line", "Text"])
        self.table.setRowCount(0)
        for row_data in self.current_text_result:
            row = self.table.rowCount()
            self.table.insertRow(row)
            self.table.setItem(row, 0, QTableWidgetItem(str(row_data["line"])))
            self.table.setItem(row, 1, QTableWidgetItem(str(row_data["text"])))

    def _decode_human_readable(self, data: bytes) -> list[dict]:
        rows: list[dict] = []
        for offset in range(len(data)):
            byte = data[offset]
            if 32 <= byte <= 126:
                ascii_char = chr(byte)
            elif byte == 0:
                ascii_char = r"\0"
            else:
                ascii_char = "."

            chunk = data[offset : offset + 4]
            int32_le = ""
            if len(chunk) == 4:
                int32_le = int.from_bytes(chunk, "little", signed=True)

            rows.append(
                {
                    "offset": offset,
                    "hex": f"{byte:02X}",
                    "uint8": byte,
                    "int32_le": int32_le,
                    "ascii": ascii_char,
                }
            )
        return rows

    def _decode_text_lines(self, data: bytes) -> list[dict]:
        """Decode log/teks tanpa profile: UTF-8, toleran noise, cocok untuk logger.bin."""
        if not data:
            return []
        printable = sum(1 for b in data if b in (9, 10, 13) or 32 <= b <= 126)
        ratio = printable / len(data)
        if ratio >= 0.80:
            text = data.decode("utf-8", errors="replace").replace("\x00", "")
            lines = [line.strip() for line in text.splitlines() if line.strip()]
            if lines:
                return [{"line": idx + 1, "text": line} for idx, line in enumerate(lines)]

        lines_out: list[str] = []
        for raw_line in data.split(b"\n"):
            raw_line = raw_line.replace(b"\r", b"").strip()
            if not raw_line:
                continue
            s = raw_line.decode("utf-8", errors="replace").replace("\x00", "")
            s = "".join(ch for ch in s if ch.isprintable() or ch in "\t")
            s = s.strip()
            if not s:
                continue
            good = sum(1 for c in s if c.isprintable() or c in "\t")
            if good / max(len(s), 1) >= 0.85:
                lines_out.append(s)

        if not lines_out:
            return []
        text_chars = sum(len(x) for x in lines_out)
        if text_chars >= min(20, max(1, len(data) // 4)) or len(lines_out) >= 3:
            return [{"line": i + 1, "text": t} for i, t in enumerate(lines_out)]
        return []

    def _export_csv(self) -> None:
        if not self.current_result:
            if not self.current_profile_result and not self.current_text_result:
                QMessageBox.warning(self, "Peringatan", "Belum ada hasil decode untuk diekspor.")
                return
        path, _ = QFileDialog.getSaveFileName(
            self, "Export CSV", "decoded.csv", "CSV Files (*.csv)"
        )
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8", newline="") as file:
                writer = csv.writer(file)
                if self.current_profile_result:
                    writer.writerow(["field", "value"])
                    for key, value in self.current_profile_result.items():
                        writer.writerow([key, value])
                elif self.current_text_result:
                    writer.writerow(["line", "text"])
                    for row in self.current_text_result:
                        writer.writerow([row["line"], row["text"]])
                else:
                    writer.writerow(["offset", "hex", "uint8", "int32_le", "ascii"])
                    for row in self.current_result:
                        writer.writerow(
                            [
                                row["offset"],
                                row["hex"],
                                row["uint8"],
                                row["int32_le"],
                                row["ascii"],
                            ]
                        )
        except Exception as exc:
            QMessageBox.critical(self, "Export Gagal", str(exc))
            return
        QMessageBox.information(self, "Sukses", f"CSV berhasil diekspor:\n{path}")

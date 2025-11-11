from pathlib import Path
from PySide6 import QtWidgets, QtUiTools
from PySide6.QtCore import QFile, QTimer, Qt
from PySide6.QtWidgets import (
    QTableView, QPushButton, QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox,
    QMessageBox, QVBoxLayout
)
from PySide6.QtGui import QStandardItemModel, QStandardItem
from crud import crud

def _get_widget(ui, name, cls, fallback=None):
    w = ui.findChild(cls, name)
    if not w and fallback:
        w = ui.findChild(fallback, name)
    return w

def _fill_table_to_view(table_view, rows):
    model = QStandardItemModel(0, 0, table_view)
    if rows:
        headers = list(rows[0].keys())
        model.setColumnCount(len(headers))
        model.setHorizontalHeaderLabels(headers)
        for r in rows:
            items = [QStandardItem("" if v is None else str(v)) for v in r.values()]
            model.appendRow(items)
    table_view.setModel(model)
    table_view.resizeColumnsToContents()


class PenilaianForm(QtWidgets.QWidget):
    TABLE = "penilaian"
    PK = "id_penilaian"
    UI_FILE = "penilaian.ui"

    FIELD_WIDGETS = {
        "id_penilaian": ("spin", "spinId"),
        "id_client": ("combo", "comboClient"),
        "id_paket": ("combo", "comboPaket"),
        "id_kriteria": ("combo", "comboKriteria"),
        "nilai": ("double", "spinNilai"),
    }

    def __init__(self):
        super().__init__()
        self.db = crud()

        base = Path(__file__).resolve().parent
        ui_path = base / self.UI_FILE
        qf = QFile(str(ui_path))
        if not qf.open(QFile.ReadOnly):
            raise RuntimeError(f"Tidak bisa membuka UI: {ui_path}")
        loader = QtUiTools.QUiLoader()
        self.ui = loader.load(qf, self)
        qf.close()

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0,0,0,0)
        lay.addWidget(self.ui)

        self.table = _get_widget(self.ui, "tableView", QTableView)
        self.btnNew = _get_widget(self.ui, "btnNew", QPushButton)
        self.btnSave = _get_widget(self.ui, "btnSave", QPushButton)
        self.btnUpdate = _get_widget(self.ui, "btnUpdate", QPushButton)
        self.btnDelete = _get_widget(self.ui, "btnDelete", QPushButton)
        self.btnClear = _get_widget(self.ui, "btnClear", QPushButton)
        self.btnRefresh = _get_widget(self.ui, "btnRefresh", QPushButton)
        self.lineSearch = _get_widget(self.ui, "lineSearch", QLineEdit)

        if self.btnNew: self.btnNew.clicked.connect(self.new_record)
        if self.btnSave: self.btnSave.clicked.connect(self.save_record)
        if self.btnUpdate: self.btnUpdate.clicked.connect(self.save_record)
        if self.btnDelete: self.btnDelete.clicked.connect(self.delete_record)
        if self.btnClear: self.btnClear.clicked.connect(self.clear_form)
        if self.btnRefresh: self.btnRefresh.clicked.connect(self.refresh_table)
        if self.lineSearch: self.lineSearch.textChanged.connect(self.search_records)

        self.clear_form()
        QTimer.singleShot(10, self._first_load)
        QTimer.singleShot(0, self._bind_selection)

    def _bind_selection(self):
        if not self.table:
            return
        sm = self.table.selectionModel()
        if sm is None:
            return
        if getattr(self, "_last_sm", None) is sm and getattr(self, "_sel_connected", False):
            return
        old_sm = getattr(self, "_last_sm", None)
        if old_sm is not None and getattr(self, "_sel_connected", False):
            try:
                old_sm.selectionChanged.disconnect(self._on_selection)
            except Exception:
                pass
        try:
            sm.selectionChanged.connect(self._on_selection)
            self._sel_connected = True
            self._last_sm = sm
        except Exception:
            self._sel_connected = False
            self._last_sm = sm

    def _first_load(self):
        try:
            self._load_fk()
            self.refresh_table()
        except Exception as e:
            QMessageBox.warning(self, "DB", f"Gagal load awal: {e}")

    def _load_fk(self):
        # Client
        cmb = _get_widget(self.ui, "comboClient", QComboBox)
        if cmb:
            cmb.clear()
            for r in self.db.fetch_options("client", "id_client", "nama_client"):
                cmb.addItem(str(r["label"]), r["id"])
        # Paket
        cmb = _get_widget(self.ui, "comboPaket", QComboBox)
        if cmb:
            cmb.clear()
            for r in self.db.fetch_options("paket", "id_paket", "nama_paket"):
                cmb.addItem(str(r["label"]), r["id"])
        # Kriteria
        cmb = _get_widget(self.ui, "comboKriteria", QComboBox)
        if cmb:
            cmb.clear()
            for r in self.db.fetch_options("kriteria", "id_kriteria", "nama_kriteria"):
                cmb.addItem(str(r["label"]), r["id"])

    def get_form_data(self):
        data = {}
        for col, (kind, name) in self.FIELD_WIDGETS.items():
            if kind == "spin":
                w = _get_widget(self.ui, name, QSpinBox); data[col] = int(w.value()) if w else None
            elif kind == "double":
                w = _get_widget(self.ui, name, QDoubleSpinBox); data[col] = float(w.value()) if w else None
            elif kind == "combo":
                w = _get_widget(self.ui, name, QComboBox); data[col] = w.currentData() if w else None
        return data

    def set_form_data(self, row: dict):
        for col, (kind, name) in self.FIELD_WIDGETS.items():
            val = row.get(col)
            if kind == "spin":
                w = _get_widget(self.ui, name, QSpinBox)
                if w: w.setValue(int(val) if (val and str(val).isdigit()) else 0)
            elif kind == "double":
                w = _get_widget(self.ui, name, QDoubleSpinBox)
                if w: w.setValue(float(val) if val not in (None,"") else 0.0)
            elif kind == "combo":
                w = _get_widget(self.ui, name, QComboBox)
                if w and val is not None:
                    idx = w.findData(val)
                    if idx >= 0: w.setCurrentIndex(idx)

    def refresh_table(self):
        try:
            rows = self.db.fetch_all(self.TABLE)
        except Exception as e:
            QMessageBox.warning(self, "DB", f"Gagal ambil data: {e}")
            rows = []
        _fill_table_to_view(self.table, rows)
        self._bind_selection()

    def search_records(self, text):
        text = (text or "").strip()
        try:
            rows = self.db.search(self.TABLE, text) if text else self.db.fetch_all(self.TABLE)
        except Exception as e:
            QMessageBox.warning(self, "DB", f"Gagal mencari: {e}")
            rows = []
        _fill_table_to_view(self.table, rows)
        self._bind_selection()

    def _on_selection(self):
        model = self.table.model()
        sel = self.table.selectionModel().selectedRows()
        if not sel: return
        row_idx = sel[0].row()
        row = {}
        for c in range(model.columnCount()):
            header = model.headerData(c, Qt.Horizontal)
            row[header] = model.index(row_idx, c).data()
        if self.PK in row and isinstance(row[self.PK], str) and row[self.PK].isdigit():
            row[self.PK] = int(row[self.PK])
        self.set_form_data(row)

    def new_record(self): self.clear_form()

    def clear_form(self):
        self.set_form_data({
            self.PK: 0,
            "id_client": None,
            "id_paket": None,
            "id_kriteria": None,
            "nilai": 0.0
        })

    def save_record(self):
        data = self.get_form_data()
        rid = int(data.get(self.PK) or 0)
        try:
            if rid == 0:
                data.pop(self.PK, None)
                new_id = self.db.insert(self.TABLE, data)
                QMessageBox.information(self, "Sukses", f"Tambah data (id={new_id})")
            else:
                self.db.update(self.TABLE, self.PK, rid, data)
                QMessageBox.information(self, "Sukses", "Ubah data")
            self.refresh_table()
            self.clear_form()
        except Exception as e:
            QMessageBox.critical(self, "DB", str(e))

    def delete_record(self):
        rid = int(self.get_form_data().get(self.PK) or 0)
        if rid <= 0:
            QMessageBox.information(self, "Hapus", "Pilih baris.")
            return
        if QMessageBox.question(self, "Konfirmasi", "Hapus data ini?") == QMessageBox.Yes:
            try:
                self.db.delete(self.TABLE, self.PK, rid)
                self.refresh_table()
                self.clear_form()
            except Exception as e:
                QMessageBox.critical(self, "DB", str(e))

import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))

from PySide6 import QtWidgets, QtUiTools
from PySide6.QtCore import QFile, Qt

from client import ClientForm
from kriteria import KriteriaForm
from paket import PaketForm
from penilaian import PenilaianForm

UI_FILE = "main.ui"

def load_ui(ui_name: str):
    ui_path = BASE / ui_name
    if not ui_path.exists():
        return None
    f = QFile(str(ui_path))
    if not f.open(QFile.ReadOnly):
        return None
    loader = QtUiTools.QUiLoader()
    w = loader.load(f, None)
    f.close()
    return w

def _open_child(parent, cls):
    child = cls()
    child.setAttribute(Qt.WA_DeleteOnClose, True)
    child.show()
    if not hasattr(parent, "_children"):
        parent._children = []
    parent._children.append(child)

def wire_buttons(win):
    mapping = {
        "btnClient": lambda: _open_child(win, ClientForm),
        "btnKriteria": lambda: _open_child(win, KriteriaForm),
        "btnPaket": lambda: _open_child(win, PaketForm),
        "btnPenilaian": lambda: _open_child(win, PenilaianForm),
    }
    found = False
    for name, handler in mapping.items():
        btn = win.findChild(QtWidgets.QPushButton, name)
        if btn:
            btn.clicked.connect(handler)
            found = True
    if not found:
        # fallback by text
        text_map = {
            "client": lambda: _open_child(win, ClientForm),
            "kriteria": lambda: _open_child(win, KriteriaForm),
            "paket": lambda: _open_child(win, PaketForm),
            "penilaian": lambda: _open_child(win, PenilaianForm),
        }
        for btn in win.findChildren(QtWidgets.QPushButton):
            t = (btn.text() or "").strip().lower()
            if t in text_map:
                btn.clicked.connect(text_map[t])
                found = True
    return found

def build_fallback():
    win = QtWidgets.QMainWindow()
    central = QtWidgets.QWidget()
    win.setCentralWidget(central)
    grid = QtWidgets.QGridLayout(central)
    buttons = [
        ("Client", lambda: _open_child(win, ClientForm)),
        ("Kriteria", lambda: _open_child(win, KriteriaForm)),
        ("Paket", lambda: _open_child(win, PaketForm)),
        ("Penilaian", lambda: _open_child(win, PenilaianForm)),
    ]
    for i, (text, handler) in enumerate(buttons):
        b = QtWidgets.QPushButton(text); b.setMinimumSize(160, 60)
        b.clicked.connect(handler)
        grid.addWidget(b, i // 2, i % 2)
    win.setWindowTitle("Menu Utama (Fallback)")
    win.resize(900, 560)
    return win

def main():
    app = QtWidgets.QApplication(sys.argv)
    win = load_ui(UI_FILE)
    if win is None:
        win = build_fallback()
    else:
        if not win.windowTitle():
            win.setWindowTitle("Menu Utama")
        if win.width() < 820 or win.height() < 520:
            win.resize(900, 560)
        if not wire_buttons(win):
            # Tambahkan toolbar jika objectName tombol beda
            if isinstance(win, QtWidgets.QMainWindow):
                tb = QtWidgets.QToolBar("Menu"); win.addToolBar(tb)
            else:
                tb = QtWidgets.QToolBar("Menu", parent=win)
                lay = win.layout() or QtWidgets.QVBoxLayout(win); lay.addWidget(tb)
            tb.addAction("Client").triggered.connect(lambda: _open_child(win, ClientForm))
            tb.addAction("Kriteria").triggered.connect(lambda: _open_child(win, KriteriaForm))
            tb.addAction("Paket").triggered.connect(lambda: _open_child(win, PaketForm))
            tb.addAction("Penilaian").triggered.connect(lambda: _open_child(win, PenilaianForm))
    win.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()

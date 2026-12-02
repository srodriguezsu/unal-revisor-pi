"""Interfaz de revisión de propiedad intelectual (PySide6)."""

from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QRect, QSettings, QSize, Qt, QThread, QTimer, QUrl, Signal
from PySide6.QtGui import (
    QColor, QDesktopServices, QFont, QFontDatabase, QFontMetrics, QKeySequence, QPainter,
    QShortcut,
)
from PySide6.QtWidgets import (
    QApplication, QButtonGroup, QDialog, QFileDialog, QFrame, QHBoxLayout, QLabel, QLineEdit,
    QListWidget, QListWidgetItem, QMainWindow, QMessageBox, QPlainTextEdit, QProgressBar,
    QPushButton, QScrollArea, QSizePolicy, QSplitter, QStackedWidget, QStyle,
    QStyledItemDelegate, QVBoxLayout, QWidget,
)

from .clasificador import REGLAS_DEFECTO, Sugerencia, cargar_reglas, clasificar, guardar_reglas
from .extractor import Proyecto, extraer

ARCHIVO_REVISION = "revision_pi.json"

# ---------------------------------------------------------------- paleta UNAL
NAVY = "#06132D"
AZUL = "#024060"     # títulos
TEAL = "#00A48A"     # hipervínculos / acción
OLIVA = "#9AB147"
AMARILLO = "#F7F874"
TXT = "#1E2A3B"
MUTED = "#6B7785"
LINEA = "#E6E9EE"
FONDO = "#F5F7F9"
ROJO = "#C62828"

C = {
    "verde": ("#DDF3EF", "#00705E"),
    "ambar": ("#FBFBC4", "#5E5C00"),
    "rojo": ("#FDE8E8", "#9B1C1C"),
    "gris": ("#EEF1F4", "#4B5563"),
    "azul": ("#E2ECF2", AZUL),
}
ESTADO_COLOR = {"Coincide": "verde", "Revisar": "ambar", "Sin dato": "gris"}
FUENTE = "Ancizar Sans"

STYLE = f"""
QWidget {{ color: {TXT}; font-family: "{FUENTE}"; font-size: 14px; }}
QMainWindow, #root {{ background: {FONDO}; }}
#header {{ background: {NAVY}; }}
#appTitle {{ font-size: 17px; font-weight: 700; color: white; }}
#headerSub {{ color: #8FA3BA; font-size: 12px; }}
#muted {{ color: {MUTED}; }}
#small {{ color: {MUTED}; font-size: 12px; }}
#h2 {{ font-size: 12px; font-weight: 700; color: {MUTED}; letter-spacing: 1px; }}
#detailTitle {{ font-size: 21px; font-weight: 700; color: {AZUL}; }}

QPushButton {{ background: white; border: 1px solid #D5DAE1; border-radius: 8px;
              padding: 7px 14px; font-weight: 600; }}
QPushButton:hover {{ border-color: {TEAL}; color: {AZUL}; }}
QPushButton:disabled {{ color: #A7B0BB; border-color: {LINEA}; }}
QPushButton#primary {{ background: {TEAL}; color: white; border: none; }}
QPushButton#primary:hover {{ background: #008C76; color: white; }}
QPushButton#flat {{ border: none; background: transparent; color: {MUTED}; padding: 6px 10px; }}
QPushButton#flat:hover {{ color: {TEAL}; background: #E6F6F3; }}
QPushButton#danger {{ border: none; background: #FDE8E8; color: {ROJO}; padding: 3px 10px;
                      border-radius: 10px; font-size: 12px; }}
QPushButton#danger:hover {{ background: {ROJO}; color: white; }}
#header QPushButton#flat {{ color: #C9D4E0; }}
#header QPushButton#flat:hover {{ color: white; background: #13244A; }}
#header QPushButton#flat:disabled {{ color: #4F607A; }}

QPushButton#chip {{ border: none; background: transparent; color: {MUTED};
                    padding: 6px 12px; border-radius: 15px; font-weight: 600; }}
QPushButton#chip:hover {{ color: {AZUL}; background: #E9EEF2; }}
QPushButton#chip:checked {{ background: {AZUL}; color: white; border-radius: 15px; }}

QPushButton#good, QPushButton#bad {{ padding: 13px; font-size: 15px; border-radius: 10px; }}
QPushButton#good:hover {{ border-color: {TEAL}; color: #00705E; }}
QPushButton#bad:hover {{ border-color: {ROJO}; color: {ROJO}; }}
QPushButton#good:checked {{ background: {TEAL}; color: white; border-color: {TEAL}; }}
QPushButton#bad:checked {{ background: {ROJO}; color: white; border-color: {ROJO}; }}

QLineEdit, QPlainTextEdit {{ background: white; border: 1px solid #D5DAE1; border-radius: 8px;
                             padding: 8px 10px; selection-background-color: {TEAL}; }}
QLineEdit:focus, QPlainTextEdit:focus {{ border: 1px solid {TEAL}; }}
QPlainTextEdit#notas {{ background: {FONDO}; border: 1px solid transparent; }}
QPlainTextEdit#notas:focus {{ background: white; border: 1px solid {TEAL}; }}

#panel {{ background: white; border-radius: 14px; }}
#sep {{ background: {LINEA}; max-height: 1px; min-height: 1px; }}

QListWidget#projects {{ background: white; border: none; border-radius: 14px; outline: none;
                        padding: 6px; }}
QListWidget#tags {{ background: white; border: 1px solid {LINEA}; border-radius: 8px; padding: 4px; }}
QListWidget#tags::item {{ padding: 5px 6px; border-radius: 6px; }}
QListWidget#tags::item:selected {{ background: #E6F6F3; color: {AZUL}; }}
QScrollArea {{ border: none; background: transparent; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 4px 2px; }}
QScrollBar::handle:vertical {{ background: #D5DAE1; border-radius: 3px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: #A7B0BB; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
QProgressBar {{ background: #E3E8ED; border: none; border-radius: 2px; max-height: 4px; }}
QProgressBar::chunk {{ background: {TEAL}; border-radius: 2px; }}
QSplitter::handle {{ background: transparent; }}
QToolTip {{ background: {NAVY}; color: white; border: none; padding: 6px 8px; }}
#toast {{ background: {NAVY}; color: white; border-radius: 10px; padding: 10px 18px; font-weight: 600; }}
"""


def recurso(rel: str) -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return base / "pi_lida" / rel


def cargar_fuentes():
    global FUENTE
    familias = set()
    for f in sorted(recurso("fonts").glob("*.ttf")):
        fid = QFontDatabase.addApplicationFont(str(f))
        familias.update(QFontDatabase.applicationFontFamilies(fid))
    if familias:
        FUENTE = sorted(familias)[0]


def pill(text: str, color: str) -> QLabel:
    bg, fg = C[color]
    lb = QLabel(text)
    lb.setStyleSheet(f"background:{bg}; color:{fg}; border-radius:10px; padding:2px 10px;"
                     "font-weight:700; font-size:12px;")
    lb.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)
    return lb


def label(text="", obj=None, wrap=False) -> QLabel:
    lb = QLabel(text)
    if obj:
        lb.setObjectName(obj)
    lb.setWordWrap(wrap)
    return lb


def sep() -> QFrame:
    return QFrame(objectName="sep")


def limpiar(layout):
    while layout.count():
        it = layout.takeAt(0)
        if w := it.widget():
            w.deleteLater()
        elif it.layout():
            limpiar(it.layout())


def si_no(v: str) -> str:
    return {"Si": "Sí", "No": "No"}.get(v, "—")


# ---------------------------------------------------------------- carga en hilo
class Cargador(QThread):
    progreso = Signal(int, int, str)
    listo = Signal(list)

    def __init__(self, carpeta: Path):
        super().__init__()
        self.carpeta = carpeta

    def run(self):
        files = sorted(self.carpeta.rglob("*.pdf"), key=lambda f: f.name.lower())
        out = []
        for i, f in enumerate(files, 1):
            self.progreso.emit(i, len(files), f.name)
            out.append(extraer(f))
        self.listo.emit(out)


# ---------------------------------------------------------------- filas de la lista
class FilaDelegate(QStyledItemDelegate):
    """Fila limpia: código y título; un punto de color solo si hay algo que mirar,
    y el veredicto como un icono discreto."""

    H = 68

    def __init__(self, win: "Ventana"):
        super().__init__()
        self.win = win

    def sizeHint(self, option, index):
        return QSize(300, self.H)

    def paint(self, p: QPainter, opt, index):
        archivo = index.data(Qt.UserRole)
        pr = self.win.por_archivo[archivo]
        s = self.win.sugerencias[archivo]
        ver = self.win.revision.get(archivo, {}).get("veredicto", "")
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        r = opt.rect.adjusted(2, 1, -2, -1)
        sel = bool(opt.state & QStyle.State_Selected)
        hover = bool(opt.state & QStyle.State_MouseOver)
        if sel or hover:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#E6F6F3" if sel else "#F3F6F8"))
            p.drawRoundedRect(r, 10, 10)
        if sel:
            p.setBrush(QColor(TEAL))
            p.drawRoundedRect(QRect(r.left(), r.top() + 14, 3, r.height() - 28), 1.5, 1.5)

        x0, ancho = r.left() + 18, r.width() - 64
        f_cod = QFont(FUENTE)
        f_cod.setPixelSize(12)
        f_cod.setWeight(QFont.DemiBold)
        f_tit = QFont(FUENTE)
        f_tit.setPixelSize(14)
        f_tit.setWeight(QFont.DemiBold if sel else QFont.Medium)

        # código + estado en texto pequeño
        p.setFont(f_cod)
        p.setPen(QColor(MUTED))
        cod = pr.codigo or "sin código"
        p.drawText(QRect(x0, r.top() + 12, ancho, 16), Qt.AlignLeft | Qt.AlignVCenter, cod)
        if s.estado != "Coincide":
            cx = x0 + QFontMetrics(f_cod).horizontalAdvance(cod) + 10
            color = {"Revisar": "#B8B500", "Sin dato": "#A7B0BB"}[s.estado]
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(color))
            p.drawEllipse(cx, r.top() + 17, 6, 6)
            p.setPen(QColor("#7A7800" if s.estado == "Revisar" else MUTED))
            p.drawText(QRect(cx + 10, r.top() + 12, 200, 16), Qt.AlignLeft | Qt.AlignVCenter,
                       "Revisar" if s.estado == "Revisar" else "Sin dato")

        # título
        p.setFont(f_tit)
        p.setPen(QColor(AZUL if sel else TXT))
        tit = QFontMetrics(f_tit).elidedText(pr.titulo or pr.archivo, Qt.ElideRight, ancho)
        p.drawText(QRect(x0, r.top() + 32, ancho, 22), Qt.AlignLeft | Qt.AlignVCenter, tit)

        # veredicto: círculo con ✓ / ✕ a la derecha
        if ver:
            c = QRect(r.right() - 38, r.center().y() - 11, 22, 22)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(TEAL if ver == "bien" else ROJO))
            p.drawEllipse(c)
            f = QFont(FUENTE)
            f.setPixelSize(13)
            f.setBold(True)
            p.setFont(f)
            p.setPen(QColor("white"))
            p.drawText(c, Qt.AlignCenter, "✓" if ver == "bien" else "✕")
        p.restore()


# ---------------------------------------------------------------- editor de reglas
class ListaTags(QWidget):
    cambio = Signal()

    def __init__(self, titulo: str, ayuda: str, color: str, palabras: list[str]):
        super().__init__()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)
        # encabezado: nombre + contador; el contador cede su lugar a "Quitar"
        # cuando hay palabras seleccionadas (acción contextual, justo sobre la lista)
        head = QHBoxLayout()
        head.addWidget(pill(titulo, color))
        head.addStretch()
        self.contador = label("", "small")
        head.addWidget(self.contador)
        self.btn_quitar = QPushButton("", objectName="danger")
        self.btn_quitar.setToolTip("Quitar las palabras seleccionadas (Supr)")
        self.btn_quitar.clicked.connect(self.quitar)
        self.btn_quitar.hide()
        head.addWidget(self.btn_quitar)
        lay.addLayout(head)
        lay.addWidget(label(ayuda, "small", wrap=True))

        # arriba: buscar dentro de la lista
        self.filtro = QLineEdit(placeholderText="🔍  Buscar en la lista")
        self.filtro.setClearButtonEnabled(True)
        self.filtro.textChanged.connect(self._filtrar)
        lay.addWidget(self.filtro)

        self.lista = QListWidget(objectName="tags")
        self.lista.setSelectionMode(QListWidget.ExtendedSelection)
        self.lista.itemChanged.connect(lambda *_: self._actualizar())
        self.lista.itemSelectionChanged.connect(self._seleccion)
        lay.addWidget(self.lista, 1)

        # abajo: agregar palabras nuevas
        fila = QHBoxLayout()
        fila.setSpacing(8)
        self.entrada = QLineEdit(placeholderText="Nueva palabra o frase")
        self.entrada.returnPressed.connect(self.agregar)
        agregar = QPushButton("+ Agregar")
        agregar.clicked.connect(self.agregar)
        fila.addWidget(self.entrada, 1)
        fila.addWidget(agregar)
        lay.addLayout(fila)
        self.aviso = label("", "small")
        self.aviso.hide()
        lay.addWidget(self.aviso)

        QShortcut(QKeySequence.Delete, self.lista, self.quitar)
        self.set_palabras(palabras)

    def _seleccion(self):
        n = len(self.lista.selectedItems())
        self.btn_quitar.setVisible(n > 0)
        self.contador.setVisible(n == 0)
        self.btn_quitar.setText(f"Quitar {n} seleccionada{'s' if n > 1 else ''}" if n else "")

    def set_palabras(self, palabras):
        self.lista.blockSignals(True)
        self.lista.clear()
        for w in palabras:
            self._item(w)
        self.lista.blockSignals(False)
        self._actualizar()

    def _item(self, w):
        it = QListWidgetItem(w)
        it.setFlags(it.flags() | Qt.ItemIsEditable)
        self.lista.addItem(it)
        return it

    def palabras(self) -> list[str]:
        vistos, out = set(), []
        for i in range(self.lista.count()):
            w = self.lista.item(i).text().strip()
            if w and w.lower() not in vistos:
                vistos.add(w.lower())
                out.append(w)
        return out

    def agregar(self):
        w = self.entrada.text().strip()
        if not w:
            return
        if w.lower() in {x.lower() for x in self.palabras()}:
            self._avisar(f"«{w}» ya está en la lista")
            self.entrada.selectAll()
            return
        self.filtro.clear()  # que la palabra nueva quede a la vista
        it = self._item(w)
        self.lista.clearSelection()
        self.lista.scrollToItem(it)
        self.entrada.clear()
        self._avisar(f"«{w}» agregada")
        self._actualizar()

    def _avisar(self, txt):
        self.aviso.setText(txt)
        self.aviso.show()
        QTimer.singleShot(2200, self.aviso.hide)

    def quitar(self):
        sel = self.lista.selectedItems()
        if not sel:
            return
        for it in sel:
            self.lista.takeItem(self.lista.row(it))
        self._avisar(f"{len(sel)} palabra{'s' if len(sel) > 1 else ''} quitada{'s' if len(sel) > 1 else ''}")
        self._actualizar()

    def _filtrar(self, q):
        q = q.lower().strip()
        for i in range(self.lista.count()):
            it = self.lista.item(i)
            it.setHidden(bool(q) and q not in it.text().lower())

    def _actualizar(self):
        self.contador.setText(f"{len(self.palabras())} palabras")
        self.cambio.emit()


class DialogoReglas(QDialog):
    def __init__(self, parent: "Ventana"):
        super().__init__(parent)
        self.win = parent
        self.setWindowTitle("Reglas del clasificador")
        self.resize(860, 620)
        self.setStyleSheet(f"QDialog {{ background: {FONDO}; }}")
        reglas = parent.reglas
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 24, 28, 22)
        lay.setSpacing(14)
        lay.addWidget(label("Reglas del clasificador", "detailTitle"))
        lay.addWidget(label(
            "Se revisa el nombre de cada producto, sin importar tildes ni mayúsculas. "
            "Las palabras <b>académicas</b> tienen prioridad. Doble clic para editar una palabra.",
            "muted", wrap=True))

        cols = QHBoxLayout()
        cols.setSpacing(16)
        self.si = ListaTags("Sugiere PI", "Productos que suelen generar un activo de PI.",
                            "verde", reglas.get("sugieren_pi", []))
        self.no = ListaTags("Académico", "Productos que por sí solos no indican PI.",
                            "gris", reglas.get("no_sugieren_pi", []))
        for w in (self.si, self.no):
            card = QFrame(objectName="panel")
            cl = QVBoxLayout(card)
            cl.setContentsMargins(18, 16, 18, 16)
            cl.addWidget(w)
            cols.addWidget(card)
            w.cambio.connect(self._previsualizar)
        lay.addLayout(cols, 1)

        abajo = QHBoxLayout()
        self.preview = label("", "muted")
        abajo.addWidget(self.preview, 1)
        rest = QPushButton("Restaurar", objectName="flat")
        rest.setToolTip("Volver a las palabras por defecto")
        rest.clicked.connect(self._restaurar)
        cancel = QPushButton("Cancelar")
        cancel.clicked.connect(self.reject)
        ok = QPushButton("Guardar", objectName="primary")
        ok.clicked.connect(self._guardar)
        for b in (rest, cancel, ok):
            abajo.addWidget(b)
        lay.addLayout(abajo)
        self._previsualizar()

    def reglas(self) -> dict:
        return {"_ayuda": REGLAS_DEFECTO["_ayuda"],
                "sugieren_pi": self.si.palabras(), "no_sugieren_pi": self.no.palabras()}

    def _previsualizar(self):
        if not hasattr(self, "preview"):
            return
        if not self.win.proyectos:
            self.preview.setText("")
            return
        r = self.reglas()
        nuevos = {p.archivo: clasificar(p, r).estado for p in self.win.proyectos}
        cambian = sum(1 for a, e in nuevos.items() if e != self.win.sugerencias[a].estado)
        n_rev = sum(1 for e in nuevos.values() if e == "Revisar")
        txt = f"Con estas reglas: <b>{n_rev}</b> proyectos para revisar"
        if cambian:
            txt += f" · <span style='color:{TEAL}'><b>{cambian}</b> cambian</span>"
        self.preview.setText(txt)

    def _restaurar(self):
        self.si.set_palabras(REGLAS_DEFECTO["sugieren_pi"])
        self.no.set_palabras(REGLAS_DEFECTO["no_sugieren_pi"])

    def _guardar(self):
        try:
            guardar_reglas(self.reglas())
        except OSError as e:
            QMessageBox.warning(self, "Error", f"No se pudieron guardar las reglas:\n{e}")
            return
        self.accept()


# ---------------------------------------------------------------- ventana principal
class Ventana(QMainWindow):
    FILTROS = [
        ("todos", "Todos"),
        ("pendientes", "Sin revisar"),
        ("senalados", "Para revisar"),
        ("mal", "Mal marcados"),
        ("sindato", "Sin dato"),
    ]

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Revisión de Propiedad Intelectual · UNAL")
        self.resize(1360, 860)
        self.setAcceptDrops(True)
        self.settings = QSettings("PIMRE", "pi-lida")
        self.carpeta: Path | None = None
        self.proyectos: list[Proyecto] = []
        self.por_archivo: dict[str, Proyecto] = {}
        self.sugerencias: dict[str, Sugerencia] = {}
        self.revision: dict[str, dict] = {}
        self.reglas = cargar_reglas()
        self.filtro = "todos"
        self._actual: Proyecto | None = None

        root = QWidget(objectName="root")
        rl = QVBoxLayout(root)
        rl.setContentsMargins(0, 0, 0, 0)
        rl.setSpacing(0)
        rl.addWidget(self._header())
        self.stack = QStackedWidget()
        self.stack.addWidget(self._pagina_vacia())
        self.stack.addWidget(self._pagina_carga())
        self.stack.addWidget(self._pagina_principal())
        rl.addWidget(self.stack, 1)
        self.setCentralWidget(root)

        self.toast = QLabel(self, objectName="toast")
        self.toast.hide()

        for seq, fn in [
            ("Ctrl+B", lambda: self.marcar("bien", avanzar=True)),
            ("Ctrl+M", lambda: self.marcar("mal", avanzar=True)),
            ("Ctrl+O", self.elegir_carpeta),
            ("Ctrl+F", lambda: (self.buscar.setFocus(), self.buscar.selectAll())),
            ("Ctrl+E", self.exportar),
            ("Alt+Down", lambda: self.mover(1)),
            ("Alt+Up", lambda: self.mover(-1)),
        ]:
            QShortcut(QKeySequence(seq), self, fn)

        ult = self.settings.value("carpeta")
        if ult and Path(ult).is_dir():
            QTimer.singleShot(0, lambda: self.cargar(Path(ult)))

    # ------------------------------------------------------------ construcción
    def _header(self) -> QWidget:
        h = QFrame(objectName="header")
        lay = QHBoxLayout(h)
        lay.setContentsMargins(24, 12, 20, 12)
        lay.setSpacing(6)
        tl = QVBoxLayout()
        tl.setSpacing(0)
        tl.addWidget(label("Revisión de Propiedad Intelectual", "appTitle"))
        self.lbl_carpeta = label("Ninguna carpeta abierta", "headerSub")
        tl.addWidget(self.lbl_carpeta)
        lay.addLayout(tl)
        lay.addStretch()
        b = QPushButton("Abrir carpeta", objectName="flat")
        b.setToolTip("Ctrl+O · también puedes arrastrar una carpeta a la ventana")
        b.clicked.connect(self.elegir_carpeta)
        self.btn_reglas = QPushButton("Reglas", objectName="flat")
        self.btn_reglas.setToolTip("Editar las palabras clave del clasificador")
        self.btn_reglas.clicked.connect(self.editar_reglas)
        self.btn_export = QPushButton("Exportar", objectName="flat")
        self.btn_export.setToolTip("Exportar a Excel (Ctrl+E)")
        self.btn_export.clicked.connect(self.exportar)
        self.btn_export.setEnabled(False)
        for w in (b, self.btn_reglas, self.btn_export):
            lay.addWidget(w)
        return h

    def _pagina_vacia(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.addStretch()
        box = QWidget()
        box.setFixedWidth(460)
        cl = QVBoxLayout(box)
        cl.setSpacing(12)
        t = label("Abre la carpeta con los reportes de Hermes", "detailTitle", wrap=True)
        t.setAlignment(Qt.AlignCenter)
        cl.addWidget(t)
        s = label("Se leen todos los PDF de la carpeta. Tus revisiones se guardan solas, "
                  "junto a los archivos.", "muted", wrap=True)
        s.setAlignment(Qt.AlignCenter)
        cl.addWidget(s)
        cl.addSpacing(8)
        b = QPushButton("Elegir carpeta", objectName="primary")
        b.setMinimumHeight(44)
        b.clicked.connect(self.elegir_carpeta)
        cl.addWidget(b)
        d = label("o arrástrala a esta ventana", "small")
        d.setAlignment(Qt.AlignCenter)
        cl.addWidget(d)
        lay.addWidget(box, 0, Qt.AlignHCenter)
        lay.addStretch()
        return w

    def _pagina_carga(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.addStretch()
        box = QWidget()
        box.setFixedWidth(400)
        bl = QVBoxLayout(box)
        bl.setSpacing(10)
        bl.addWidget(label("Leyendo los PDF…", "detailTitle"))
        self.carga_bar = QProgressBar(textVisible=False)
        bl.addWidget(self.carga_bar)
        self.carga_lbl = label("", "small")
        bl.addWidget(self.carga_lbl)
        lay.addWidget(box, 0, Qt.AlignHCenter)
        lay.addStretch()
        return w

    def _pagina_principal(self) -> QWidget:
        w = QWidget()
        lay = QHBoxLayout(w)
        lay.setContentsMargins(20, 18, 20, 18)
        split = QSplitter()
        split.setHandleWidth(18)

        # --- izquierda: búsqueda, filtros, lista, progreso
        izq = QWidget()
        il = QVBoxLayout(izq)
        il.setContentsMargins(0, 0, 0, 0)
        il.setSpacing(10)
        self.buscar = QLineEdit(placeholderText="Buscar código o título")
        self.buscar.setClearButtonEnabled(True)
        self.buscar.setToolTip("Ctrl+F")
        self.buscar.textChanged.connect(self.refrescar_lista)
        il.addWidget(self.buscar)

        chips = QHBoxLayout()
        chips.setSpacing(2)
        self.grupo = QButtonGroup(self)
        self.chips: dict[str, QPushButton] = {}
        for clave, txt in self.FILTROS:
            b = QPushButton(txt, objectName="chip", checkable=True)
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _=False, k=clave: self.set_filtro(k))
            self.grupo.addButton(b)
            self.chips[clave] = b
            chips.addWidget(b)
        chips.addStretch()
        il.addLayout(chips)

        self.lista = QListWidget(objectName="projects")
        self.lista.setItemDelegate(FilaDelegate(self))
        self.lista.setMouseTracking(True)
        self.lista.setVerticalScrollMode(QListWidget.ScrollPerPixel)
        self.lista.currentItemChanged.connect(lambda *_: self.mostrar_detalle())
        il.addWidget(self.lista, 1)
        self.vacio_filtro = label("No hay proyectos en este filtro", "muted")
        self.vacio_filtro.setAlignment(Qt.AlignCenter)
        il.addWidget(self.vacio_filtro, 1)
        self.bar_progreso = QProgressBar(textVisible=False)
        il.addWidget(self.bar_progreso)
        self.lbl_progreso = label("", "small")
        il.addWidget(self.lbl_progreso)
        split.addWidget(izq)

        # --- derecha: detalle
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self.detalle = QFrame(objectName="panel")
        scroll.setWidget(self.detalle)
        self._construir_detalle()
        split.addWidget(scroll)
        split.setSizes([460, 900])
        split.setChildrenCollapsible(False)
        lay.addWidget(split)
        return w

    def _construir_detalle(self):
        d = QVBoxLayout(self.detalle)
        d.setContentsMargins(36, 28, 36, 28)
        d.setSpacing(0)

        top = QHBoxLayout()
        self.det_meta = label("", "small")
        top.addWidget(self.det_meta)
        top.addStretch()
        self.btn_pdf = QPushButton("Ver PDF ↗", objectName="flat")
        self.btn_pdf.clicked.connect(self.abrir_pdf)
        top.addWidget(self.btn_pdf)
        d.addLayout(top)
        d.addSpacing(4)
        self.det_titulo = label("", "detailTitle", wrap=True)
        self.det_titulo.setTextInteractionFlags(Qt.TextSelectableByMouse)
        d.addWidget(self.det_titulo)
        d.addSpacing(22)

        # resumen: una sola franja con lo declarado, lo sugerido y qué pasa
        self.resumen = QFrame()
        rl = QVBoxLayout(self.resumen)
        rl.setContentsMargins(18, 14, 18, 14)
        rl.setSpacing(4)
        self.res_linea = label("", wrap=True)
        self.res_explica = label("", wrap=True)
        rl.addWidget(self.res_linea)
        rl.addWidget(self.res_explica)
        d.addWidget(self.resumen)

        self.errores = label("", "small", wrap=True)
        self.errores.setStyleSheet(f"color: {ROJO}; padding-top: 8px;")
        d.addWidget(self.errores)
        d.addSpacing(26)

        d.addWidget(label("PRODUCTOS", "h2"))
        d.addSpacing(6)
        self.prod_box = QVBoxLayout()
        self.prod_box.setSpacing(0)
        d.addLayout(self.prod_box)
        d.addSpacing(30)

        d.addWidget(label("¿LA PI ESTÁ BIEN MARCADA?", "h2"))
        d.addSpacing(10)
        vb = QHBoxLayout()
        vb.setSpacing(12)
        self.btn_bien = QPushButton("✓  Sí, bien marcada", objectName="good", checkable=True)
        self.btn_mal = QPushButton("✕  No, mal marcada", objectName="bad", checkable=True)
        self.btn_bien.setToolTip("Ctrl+B — marca y pasa al siguiente")
        self.btn_mal.setToolTip("Ctrl+M — marca y pasa al siguiente")
        self.btn_bien.clicked.connect(lambda: self.marcar("bien"))
        self.btn_mal.clicked.connect(lambda: self.marcar("mal"))
        vb.addWidget(self.btn_bien)
        vb.addWidget(self.btn_mal)
        d.addLayout(vb)
        d.addSpacing(10)
        self.notas = QPlainTextEdit(objectName="notas", placeholderText="Agregar una nota…")
        self.notas.setFixedHeight(70)
        self.notas.textChanged.connect(self.guardar_notas)
        d.addWidget(self.notas)
        d.addStretch()

        nav = QHBoxLayout()
        nav.addStretch()
        ant = QPushButton("← Anterior", objectName="flat")
        sig = QPushButton("Siguiente →", objectName="flat")
        ant.setToolTip("Alt+↑")
        sig.setToolTip("Alt+↓")
        ant.clicked.connect(lambda: self.mover(-1))
        sig.clicked.connect(lambda: self.mover(1))
        nav.addWidget(ant)
        nav.addWidget(sig)
        d.addSpacing(16)
        d.addLayout(nav)

    # ------------------------------------------------------------ toast / drag&drop
    def notificar(self, texto: str):
        self.toast.setText(texto)
        self.toast.adjustSize()
        self.toast.move((self.width() - self.toast.width()) // 2, self.height() - self.toast.height() - 28)
        self.toast.raise_()
        self.toast.show()
        QTimer.singleShot(2600, self.toast.hide)

    def dragEnterEvent(self, e):
        urls = e.mimeData().urls()
        if urls and Path(urls[0].toLocalFile()).is_dir():
            e.acceptProposedAction()

    def dropEvent(self, e):
        self.cargar(Path(e.mimeData().urls()[0].toLocalFile()))

    # ------------------------------------------------------------ carga
    def elegir_carpeta(self):
        d = QFileDialog.getExistingDirectory(self, "Carpeta con los PDF", str(self.carpeta or Path.home()))
        if d:
            self.cargar(Path(d))

    def cargar(self, carpeta: Path):
        if getattr(self, "hilo", None) and self.hilo.isRunning():
            return
        self.carpeta = carpeta
        self.settings.setValue("carpeta", str(carpeta))
        self.lbl_carpeta.setText(str(carpeta))
        f = carpeta / ARCHIVO_REVISION
        try:
            self.revision = json.loads(f.read_text("utf-8")) if f.exists() else {}
        except (OSError, json.JSONDecodeError):
            self.revision = {}
        self.stack.setCurrentIndex(1)
        self.carga_lbl.setText("Buscando archivos…")
        self.hilo = Cargador(carpeta)
        self.hilo.progreso.connect(self._progreso_carga)
        self.hilo.listo.connect(self._cargado)
        self.hilo.start()

    def _progreso_carga(self, i, n, nombre):
        self.carga_bar.setMaximum(n)
        self.carga_bar.setValue(i)
        self.carga_lbl.setText(f"{i} de {n} · {nombre}")

    def _cargado(self, proyectos: list[Proyecto]):
        self.proyectos = proyectos
        self.por_archivo = {p.archivo: p for p in proyectos}
        self.reclasificar()
        self.btn_export.setEnabled(bool(proyectos))
        if not proyectos:
            self.stack.setCurrentIndex(0)
            QMessageBox.information(self, "Sin PDF", "No se encontraron archivos PDF en esa carpeta.")
            return
        self.stack.setCurrentIndex(2)
        self.set_filtro("todos")
        if self.lista.count():
            self.lista.setCurrentRow(0)
        self.lista.setFocus()

    def reclasificar(self):
        self.sugerencias = {p.archivo: clasificar(p, self.reglas) for p in self.proyectos}

    # ------------------------------------------------------------ lista
    def set_filtro(self, clave: str):
        self.filtro = clave
        self.chips[clave].setChecked(True)
        self.refrescar_lista()

    def _visible(self, p: Proyecto) -> bool:
        s = self.sugerencias[p.archivo]
        v = self.revision.get(p.archivo, {}).get("veredicto", "")
        ok = {
            "todos": True,
            "pendientes": not v,
            "senalados": s.estado == "Revisar",
            "mal": v == "mal",
            "sindato": s.estado == "Sin dato",
        }[self.filtro]
        q = self.buscar.text().strip().lower()
        return ok and (not q or q in p.codigo.lower() or q in p.titulo.lower() or q in p.archivo.lower())

    def refrescar_lista(self):
        sel = self._actual.archivo if self._actual else None
        self.lista.blockSignals(True)
        self.lista.clear()
        fila_sel = -1
        for p in self.proyectos:
            if not self._visible(p):
                continue
            it = QListWidgetItem()
            it.setData(Qt.UserRole, p.archivo)
            self.lista.addItem(it)
            if p.archivo == sel:
                fila_sel = self.lista.count() - 1
        self.lista.blockSignals(False)
        vacio = self.lista.count() == 0
        self.vacio_filtro.setVisible(vacio)
        self.lista.setVisible(not vacio)
        if fila_sel >= 0:
            self.lista.setCurrentRow(fila_sel)
        elif self.lista.count():
            self.lista.setCurrentRow(0)
        else:
            self.mostrar_detalle()
        self._estadisticas()

    def _estadisticas(self):
        ver = lambda a: self.revision.get(a, {}).get("veredicto", "")  # noqa: E731
        n = len(self.proyectos)
        hechos = sum(1 for p in self.proyectos if ver(p.archivo))
        cuentas = {
            "todos": n,
            "pendientes": n - hechos,
            "senalados": sum(1 for s in self.sugerencias.values() if s.estado == "Revisar"),
            "mal": sum(1 for p in self.proyectos if ver(p.archivo) == "mal"),
            "sindato": sum(1 for s in self.sugerencias.values() if s.estado == "Sin dato"),
        }
        for k, txt in self.FILTROS:
            self.chips[k].setText(f"{txt}  {cuentas[k]}")
        self.bar_progreso.setMaximum(max(n, 1))
        self.bar_progreso.setValue(hechos)
        self.lbl_progreso.setText(
            "Todo revisado ✓" if n and hechos == n else f"{hechos} de {n} revisados")

    def mover(self, delta: int):
        if not self.lista.count():
            return
        r = max(0, min(self.lista.count() - 1, self.lista.currentRow() + delta))
        self.lista.setCurrentRow(r)

    # ------------------------------------------------------------ detalle
    def mostrar_detalle(self):
        it = self.lista.currentItem()
        self.detalle.setVisible(it is not None)
        if not it:
            self._actual = None
            return
        p = self.por_archivo[it.data(Qt.UserRole)]
        self._actual = p
        s = self.sugerencias[p.archivo]

        self.det_meta.setText(f"{p.codigo or 'Sin código'}  ·  {p.archivo}")
        self.det_titulo.setText(p.titulo or "(sin título)")

        # franja de resumen
        bg, fg = C[ESTADO_COLOR[s.estado]]
        self.resumen.setStyleSheet(f"background:{bg}; border-radius:10px;")
        decl = si_no(p.pi)
        activo = f" <span style='color:{MUTED}'>({p.pi_activos.lower()})</span>" if p.pi_activos else ""
        sug = si_no(s.sugerido) if s.sugerido != "?" else "—"
        self.res_linea.setText(
            f"Declara <b>{decl}</b>{activo} &nbsp;&nbsp;·&nbsp;&nbsp; Sugerencia <b>{sug}</b>")
        self.res_linea.setStyleSheet(f"font-size:16px; color:{AZUL}; background:transparent;")
        if s.estado == "Coincide":
            msg = "Lo declarado coincide con los productos."
        elif s.estado == "Revisar" and p.pi == "Si":
            msg = "Declara PI, pero ningún producto parece generar un activo de PI."
        elif s.estado == "Revisar":
            msg = f"No declara PI, pero {s.n_pi} producto(s) podrían generarla."
        elif not p.pi:
            msg = "El documento no tiene sección de propiedad intelectual."
        else:
            msg = "No se encontraron productos para comparar."
        self.res_explica.setText(msg)
        self.res_explica.setStyleSheet(f"color:{fg}; font-weight:600; background:transparent;")

        self.errores.setVisible(bool(p.errores) and s.estado != "Sin dato")
        self.errores.setText(" · ".join(p.errores))

        # productos: lista simple con separadores; solo se resalta lo que sugiere PI
        limpiar(self.prod_box)
        if not s.detalle:
            self.prod_box.addWidget(label("No se encontraron productos.", "muted"))
        for i, c in enumerate(s.detalle):
            if i:
                self.prod_box.addWidget(sep())
            row = QWidget()
            rl = QHBoxLayout(row)
            rl.setContentsMargins(0, 10, 0, 10)
            rl.setSpacing(14)
            q = label(f"{c.cantidad or '–'}×", "small")
            q.setFixedWidth(26)
            q.setAlignment(Qt.AlignRight | Qt.AlignTop)
            rl.addWidget(q, 0, Qt.AlignTop)
            n = label(c.producto, wrap=True)
            n.setTextInteractionFlags(Qt.TextSelectableByMouse)
            rl.addWidget(n, 1)
            if c.tipo == "pi":
                rl.addWidget(pill(f"Sugiere PI · {c.palabra}", "verde"), 0, Qt.AlignTop)
            row.setToolTip({"pi": f"Contiene «{c.palabra}» (regla: sugiere PI)",
                            "academico": f"Contiene «{c.palabra}» (regla: académico)",
                            "ninguno": "Ninguna regla aplica"}[c.tipo])
            self.prod_box.addWidget(row)

        ver = self.revision.get(p.archivo, {}).get("veredicto", "")
        self.btn_bien.setChecked(ver == "bien")
        self.btn_mal.setChecked(ver == "mal")
        self.notas.blockSignals(True)
        self.notas.setPlainText(self.revision.get(p.archivo, {}).get("notas", ""))
        self.notas.blockSignals(False)

    # ------------------------------------------------------------ revisión
    def marcar(self, veredicto: str, avanzar=False):
        if not self._actual:
            return
        r = self.revision.setdefault(self._actual.archivo, {})
        # clic sobre el botón ya activo => quitar la marca
        if not avanzar and r.get("veredicto") == veredicto:
            veredicto = ""
        r["veredicto"] = veredicto
        r["fecha"] = datetime.now().isoformat(timespec="seconds")
        self._guardar()
        archivo = self._actual.archivo
        fila = self.lista.currentRow()
        self.refrescar_lista()  # puede sacar el proyecto del filtro actual
        cur = self.lista.currentItem()
        if cur is None or cur.data(Qt.UserRole) != archivo:
            self.lista.setCurrentRow(min(fila, self.lista.count() - 1))
        elif avanzar:
            self.mover(1)
        self.mostrar_detalle()

    def guardar_notas(self):
        if self._actual:
            self.revision.setdefault(self._actual.archivo, {})["notas"] = self.notas.toPlainText()
            self._guardar()

    def _guardar(self):
        if not self.carpeta:
            return
        try:
            (self.carpeta / ARCHIVO_REVISION).write_text(
                json.dumps(self.revision, ensure_ascii=False, indent=2), "utf-8")
        except OSError as e:
            QMessageBox.warning(self, "Error", f"No se pudo guardar la revisión:\n{e}")

    def abrir_pdf(self):
        if self._actual and self.carpeta:
            f = next(self.carpeta.rglob(self._actual.archivo), None)
            if f:
                QDesktopServices.openUrl(QUrl.fromLocalFile(str(f)))

    # ------------------------------------------------------------ reglas
    def editar_reglas(self):
        dlg = DialogoReglas(self)
        if dlg.exec():
            self.reglas = cargar_reglas()
            self.reclasificar()
            self.refrescar_lista()
            self.mostrar_detalle()
            self.notificar("Reglas guardadas y proyectos reclasificados")

    # ------------------------------------------------------------ export
    def exportar(self):
        if not self.proyectos:
            return
        destino, _ = QFileDialog.getSaveFileName(
            self, "Exportar", str((self.carpeta or Path.home()) / "revision_pi.xlsx"), "Excel (*.xlsx)")
        if not destino:
            return
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Font, PatternFill

        wb = Workbook()
        ws = wb.active
        ws.title = "Proyectos"
        ws.append(["Archivo", "Código", "Título", "Productos", "PI declarada",
                   "Revisión", "Notas", "Avisos de extracción"])
        for p in self.proyectos:
            r = self.revision.get(p.archivo, {})
            ws.append([
                p.archivo, p.codigo, p.titulo,
                "\n".join(f"{x.nombre} ({x.cantidad})" for x in p.productos),
                si_no(p.pi) if p.pi else "Sin dato",
                {"bien": "Bien marcada", "mal": "Mal marcada"}.get(r.get("veredicto", ""), "Sin revisar"),
                r.get("notas", ""), "; ".join(p.errores),
            ])
        for c in ws[1]:
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = PatternFill("solid", fgColor="024060")
        for col, w in zip("ABCDEFGH", (26, 10, 60, 70, 12, 14, 40, 30)):
            ws.column_dimensions[col].width = w
        for row in ws.iter_rows(min_row=2):
            for c in row:
                c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions
        try:
            wb.save(destino)
        except OSError as e:
            QMessageBox.warning(self, "Error", f"No se pudo guardar:\n{e}")
            return
        self.notificar(f"Exportado: {Path(destino).name}")


def main():
    global STYLE
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    cargar_fuentes()
    app.setFont(QFont(FUENTE, 10))
    app.setStyleSheet(STYLE.replace('"Ancizar Sans"', f'"{FUENTE}"'))
    w = Ventana()
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

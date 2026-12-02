"""Extracción de código, título, productos y propiedad intelectual de los
reportes Hermes (formato-proyecto / formato-propuesta) en PDF."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import pdfplumber

LINE_TOL = 3  # px para agrupar palabras en la misma línea

# Encabezados que cierran la tabla de productos
END_PRODUCTS = re.compile(
    r"^(REGIÓN QUE IMPACTA|INFORMACIÓN ESPECÍFICA|PROPIEDAD INTELECTUAL|BIODIVERSIDAD"
    r"|CRONOGRAMA|PRESUPUESTO|PROPUESTA DE FINANCIACIÓN|ENTIDADES|PARTICIPANTES)",
)
FOOTER = re.compile(r"^\d{1,2}/\d{1,2}/\d{4} \d{1,2}:\d{2}|Pág\. \d+ de \d+")
QTY = re.compile(r"^\d+$")


@dataclass
class Producto:
    nombre: str
    descripcion: str = ""
    cantidad: str = ""


@dataclass
class Proyecto:
    archivo: str
    tipo_formato: str = ""  # proyecto / propuesta
    codigo: str = ""
    titulo: str = ""
    productos: list[Producto] = field(default_factory=list)
    pi: str = ""  # "Si" / "No" / "" (sin sección)
    pi_activos: str = ""
    errores: list[str] = field(default_factory=list)


@dataclass
class Linea:
    page: int
    top: float
    words: list[dict]

    @property
    def text(self) -> str:
        return " ".join(w["text"] for w in self.words)


def _lineas(pdf) -> list[Linea]:
    out: list[Linea] = []
    for pno, page in enumerate(pdf.pages):
        words = page.extract_words(keep_blank_chars=False, use_text_flow=False)
        words.sort(key=lambda w: (round(w["top"]), w["x0"]))
        cur: Linea | None = None
        for w in words:
            if cur and abs(w["top"] - cur.top) <= LINE_TOL:
                cur.words.append(w)
            else:
                cur = Linea(pno, w["top"], [w])
                out.append(cur)
    for ln in out:
        ln.words.sort(key=lambda w: w["x0"])
    return [ln for ln in out if not FOOTER.search(ln.text)]


def _idx(lines: list[Linea], pattern: str, start: int = 0) -> int:
    rx = re.compile(pattern)
    for i in range(start, len(lines)):
        if rx.search(lines[i].text):
            return i
    return -1


def _codigo_titulo(lines: list[Linea], p: Proyecto) -> None:
    i = _idx(lines, r"^Código de(l proyecto| la propuesta):")
    if i < 0:
        p.errores.append("No se encontró el código del proyecto")
        return
    m = re.search(r"(\d+)", lines[i].text)
    p.codigo = m.group(1) if m else ""
    j = _idx(lines, r"^(Tipo de proyecto|Tipología:|Estado:)", i + 1)
    bloque = lines[i + 1 : j if j > 0 else i + 4]
    partes = []
    for ln in bloque:
        t = re.sub(r"^Nombre[^:]{0,40}:\s*", "", ln.text).strip()
        if t:
            partes.append(t)
    p.titulo = " ".join(partes)


def _productos(lines: list[Linea], p: Proyecto) -> None:
    i = _idx(lines, r"^PRODUCTOS$")
    if i < 0:
        p.errores.append("No se encontró la sección PRODUCTOS")
        return
    header = lines[i + 1]
    xs = {w["text"]: w["x0"] for w in header.words}
    x_desc = xs.get("Descripción")
    x_cant = xs.get("Cantidad")
    if x_cant is None:
        p.errores.append("Tabla de productos sin columna Cantidad")
        return
    # límites de columna: un poco antes del texto del encabezado
    lim_desc = (x_desc - 40) if x_desc else None
    lim_cant = x_cant - 15

    cur: Producto | None = None
    for ln in lines[i + 2 :]:
        if END_PRODUCTS.search(ln.text):
            break
        # encabezado repetido en página nueva
        if ln.text.startswith("Producto") and "Cantidad" in ln.text:
            continue
        nom, desc, cant = [], [], []
        for w in ln.words:
            if w["x0"] >= lim_cant:
                cant.append(w["text"])
            elif lim_desc is not None and w["x0"] >= lim_desc:
                desc.append(w["text"])
            else:
                nom.append(w["text"])
        cant_txt = " ".join(cant)
        # Una fila nueva empieza en la línea que trae la cantidad
        if QTY.match(cant_txt) or cur is None:
            cur = Producto(" ".join(nom), " ".join(desc), cant_txt)
            p.productos.append(cur)
        else:
            if nom:
                cur.nombre = (cur.nombre + " " + " ".join(nom)).strip()
            if desc:
                cur.descripcion = (cur.descripcion + " " + " ".join(desc)).strip()
    p.productos = [x for x in p.productos if x.nombre]


def _pi(lines: list[Linea], p: Proyecto) -> None:
    i = _idx(lines, r"activos? de propiedad intelectual\?")
    if i < 0:
        p.errores.append("Sin sección de propiedad intelectual")
        return
    m = re.search(r"\b(Si|Sí|No)\s*$", lines[i].text)
    p.pi = ("Si" if m.group(1).startswith("S") else "No") if m else ""
    if not p.pi:
        p.errores.append("No se pudo leer la respuesta de PI")
    activos = []
    for ln in lines[i + 1 : i + 8]:
        if ln.text.startswith("Activo de propiedad intelectual"):
            activos.append(ln.text.removeprefix("Activo de propiedad intelectual").strip())
        elif ln.text.isupper():
            break
        elif activos:
            activos.append(ln.text.strip())
    p.pi_activos = "; ".join(a for a in activos if a)


def extraer(path: str | Path) -> Proyecto:
    path = Path(path)
    p = Proyecto(archivo=path.name)
    name = path.stem.lower()
    p.tipo_formato = "propuesta" if "propuesta" in name else "proyecto"
    try:
        with pdfplumber.open(path) as pdf:
            lines = _lineas(pdf)
    except Exception as e:  # PDF dañado, protegido, etc.
        p.errores.append(f"No se pudo leer el PDF: {e}")
        return p
    _codigo_titulo(lines, p)
    _productos(lines, p)
    _pi(lines, p)
    return p


def extraer_carpeta(folder: str | Path) -> list[Proyecto]:
    files = sorted(Path(folder).rglob("*.pdf"), key=lambda f: f.name.lower())
    return [extraer(f) for f in files]


if __name__ == "__main__":
    import sys

    for pr in extraer_carpeta(sys.argv[1] if len(sys.argv) > 1 else "data"):
        print(f"\n== {pr.archivo} [{pr.codigo}] PI={pr.pi or '-'} {pr.pi_activos}")
        print(f"   {pr.titulo}")
        for x in pr.productos:
            print(f"   - ({x.cantidad}) {x.nombre}")
        for e in pr.errores:
            print(f"   ! {e}")

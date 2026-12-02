"""Clasificador por reglas: sugiere si un proyecto debería declarar PI a partir
de los nombres de sus productos. Las palabras clave se pueden editar en
reglas_pi.json (se crea junto al ejecutable la primera vez)."""

from __future__ import annotations

import json
import sys
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from .extractor import Proyecto

REGLAS_DEFECTO = {
    "_ayuda": (
        "Palabras o frases (sin importar tildes ni mayúsculas). Si algún producto "
        "contiene una de 'sugieren_pi', se sugiere que el proyecto SÍ debe marcar PI. "
        "'no_sugieren_pi' tiene prioridad: si un producto contiene una de ellas, no cuenta como PI."
    ),
    "sugieren_pi": [
        "software", "aplicativo", "aplicacion movil", "app ", "plataforma",
        "prototipo", "patente", "modelo de utilidad", "diseno industrial",
        "secreto empresarial", "signo distintivo", "marca", "variedad vegetal",
        "nueva raza", "planta piloto", "producto tecnologico", "desarrollo tecnologico",
        "innovacion", "spin-off", "spin off", "empresa de base tecnologica",
        "esquema de circuito", "base de datos", "obra", "creacion", "audiovisual",
        "fonograma", "composicion musical", "multimedia", "video", "documental",
        "cartilla", "manual", "guia", "libro", "capitulo de libro", "coleccion",
        "dispositivo", "metodo", "proceso", "protocolo", "licencia", "transferencia",
    ],
    "no_sugieren_pi": [
        "articulo", "ponencia", "poster", "tesis", "tdg", "trabajo dirigido de grado",
        "trabajo de grado", "informe", "evento", "socializacion", "hoja de vida",
        "formular", "proyecto de ct", "estudiante", "seminario", "taller",
        "semillero", "participacion ciudadana", "proyecto formulado",
    ],
}


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s.lower())
    return " ".join("".join(c for c in s if not unicodedata.combining(c)).split()) + " "


def ruta_base() -> Path:
    if getattr(sys, "frozen", False):  # ejecutable de PyInstaller
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent


def cargar_reglas() -> dict:
    f = ruta_base() / "reglas_pi.json"
    if not f.exists():
        try:
            f.write_text(json.dumps(REGLAS_DEFECTO, ensure_ascii=False, indent=2), "utf-8")
        except OSError:
            return REGLAS_DEFECTO
        return REGLAS_DEFECTO
    try:
        return json.loads(f.read_text("utf-8"))
    except (OSError, json.JSONDecodeError):
        return REGLAS_DEFECTO


def guardar_reglas(reglas: dict) -> Path:
    f = ruta_base() / "reglas_pi.json"
    f.write_text(json.dumps(reglas, ensure_ascii=False, indent=2), "utf-8")
    return f


@dataclass
class Coincidencia:
    producto: str
    cantidad: str
    tipo: str  # "pi" / "academico" / "ninguno"
    palabra: str = ""


@dataclass
class Sugerencia:
    sugerido: str  # "Si" / "No" / "?"
    estado: str  # "Coincide" / "Revisar" / "Sin dato"
    detalle: list[Coincidencia]

    @property
    def n_pi(self) -> int:
        return sum(1 for c in self.detalle if c.tipo == "pi")


def _buscar(txt: str, claves: list[str]) -> str | None:
    return next((k for k in claves if k and f" {k}" in f" {txt}"), None)


def clasificar(p: Proyecto, reglas: dict) -> Sugerencia:
    si = [_norm(k).strip() for k in reglas.get("sugieren_pi", [])]
    no = [_norm(k).strip() for k in reglas.get("no_sugieren_pi", [])]
    detalle = []
    for prod in p.productos:
        txt = _norm(prod.nombre)
        if k := _buscar(txt, no):
            detalle.append(Coincidencia(prod.nombre, prod.cantidad, "academico", k))
        elif k := _buscar(txt, si):
            detalle.append(Coincidencia(prod.nombre, prod.cantidad, "pi", k))
        else:
            detalle.append(Coincidencia(prod.nombre, prod.cantidad, "ninguno"))
    if not detalle:
        return Sugerencia("?", "Sin dato", [])
    sugerido = "Si" if any(c.tipo == "pi" for c in detalle) else "No"
    if not p.pi:
        estado = "Sin dato"
    else:
        estado = "Coincide" if p.pi == sugerido else "Revisar"
    return Sugerencia(sugerido, estado, detalle)

# Revisor PI · UNAL

Herramienta de escritorio para verificar si los proyectos de investigación registrados en
**Hermes** (Universidad Nacional de Colombia) declaran correctamente la **propiedad intelectual (PI)**.

A partir de los reportes en PDF de Hermes, la aplicación extrae el código, el título, los productos
comprometidos y la respuesta a *“¿Considera que este proyecto puede generar activos de propiedad
intelectual?”*. Un clasificador por reglas compara esa respuesta con los productos del proyecto y
señala las posibles inconsistencias, para que una persona las revise y deje constancia de su decisión.

## Funcionalidades

- **Extracción automática** de los reportes *formato-proyecto* y *formato-propuesta* de Hermes. No usa OCR
  porque lee directamente el texto del PDF.
- **Clasificador por palabras clave**, configurable desde la aplicación (botón *Reglas*). Clasifica los productos como:
  - *Sugiere PI*: software, prototipos, patentes, diseños industriales, etc.
  - *Académico*: artículos, ponencias, tesis, etc. Estas reglas tienen prioridad.
- **Revisión manual**. Cada proyecto se marca como *bien* o *mal marcado*, con notas opcionales.
  Todo se guarda automáticamente en `revision_pi.json`, junto a los PDF.
- **Filtros**: todos, sin revisar, señalados por el clasificador, mal marcados y sin dato.
- **Exportación a Excel** con el resultado de la revisión.
- Identidad visual institucional: paleta de la guía de imagen UNAL y tipografía Ancízar Sans.

## Descarga

Los ejecutables para Windows, macOS y Linux están en la sección
[Releases](../../releases). No requieren instalar Python.

| Sistema | Archivo | Cómo abrirlo |
|---|---|---|
| Windows | `RevisorPI-windows-x64.zip` | Descomprimir y abrir `RevisorPI.exe`. Si SmartScreen avisa: *Más información → Ejecutar de todas formas*. |
| macOS (Apple Silicon) | `RevisorPI-macos-arm64.zip` | Descomprimir. La primera vez: clic derecho sobre la app → *Abrir*. |
| Linux | `RevisorPI-linux-x64.tar.gz` | `tar -xzf RevisorPI-linux-x64.tar.gz && ./RevisorPI` |

## Uso

1. Abrir la aplicación y elegir (o arrastrar) la carpeta con los PDF de Hermes.
2. Recorrer los proyectos. Para cada uno se muestra lo declarado, la sugerencia del clasificador
   y los productos que la justifican.
3. Marcar **Sí, bien marcada** o **No, mal marcada**.
4. Exportar el resultado con **Exportar**.

### Atajos de teclado

| Atajo | Acción |
|---|---|
| `Ctrl+B` / `Ctrl+M` | Marcar bien / mal y pasar al siguiente |
| `Alt+↑` / `Alt+↓` | Proyecto anterior / siguiente |
| `Ctrl+F` | Buscar |
| `Ctrl+O` | Abrir carpeta |
| `Ctrl+E` | Exportar a Excel |

### Archivos que genera

| Archivo | Ubicación | Contenido |
|---|---|---|
| `revision_pi.json` | Carpeta de los PDF | Veredictos y notas de la revisión |
| `reglas_pi.json` | Junto al ejecutable | Palabras clave del clasificador |

## Desarrollo

Requiere [uv](https://docs.astral.sh/uv/) y Python 3.12.

```bash
uv sync                      # instalar dependencias
uv run python run_app.py     # ejecutar la aplicación
uv run python -m revisor_pi.extractor ruta/a/pdfs   # probar la extracción en consola
```

### Estructura

```
revisor_pi/
├── extractor.py     # lectura de los PDF de Hermes (pdfplumber)
├── clasificador.py  # reglas de palabras clave y sugerencia de PI
├── app.py           # interfaz de escritorio (PySide6)
└── fonts/           # Ancízar Sans (licencia OFL)
run_app.py           # punto de entrada
```

### Generar el ejecutable localmente

```bash
uv run pyinstaller --noconfirm --onefile --windowed --name RevisorPI \
  --exclude-module tkinter --add-data "revisor_pi/fonts:revisor_pi/fonts" run_app.py
```

PyInstaller no compila para otro sistema operativo: cada ejecutable se genera en su propia plataforma.

### Publicar una versión

Las versiones se compilan con GitHub Actions (`.github/workflows/release.yml`) al publicar una
etiqueta:

```bash
git tag -a v1.1.0 -m "v1.1.0"
git push origin v1.1.0
```

## Privacidad

Los reportes de Hermes contienen datos personales: nombres, documentos de identidad y correos.
**No se deben subir al repositorio.** El `.gitignore` excluye `data/`, los PDF, los Excel y
`revision_pi.json`.

## Licencia

Uso interno de la Universidad Nacional de Colombia. La tipografía Ancízar Sans se distribuye bajo la
[SIL Open Font License](revisor_pi/fonts/OFL.txt).

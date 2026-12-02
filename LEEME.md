# Revisión de Propiedad Intelectual – Proyectos Hermes

Extrae código, título, productos y la respuesta de PI de los PDF de Hermes,
sugiere si la PI está bien marcada y permite revisarla a mano.

## Ejecutar (Linux o Windows)

```
uv sync
uv run python run_app.py
```

- Las marcas y notas se guardan en `revision_pi.json` dentro de la carpeta de los PDF.
- Las palabras clave del clasificador están en `reglas_pi.json` (junto al programa) y se pueden editar.
- Atajos: Ctrl+B = bien marcada, Ctrl+M = mal marcada (avanza al siguiente).

## Generar el ejecutable

PyInstaller no compila de forma cruzada: el `.exe` se genera en Windows.

```
uv sync
uv run pyinstaller --noconfirm --onefile --windowed --name RevisionPI --exclude-module tkinter --add-data "pi_lida/fonts:pi_lida/fonts" run_app.py
```

El resultado queda en `dist/RevisionPI.exe`.

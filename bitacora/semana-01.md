# Bitácora de la práctica – Semana 1

**Proyecto:** Anuarios de Estadísticas Universitarias de la UNCa → conjunto de datos abierto
**Semana:** 1 (9 al 15 de noviembre de 2026)
**Horas dedicadas:** 24 (de un total de 60 en las 3 semanas de la práctica)
**Etapas del plan que corresponden:** Etapa 1 (Inducción y relevamiento) y comienzo de la Etapa 2 (Extracción piloto)

## Objetivo de la semana
Entender el alcance de la práctica, preparar el entorno de trabajo, reunir los 25 anuarios (2001–2025) y probar de punta a punta la extracción de una tabla.

## Actividades realizadas
1. **Lectura de la documentación** de la práctica (Nota de presentación, Anexo I – Acta individual, Anexo II – Plan de trabajo) y armado de un esquema de etapas, productos y criterios de evaluación.
2. **Preparación del entorno:** Visual Studio Code, Python 3, entorno virtual (`.venv`) y librerías (`pdfplumber`, `pandas`, `pyarrow`, `duckdb`, entre otras). Se creó el repositorio con la estructura `data/raw`, `data/interim`, `data/processed`, `src`, `notebooks`, `tests`, `docs` y `bitacora`, y se inició el control de versiones con Git (`.gitignore` para PDFs y entorno virtual).
3. **Descarga de los 25 anuarios** (2001–2025) y copia a `data/raw/` con el nombre `AAAA.pdf`.
4. **Inventario de los PDF** (`src/inventario.py`): páginas por edición y verificación de si traen texto extraíble.
5. **Piloto con el Cuadro 1 del anuario 2025** (alumnos, nuevos inscriptos, reinscriptos y egresados por unidad académica y sexo): lectura del texto de la página con `pdfplumber`, armado de una tabla ordenada y **controles de calidad** contra los totales que publica el propio anuario (las unidades suman el total, Masculino + Femenino = Total, y coherencias dentro de cada fila).
6. Guardado de resultados en CSV y Parquet. Se estudiaron los conceptos de DuckDB (SQL sobre archivos, sin servidor, almacenamiento por columnas) y su diferencia con MongoDB; las consultas con DuckDB quedan para la etapa 4.

## Resultados
- Los 25 anuarios están descargados y organizados.
- El inventario indicó que los 25 PDF tienen una capa de texto (esta conclusión se corrigió en la semana 2: en 2001–2013 esa capa proviene de un OCR previo de mala calidad).
- **Piloto exitoso:** el Cuadro 1 de 2025 se extrajo con 27 filas y los cuatro controles de calidad dieron correcto.
- Las tablas de los PDF **no tienen líneas dibujadas**, por eso no sirve la detección automática de tablas de `pdfplumber`; se resolvió leyendo el texto línea por línea.

## Hallazgos y decisiones
- En el Cuadro 1.4 (Ciencias Económicas) del anuario 2025, la última fila del bloque Femenino repite el nombre de otra carrera. Por los números corresponde a la *Tecnicatura Universitaria en Administración Pública*. El error está en el PDF original (se repite también en 2023 y 2024). **Se registra y no se corrige** (ver semana 2).

## Dificultades
- Configuración inicial del entorno (librerías instaladas en un Python distinto del del proyecto; ejecución de comandos en PowerShell). Se resolvió instalando con `python -m pip` dentro del entorno virtual.

## Próximos pasos
- Convertir el piloto en una función reutilizable que reciba el año y la página.
- Probar el Cuadro 1.1 y los cuadros por carrera, y extender a 2024.
- Armar la búsqueda automática de las páginas de cada cuadro.

# Diccionario de datos

Conjunto de datos: **Anuarios de Estadísticas Universitarias de la UNCa, 2001–2025**
(población estudiantil de grado, Capítulo 1: Cuadro 1 y Cuadros 1.1 a 1.8 de cada edición).

Archivos en `data/processed/`:

| Archivo | Qué es | Filas |
|---|---|---|
| `anuarios_tidy.csv` / `.parquet` | Tabla principal: una fila por cada renglón impreso en los cuadros | 6571 |
| `catalogo_unidades.csv` | Las 8 unidades académicas y el total de la Universidad | 9 |
| `catalogo_carreras.csv` | Carreras, con un identificador estable entre años | 128 |
| `carreras_variantes.csv` | Cada nombre tal cual figura en el anuario → carrera del catálogo y cómo se decidió | |
| `poblacion_AAAA.parquet` | Una tabla por año, antes de unificar (formato de la extracción) | 25 archivos |

## 1. `anuarios_tidy` (tabla principal)

Cada fila es **un renglón de un cuadro del anuario** para un sexo. Los números son **los impresos**,
sin corregir (ver «Reglas»).

| Columna | Tipo | Significado | Valores / notas |
|---|---|---|---|
| `anio` | entero | Año de la edición del anuario | 2001 a 2025 |
| `nivel` | texto | Qué representa la fila | `universidad` (total de la UNCa), `unidad_academica` (una facultad o la escuela), `carrera` |
| `unidad_id` | texto | Unidad académica | `UNCA`, `ARQ`, `AGR`, `ECO`, `EXA`, `SAL`, `DER`, `HUM`, `TEC` (ver catálogo) |
| `carrera_id` | texto | Carrera (solo si `nivel = carrera`) | Ej. `DER-01`. Vacío en las otras filas |
| `sexo` | texto | A qué grupo corresponde la fila | `Total`, `Masculino`, `Femenino` |
| `alumnos` | entero | Alumnos | Nuevos inscriptos + reinscriptos |
| `nuevos_inscriptos` | entero | Nuevos inscriptos | |
| `nuevos_primera_vez` | entero | Nuevos inscriptos por primera vez | **Solo 2025** |
| `nuevos_equivalencia` | entero | Nuevos inscriptos por equivalencia | **Solo 2025** |
| `reinscriptos` | entero | Reinscriptos | |
| `no_reinscriptos` | entero | No reinscriptos | **Solo 2001–2009**; después el anuario no lo imprime |
| `egresados` | entero | Egresados | Ver «Egresados» abajo |
| `cuadro` | texto | Número de cuadro del anuario | `1` (Cuadro 1: toda la Universidad) o `1.1`…`1.8`. **La numeración cambia entre ediciones: no usar `cuadro` para saber la unidad, usar `unidad_id`** |
| `pagina_pdf` | entero | Página del PDF de donde sale la fila | Sirve para verificar contra el original |
| `fila_id` | texto | Identificador de la fila dentro de su año | Ej. `p13-M3` (página 13, bloque Masculino, renglón 3). Único por año |
| `nombre_original` | texto | Nombre tal cual figura en el anuario | Puede tener errores de lectura del OCR en 2001–2013 |
| `metodo_catalogo` | texto | Cómo se asignó la carrera (solo `nivel = carrera`) | `exacto`, `aproximado` (nombre parecido, ver `carreras_variantes.csv`), `inferido` (ver «Reglas») |
| `fuente` | texto | Cómo se obtuvo | `texto_pdf` (2014–2025, texto del PDF) u `ocr` (2001–2013, escaneos) |

Los valores vacíos significan que **el anuario no imprime ese dato** (no es cero). Un cero impreso se guarda como 0.

### Cómo contar sin equivocarse

- Cada entidad aparece **tres veces** por año (`Total`, `Masculino`, `Femenino`). Para sumar personas hay que
  filtrar `sexo = 'Total'`; si no, se cuenta tres veces.
- Alumnos de toda la UNCa: filas con `nivel = 'universidad'`. Alumnos de una unidad académica:
  filas `nivel = 'unidad_academica'` con `cuadro = '1'` (o `cuadro <> '1'` para el TOTAL en su propio cuadro;
  deberían coincidir y casi siempre coinciden).
- Para una carrera a lo largo del tiempo usar `carrera_principal_id` del catálogo y **sumar**: en algunos años
  el anuario imprime dos planes de la misma carrera como renglones separados.

## 2. `catalogo_unidades`

| Columna | Significado |
|---|---|
| `unidad_id` | `UNCA`, `ARQ` (Escuela de Arqueología), `AGR` (Ciencias Agrarias), `ECO` (Ciencias Económicas y de Administración), `EXA` (Ciencias Exactas y Naturales), `SAL` (Ciencias de la Salud), `DER` (Derecho), `HUM` (Humanidades), `TEC` (Tecnología y Ciencias Aplicadas) |
| `nombre` | Nombre completo |

## 3. `catalogo_carreras`

| Columna | Significado |
|---|---|
| `carrera_id` | Identificador de carrera (unidad + número). Es único por programa impreso |
| `unidad_id` | Unidad a la que pertenece |
| `nombre` | Nombre normalizado de la carrera |
| `carrera_principal_id` | Igual a `carrera_id`, salvo en los planes impresos aparte (ver abajo): ahí apunta a la carrera principal, para agrupar |
| `continuidad_a_confirmar` | Aviso cuando se supuso que dos nombres del anuario son la misma carrera y falta confirmarlo con la Facultad |
| `primer_anio`, `ultimo_anio`, `anios_con_datos` | Años en que aparece la carrera |

## 4. Reglas con las que se construyó

1. **Valores impresos.** Se publican tal como están en el anuario. Si un número impreso no cierra con otro
   (suma, Total ≠ Masculino + Femenino), **no se corrige**: se documenta en `docs/errores_impresos.md`. Lo
   manuscrito sobre las páginas se ignora.
2. **Lectura por OCR (2001–2013).** Los valores se leyeron tres veces y se contrastaron con las sumas del
   anuario; las dudas se confirmaron mirando la página (`data/manual/revision_AAAA.csv`). Correcciones de
   lectura, no del anuario.
3. **Nombre repetido en Económicas (2023–2025).** En el bloque Femenino, el último renglón repite el nombre
   «Tecnicatura en Administración de Educación Superior». Por los totales corresponde a la Tecnicatura Universitaria
   en Administración Pública: se le asigna esa carrera con `metodo_catalogo = inferido`. Los números no cambian.
4. **Nombres incompletos.** 2016 (renglón sin nombre en Agrarias) y 2023–2024 («Licenciatura en», cortado, en
   Derecho) se asignan por el total del bloque, con `metodo_catalogo = inferido`.
5. **Planes impresos aparte.** Cuando un año trae dos renglones del mismo programa con planes distintos
   (Arqueología 2016, Química y Técnico Químico 2025, Contador Público 2024) cada uno tiene su `carrera_id`,
   y el plan anterior apunta a la carrera principal con `carrera_principal_id`.
6. **Obstetricia.** «Obstetricia/Obstetra» y «Licenciatura en Obstetricia» son dos carreras: entre 2007 y 2017 el
   anuario imprime las dos en el mismo año.

## 5. Límites conocidos

- **2015 no tiene carreras de Humanidades:** el anuario no trae el Cuadro 1.7 (la página 17 está en blanco).
  Solo existe la fila de Humanidades del Cuadro 1.
- **Egresados:** hasta la edición 2009 el rótulo de la columna indica el año anterior; desde 2010, el mismo
  año. Falta confirmar la interpretación con la Subsecretaría de Informática.
- **Arqueología:** en 2006 y 2013 las filas Masculino/Femenino de su cuadro están en blanco en el anuario.
- **Continuidad de carreras:** los nombres cambian entre años. Los casos dudosos están en
  `continuidad_a_confirmar`; no se unieron «Profesorado en Ciencias Biológicas» con «Profesorado en Biología»,
  ni «Licenciatura en Tecnología» con «Licenciatura en Tecnología Educativa».
- **Diferencias entre cifras del propio anuario:** 200 en total (191 revisadas contra el PDF y documentadas,
  9 estructurales); el detalle está en `data/manual/discrepancias_conocidas.csv`.

# Bitácora de la práctica – Semana 3

**Proyecto:** Anuarios de Estadísticas Universitarias de la UNCa → conjunto de datos abierto
**Semana:** 3 (23 al 29 de noviembre de 2026; fecha de finalización: 29/11/2026)
**Horas dedicadas:** 12 (de un total de 60 en las 3 semanas de la práctica)
**Etapas del plan que corresponden:** Etapa 3 (serie histórica: cierre del OCR 2001–2008), Etapa 4 (modelado y almacenamiento), Etapa 5 (calidad y documentación) y comienzo de la Etapa 6 (tablero e informe final)

## Objetivo de la semana

Terminar la lectura de las ediciones escaneadas (2008 a 2001), unificar las 25 ediciones en una sola tabla con catálogos de unidades y carreras, y dejar pruebas de calidad, diccionario de datos y consultas de ejemplo.

## Actividades realizadas

1. **OCR de 2008 a 2001.** Se adaptó el lector a cinco columnas (con `no_reinscriptos`) y se procesaron las ocho ediciones con el mismo flujo: triple lectura, conciliación con las sumas del anuario y confirmación mirando el PDF de lo que quedaba dudoso. Las confirmaciones se guardan en `data/manual/revision_AAAA.csv`.

   | Año | Filas | Correcciones automáticas | Confirmadas a mano | Avisos que quedan |
   |---|---:|---:|---:|---|
   | 2008 | 234 | 64 | 28 | 1 (error impreso) |
   | 2007 | 237 | 2 | 0 | 4 (errores impresos) |
   | 2006 | 228 | 4 | 0 | 0 |
   | 2005 | 231 | 1 | 0 | 0 |
   | 2004 | 219 | 1 | 0 | 0 |
   | 2003 | 222 | 27 | 7 | 10 (errores impresos) |
   | 2002 | 228 | 32 | 7 | 0 |
   | 2001 | 225 | 38 | 4 | 1 (error impreso) |

2. **Mejoras al lector de OCR** a partir de lo que fue fallando: detección de las páginas del Cuadro 1 cuando el título sale muy deformado (2002 y 2007), lectura de títulos con espacios o signos sueltos («1. 7», «~»), reconocimiento de la fila TOTAL cuando el OCR la lee como «IHOrAL», y reconstrucción de los títulos a partir de la capa de texto del PDF con el OCR como respaldo.
3. **Errores impresos documentados** (`docs/errores_impresos.md`): se agregaron las secciones de 2001, 2003, 2007 y 2008, más una sección de los años digitales (2014–2025) con las diferencias, las omisiones y las filas corridas, cada una verificada contra el texto del PDF.
4. **Catálogos y tabla unificada** (`src/catalogo.py`, `src/construir_tidy.py`): una única tabla `anuarios_tidy` con los 25 años (6.571 filas), el catálogo de 9 unidades y de 128 carreras con identificador estable, y el archivo de variantes de nombre. Las carreras se asignan por nombre normalizado (`exacto` 5.208, `aproximado` 86, `inferido` 7). El número de cuadro no sirve para identificar la unidad porque su numeración cambia entre ediciones; la unidad se deduce del nombre.
5. **Controles de consistencia** (`src/controles.py`): suma de las carreras = total de la unidad, Total = Masculino + Femenino, fila de la unidad en el Cuadro 1 = total de su cuadro, y suma de unidades = total de la Universidad. Dieron 209 diferencias; se revisaron una por una. Todas son diferencias que trae el propio anuario o consecuencias de ellas.
6. **Dos fallas propias encontradas con esos controles** y corregidas:
   - **2014, Cuadro 1.1 (Escuela de Arqueología) no se extraía:** en esa página el texto está levemente inclinado y la librería lo devolvía desordenado, así que no se encontraba el título. Se agregó una segunda lectura de respaldo, que solo actúa cuando la normal falla, y el reconocimiento de los encabezados «Sexo Masculino/Femenino» sin números. Se comprobó que en 2015–2025 no cambió ninguna fila (comparación fila por fila antes y después).
   - **Carreras mezcladas:** 90 filas compartían identificador dentro del mismo año porque el anuario imprime dos renglones del mismo programa (Obstetra y Licenciatura en Obstetricia 2007–2017; planes distintos de Arqueología 2016, Química y Técnico Químico 2025, Contador Público 2024). Cada renglón pasó a tener su propio `carrera_id`, y el catálogo agrega `carrera_principal_id` para agrupar los planes.
7. **Pruebas de calidad** (`tests/test_calidad.py`, pytest, 19 pruebas): forma de la tabla, claves únicas, años y unidades presentes, ausencia de valores negativos salvo los impresos, consistencia entre cifras y una prueba que **falla si aparece una diferencia nueva** que no esté revisada en `data/manual/discrepancias_conocidas.csv` (200 diferencias: 191 documentadas, 9 estructurales). Se comprobó que las pruebas detectan el problema introduciendo fallas a propósito (un valor alterado, una página perdida, una fila repetida, un negativo).
8. **Diccionario de datos** (`docs/diccionario_datos.md`) y **consultas de ejemplo** (`docs/consultas.sql` y `src/consultas_duckdb.py`): matrícula por año, por unidad académica, porcentaje de mujeres, ranking de carreras, evolución de una carrera, variación anual y egresados.
9. **Repositorio.** Se publicó el proyecto en GitHub. El primer envío fue rechazado porque un archivo comprimido de 154 MB había quedado en el historial (el límite es 100 MB); se lo sacó del historial, se agregó `*.zip` a `.gitignore` y se volvió a enviar.

## Resultados

- **Las 25 ediciones (2001–2025) están extraídas y unificadas** en una tabla de 6.571 filas, con 128 carreras catalogadas y ninguna fila sin asignar.
- 13 ediciones por OCR (2001–2013) y 12 por texto del PDF (2014–2025).
- Todos los valores que no cierran entre sí están identificados y explicados: provienen del anuario impreso (200 diferencias en total).

## Hallazgos y decisiones

- **Omisión del anuario:** la edición 2015 no incluye el Cuadro 1.7 (Humanidades); la página 17 está en blanco. En 2015 no hay carreras de Humanidades, solo la fila de la facultad en el Cuadro 1.
- **Filas corridas o con rótulo equivocado:** en 2023–2025 el bloque Femenino de Económicas repite un nombre; por los totales corresponde a la Tecnicatura Universitaria en Administración Pública. Se le asigna esa carrera marcada como `inferido`, sin cambiar los números. En Exactas 2023 y 2024 hay una fila corrida (Química Universitaria).
- **Decisión:** se mantiene el criterio del tutor (valores impresos, sin corrección). Lo que sí se decide en el catálogo —qué carrera corresponde a un nombre— queda marcado en `metodo_catalogo` y en `continuidad_a_confirmar`.
- **Obstetricia se separó en dos carreras** porque el anuario imprime ambas en el mismo año; antes estaban unidas.

## Dificultades

- Algunas páginas escaneadas tienen títulos tan deformados que el detector no las reconocía; hubo que ajustar el reconocimiento varias veces.
- El historial de Git tenía un archivo muy grande y hubo que reescribirlo para poder subir el proyecto.

## Consultas pendientes

- ¿La Subsecretaría de Informática conserva las planillas o la base original de 2001–2013?
- ¿Cómo debe interpretarse el rótulo «Egresados» en las ediciones hasta 2009 (año anterior)?
- Filas con rótulo repetido en Económicas 2023–2025: ¿se asignan a Administración Pública (decisión actual) o se dejan con el nombre impreso?
- Continuidad de carreras entre nombres (lista en `continuidad_a_confirmar`): Abogado/Abogacía, Arquitecto/Arquitectura, Contador Público, Obstetra, Profesorado en Ciencias Biológicas/Biología, Licenciatura en Tecnología.

> Estas consultas no tendrán respuesta antes de la entrega. Quedan registradas como pendientes en el informe de calidad (sección 6).

## Próximos pasos

Cierre de la práctica (29/11): consultas con DuckDB y tablero con la serie histórica (hechos: `docs/index.html`, publicado con GitHub Pages), informe de calidad (`docs/informe_calidad.md`), informe final y ficha de portafolio. Quedan registradas como pendientes las consultas a los tutores (planillas originales de 2001–2013, rótulo «Egresados» hasta 2009 y continuidad de carreras).

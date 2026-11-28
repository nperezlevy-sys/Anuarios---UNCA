# Bitácora de la práctica – Semana 2

**Proyecto:** Anuarios de Estadísticas Universitarias de la UNCa → conjunto de datos abierto
**Semana:** 2 (aprox. 16 al 20 de noviembre de 2026) – *[confirmar fechas]*
**Horas dedicadas:** *[completar]*
**Etapas del plan que corresponden:** Etapa 2 (cierre del piloto 2024–2025) y Etapa 3 (serie histórica)

> Borrador preparado a partir del trabajo realizado. Revisar fechas, horas y cualquier detalle antes de entregarlo.

## Objetivo de la semana

Extender la extracción de 2025 al resto de las ediciones, automatizar la búsqueda de las páginas de cada cuadro y resolver las ediciones escaneadas (2001–2013).

## Actividades realizadas

1. **Extractor general.** El script del piloto se convirtió en un módulo (`src/extractor.py`) con las funciones `extraer_cuadro(año, página)`, `extraer_paginas`, `validar` y `buscar_paginas`. Esta última localiza sola las páginas del Cuadro 1 y de los Cuadros 1.1 a 1.8 de cada edición leyendo los títulos.
2. **Edición 2024.** Tiene 4 columnas numéricas (2025 tiene 6: separa nuevos inscriptos por primera vez y por equivalencia). El extractor detecta ahora si cada página tiene 4 o 6 columnas, y el esquema de salida es único para todos los años (las columnas que un año no trae quedan vacías).
3. **Recorrido de todas las ediciones** con `correr_todos.py`: una tabla resumen con las páginas encontradas, las filas leídas, las columnas, los avisos de los controles y el estado de cada año.
4. **Correcciones al extractor a partir de ese recorrido:**
   - Ajuste del recorte de página que fallaba en 2001–2014 (los límites de la página no empiezan en cero).
   - El título del Cuadro 1.3 de 2018 está más abajo en la hoja que en otros años; se amplió la zona de búsqueda (2018 pasó de 12 a 13 páginas y de 294 a 303 filas).
   - Filas con el nombre de la carrera en blanco en el PDF (2016, Cuadro 1.2): ahora se leen con la etiqueta "(SIN NOMBRE EN EL PDF)" y se avisan.
5. **Diagnóstico de las ediciones 2001–2013.** Se comprobó que son **escaneos**: cada página es una imagen con una capa de texto de OCR de mala calidad. Esto invalida la conclusión del inventario de la semana 1 para esos años y obliga a usar OCR propio.
6. **Revisión visual de las páginas escaneadas.** Se revisaron todos los Cuadros 1 de 2001–2013 y las páginas de detalle de 2001–2006 y de 2013. Se encontraron anotaciones a mano en 2013 (p. 8), 2005 (p. 10) y 2006 (p. 13).
7. **Consulta al tutor.** Se redactó una consulta con los casos concretos de números manuscritos junto a los impresos, con capturas de cada página. **Respuesta del tutor:** usar los datos impresos de cada anuario tal como están; si hubo correcciones a mano, no consta que se hayan hecho en la publicación, y lo adecuado habría sido reimprimir el anuario.
8. **Flujo de OCR (`src/ocr_extractor.py`, `src/correr_ocr.py`).** Se instaló Tesseract y se diseñó una lectura propia:
   - limpieza de la imagen (borrado de líneas y motas, enderezado de páginas torcidas);
   - agrupación de los números por columna y fila según su posición;
   - triple lectura de cada celda (página, fila y celda) con votación;
   - conciliación con las sumas del anuario para ubicar y corregir errores de lectura cuando hay una única explicación;
   - hoja de revisión con las celdas dudosas (página, fila, columna) y un archivo `data/manual/revision_AAAA.csv` con los valores confirmados mirando el PDF, que se aplican en cada corrida.
9. **Medición de la lectura.** En una prueba controlada (2014 convertido en imágenes, 1.068 celdas con valores conocidos) el OCR acertó el 99,6 % de las celdas, y el 99,8 % tras conciliar con las sumas.
10. **Procesamiento de 2009 a 2013** con el flujo de OCR y revisión dirigida. Correcciones confirmadas mirando el PDF: 5 en 2009, 3 en 2010, 1 en 2011, 4 en 2012 y 39 en 2013. En 2009 se resolvió un problema de columnas (las tablas por carrera tienen 5 columnas y el Cuadro 1 tiene 4).

## Resultados

- Ediciones 2014–2025 extraídas con el método digital (12 años); 2009–2013 con OCR (5 años). En total, 17 ediciones y 4.743 filas.
- Controles de calidad en 2009–2013: lo que queda marcado son inconsistencias del propio anuario impreso (2009: 2, 2010: 3, 2011: 0, 2012: 0, 2013: 13).
- Quedan por procesar 2001–2008 (escaneos con 5 columnas) y por revisar algunos avisos de 2014, 2015, 2018 y 2023.

## Hallazgos y decisiones

- **Decisión (tutor):** se usan los valores impresos; lo manuscrito se ignora; los errores impresos se documentan sin corregirse.
- **Errores del anuario impreso verificados:** 2023–2025 Cuadro 1.4 p. 14 (nombre repetido); 2024 Cuadro 1.5 p. 17 (seis filas con valores corridos); 2015 Cuadro 1.2 (encabezado femenino 56 frente a 200 de las carreras) y ausencia del cuadro de Humanidades; 2016 Cuadro 1.2 (dos filas sin nombre); 2013 Cuadros 1, 1.2 y 1.4 (inconsistencias de suma); 2010 Cuadro 1.8 (39 frente a 42); 2009 Cuadro 1.1 (8 frente a 7) y un valor negativo impreso (−2) en el Cuadro 1.8.
- **Formato:** columnas numéricas: 5 en 2001–2008; 4 y 5 en 2009; 4 en 2010–2024; 6 en 2025. El rótulo de egresados indica el año anterior hasta 2009 y el mismo año desde 2010 (a confirmar con el ente receptor).

## Dificultades

- Las páginas escaneadas introducen errores de lectura (por ejemplo, un 8 leído como 3) y algunas están torcidas.
- Primeras corridas del OCR: Tesseract sin el paquete de idioma español y errores al guardar el Parquet; se corrigieron.

## Consultas pendientes

- ¿La Subsecretaría de Informática conserva las planillas o la base original de 2001–2013?
- ¿Cómo debe interpretarse el rótulo "Egresados" en las ediciones hasta 2009?

## Próximos pasos

Semana 3: adaptar el lector OCR a las cinco columnas y procesar 2008 a 2005; contrastar los avisos pendientes de las ediciones digitales; seguir con 2004–2001 y comenzar los catálogos de unidades académicas y carreras.

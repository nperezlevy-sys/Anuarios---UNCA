# Errores impresos en los anuarios

Regla acordada con el tutor: **se usa el valor impreso tal como fue publicado**. Si un
número impreso no cierra con los controles del propio cuadro, no se corrige: se deja
como está y se anota acá, para que quede claro que la diferencia es del anuario y no
del programa.

Los controles que se usan son los que trae el cuadro:

- **Alumnos = Nuevos inscriptos + Reinscriptos** en cada fila.
- **Total = Masculino + Femenino** en cada carrera y en los encabezados de bloque.
- **La suma de las carreras = fila TOTAL** de cada bloque.

También se ignoran las anotaciones hechas a mano sobre el papel (por ejemplo, los
números escritos a mano en la página 8 de 2013): son correcciones de alguien, no
valores publicados.

## 2013

Verificado contra las imágenes de las páginas 8, 10 a 21.

| Cuadro | Pág. | Fila | Sexo | Columna | Impreso | Lo que dicen los controles | Diferencia |
|--------|------|------|------|---------|--------:|----------------------------|-----------:|
| 1 | 8 | Facultad de Derecho | Masculino | Alumnos | 696 | Nuevos 281 + Reinscriptos 478 = 759 | −63 |
| 1 | 8 | Facultad de Derecho | Femenino | Alumnos | 830 | Nuevos 149 + Reinscriptos 618 = 767 | +63 |
| 1.2 | 11 | TOTAL | Femenino | Alumnos | 47 | Las carreras suman 138 + 27 + 20 = 185 | −138 |
| 1.4 | 13 | Profesor de Computación | Total | Alumnos | 338 | Nuevos 98 + Reinscriptos 252 = 350 | −12 |
| 1.4 | 15 | Profesor de Computación | Femenino | Alumnos | 101 | Nuevos 25 + Reinscriptos 88 = 113 | −12 |
| 1.4 | 13 | Técnico Químico Universitario | Total | Alumnos | 99 | Nuevos 24 + Reinscriptos 77 = 101 | −2 |
| 1.4 | 15 | Técnico Químico Universitario | Femenino | Alumnos | 67 | Nuevos 13 + Reinscriptos 56 = 69 | −2 |

Efectos derivados (no son errores nuevos, son consecuencia de los de arriba):

- Cuadro 1, encabezados: Masculino 5213 y Femenino 6853 no cierran con sus propios
  Nuevos + Reinscriptos, por el error de Derecho.
- Cuadro 1.4, encabezados: Total 3166 y Femenino 1769 no cierran por los errores de
  Profesor de Computación y Técnico Químico Universitario.

Dato útil: el total del Cuadro 1.6 (Facultad de Derecho) coincide con la fila de
Derecho del Cuadro 1 (1526 / 430 / 1096 / 14), así que el problema está solo en cómo
se repartió Alumnos entre Masculino y Femenino.

### Totales de sexo que el anuario no imprime

En el Cuadro 1.1 (p.10) las filas "Sexo Masculino" y "Sexo Femenino" van con las celdas
en blanco: el anuario no imprime el total de cada sexo. El programa completa esas celdas
con la **suma de las carreras del bloque** (26/10/16/1 y 30/7/23/1), porque cada bloque
tiene una sola carrera. No es la corrección de un error impreso: es un total derivado y
queda anotado con ese motivo en `data/interim/ocr_correcciones_2013.csv`.

## 2012

Verificado contra las imágenes de las páginas 10 y 12 a 23: **no se encontraron errores
impresos** en los cuadros del Capítulo 1. Todos los controles cierran.

Único arreglo de nombre (los valores no se tocan): en el Cuadro 1.6 (p.19) el OCR leyó
`posea` donde el impreso dice **Abogacía** (bloque Masculino). Se corrige con
`data/manual/nombres.csv`, que guarda el año, la página, el cuadro, el nombre leído y el
correcto, con una nota de dónde se verificó.

## 2001

Verificado contra las imágenes de las páginas 7, 13 a 16. Los valores se cargan **tal como
están impresos**. Los 4 valores que el OCR leyó mal están en `data/manual/revision_2001.csv`
(errores de lectura, no del anuario).

| Página | Cuadro | Dónde | Qué dice el anuario | Observación |
|---|---|---|---|---|
| 13 | 1.4 | Ciencias Exactas, bloque Total, Licenciado en Ciencias Biológicas, no reinscriptos | 40 | Masculino dice 12 y Femenino 2, así que M + F = 14 (diferencia de 26). Las demás filas cierran y el TOTAL del bloque (697) suma con ese 40. Se deja el 40 impreso. |

## 2003

Verificado contra las imágenes de las páginas 11, 14, 16, 19, 22, 23 y 24. Los valores se
cargan **tal como están impresos**. Los 7 valores que el OCR leyó mal están en
`data/manual/revision_2003.csv` (errores de lectura, no del anuario).

| Página | Cuadro | Dónde | Qué dice el anuario | Observación |
|---|---|---|---|---|
| 11 | 1 | Sexo Masculino, TOTAL | Alumnos 5969; Nuevos 1951; Reinscriptos 4019 | 1951 + 4019 = 5970 ≠ 5969 (diferencia de 1). |
| 11 | 1 | Masculino, Escuela de Arqueología | Alumnos 43; Nuevos 10; Reinscriptos 34 | 10 + 34 = 44 ≠ 43 (diferencia de 1). |
| 11 | 1 | Arqueología, alumnos | Total 89; Masculino 43 y Femenino 45 | M + F = 88 ≠ 89 (diferencia de 1). |
| 14 | 1.1 | Arqueología, Masculino (TOTAL y carrera) | Alumnos 43; Nuevos 10; Reinscriptos 34 | 10 + 34 = 44 ≠ 43. Mismo error que en el Cuadro 1. |
| 14 | 1.1 | Arqueología, Femenino (TOTAL y carrera) | Alumnos **46**; Nuevos 18; Reinscriptos 27 | 18 + 27 = 45 ≠ 46. El Cuadro 1 (pág. 11) imprime 45 para el mismo dato. |
| 24 | 1.7 | Humanidades, Femenino, TOTAL, alumnos | 2454 | Las carreras suman 2654 (diferencia de 200). El Cuadro 1 imprime 2654 y 853 + 2654 = 3507 = Total. Parece un error de tipeo del anuario; se deja el 2454 impreso. |
| 22 | 1.7 | Humanidades, Total, Licenciatura en Trabajo Social, no reinscriptos | 0 | Masculino dice 21 y Femenino 71, así que M + F = 92. El TOTAL del bloque (525) suma con ese 0 pero M + F del TOTAL da 617 (161 + 456). Se deja el 0 impreso. |

## 2007

Verificado contra las imágenes de las páginas 8 y 18 a 20. Todos los valores se cargan
**tal como están impresos**; el OCR los leyó bien y no hizo falta ninguna corrección manual.

| Página | Cuadro | Dónde | Qué dice el anuario | Observación |
|---|---|---|---|---|
| 8 | 1 | Sexo Masculino, TOTAL | Alumnos 4704; Nuevos 1324; Reinscriptos 3381 | 1324 + 3381 = 4705 ≠ 4704 (diferencia de 1). |
| 8 | 1 | Masculino, Escuela de Arqueología | Alumnos 31; Nuevos 7; Reinscriptos 25 | 7 + 25 = 32 ≠ 31 (diferencia de 1). |
| 8 | 1 | Escuela de Arqueología, alumnos | Total 75; Masculino 31 y Femenino 43 | 31 + 43 = 74 ≠ 75 (diferencia de 1). Mismo origen probable que la fila anterior. |
| 8 | 1 | Total, alumnos | Total 11608; Masculino 4704 y Femenino 6903 | M + F = 11607 ≠ 11608 (diferencia de 1; arrastra lo anterior). |
| 20 | 1.7 | Humanidades, Femenino, no reinscriptos | 465 | El Total dice 668 y Masculino 205, así que M + F = 670 ≠ 668. El Cuadro 1 (pág. 8) imprime **463** para el mismo dato. Se deja el 465 impreso. |

## 2008

Verificado contra las imágenes de las páginas 12 y 14 a 25. Los valores se cargan **tal
como están impresos** (decisión del tutor); no se corrigen.

| Página | Cuadro | Dónde | Qué dice el anuario | Observación |
|---|---|---|---|---|
| 12 | 1 | Escuela de Arqueología, no reinscriptos | Total 15; Masculino 5 y Femenino 12 | M + F = 17 ≠ 15 (diferencia de 2). Se deja el 15 impreso. |
| 19 | 1.4 | Femenino, Profesorado en Tecnología, no reinscriptos | **−10** | Valor negativo impreso. Con −10 el bloque suma 515 = TOTAL. En egresados dice 40. Se dejan ambos. |

Los 28 valores que el OCR leyó mal se confirmaron contra las imágenes y están en
`data/manual/revision_2008.csv` (son errores de lectura, no del anuario).

## Años digitales (2014–2025): inconsistencias impresas

Se verificó con `pdftotext -layout` que el extractor copia lo que dice el PDF. Se dejan los valores impresos.

| Año | Pág. | Cuadro | Dónde | Qué dice el PDF | Problema |
|---|---|---|---|---|---|
| 2014 | 12 | 1.2 Agrarias | Encabezado "Sexo Femenino", alumnos | 43 | Las carreras suman 189 (146+28+15) y 455−266 = 189. Es un error de tipeo del encabezado. |
| 2014 | 19 | 1.7 Humanidades | Traductor Público Nacional en Inglés, fila Total | Alumnos 122, nuevos 15, reinscriptos 103 | 15 + 103 = 118 ≠ 122. Masculino + Femenino da 19 nuevos, y con 19 sí cierra (19 + 103 = 122). Por eso el encabezado de la facultad también difiere (nuevos 632 vs 636). |
| 2015 | 12–14 | 1.4 Exactas | Total vs. Masculino + Femenino | Total 3000; M 1425 + F 1681 = 3106 | Varias carreras no cierran (ej. Prof. en Química 106 vs 32+69 = 101; Prof. Ciencias Naturales 89 vs 27+126 = 153). Los bloques no son consistentes entre sí. |
| 2018 | 29 | 1.8 Tecnología | Total vs. M + F | Total 1672; M 1132 + F 559 = 1691 | Ing. Electrónica 209 vs 177+66 = 243; Ing. de Minas 205 vs 121+88 = 209; Ing. en Agrimensura 190 vs 124+47 = 171. Cada bloque suma bien con su propio encabezado. |
| 2023 | 13 | 1.3 Derecho | Encabezado "Sexo Femenino", alumnos | 1224 | Las carreras suman 1254 y 2003−749 = 1254. Error del encabezado. |
| 2023 | 14 | 1.4 Económicas | Última fila de Femenino | "Tecnicatura en Administración de Educación Superior" 204/204/0/0 | **Nombre repetido.** Por el total (253 = 49 + 204) corresponde a *Tecnicatura Universitaria en Administración Pública*. |
| 2024 | 14 | 1.4 Económicas | Última fila de Femenino | Mismo nombre repetido: 360/236/124 | Corresponde a Tec. Univ. en Administración Pública (461 = 101 + 360). |
| 2025 | 14 | 1.4 Económicas | Última fila de Femenino | Mismo nombre repetido | Mismo caso (Femenino 359). |
| 2024 | 17 | 1.5 Exactas | Femenino, últimas filas | Tec. en Ciencias Ambientales egresados 33; Tec. Univ. Energías Renovables 0/0/35; Tec. Química Universitaria 83/22/0/0 | Valores corridos de columna. No cierran con Total ni con Masculino. |
| 2023 | 15–17 | 1.5 Exactas | Tec. Química Universitaria | Total 126; M 43; F 0/0/0/0 | Fila Femenino en cero, no cierra con el Total. |

### Omisiones y filas incompletas o corridas (años digitales)

| Año | Pág. | Qué pasa | Efecto en el dataset |
|---|---|---|---|
| 2015 | 17 | **El anuario no incluye el Cuadro 1.7 (Facultad de Humanidades).** La página 17 está en blanco, solo tiene el número. | No hay carreras de Humanidades en 2015. Solo existe la fila de Humanidades del Cuadro 1 (nivel unidad académica). |
| 2019 | 16 | En el bloque Masculino de Exactas, la fila "Tecnicatura Universitario en Tecnología Educativa" trae un solo número (0) y las demás celdas vacías. | La fila Masculino no se carga por estar incompleta. Total y Femenino sí figuran (todo en 0). |
| 2023 | 17 | En el bloque Femenino de Exactas aparece "Tecnicatura en Tecnología Educativa 83/24" y la fila siguiente, Química Universitaria, está en 0. Esa carrera no existe en Total ni en Masculino, y 126 − 43 = 83. | Los valores corresponden a Tecnicatura Química Universitaria, con el nombre corrido una fila. Se dejan como están impresos. |
| 2024 | 17 | Mismo corrimiento de filas (Química Universitaria 83/22/0/0, ver tabla anterior). | Se dejan como están impresos. |

**Criterio.** Tal como decidió el tutor, se publican los valores impresos y no se corrigen.
Para el nombre repetido (filas de Económicas) el dataset conserva el nombre impreso en
`nombre_original`; la asignación a la carrera correcta queda como decisión a confirmar con
los tutores. En 2016 una fila de Agrarias sin nombre y en 2021/2023/2024 dos filas de Derecho
con nombre incompleto se documentan en `catalogo.py` (`_INFERIDOS`).

## Cómo se completa

Cada año se agrega su tabla acá cuando se corre el OCR y se revisa la página escaneada.
Las diferencias también quedan listadas en `data/interim/ocr_pendientes_<año>.txt`, que
genera el propio programa.

Los nombres de carreras mal leídos por el OCR se corrigen en `data/manual/nombres.csv`
(no son valores publicados: el número no cambia). Los valores que se confirmaron a mano
en la hoja de revisión van en `data/manual/revision_<año>.csv`.

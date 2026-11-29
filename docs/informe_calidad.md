# Informe de calidad de los datos

Proyecto: Anuarios de Estadísticas Universitarias de la UNCa, 2001–2025.
Tabla evaluada: `data/processed/anuarios_tidy.csv` y `.parquet` (6.571 filas, 25 ediciones).

## 1. Criterio de calidad

Los datos publicados son **los valores impresos en cada anuario, sin corregir** (decisión del tutor). Los números escritos a mano se ignoran. Por eso "calidad" significa dos cosas:

1. **Fidelidad:** que la tabla reproduzca lo que dice el anuario impreso.
2. **Trazabilidad:** que toda diferencia entre dos cifras del propio anuario esté identificada, explicada y no se corrija en silencio.

## 2. Cobertura

| Aspecto | Resultado |
|---|---|
| Ediciones | 25 (2001–2025), todas presentes |
| Extracción | 13 por OCR (2001–2013, confirmadas mirando el PDF); 12 por texto del PDF (2014–2025) |
| Filas | 6.571 |
| Carreras catalogadas | 128, ninguna fila sin asignar |
| Unidades académicas | 8 por edición, más el total de la Universidad |
| Método de asignación al catálogo (filas de carrera) | exacto 5.208 · aproximado 86 · inferido 7 |

## 3. Controles de consistencia

Cada control compara dos números que el anuario debería mostrar iguales (`src/controles.py`).

| Control | Qué compara | Diferencias |
|---|---|---|
| a | Suma de las carreras = total de su unidad | 13 |
| b | Total = Masculino + Femenino | 144 |
| c | Fila de la unidad en el Cuadro 1 = total de la unidad en su propio cuadro | 43 |
| **Total** | | **200** |

Estado de las 200 diferencias (`data/manual/discrepancias_conocidas.csv`):

- **191 documentadas:** el error está impreso en el anuario. Se revisó contra el PDF y quedó explicado en `docs/errores_impresos.md`.
- **9 estructurales:** celdas que el anuario deja en blanco, por lo que el control no aplica.
- **0 sin clasificar.**

Por edición, las diferencias se concentran en 2015 (97, casi todas porque falta el cuadro de Humanidades), 2003 (14), 2013 (15), 2018 (14), 2023 (16) y 2024 (12). Las demás ediciones tienen entre 0 y 10.

## 4. Pruebas automáticas

`tests/test_calidad.py` tiene 20 pruebas; todas pasan (`pytest -q`: 20 passed). Verifican, entre otras cosas:

- estructura de columnas y valores permitidos (nivel, sexo, fuente);
- identificadores únicos (`fila_id`, y la clave año + carrera + sexo);
- consistencia del catálogo (toda carrera existe, `carrera_principal_id` válido);
- 25 ediciones y 8 unidades por edición (excepción documentada: Humanidades 2015 sin carreras);
- que no haya valores negativos, salvo dos impresos así (2008 y 2009, `no_reinscriptos`);
- que Nuevos + Reinscriptos ≈ Alumnos;
- que **no aparezcan diferencias nuevas** respecto de las conocidas y que **ninguna conocida haya desaparecido**;
- que el Parquet sea igual al CSV.

La prueba de "sin diferencias nuevas" es la que protege el trabajo: si un cambio en la extracción rompe un valor, el test falla.

## 5. Límites conocidos

- **Humanidades 2015:** el anuario no trae el Cuadro de sus carreras (página en blanco). Hay total de la facultad, pero no carreras.
- **Columna "Egresados" hasta 2009:** el anuario la rotula con el año anterior. Se publica en el año de la edición, tal como aparece, y la interpretación no está confirmada.
- **Rótulo repetido en Económicas 2023–2025:** el segundo bloque Femenino repite un nombre; por los totales se asignó a Administración Pública y se marcó `inferido` (7 filas). Los números no se tocaron.
- **Filas corridas o incompletas:** Exactas 2023 y 2024 (Química), 2019 página 16. Documentadas en `errores_impresos.md`.
- **Continuidad de carreras:** el catálogo agrupa nombres que cambian entre años. Hay casos marcados `continuidad_a_confirmar` (Abogado/Abogacía, Arquitecto/Arquitectura, Contador Público, Obstetra/Licenciatura en Obstetricia, Profesorado en Ciencias Biológicas/Biología, Licenciatura en Tecnología). Hasta confirmarlos, no conviene comparar esas carreras entre años sin mirar la bandera.
- **OCR:** los años 2001–2013 pasaron por OCR y revisión contra el PDF, pero no existe una segunda fuente independiente. Los controles de suma sí detectan errores de lectura.

## 6. Consultas pendientes (sin respuesta al cierre de la práctica)

Estas consultas no se pudieron resolver antes de la entrega y quedan abiertas:

1. ¿La Subsecretaría conserva las planillas o la base original de 2001–2013?
2. ¿Cómo debe interpretarse el rótulo "Egresados" en las ediciones hasta 2009?
3. ¿Se confirma la asignación a Administración Pública del rótulo repetido en Económicas 2023–2025?
4. Continuidad de los nombres de carrera listados arriba.

## 7. Cómo reproducir esta verificación

```
python src/construir_tidy.py
python -m pytest -q
python src/consultas_duckdb.py
```

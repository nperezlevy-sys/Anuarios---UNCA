-- Consultas de ejemplo sobre la tabla anuarios_tidy.
-- Se corren con:  python src/consultas_duckdb.py
-- En DuckDB la tabla se llama `tidy` (vista sobre el parquet). SQL estándar.
-- Regla general: para sumar personas usar UNA sola fila por entidad y año, es decir,
-- filtrar sexo = 'Total' (si no, se cuenta tres veces: Total, Masculino y Femenino).

-- [1] Matrícula de toda la universidad por año
SELECT anio, alumnos, nuevos_inscriptos, reinscriptos, egresados
FROM tidy
WHERE nivel = 'universidad' AND sexo = 'Total'
ORDER BY anio;

-- [2] Alumnos por unidad académica y año (filas de unidad del Cuadro 1)
SELECT anio, unidad_id, alumnos
FROM tidy
WHERE nivel = 'unidad_academica' AND cuadro = '1' AND sexo = 'Total'
ORDER BY unidad_id, anio;

-- [3] Porcentaje de mujeres entre los alumnos, por año
SELECT t.anio,
       t.alumnos AS total,
       f.alumnos AS mujeres,
       ROUND(100.0 * f.alumnos / t.alumnos, 1) AS pct_mujeres
FROM tidy t
JOIN tidy f ON f.anio = t.anio AND f.nivel = 'universidad' AND f.sexo = 'Femenino'
WHERE t.nivel = 'universidad' AND t.sexo = 'Total'
ORDER BY t.anio;

-- [4] Las 10 carreras con más alumnos en 2025 (suma los planes de una misma carrera)
SELECT p.nombre, p.unidad_id, SUM(t.alumnos) AS alumnos
FROM tidy t
JOIN catalogo_carreras c ON c.carrera_id = t.carrera_id
JOIN catalogo_carreras p ON p.carrera_id = c.carrera_principal_id
WHERE t.anio = 2025 AND t.nivel = 'carrera' AND t.sexo = 'Total'
GROUP BY p.nombre, p.unidad_id
ORDER BY alumnos DESC
LIMIT 10;

-- [5] Evolución de una carrera (ejemplo: Contador Público Nacional)
SELECT t.anio, SUM(t.alumnos) AS alumnos, SUM(t.nuevos_inscriptos) AS nuevos_inscriptos,
       SUM(t.egresados) AS egresados
FROM tidy t
JOIN catalogo_carreras c ON c.carrera_id = t.carrera_id
JOIN catalogo_carreras p ON p.carrera_id = c.carrera_principal_id
WHERE p.nombre = 'Contador Público Nacional' AND t.nivel = 'carrera' AND t.sexo = 'Total'
GROUP BY t.anio
ORDER BY t.anio;

-- [6] Variación porcentual anual de la matrícula total
SELECT anio, alumnos,
       ROUND(100.0 * (alumnos - LAG(alumnos) OVER (ORDER BY anio))
             / LAG(alumnos) OVER (ORDER BY anio), 1) AS variacion_pct
FROM tidy
WHERE nivel = 'universidad' AND sexo = 'Total'
ORDER BY anio;

-- [7] Egresados por unidad académica en el último año disponible
SELECT unidad_id, egresados
FROM tidy
WHERE nivel = 'unidad_academica' AND cuadro = '1' AND sexo = 'Total' AND anio = 2025
ORDER BY egresados DESC;

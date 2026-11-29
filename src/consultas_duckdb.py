"""Corre las consultas de docs/consultas.sql sobre el parquet con DuckDB.

Uso (desde la carpeta del proyecto):
    pip install duckdb
    python src/consultas_duckdb.py
"""
import re
from pathlib import Path

import duckdb

RAIZ = Path(__file__).resolve().parents[1]
PROCESADOS = RAIZ / "data" / "processed"

con = duckdb.connect()   # base en memoria: no crea archivos
con.sql(f"CREATE VIEW tidy AS SELECT * FROM read_parquet('{(PROCESADOS / 'anuarios_tidy.parquet').as_posix()}')")
con.sql(f"CREATE VIEW catalogo_carreras AS SELECT * FROM read_csv_auto('{(PROCESADOS / 'catalogo_carreras.csv').as_posix()}')")

texto = (RAIZ / "docs" / "consultas.sql").read_text(encoding="utf-8")
# cada consulta empieza con un comentario "-- [n] título"
for bloque in re.split(r"(?m)^-- (?=\[\d+\])", texto)[1:]:
    titulo, _, sql = bloque.partition("\n")
    print(f"\n=== {titulo.strip()}")
    print(con.sql(sql).df().to_string(index=False))

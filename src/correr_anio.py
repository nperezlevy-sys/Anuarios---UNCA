import sys
import pandas as pd
from extractor import buscar_paginas, extraer_paginas, validar

# Se usa así:  python src/correr_anio.py 2024
anio = int(sys.argv[1])

# 1) Buscar solas las páginas de los cuadros
encontradas = buscar_paginas(anio)
paginas = [n for n, cuadro in encontradas]
print(f"Año {anio}: encontré {len(paginas)} páginas de cuadros 1 / 1.x")
for n, cuadro in encontradas:
    print(f"   página {n:>3} -> Cuadro {cuadro}")

if not paginas:
    sys.exit("No encontré ningún cuadro. Pasame este mensaje y lo revisamos.")

# 2) Extraer y controlar
df = extraer_paginas(anio, paginas)
if df.empty:
    sys.exit(f"Año {anio}: encontré las páginas pero no pude leer ninguna fila de datos.")

print("\nFilas:", len(df), "| Cuadros distintos:", df.cuadro.nunique())
print("Columnas con datos:", [c for c in df.columns[7:] if df[c].notna().any()])

problemas = validar(df)
print("Problemas encontrados:", len(problemas))
for p in problemas:
    print(" -", p)

# 3) Guardar
df.to_csv(f"data/interim/poblacion_{anio}.csv", index=False)
df.to_parquet(f"data/processed/poblacion_{anio}.parquet", index=False)
print("\nGuardado: poblacion_%d.csv y .parquet" % anio)
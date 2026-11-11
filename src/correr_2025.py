import pandas as pd
from extractor import extraer_cuadro, extraer_paginas, validar

ANIO = 2025

# Cuadro 1 (por unidad académica) + Cuadros 1.1 a 1.8 (por carrera)
cuadro_1 = extraer_cuadro(ANIO, 9)
cuadros_1x = extraer_paginas(ANIO, range(11, 23))
df = pd.concat([cuadro_1, cuadros_1x], ignore_index=True)

print("Filas:", len(df), "| Cuadros:", df.cuadro.nunique())

problemas = validar(df)
print("\nProblemas encontrados:", len(problemas))
for p in problemas:
    print(" -", p)

df.to_csv(f"data/interim/poblacion_{ANIO}.csv", index=False)
df.to_parquet(f"data/processed/poblacion_{ANIO}.parquet", index=False)
print("\nGuardado en data/interim y data/processed")
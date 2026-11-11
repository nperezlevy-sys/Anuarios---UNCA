import pandas as pd
from extractor import buscar_paginas, extraer_paginas, validar, COLUMNAS

ANIOS = range(2001, 2026)

resumen = []
detalle_problemas = []

for anio in ANIOS:
    fila = {"anio": anio, "paginas": 0, "filas": 0, "columnas": 0,
            "avisos": 0, "estado": ""}
    try:
        paginas = [n for n, cuadro in buscar_paginas(anio)]
        fila["paginas"] = len(paginas)

        if not paginas:
            fila["estado"] = "No encontré cuadros 1 / 1.x"
        else:
            df = extraer_paginas(anio, paginas)
            if df.empty:
                fila["estado"] = "Encontré páginas pero sin filas legibles"
            else:
                problemas = validar(df)
                fila["filas"] = len(df)
                fila["columnas"] = sum(df[c].notna().any() for c in COLUMNAS)
                fila["avisos"] = len(problemas)
                fila["estado"] = "OK" if not problemas else "OK con avisos"
                for p in problemas:
                    detalle_problemas.append(f"{anio}: {p}")
                df.to_csv(f"data/interim/poblacion_{anio}.csv", index=False)
                df.to_parquet(f"data/processed/poblacion_{anio}.parquet", index=False)
    except Exception as e:
        fila["estado"] = f"ERROR: {e}"[:100]

    print(f"{anio}: {fila['estado']}")
    resumen.append(fila)

resumen = pd.DataFrame(resumen)
print("\n=== RESUMEN ===")
print(resumen.to_string(index=False))

resumen.to_csv("data/interim/resumen_corridas.csv", index=False)
with open("data/interim/avisos_todos.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(detalle_problemas))
print("\nGuardado: data/interim/resumen_corridas.csv y avisos_todos.txt")
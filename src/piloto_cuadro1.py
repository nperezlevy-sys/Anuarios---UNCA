import re
import pdfplumber
import pandas as pd

PDF = "data/raw/2025.pdf"
PAGINA = 9    # número de página como lo ves en el lector (empieza en 1)

# Nombres de las 6 columnas numéricas de la tabla
COLUMNAS = ["alumnos", "nuevos_totales", "nuevos_primera_vez",
            "nuevos_equivalencia", "reinscriptos", "egresados"]

# Plantilla: un nombre, y al final exactamente 6 números separados por espacios
patron = re.compile(r"^(?P<nombre>.+?)\s+" + r"\s+".join([r"(\d+)"] * 6) + r"$")

# 1) Leer el texto de la página
with pdfplumber.open(PDF) as pdf:
    texto = pdf.pages[PAGINA - 1].extract_text()

# 2) Recorrer línea por línea y quedarnos con las que cumplen la plantilla
filas = []
sexo = "Total"    # el cuadro tiene 3 bloques: Total, Masculino y Femenino
for linea in texto.split("\n"):
    m = patron.match(linea.strip())
    if not m:
        continue    # esta línea no es una fila de datos, la salteamos

    nombre = m.group("nombre").strip()
    valores = [int(v) for v in m.groups()[1:]]

    # Las líneas "TOTAL", "Sexo Masculino" y "Sexo Femenino" marcan el cambio de bloque
    if nombre.upper() == "TOTAL":
        sexo, unidad = "Total", "TOTAL UNIVERSIDAD"
    elif nombre.startswith("Sexo Masculino"):
        sexo, unidad = "Masculino", "TOTAL UNIVERSIDAD"
    elif nombre.startswith("Sexo Femenino"):
        sexo, unidad = "Femenino", "TOTAL UNIVERSIDAD"
    else:
        unidad = nombre

    filas.append({"anio": 2025, "sexo": sexo, "unidad_academica": unidad,
                  **dict(zip(COLUMNAS, valores))})

df = pd.DataFrame(filas)
print(df.shape)
print(df.head(12).to_string())

# 3) Controles de calidad: comparar contra los totales que publica el PDF
tot = df[df.unidad_academica == "TOTAL UNIVERSIDAD"].set_index("sexo")[COLUMNAS]
suma_unidades = (df[df.unidad_academica != "TOTAL UNIVERSIDAD"]
                 .groupby("sexo")[COLUMNAS].sum())

print("\nSuma de unidades menos total publicado (debe dar 0):")
print((suma_unidades - tot).to_string())

print("\nMasculino + Femenino menos Total (debe dar 0):")
print((tot.loc["Masculino"] + tot.loc["Femenino"] - tot.loc["Total"]).to_string())

print("\nnuevos_totales = 1ra vez + equivalencia ->",
      ((df.nuevos_totales - df.nuevos_primera_vez - df.nuevos_equivalencia) == 0).all())
print("alumnos = nuevos + reinscriptos ->",
      ((df.alumnos - df.nuevos_totales - df.reinscriptos) == 0).all())

# 4) Guardar
df.to_csv("data/interim/cuadro_1_2025.csv", index=False)
df.to_parquet("data/processed/cuadro_1_2025.parquet", index=False)
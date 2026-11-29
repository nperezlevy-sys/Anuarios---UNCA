"""Junta los 25 años en una sola tabla ordenada (tidy) con el catálogo de unidades y carreras.

Uso (desde la carpeta del proyecto):   python src/construir_tidy.py

Entrada : data/interim/poblacion_AAAA.csv  (uno por año, ya revisado)
Salida  : data/processed/anuarios_tidy.csv y .parquet
          data/processed/catalogo_unidades.csv
          data/processed/catalogo_carreras.csv
          data/processed/carreras_variantes.csv   (cada nombre leído -> carrera, y cómo se decidió)
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import catalogo as C                                           # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
ENTRADA = RAIZ / "data" / "interim"
SALIDA = RAIZ / "data" / "processed"
VALORES = ["alumnos", "nuevos_inscriptos", "nuevos_primera_vez", "nuevos_equivalencia",
           "reinscriptos", "no_reinscriptos", "egresados"]
COLUMNAS = ["anio", "nivel", "unidad_id", "carrera_id", "sexo", *VALORES,
            "cuadro", "pagina_pdf", "fila_id", "nombre_original", "metodo_catalogo", "fuente"]


def leer_anio(anio):
    df = pd.read_csv(ENTRADA / f"poblacion_{anio}.csv", dtype={"cuadro": str})
    df["anio"] = anio
    if "fila_id" not in df.columns:                      # 2014 en adelante: mismo formato que el OCR (p13-M3)
        inicial = df["sexo"].str[0].str.upper().map({"T": "T", "M": "M", "F": "F"})
        df["fila_id"] = ("p" + df["pagina"].astype(str) + "-" + inicial + "-"
                         + df.groupby(["pagina", "sexo"]).cumcount().astype(str))
        df["fila_id"] = df["fila_id"].str.replace("-", "", n=0).str.replace(r"^(p\d+)(-)([TMF])(-)(\d+)$", r"\1-\3\5", regex=True)
    for c in VALORES:
        if c not in df.columns:
            df[c] = pd.NA
    return df


def clasificar(df, anio):
    unidades, carreras, metodos, niveles = [], [], [], []
    for r in df.itertuples():
        if str(r.cuadro) == "1":                       # Cuadro 1: toda la Universidad
            if r.es_total and str(r.nombre).strip().upper().startswith("TOTAL"):
                niveles.append("universidad"); unidades.append("UNCA")
            else:
                niveles.append("unidad_academica"); unidades.append(C.unidad_id(r.nombre))
            carreras.append(pd.NA); metodos.append("")
            continue
        u = C.unidad_id(r.ambito)
        unidades.append(u)
        if r.es_total:                                 # TOTAL de la unidad en su propio cuadro
            niveles.append("unidad_academica"); carreras.append(pd.NA); metodos.append("")
        else:
            cid, metodo, _ = C.carrera_id(r.nombre, u, anio=anio)
            niveles.append("carrera"); carreras.append(cid if cid else pd.NA); metodos.append(metodo)
    df["nivel"], df["unidad_id"], df["carrera_id"], df["metodo_catalogo"] = niveles, unidades, carreras, metodos
    return df


def corregir_rotulos_repetidos(df):
    """En 2023-2025 el último renglón del bloque Femenino de Económicas dice
    «Tecnicatura en Administración de Educación Superior» (ECO-03) por segunda vez; por los totales
    corresponde a la Tecnicatura Universitaria en Administración Pública (ver docs/errores_impresos.md).
    Los números NO se tocan: solo se le asigna a la fila su carrera, marcada como 'inferido'."""
    m = (df["nivel"] == "carrera") & (df["unidad_id"] == "ECO") & (df["sexo"] == "Femenino") \
        & (df["carrera_id"] == "ECO-03")
    idx = df.index[m]
    if len(idx) > 1 and not ((df["carrera_id"] == "ECO-06") & (df["sexo"] == "Femenino")).any():
        df.loc[idx[1:], "carrera_id"] = "ECO-06"
        df.loc[idx[1:], "metodo_catalogo"] = "inferido"
    return df


def main():
    SALIDA.mkdir(parents=True, exist_ok=True)
    partes, variantes = [], []
    for anio in range(2001, 2026):
        df = corregir_rotulos_repetidos(clasificar(leer_anio(anio), anio))
        df["fuente"] = "ocr" if anio <= 2013 else "texto_pdf"
        df = df.rename(columns={"pagina": "pagina_pdf", "nombre": "nombre_original"})
        partes.append(df[COLUMNAS])
        sub = df[df["nivel"] == "carrera"]
        variantes.append(sub[["anio", "unidad_id", "nombre_original", "carrera_id", "metodo_catalogo"]])
    tidy = pd.concat(partes, ignore_index=True)
    for c in VALORES:
        tidy[c] = pd.to_numeric(tidy[c], errors="coerce").astype("Int64")
    tidy["anio"] = tidy["anio"].astype("int16")
    tidy.to_csv(SALIDA / "anuarios_tidy.csv", index=False, encoding="utf-8")
    try:
        tidy.to_parquet(SALIDA / "anuarios_tidy.parquet", index=False)
    except ImportError:
        print("Aviso: falta pyarrow; solo se guardó el CSV.")

    pd.DataFrame([{"unidad_id": k, "nombre": v} for k, v in C.UNIDADES.items()]) \
        .to_csv(SALIDA / "catalogo_unidades.csv", index=False, encoding="utf-8")
    cat = pd.DataFrame(C._CARRERAS_LISTA)[["carrera_id", "unidad_id", "nombre", "carrera_principal_id",
                                            "continuidad_a_confirmar"]]
    uso = tidy[tidy["nivel"] == "carrera"].groupby("carrera_id")["anio"].agg(primer_anio="min", ultimo_anio="max",
                                                                          anios_con_datos="nunique")
    cat = cat.merge(uso, left_on="carrera_id", right_index=True, how="left")
    cat.to_csv(SALIDA / "catalogo_carreras.csv", index=False, encoding="utf-8")
    var = pd.concat(variantes, ignore_index=True)
    var = (var.groupby(["unidad_id", "nombre_original", "carrera_id", "metodo_catalogo"])["anio"]
              .agg(anios=lambda s: ",".join(map(str, sorted(set(s))))).reset_index())
    var.to_csv(SALIDA / "carreras_variantes.csv", index=False, encoding="utf-8")

    print(f"Filas: {len(tidy)} | años: {tidy['anio'].nunique()} | carreras en el catálogo: {len(cat)}")
    print("Cómo se asignaron los nombres de carreras:")
    print(tidy[tidy["nivel"] == "carrera"]["metodo_catalogo"].value_counts().to_string())
    sin = tidy[(tidy["nivel"] == "carrera") & tidy["carrera_id"].isna()]
    print(f"Filas de carrera sin asignar: {len(sin)}")


if __name__ == "__main__":
    main()

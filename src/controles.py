"""Controles de consistencia sobre la tabla tidy (anuarios_tidy.csv).

Cada control compara dos números que el anuario debería mostrar iguales.
Devuelve una fila por cada diferencia encontrada. Las diferencias que ya se
revisaron contra el PDF están en data/manual/discrepancias_conocidas.csv.
"""
import numpy as np
import pandas as pd

VARIABLES = ["alumnos", "nuevos_inscriptos", "reinscriptos", "no_reinscriptos", "egresados"]
COLUMNAS = ["control", "anio", "unidad_id", "clave", "variable", "esperado", "observado"]


def leer_tidy(ruta):
    return pd.read_csv(ruta, dtype={"cuadro": str})


def _filas(control, indice, variable, esperado, observado):
    anio, unidad, clave = indice
    return [control, int(anio), unidad, clave, variable, int(esperado), int(observado)]


def calcular_discrepancias(t):
    V = VARIABLES
    out = []
    car = t[t.nivel == "carrera"]
    uni = t[(t.nivel == "unidad_academica") & (t.cuadro != "1")]
    c1 = t[(t.nivel == "unidad_academica") & (t.cuadro == "1")]

    # a) suma de las carreras = TOTAL de la unidad (por sexo)
    s = car.groupby(["anio", "unidad_id", "sexo"])[V].sum(min_count=1)
    u = uni.groupby(["anio", "unidad_id", "sexo"])[V].sum(min_count=1)
    j = s.join(u, lsuffix="_c", rsuffix="_u", how="outer")
    for v in V:
        d = j[v + "_c"] - j[v + "_u"]
        for (anio, unidad, sexo), _ in d[d.notna() & (d != 0)].items():
            out.append(_filas("a_suma_carreras", (anio, unidad, sexo), v,
                              j.loc[(anio, unidad, sexo), v + "_u"], j.loc[(anio, unidad, sexo), v + "_c"]))

    # b) Total = Masculino + Femenino
    for nivel in ("carrera", "unidad_academica", "universidad"):
        d = t[t.nivel == nivel].copy()
        if nivel == "carrera":
            d["clave"] = d.carrera_id
        elif nivel == "unidad_academica":
            d["clave"] = np.where(d.cuadro == "1", "cuadro1", "cuadro_unidad")
        else:
            d["clave"] = "universidad"
        p = d.pivot_table(index=["anio", "unidad_id", "clave"], columns="sexo", values=V, aggfunc="sum")
        for v in V:
            if all((v, x) in p.columns for x in ("Total", "Masculino", "Femenino")):
                diff = p[(v, "Total")] - p[(v, "Masculino")] - p[(v, "Femenino")]
                for idx in diff[diff.notna() & (diff != 0)].index:
                    out.append(_filas("b_total_igual_M_mas_F", idx, v, p.loc[idx, (v, "Total")],
                                      p.loc[idx, (v, "Masculino")] + p.loc[idx, (v, "Femenino")]))

    # c) fila de la unidad en el Cuadro 1 = TOTAL de la unidad en su propio cuadro
    a = c1.groupby(["anio", "unidad_id", "sexo"])[V].sum(min_count=1)
    jj = a.join(u, lsuffix="_c1", rsuffix="_cu", how="outer")
    for v in V:
        d = jj[v + "_c1"] - jj[v + "_cu"]
        for (anio, unidad, sexo), _ in d[d.notna() & (d != 0)].items():
            out.append(_filas("c_cuadro1_vs_unidad", (anio, unidad, sexo), v,
                              jj.loc[(anio, unidad, sexo), v + "_cu"], jj.loc[(anio, unidad, sexo), v + "_c1"]))

    # d) suma de las unidades del Cuadro 1 = total de la universidad
    su = c1.groupby(["anio", "sexo"])[V].sum(min_count=1)
    un = t[t.nivel == "universidad"].groupby(["anio", "sexo"])[V].sum(min_count=1)
    j4 = su.join(un, lsuffix="_s", rsuffix="_u")
    for v in V:
        d = j4[v + "_s"] - j4[v + "_u"]
        for (anio, sexo), _ in d[d.notna() & (d != 0)].items():
            out.append(_filas("d_suma_unidades", (anio, "UNCA", sexo), v,
                              j4.loc[(anio, sexo), v + "_u"], j4.loc[(anio, sexo), v + "_s"]))

    df = pd.DataFrame(out, columns=COLUMNAS).drop_duplicates()
    return df.sort_values(COLUMNAS[:5]).reset_index(drop=True)

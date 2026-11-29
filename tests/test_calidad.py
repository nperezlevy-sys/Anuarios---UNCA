"""Pruebas de calidad de la tabla tidy (data/processed/anuarios_tidy.csv).

Se corren con:  pytest -v
Las pruebas separan tres cosas:
  1. que la tabla tenga la forma esperada (columnas, tipos, claves únicas);
  2. que cubra todos los años y unidades (con las omisiones del propio anuario anotadas);
  3. que los números sean consistentes entre sí. Las diferencias que ya se revisaron
     contra el PDF están en data/manual/discrepancias_conocidas.csv: cualquier diferencia
     NUEVA hace fallar la prueba.
"""
import sys
from pathlib import Path

import pandas as pd
import pytest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
import controles  # noqa: E402

TIDY = RAIZ / "data" / "processed" / "anuarios_tidy.csv"
CATALOGO_CARRERAS = RAIZ / "data" / "processed" / "catalogo_carreras.csv"
CATALOGO_UNIDADES = RAIZ / "data" / "processed" / "catalogo_unidades.csv"
CONOCIDAS = RAIZ / "data" / "manual" / "discrepancias_conocidas.csv"

ANIOS = list(range(2001, 2026))
UNIDADES = {"UNCA", "ARQ", "AGR", "ECO", "EXA", "SAL", "DER", "HUM", "TEC"}
VARIABLES = controles.VARIABLES

# Valores negativos que el anuario IMPRIME (decisión del tutor: se publican tal cual).
NEGATIVOS_IMPRESOS = {("2008", "p19-F10", "no_reinscriptos"), ("2009", "p20-F4", "no_reinscriptos")}

# Combinaciones (año, unidad) sin carreras porque el propio anuario no las trae.
# 2015: el Cuadro 1.7 (Humanidades) no está impreso; la p.17 está en blanco.
SIN_CARRERAS_EN_EL_ANUARIO = {(2015, "HUM")}


@pytest.fixture(scope="session")
def tidy():
    return controles.leer_tidy(TIDY)


@pytest.fixture(scope="session")
def conocidas():
    return pd.read_csv(CONOCIDAS)


# ---------------------------------------------------------------- 1. forma

def test_columnas(tidy):
    esperadas = ["anio", "nivel", "unidad_id", "carrera_id", "sexo", *VARIABLES[:2],
                 "nuevos_primera_vez", "nuevos_equivalencia", "reinscriptos",
                 "no_reinscriptos", "egresados", "cuadro", "pagina_pdf", "fila_id",
                 "nombre_original", "metodo_catalogo", "fuente"]
    assert set(esperadas) <= set(tidy.columns)


def test_fila_id_unica_por_anio(tidy):
    dup = tidy[tidy.duplicated(["anio", "fila_id"], keep=False)]
    assert dup.empty, f"fila_id repetido:\n{dup[['anio','fila_id']].head()}"


def test_una_fila_por_carrera_anio_y_sexo(tidy):
    """Si el anuario imprime dos filas del mismo programa en un año (planes distintos),
    cada una tiene su propio carrera_id; así no se mezclan ni se cuentan dos veces."""
    car = tidy[tidy.nivel == "carrera"]
    dup = car[car.duplicated(["anio", "carrera_id", "sexo"], keep=False)]
    assert dup.empty, dup[["anio", "carrera_id", "sexo", "nombre_original"]].head(10).to_string()


def test_valores_de_dominio(tidy):
    assert set(tidy.nivel) == {"universidad", "unidad_academica", "carrera"}
    assert set(tidy.sexo) == {"Total", "Masculino", "Femenino"}
    assert set(tidy.unidad_id) <= UNIDADES
    assert set(tidy.fuente) <= {"texto_pdf", "ocr"}


def test_carreras_tienen_identificador(tidy):
    car = tidy[tidy.nivel == "carrera"]
    assert car.carrera_id.notna().all()
    assert car.unidad_id.notna().all()
    assert car.metodo_catalogo.isin(["exacto", "aproximado", "inferido"]).all()


def test_no_hay_valores_negativos_salvo_los_impresos(tidy):
    errores = []
    for v in VARIABLES:
        for _, f in tidy[tidy[v] < 0].iterrows():
            if (str(f.anio), f.fila_id, v) not in NEGATIVOS_IMPRESOS:
                errores.append((f.anio, f.fila_id, v, f[v]))
    assert not errores, errores


def test_valores_son_enteros(tidy):
    for v in VARIABLES + ["nuevos_primera_vez", "nuevos_equivalencia"]:
        x = tidy[v].dropna()
        assert (x == x.round()).all(), v


def test_catalogos_consistentes(tidy):
    cc = pd.read_csv(CATALOGO_CARRERAS)
    cu = pd.read_csv(CATALOGO_UNIDADES)
    assert cc.carrera_id.is_unique and cu.unidad_id.is_unique
    assert set(cc.unidad_id) <= set(cu.unidad_id)
    usados = set(tidy.carrera_id.dropna())
    assert usados <= set(cc.carrera_id)
    assert set(cc.carrera_id) <= usados, "hay carreras en el catálogo sin ninguna fila"
    assert set(cc.carrera_principal_id) <= set(cc.carrera_id)


# ------------------------------------------------------------- 2. cobertura

def test_estan_los_25_anios(tidy):
    assert sorted(tidy.anio.unique()) == ANIOS


def test_cada_anio_tiene_total_universidad_en_los_tres_sexos(tidy):
    u = tidy[tidy.nivel == "universidad"].groupby("anio").sexo.apply(set)
    assert (u.apply(lambda s: s == {"Total", "Masculino", "Femenino"})).all(), u


def test_cada_anio_tiene_las_8_unidades_academicas(tidy):
    ua = tidy[tidy.nivel == "unidad_academica"].groupby("anio").unidad_id.apply(set)
    faltan = {a: UNIDADES - {"UNCA"} - s for a, s in ua.items() if (UNIDADES - {"UNCA"}) - s}
    assert not faltan, faltan


def test_cada_unidad_tiene_carreras_cada_anio(tidy):
    car = tidy[(tidy.nivel == "carrera") & (tidy.sexo == "Total")]
    hay = set(map(tuple, car[["anio", "unidad_id"]].drop_duplicates().values))
    faltan = {(a, u) for a in ANIOS for u in UNIDADES - {"UNCA"}} - hay
    assert faltan == SIN_CARRERAS_EN_EL_ANUARIO, faltan


def test_cantidad_de_filas_por_anio_no_cae_de_golpe(tidy):
    """Detecta páginas perdidas: una caída de más del 25% respecto del año anterior
    (2015 baja por la omisión de Humanidades, ver errores_impresos.md)."""
    n = tidy.groupby("anio").size()
    caidas = [a for a in ANIOS[1:] if n[a] < 0.75 * n[a - 1]]
    assert caidas == [2015], (caidas, n.to_dict())


# ---------------------------------------------------------- 3. consistencia

def test_nuevos_es_primera_vez_mas_equivalencia(tidy):
    x = tidy[tidy.nuevos_primera_vez.notna()]
    suma = x.nuevos_primera_vez + x.nuevos_equivalencia.fillna(0)
    assert (suma == x.nuevos_inscriptos).all()


def test_alumnos_es_nuevos_mas_reinscriptos_salvo_impresos(tidy):
    """Nuevos + Reinscriptos = Alumnos en cada fila. Las excepciones son errores impresos
    ya documentados (se cuentan para que no crezcan sin que nos demos cuenta)."""
    x = tidy.dropna(subset=["alumnos", "nuevos_inscriptos", "reinscriptos"])
    malas = x[x.alumnos != x.nuevos_inscriptos + x.reinscriptos]
    assert len(malas) <= 60, f"{len(malas)} filas no cierran; revisar:\n{malas[['anio','fila_id']].head(20)}"


def test_no_aparecen_diferencias_nuevas(tidy, conocidas):
    """Todo desajuste entre números debe estar revisado y anotado en
    data/manual/discrepancias_conocidas.csv."""
    hoy = controles.calcular_discrepancias(tidy)
    k = controles.COLUMNAS[:5] + ["esperado", "observado"]
    m = hoy.merge(conocidas[k], on=k, how="left", indicator=True)
    nuevas = m[m._merge == "left_only"]
    assert nuevas.empty, f"Hay {len(nuevas)} diferencias sin revisar:\n{nuevas.head(20).to_string()}"


def test_las_conocidas_siguen_existiendo(tidy, conocidas):
    """Si una diferencia ya no aparece (porque se corrigió el extractor), hay que
    sacarla de la lista para que no quede basura."""
    hoy = controles.calcular_discrepancias(tidy)
    k = controles.COLUMNAS[:5] + ["esperado", "observado"]
    m = conocidas[k].merge(hoy, on=k, how="left", indicator=True)
    viejas = m[m._merge == "left_only"]
    assert viejas.empty, viejas.to_string()


def test_estados_de_las_conocidas(conocidas):
    assert set(conocidas.estado) <= {"documentado", "estructural", "pendiente_confirmar"}
    assert conocidas.nota.notna().all()


def test_pendientes_no_aumentan(conocidas):
    """'pendiente_confirmar' = diferencia aún no contrastada con el PDF. Hoy no queda ninguna;
    si aparece alguna, primero hay que mirar la página del PDF y después marcarla como documentada."""
    assert (conocidas.estado == "pendiente_confirmar").sum() == 0


# ----------------------------------------------------------------- 4. archivos

def test_parquet_igual_al_csv(tidy):
    pq = TIDY.with_suffix(".parquet")
    pytest.importorskip("pyarrow")
    if not pq.exists():
        pytest.skip("no existe el parquet")
    p = pd.read_parquet(pq)
    assert len(p) == len(tidy)
    assert list(p.columns) == list(tidy.columns)

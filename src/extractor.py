import logging
import re
from pathlib import Path

import pandas as pd
import pdfplumber

# Silenciar avisos molestos de pdfminer (la librería que usa pdfplumber por debajo)
logging.getLogger("pdfminer").setLevel(logging.ERROR)

CARPETA_PDF = Path("data/raw")

# Columnas que puede tener un cuadro, según el año
COLUMNAS_6 = ["alumnos", "nuevos_inscriptos", "nuevos_primera_vez",
              "nuevos_equivalencia", "reinscriptos", "egresados"]
COLUMNAS_4 = ["alumnos", "nuevos_inscriptos", "reinscriptos", "egresados"]
# esquema único para todos los años: las columnas que un año no tiene quedan vacías (NA)
COLUMNAS = ["alumnos", "nuevos_inscriptos", "nuevos_primera_vez", "nuevos_equivalencia",
            "reinscriptos", "no_reinscriptos", "egresados"]

# Título: "Cuadro 1.4. <ámbito> - Nuevos Inscriptos..." o "Cuadro 1 <ámbito> - Alumnos..."
PATRON_TITULO = re.compile(
    r"Cuadro\s+(?P<cuadro>\d+(?:\.\d+)?)\.?\s+(?P<ambito>.+?)\s*-\s*(?:Alumnos|Nuevos)"
)

# Filas que marcan un bloque (no llevan nombre de carrera)
PATRON_BLOQUE = re.compile(r"^(TOTAL|Sexo Masculino|Sexo Femenino)\s+((?:\d+\s*)+)$")


def _patron_fila(n):
    """Una fila de datos = un nombre + exactamente n números al final."""
    return re.compile(r"^(?P<nombre>.+?)\s+" + r"\s+".join([r"(\d+)"] * n) + r"$")


SIN_NOMBRE = "(SIN NOMBRE EN EL PDF)"


def _texto_pagina(pagina):
    """Texto de una página de pdfplumber.

    Si el título 'Cuadro ...' no aparece en las primeras líneas (hay páginas, como la
    p.11 de 2014, con el texto levemente inclinado y los caracteres desordenados),
    se vuelve a leer con use_text_flow=True y el título se pasa al principio.
    """
    texto = pagina.extract_text() or ""
    if PATRON_TITULO.search(" ".join(texto.split("\n")[:3])):
        return texto
    alterno = pagina.extract_text(use_text_flow=True) or ""
    lineas = alterno.split("\n")
    for i, linea in enumerate(lineas):
        if PATRON_TITULO.search(linea):
            return "\n".join([linea] + lineas[:i] + lineas[i + 1:])
    return texto


def _detectar_n_columnas(lineas):
    """Cuenta cuántos números tiene la fila TOTAL de la página (4 o 6)."""
    for linea in lineas:
        m = PATRON_BLOQUE.match(linea.strip())
        if m:
            return len(m.group(2).split())
    return None


def extraer_cuadro(anio, pagina, sexo_inicial=None):
    """Lee UNA página del anuario `anio` y devuelve sus filas en un DataFrame."""
    ruta = CARPETA_PDF / f"{anio}.pdf"
    with pdfplumber.open(ruta) as pdf:
        texto = _texto_pagina(pdf.pages[pagina - 1])

    lineas = texto.split("\n")
    m_titulo = PATRON_TITULO.search(" ".join(lineas[:3]))
    if not m_titulo:
        raise ValueError(f"{anio} p.{pagina}: no encontré el título 'Cuadro ...'")
    cuadro = m_titulo.group("cuadro")
    ambito = re.sub(r"\s+", " ", m_titulo.group("ambito")).strip()

    n = _detectar_n_columnas(lineas)
    if n not in (4, 6):
        raise ValueError(f"{anio} p.{pagina}: no pude saber cuántas columnas numéricas "
                         f"tiene la tabla (encontré: {n}).")
    columnas = COLUMNAS_6 if n == 6 else COLUMNAS_4
    patron = _patron_fila(n)
    patron_solo_numeros = re.compile(r"^(\d+)(?:\s+(\d+)){%d}$" % (n - 1))

    filas = []
    sexo = sexo_inicial
    for linea in lineas:
        if linea.strip() in ("Sexo Masculino", "Sexo Femenino"):
            # encabezado de bloque sin números impresos (ej. Arqueología 2014)
            sexo = "Masculino" if linea.strip().endswith("Masculino") else "Femenino"
            continue
        m = patron.match(linea.strip())
        if m:
            nombre = m.group("nombre").strip()
            valores = [int(v) for v in m.groups()[1:]]
        elif patron_solo_numeros.match(linea.strip()):
            # Fila con los n números pero sin nombre de carrera en el PDF
            nombre = SIN_NOMBRE
            valores = [int(v) for v in linea.split()]
        else:
            continue

        # Las filas TOTAL / Sexo Masculino / Sexo Femenino marcan el bloque
        es_total = True
        if nombre.upper() == "TOTAL":
            sexo = "Total"
        elif nombre.startswith("Sexo Masculino"):
            sexo = "Masculino"
        elif nombre.startswith("Sexo Femenino"):
            sexo = "Femenino"
        else:
            es_total = False

        if sexo is None:
            raise ValueError(
                f"{anio} p.{pagina}: hay filas antes de saber el sexo. "
                f"Pasá sexo_inicial='Masculino' (o el que corresponda)."
            )
        fila = {c: pd.NA for c in COLUMNAS}
        fila.update(dict(zip(columnas, valores)))
        filas.append({
            "anio": anio, "pagina": pagina, "cuadro": cuadro, "ambito": ambito,
            "sexo": sexo, "nombre": "TOTAL" if es_total else nombre,
            "es_total": es_total, **fila,
        })
    df = pd.DataFrame(filas)
    if not df.empty:
        df[COLUMNAS] = df[COLUMNAS].astype("Int64")
    return df


def extraer_paginas(anio, paginas):
    """Junta varias páginas (ej: [15, 16, 17]) en un solo DataFrame."""
    return pd.concat([extraer_cuadro(anio, p) for p in paginas], ignore_index=True)


def validar(df):
    """Devuelve una lista de problemas encontrados (vacía = todo bien)."""
    problemas = []
    claves = ["cuadro", "ambito", "sexo"]
    activas = [c for c in COLUMNAS if df[c].notna().any()]   # las que existen ese año

    # 1) las filas de detalle deben sumar la fila TOTAL de su bloque
    detalle = df[~df.es_total].groupby(claves)[activas].sum()
    total = df[df.es_total].groupby(claves)[activas].sum(min_count=1)   # encabezado en blanco -> sin dato
    dif = (detalle - total).abs().sum(axis=1)
    for clave, d in dif[dif != 0].items():
        problemas.append(f"Suma != total en {clave}: diferencia {d}")

    # 2) Masculino + Femenino = Total
    t = df[df.es_total].groupby(claves)[activas].sum(min_count=1)
    for (cu, am), _ in t.groupby(level=[0, 1]):
        try:
            d = (t.loc[(cu, am, "Masculino")] + t.loc[(cu, am, "Femenino")]
                 - t.loc[(cu, am, "Total")]).abs().sum()
            if d != 0:
                problemas.append(f"M + F != Total en {cu} {am}: {d}")
        except KeyError:
            problemas.append(f"Falta algún bloque de sexo en {cu} {am}")

    # 3) coherencias internas de cada fila
    if "nuevos_primera_vez" in activas:
        mal1 = df[df.nuevos_inscriptos != df.nuevos_primera_vez + df.nuevos_equivalencia]
    else:
        mal1 = df.iloc[0:0]
    mal2 = df[df.alumnos != df.nuevos_inscriptos + df.reinscriptos]
    for _, f in pd.concat([mal1, mal2]).drop_duplicates().iterrows():
        problemas.append(f"Fila incoherente: {f.cuadro} {f.sexo} {f.nombre}")

    # 4a) filas cuyo nombre falta en el PDF
    for _, f in df[df.nombre == SIN_NOMBRE].iterrows():
        problemas.append(f"Fila sin nombre en el PDF: {f.cuadro} {f.sexo} (p.{f.pagina}) "
                         f"valores {f.alumnos}/{f.nuevos_inscriptos}/{f.reinscriptos}/{f.egresados}")

    # 4) nombres repetidos dentro de un mismo bloque
    det = df[~df.es_total]
    rep = det[det.duplicated(["cuadro", "ambito", "sexo", "nombre"], keep=False)]
    for _, f in rep.iterrows():
        problemas.append(f"Nombre repetido: {f.cuadro} {f.sexo} '{f.nombre}' (p.{f.pagina})")

    return list(dict.fromkeys(problemas))   # sin avisos repetidos


def buscar_paginas(anio, hasta_pagina=80):
    """Busca en qué páginas están el Cuadro 1 y los Cuadros 1.1, 1.2, ...
    Devuelve una lista de (numero_de_pagina, numero_de_cuadro)."""
    ruta = CARPETA_PDF / f"{anio}.pdf"
    encontradas = []
    with pdfplumber.open(ruta) as pdf:
        for n, pagina in enumerate(pdf.pages[:hasta_pagina], start=1):
            try:
                # Solo miro la mitad de arriba de la página, donde está el título.
                # Uso los límites reales de la página (algunas no empiezan en 0).
                x0, arriba, x1, abajo = pagina.bbox
                zona = pagina.crop((x0, arriba, x1, arriba + (abajo - arriba) * 0.5))
                texto = zona.extract_text() or ""
            except ValueError:
                # Si el recorte falla, leo la página entera
                texto = pagina.extract_text() or ""
            m = PATRON_TITULO.search(" ".join(texto.split("\n")[:3]))
            if not m:
                # texto desordenado: leo la página entera con use_text_flow
                alterno = pagina.extract_text(use_text_flow=True) or ""
                m = next((mm for mm in (PATRON_TITULO.match(l) for l in alterno.split("\n"))
                          if mm), None)
            if m and re.fullmatch(r"1(\.\d+)?", m.group("cuadro")):
                encontradas.append((n, m.group("cuadro")))
    return encontradas

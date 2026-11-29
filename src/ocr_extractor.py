"""Lectura con OCR de los anuarios escaneados (2001-2013).

Regla acordada con el tutor: se usan los valores IMPRESOS de cada anuario tal
como fueron publicados. Lo escrito a mano se ignora y los errores impresos
no se corrigen: solo se avisan.

Cómo lee: Tesseract devuelve cada palabra con su posición en la página. Los
números de cada columna están alineados a la derecha, así que se agrupan por
columna y por fila según su posición, en vez de leer "línea por línea".
"""
from difflib import SequenceMatcher
import csv
import io
import json
import re
import shutil
from collections import Counter
import subprocess
import tempfile
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
import pdfplumber

from extractor import CARPETA_PDF, COLUMNAS, PATRON_TITULO

CARPETA_OCR = Path("data/interim/ocr")      # caché: texto leído de cada página
IDIOMA = None                               # None = automático: español si está instalado, si no inglés
DPI = 300

COLUMNAS_5 = ["alumnos", "nuevos_inscriptos", "reinscriptos", "no_reinscriptos", "egresados"]
COLUMNAS_4 = ["alumnos", "nuevos_inscriptos", "reinscriptos", "egresados"]


def columnas_del_anio(anio):
    """Por defecto: 2001-2008 traen la columna 'No Reinscriptos'; 2009 en adelante no."""
    return COLUMNAS_5 if anio <= 2008 else COLUMNAS_4


def columnas_de_la_pagina(anio, pagina):
    """Columnas de números de una página. Se mira el texto que ya trae el PDF: si el
    rótulo "No Reinscriptos" aparece, son 5; si aparece "Reinscriptos" solo, son 4.
    (2009, por ejemplo, tiene 4 columnas en el Cuadro 1 y 5 en los cuadros por carrera.)"""
    with pdfplumber.open(CARPETA_PDF / f"{anio}.pdf") as pdf:
        t = pdf.pages[pagina - 1].extract_text() or ""
    cabeza = t[:900]
    if re.search(r"(?i)\bno\s*\n?\s*re[il1]nscr", cabeza):
        return COLUMNAS_5
    if anio <= 2008:                 # 2001-2008: el PDF casi no trae texto útil; lo que se ve en la página manda
        return COLUMNAS_5
    if re.search(r"(?i)re[il1]nscr", cabeza):
        return COLUMNAS_4
    return columnas_del_anio(anio)


# ---------------------------------------------------------------- páginas
def paginas_con_tablas(anio, hasta_pagina=45):
    """Páginas del Capítulo 1 que tienen tablas. Usa el texto que ya trae el PDF
    (malo para leer números, pero alcanza para ubicar las páginas)."""
    paginas = []
    with pdfplumber.open(CARPETA_PDF / f"{anio}.pdf") as pdf:
        for n, p in enumerate(pdf.pages[:hasta_pagina], start=1):
            t = p.extract_text() or ""
            if re.search(r"(?i)gr[aá]fico", t[:300]):
                continue
            if re.search(r"(?i)ofertas\s+de\s+posgrado", t):
                break                                    # empieza el Cuadro 2 (posgrado)
            if re.search(r"(?i)reinscr|nuevos\s+insc", t) and re.search(r"(?i)cua\w{2,3}\s*1", t):
                paginas.append(n)
        if paginas:                                      # el Cuadro 1 puede traer el título tan roto que no se reconoce
            for n in range(min(paginas) - 1, 4, -1):
                t = pdf.pages[n - 1].extract_text() or ""
                if (n not in paginas and not re.search(r"(?i)gr[aá]fico", t[:300])
                        and re.search(r"(?i)^\W*c\w{2,7}\s*1\s+\w*u\w*", t[:40])
                        and re.search(r"(?i)\w{0,3}umn", t[:250]) and re.search(r"(?i)unid\w*\s+ac", t[:300])):
                    paginas.append(n)
        if paginas:                                      # rellenar huecos con títulos rotos
            for n in range(min(paginas), max(paginas) + 1):
                if n in paginas:
                    continue
                t = pdf.pages[n - 1].extract_text() or ""
                if len(t) > 300 and not re.search(r"(?i)gr[aá]fico", t[:300]):
                    paginas.append(n)
    return sorted(paginas)


# -------------------------------------------------------------------- OCR
def enderezar(gris):
    """Si la página se escaneó un poco torcida, la gira para dejar las líneas de la tabla
    horizontales (si no, los números de una fila quedan más arriba o abajo que su nombre).
    Devuelve (imagen_enderezada, ángulo_en_grados)."""
    _, tinta = cv2.threshold(gris, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    alto, ancho = tinta.shape
    largas = cv2.morphologyEx(tinta, cv2.MORPH_OPEN,
                              cv2.getStructuringElement(cv2.MORPH_RECT, (int(0.05 * ancho), 1)))
    segmentos = cv2.HoughLinesP(largas, 1, np.pi / 1800, threshold=200,
                                minLineLength=int(0.15 * ancho), maxLineGap=25)
    if segmentos is None:
        return gris, 0.0
    angulos = []
    for x1, y1, x2, y2 in segmentos.reshape(-1, 4):
        a = np.degrees(np.arctan2(y2 - y1, x2 - x1))
        if abs(a) <= 6:
            angulos.append(a)
    if len(angulos) < 3:
        return gris, 0.0
    angulo = float(np.median(angulos))
    if abs(angulo) < 0.15:
        return gris, angulo
    M = cv2.getRotationMatrix2D((ancho / 2, alto / 2), angulo, 1.0)
    girada = cv2.warpAffine(gris, M, (ancho, alto), flags=cv2.INTER_CUBIC,
                            borderMode=cv2.BORDER_CONSTANT, borderValue=255)
    return girada, angulo


def _refinar_giro(gris):
    """Segunda pasada de enderezado para escaneos sin líneas largas (2001-2008): prueba
    pequeños giros y se queda con el que deja las filas de texto más 'apretadas' (las filas
    bien horizontales dan picos y valles marcados al sumar la tinta fila por fila)."""
    _, t = cv2.threshold(gris, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    t = cv2.resize(t, None, fx=0.25, fy=0.25, interpolation=cv2.INTER_AREA)
    h, w = t.shape
    mejor, ang = -1.0, 0.0
    for a in np.arange(-2.0, 2.01, 0.05):
        M = cv2.getRotationMatrix2D((w / 2, h / 2), a, 1)
        v = float(cv2.warpAffine(t, M, (w, h)).sum(axis=1).astype(float).var())
        if v > mejor:
            mejor, ang = v, float(a)
    if abs(ang) < 0.1:
        return gris
    alto, ancho = gris.shape
    M = cv2.getRotationMatrix2D((ancho / 2, alto / 2), ang, 1.0)
    return cv2.warpAffine(gris, M, (ancho, alto), flags=cv2.INTER_CUBIC,
                          borderMode=cv2.BORDER_CONSTANT, borderValue=255)


def preparar_imagen(imagen_pil, minimo_area=12, unir_huecos=False):
    """Borra las líneas de la tabla y las motas del escaneo para que Tesseract
    lea solo el texto (con las líneas, confunde bordes con letras y números)."""
    gris = cv2.cvtColor(np.array(imagen_pil.convert("RGB")), cv2.COLOR_RGB2GRAY)
    gris, _ = enderezar(gris)
    if unir_huecos:
        gris = _refinar_giro(gris)
    _, tinta = cv2.threshold(gris, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    alto, ancho = tinta.shape
    horiz = cv2.getStructuringElement(cv2.MORPH_RECT, (max(int(0.04 * ancho), 40), 1))
    vert = cv2.getStructuringElement(cv2.MORPH_RECT, (1, max(int(0.025 * alto), 40)))
    lineas = cv2.morphologyEx(tinta, cv2.MORPH_OPEN, horiz) | cv2.morphologyEx(tinta, cv2.MORPH_OPEN, vert)
    if unir_huecos:
        # Escaneos más viejos (2001-2008): las líneas verticales salen cortadas y dejan pedacitos
        # pegados a los números (Tesseract los lee como un "1" o una "|"). Se buscan las posiciones
        # donde hay una línea vertical (mucha tinta en esa columna de la página) y se borra esa franja.
        filas_lin = np.where(cv2.morphologyEx(tinta, cv2.MORPH_OPEN, horiz).sum(axis=1) > 0)[0]
        if len(filas_lin) > 1:
            y0, y1 = int(filas_lin.min()), int(filas_lin.max())      # de arriba a abajo de la tabla
            col = np.convolve((tinta[y0:y1] > 0).sum(axis=0).astype(float), np.ones(5) / 5, "same")
            largo = max(y1 - y0, 1)
            for x in range(3, ancho - 3):
                if col[x] >= 0.45 * largo and col[x] == col[max(0, x - 15):x + 16].max():
                    lineas[:, max(0, x - 4):x + 5] = 255
    lineas = cv2.dilate(lineas, np.ones((3, 3), np.uint8))
    limpio = cv2.bitwise_and(tinta, cv2.bitwise_not(lineas))
    n, etiquetas, stats, _ = cv2.connectedComponentsWithStats(limpio, 8)
    for i in range(1, n):
        if stats[i, cv2.CC_STAT_AREA] < minimo_area:
            limpio[etiquetas == i] = 0
        elif unir_huecos:
            w, h = stats[i, cv2.CC_STAT_WIDTH], stats[i, cv2.CC_STAT_HEIGHT]
            x0 = stats[i, cv2.CC_STAT_LEFT]
            # fuera los pedacitos finos de línea; los verticales solo a la derecha (zona de los números),
            # porque a la izquierda hay letras (la "i", la "l") que también son rayitas finas
            if (h <= 10 and w >= 20) or (w <= 5 and h >= 14 and x0 > 0.42 * ancho):
                limpio[etiquetas == i] = 0       # pedacito de línea (horizontal o vertical) suelto
    return cv2.bitwise_not(limpio)


def _ruta_tesseract():
    """Busca el programa Tesseract: primero en el PATH, después en las carpetas
    donde lo instala Windows por defecto."""
    if shutil.which("tesseract"):
        return "tesseract"
    for ruta in (r"C:\Program Files\Tesseract-OCR\tesseract.exe",
                 r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"):
        if Path(ruta).exists():
            return ruta
    raise RuntimeError(
        "No encontré Tesseract. Instalalo (UB Mannheim, con el idioma Spanish tildado) "
        "y volvé a correr el script.")


def idioma_disponible():
    """'spa' si Tesseract tiene el paquete de español instalado; si no, 'eng'."""
    r = subprocess.run([_ruta_tesseract(), "--list-langs"], capture_output=True)
    langs = r.stdout.decode("utf-8", "replace").split()
    return "spa" if "spa" in langs else "eng"


def _tesseract(imagen, idioma, psm=6, extra=()):
    with tempfile.TemporaryDirectory() as d:
        png = Path(d) / "p.png"
        cv2.imwrite(str(png), imagen)
        r = subprocess.run([_ruta_tesseract(), str(png), "stdout", "--psm", str(psm), "-l", idioma, *extra],
                           capture_output=True)
    error = r.stderr.decode("utf-8", "replace")
    if r.returncode != 0 or "Failed loading language" in error or "Could not initialize" in error:
        raise RuntimeError(f"Tesseract no pudo leer con el idioma '{idioma}': {error.strip()[:200]}")
    return r.stdout.decode("utf-8", "replace")


def _imagen_limpia(anio, pagina, minimo_area=12):
    with pdfplumber.open(CARPETA_PDF / f"{anio}.pdf") as pdf:
        return preparar_imagen(pdf.pages[pagina - 1].to_image(resolution=DPI).original, minimo_area,
                               unir_huecos=anio <= 2008)


def palabras_pagina(anio, pagina, idioma=None):
    """Palabras leídas en la página, cada una con su posición (caché en disco)."""
    idioma = idioma or IDIOMA or idioma_disponible()
    CARPETA_OCR.mkdir(parents=True, exist_ok=True)
    cache = CARPETA_OCR / f"{anio}_p{pagina}_{idioma}.tsv"
    if cache.exists():
        tsv = cache.read_text(encoding="utf-8")
    else:
        tsv = _tesseract(_imagen_limpia(anio, pagina), idioma, 6, ("tsv",))
        cache.write_text(tsv, encoding="utf-8")
    filas = list(csv.DictReader(io.StringIO(tsv), delimiter="\t", quoting=csv.QUOTE_NONE))
    palabras = []
    for f in filas:
        if f.get("level") != "5" or not (f.get("text") or "").strip():
            continue
        x, y, w, h = int(f["left"]), int(f["top"]), int(f["width"]), int(f["height"])
        texto = f["text"].strip()
        if re.fullmatch(r"[\(\[]?[0OoQ°©]{1,2}[\)\]\.,;:]*", texto):
            texto = "0"                    # un cero suelto el OCR suele verlo como letra O
        palabras.append({"texto": texto, "x0": x, "x1": x + w,
                         "yc": y + h / 2, "alto": h})
    return palabras


# ---------------------------------------------------------------- parseo
PAT_NUM = re.compile(r"^[\(\[]?(\d{1,5})[\)\]\.,;:]*$")
PAT_MASC = re.compile(r"(?i)sexo\s*masc|varones|^\W*masc")
PAT_FEM = re.compile(r"(?i)sexo\s*fem|mujeres|^\W*fem")
PAT_TOTAL = re.compile(r"(?i)^\W*\w?\W?total\b")      # tolera una letra de ruido delante (ej: "ÍTOTAL")
ORDEN_BLOQUES = ["Total", "Masculino", "Femenino"]


def _contar_columnas(x_derecha):
    """Cuenta cuántas columnas de números hay mirando cuántos picos fuertes forman los
    bordes derechos de los números (cada columna alineada a la derecha es un pico)."""
    xs = np.array(x_derecha, dtype=float)
    if len(xs) < 6:
        return None
    bins = np.arange(0, xs.max() + 20, 10)
    cuenta, _ = np.histogram(xs, bins=bins)
    suave = np.convolve(cuenta, np.ones(5), mode="same").astype(float)
    umbral = 0.3 * suave.max()
    picos = 0
    while True:
        i = int(np.argmax(suave))
        if suave[i] < umbral or picos >= 8:
            break
        picos += 1
        suave[max(0, i - 15): i + 16] = 0
    return picos


def _agrupar_columnas(x_derecha, n):
    """Busca las n columnas de números. Como están alineados a la derecha, el borde
    derecho de los números de una columna cae siempre en el mismo lugar: cada columna
    es un pico en el histograma de posiciones (lo suelto, como la escritura a mano,
    no forma pico)."""
    xs = np.array(x_derecha, dtype=float)
    if len(xs) < n:
        return None
    bins = np.arange(0, xs.max() + 20, 10)
    cuenta, bordes = np.histogram(xs, bins=bins)
    suave = np.convolve(cuenta, np.ones(5), mode="same")      # sumar vecinos (±20 px)
    centros = []
    suave = suave.astype(float)
    for _ in range(n):
        i = int(np.argmax(suave))
        if suave[i] <= 0:
            return None
        c = bordes[i] + 5
        centros.append(float(np.median(xs[np.abs(xs - c) <= 25])))
        suave[max(0, i - 15): i + 16] = 0                      # no repetir cerca (±150 px)
    return sorted(centros)


def _agrupar_filas(palabras, unir_partidas=False):
    filas, actual = [], []
    for p in sorted(palabras, key=lambda p: p["yc"]):
        if actual and p["yc"] - np.mean([q["yc"] for q in actual]) > 0.7 * np.median([q["alto"] for q in actual]):
            filas.append(actual)
            actual = []
        actual.append(p)
    if actual:
        filas.append(actual)
    return _unir_filas_partidas(filas) if unir_partidas else filas


def _unir_filas_partidas(filas):
    """En escaneos torcidos, el nombre de una carrera y sus números pueden quedar en 'filas' distintas
    (una con solo el nombre, otra con solo números). Si están pegadas, es una sola fila: se unen."""
    def numeros(f):
        return sum(1 for p in f if PAT_NUM.match(p["texto"]))

    def letras(f):
        return sum(len(re.findall(r"[A-Za-zÁÉÍÓÚáéíóúñÑ]", p["texto"])) for p in f if not PAT_NUM.match(p["texto"]))

    salida, i = [], 0
    while i < len(filas):
        if i + 1 < len(filas):
            a, b = filas[i], filas[i + 1]
            ya, yb = np.mean([p["yc"] for p in a]), np.mean([p["yc"] for p in b])
            alto = np.median([p["alto"] for p in a + b])
            solo_nombre_a = numeros(a) <= 1 and letras(a) >= 4
            solo_nombre_b = numeros(b) <= 1 and letras(b) >= 4
            if abs(yb - ya) <= 1.4 * alto and ((solo_nombre_a and numeros(b) >= 2 and letras(b) < 4)
                                               or (solo_nombre_b and numeros(a) >= 2 and letras(a) < 4)):
                salida.append(a + b)
                i += 2
                continue
        salida.append(filas[i])
        i += 1
    return salida


def _leer_celda(imagen, x_derecha, ancho_col, yc, alto):
    """Vuelve a leer UNA celda: recorta alrededor de la tinta, la agranda y lee solo
    dígitos. Devuelve un entero, o None si la celda está vacía o no se entiende."""
    x0 = max(int(x_derecha - 0.85 * ancho_col), 0)
    x1 = int(x_derecha + 25)
    y0 = max(int(yc - alto * 0.9), 0)
    y1 = int(yc + alto * 0.9)
    recorte = imagen[y0:y1, x0:x1]
    if recorte.size == 0:
        return None
    ys, xs = np.nonzero(recorte < 128)                 # tinta = píxeles oscuros
    if len(xs) < 15:
        return None                                    # celda vacía
    recorte = recorte[max(ys.min() - 6, 0): ys.max() + 7, max(xs.min() - 6, 0): xs.max() + 7]
    recorte = cv2.resize(recorte, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    recorte = cv2.copyMakeBorder(recorte, 25, 25, 25, 25, cv2.BORDER_CONSTANT, value=255)
    # Cuántos trazos separados hay: un solo dígito (ej.: un 0) se lee mejor como "un carácter"
    # (psm 10); varios dígitos, como una palabra (psm 7).
    n_trazos, _, est, _ = cv2.connectedComponentsWithStats((recorte < 128).astype(np.uint8), 8)
    trazos = sum(1 for k in range(1, n_trazos) if est[k, cv2.CC_STAT_AREA] >= 25)
    psm = 10 if trazos <= 1 else 7
    texto = _tesseract(recorte, "eng", psm, ("-c", "tessedit_char_whitelist=0123456789"))
    numeros = re.findall(r"\d{1,5}", texto)
    return int(numeros[-1]) if numeros else None


def _leer_fila_numeros(imagen, centros, ancho_col, yc, alto, n):
    """Relee los números de UNA fila recortándola como una tira (solo dígitos).
    Es mucho más preciso que leer la página entera: confunde menos el 8 con el 3,
    ni inventa dígitos. Devuelve una lista de n enteros, o None si no coincide."""
    y0, y1 = max(int(yc - alto), 0), int(yc + alto)
    x0, x1 = max(int(centros[0] - 0.8 * ancho_col), 0), int(centros[-1] + 40)
    tira = imagen[y0:y1, x0:x1]
    if tira.size == 0:
        return None
    tira = cv2.copyMakeBorder(tira, 20, 20, 20, 20, cv2.BORDER_CONSTANT, value=255)
    texto = _tesseract(tira, "eng", 7, ("-c", "tessedit_char_whitelist=0123456789 "))
    numeros = re.findall(r"\d{1,5}", texto)
    return [int(x) for x in numeros] if len(numeros) == n else None


VARIANTES_TIRA = [dict(s=0.8, blur=True), dict(s=0.7, blur=True), dict(s=1.0, grueso=True),
                  dict(s=1.0), dict(s=0.9, blur=True), dict(s=0.8, grueso=True, blur=True)]


def _leer_fila_numeros_multi(imagen, centros, ancho_col, yc, alto, n):
    """Como _leer_fila_numeros, pero lee la fila varias veces con la imagen un poco cambiada
    (más chica, suavizada, con la tinta engrosada) y se queda con el valor más votado de cada
    columna. En escaneos viejos (2001-2008) el mismo dígito se lee mal de una manera con una
    imagen y de otra con otra, y la votación compensa.
    Devuelve (valores_por_columna o None, lista_de_valores_alternativos_por_columna)."""
    y0, y1 = max(int(yc - alto), 0), int(yc + alto)
    x0, x1 = max(int(centros[0] - 0.8 * ancho_col), 0), int(centros[-1] + 40)
    base = imagen[y0:y1, x0:x1]
    if base.size == 0:
        return None, None
    base = cv2.copyMakeBorder(base, 20, 20, 20, 20, cv2.BORDER_CONSTANT, value=255)
    lecturas = []
    for v in VARIANTES_TIRA:
        t = base
        if v["s"] != 1.0:
            t = cv2.resize(t, None, fx=v["s"], fy=v["s"], interpolation=cv2.INTER_AREA)
        if v.get("blur"):
            t = cv2.GaussianBlur(t, (3, 3), 0)
        if v.get("grueso"):
            t = cv2.erode(t, np.ones((2, 2), np.uint8))
        texto = _tesseract(t, "eng", 7, ("-c", "tessedit_char_whitelist=0123456789 "))
        numeros = [int(x) for x in re.findall(r"\d{1,5}", texto)]
        if len(numeros) == n:
            lecturas.append(numeros)
    if not lecturas:
        return None, None
    votos = [Counter(l[j] for l in lecturas) for j in range(n)]
    return [c.most_common(1)[0][0] for c in votos], [sorted(c) for c in votos]


VERSION_LECTURA = "v12"      # subir el número si cambia la forma de leer: así se descarta el caché viejo
VERSION_LECTURA_2009_EN_ADELANTE = "v8"   # esos años no cambiaron: se conserva lo ya leído


def _version(anio):
    return VERSION_LECTURA if anio <= 2008 else VERSION_LECTURA_2009_EN_ADELANTE


def leer_pagina(anio, pagina, idioma=None, modo_celdas=True):
    """Lee una página con OCR. Lo leído se guarda en disco (caché) para no repetir el trabajo."""
    idioma = idioma or IDIOMA or idioma_disponible()
    CARPETA_OCR.mkdir(parents=True, exist_ok=True)
    cache = CARPETA_OCR / f"{anio}_p{pagina}_{idioma}_lectura_{_version(anio)}.json"
    if cache.exists():
        d = json.loads(cache.read_text(encoding="utf-8"))
        return d["cuadro"], d["ambito"], d["filas"], d["avisos"], d["columnas"]
    cuadro, ambito, filas, avisos, columnas = _leer_pagina_sin_cache(anio, pagina, idioma, modo_celdas)
    cache.write_text(json.dumps({"cuadro": cuadro, "ambito": ambito, "filas": filas,
                                 "avisos": avisos, "columnas": columnas}, ensure_ascii=False),
                     encoding="utf-8")
    return cuadro, ambito, filas, avisos, columnas


PAT_TITULO_FLEX = re.compile(
    r"C\w{0,2}adro\s*([\dfFlI|]+(?:[\.,]\s?[\dfFlI|]+)?)\.?\s+(.+?)\s*[-–—•■·~]\s*(?:Nue\w+|\w{3,9})")


def _parsear_titulo(texto):
    """Número de cuadro y ámbito de un título, aunque el OCR haya cambiado letras o el guion."""
    m = PAT_TITULO_FLEX.search(re.sub(r"\s+", " ", texto))
    if m:
        numero = m.group(1).replace(" ", "").replace(",", ".").translate(str.maketrans("fFlI|", "11111"))   # "f.1" es un "1.1" mal leído
        if re.fullmatch(r"1\d", numero):         # "14" es un "1.4" sin el punto
            numero = "1." + numero[1]
        if not numero.startswith("1"):          # todos los cuadros del Capítulo 1 empiezan con 1: "7.4" es un "1.4" mal leído
            numero = "1" + numero[1:]
        return numero, re.sub(r"\s+", " ", m.group(2)).strip(" ■•·~-–—")
    return None, None


def _titulo_pdf(anio, pagina):
    """Número de cuadro y ámbito, leídos del texto que ya trae el PDF."""
    with pdfplumber.open(CARPETA_PDF / f"{anio}.pdf") as pdf:
        t = pdf.pages[pagina - 1].extract_text() or ""
    return _parsear_titulo(" ".join(t.split("\n")[:3]))


def _leer_pagina_sin_cache(anio, pagina, idioma=None, modo_celdas=True):
    """Devuelve (cuadro, ambito, filas, avisos) de una página escaneada."""
    columnas = columnas_de_la_pagina(anio, pagina)
    n = len(columnas)
    palabras = palabras_pagina(anio, pagina, idioma)
    filas_pal = _agrupar_filas(palabras, unir_partidas=anio <= 2008)

    # título del cuadro (primera fila de texto)
    titulo = " ".join(p["texto"] for p in sorted(filas_pal[0], key=lambda p: p["x0"])) if filas_pal else ""
    cuadro, ambito = _parsear_titulo(titulo)          # título leído por el OCR (respaldo)
    c_pdf, a_pdf = _titulo_pdf(anio, pagina)         # el texto del PDF manda
    if c_pdf:
        cuadro, ambito = c_pdf, a_pdf

    # filas de datos = las que tienen al menos 2 números
    def numericos(fila):
        return [p for p in fila if PAT_NUM.match(p["texto"])]
    datos = [f for f in filas_pal if len(numericos(f)) >= 2]
    todos_x = [p["x1"] for f in datos for p in numericos(f)]
    contadas = _contar_columnas(todos_x)
    if contadas in (4, 5) and contadas != n:          # lo que se ve en la página manda
        columnas = COLUMNAS_5 if contadas == 5 else COLUMNAS_4
        n = len(columnas)
    centros = _agrupar_columnas(todos_x, n)
    avisos = []
    if centros is None:
        return cuadro, ambito, [], [f"p.{pagina}: no encontré columnas de números"], columnas
    ancho_col = np.median(np.diff(centros)) if n > 1 else 150
    tol = 0.28 * ancho_col

    # También son filas de datos las que tienen nombre de carrera pero ningún número que
    # Tesseract haya reconocido (por ejemplo, una fila de ceros "0 0 0 0")
    centros_y = sorted(float(np.mean([p["yc"] for p in f])) for f in datos)
    paso_y = float(np.median(np.diff(centros_y))) if len(centros_y) > 2 else 60.0
    izq0 = min(centros) - 0.9 * ancho_col
    ids_datos = {id(f) for f in datos}
    for f in filas_pal:
        if id(f) in ids_datos:
            continue
        yc_f = float(np.mean([p["yc"] for p in f]))
        if not (centros_y[0] <= yc_f <= centros_y[-1] + 1.6 * paso_y):
            continue
        ordenada = sorted(f, key=lambda p: p["x0"])
        nombre_f = " ".join(p["texto"] for p in ordenada if p["x1"] < izq0 and not PAT_NUM.match(p["texto"]))
        texto_f = " ".join(p["texto"] for p in ordenada)
        if (len(re.findall(r"[A-Za-zÁÉÍÓÚáéíóúñÑ]", nombre_f)) >= 4
                and not re.search(r"(?i)fuente|secretar|subsecretar|\(\*|\*\)|esta carrera|cuadro", texto_f)):
            datos.append(f)
    datos.sort(key=lambda f: float(np.mean([p["yc"] for p in f])))

    filas = []
    imagen_limpia = [None]          # se calcula una sola vez por página
    for fila in datos:
        pagina_completa = [None] * n                 # lectura 1: Tesseract mirando toda la página
        nums = numericos(fila)
        for j, c in enumerate(centros):
            cand = [p for p in nums if abs(p["x1"] - c) <= tol]
            if cand:
                mejor = min(cand, key=lambda p: abs(p["x1"] - c))
                pagina_completa[j] = int(PAT_NUM.match(mejor["texto"]).group(1))
        izq = min(c for c in centros) - 0.9 * ancho_col
        nombre = " ".join(p["texto"] for p in sorted(fila, key=lambda p: p["x0"])
                          if p["x1"] < izq and not PAT_NUM.match(p["texto"]))
        nombre = re.sub(r"\s+", " ", nombre).strip(" .,;:-|\\/[]")
        letras = len(re.findall(r"[A-Za-zÁÉÍÓÚáéíóúñÑ]", nombre))
        if PAT_TOTAL.search(nombre) or (len(nombre) <= 8 and
                                        SequenceMatcher(None, nombre.upper(), "TOTAL").ratio() >= 0.7) or (
                len(nombre) <= 10 and nombre.split() and nombre.split()[0].upper().endswith("AL") and
                SequenceMatcher(None, nombre.split()[0].upper(), "TOTAL").ratio() >= 0.5):   # "TOTAE", "IHOrAL l"
            tipo, marca = "bloque", "Total"
        elif PAT_MASC.search(nombre):
            tipo, marca = "bloque", "Masculino"
        elif PAT_FEM.search(nombre):
            tipo, marca = "bloque", "Femenino"
        elif re.match(r"(?i)^\W*sex", nombre) or letras < 4:
            tipo, marca = "bloque", None             # encabezado de bloque con el nombre ilegible
        else:
            tipo, marca = "detalle", None

        if imagen_limpia[0] is None:
            imagen_limpia[0] = _imagen_limpia(anio, pagina, 45)   # motas de hasta 45 px fuera
        alto_fila = float(np.median([p["alto"] for p in fila]))
        yc_fila = float(np.mean([p["yc"] for p in fila]))
        if anio <= 2008:
            tira, extra = _leer_fila_numeros_multi(imagen_limpia[0], centros, ancho_col, yc_fila, alto_fila, n)
        else:
            tira, extra = _leer_fila_numeros(imagen_limpia[0], centros, ancho_col, yc_fila, alto_fila, n), None   # lectura 2
        por_celda = [_leer_celda(imagen_limpia[0], centros[j], ancho_col, yc_fila, alto_fila)     # lectura 3
                     for j in range(n)]
        celdas, candidatos = [], []
        for j in range(n):
            lecturas = [v for v in (pagina_completa[j], tira[j] if tira else None, por_celda[j]) if v is not None]
            if not lecturas:
                celdas.append(None)
                candidatos.append([])
                avisos.append(f"p.{pagina}: no pude leer la celda {columnas[j]} de '{nombre[:40]}'")
                continue
            valor, veces = Counter(lecturas).most_common(1)[0]
            if veces < 2:                            # ninguna coincide: prefiero la de la tira
                valor = tira[j] if tira else lecturas[0]
            celdas.append(valor)
            candidatos.append(sorted(set(lecturas) | set(extra[j] if extra else [])))
        if tipo == "bloque" and marca is None and all(v is None for v in celdas):
            continue                  # algo parecido a un encabezado pero sin ningún número: es ruido
        filas.append({"tipo": tipo, "marca": marca, "nombre": nombre, "valores": celdas,
                      "candidatos": candidatos})
    for f in filas:                  # encabezado de bloque con celdas en blanco: lo suelto es una mota
        if f["tipo"] == "bloque" and sum(v is not None for v in f["valores"]) <= 1:
            f["valores"] = [None] * n
            f["candidatos"] = [[] for _ in range(n)]
    # un "encabezado" sin nombre reconocible y sin ningún número no es un encabezado: es ruido
    filas = [f for f in filas if not (f["tipo"] == "bloque" and f["marca"] is None
                                      and all(v is None for v in f["valores"]))]
    primero = next((i for i, f in enumerate(filas) if f["tipo"] == "bloque"), None)
    if primero:                      # lo anterior es el título y los rótulos de las columnas
        perdidas = [f["nombre"][:30] for f in filas[:primero]
                    if f["tipo"] == "detalle" and sum(v is not None for v in f["valores"]) >= 2]
        if perdidas:                 # si hay filas con números acá, no es un título: avisar
            avisos.append(f"p.{pagina}: descarté {len(perdidas)} fila(s) con números antes del "
                          f"primer bloque: {perdidas}")
        filas = filas[primero:]
    return cuadro, ambito, filas, avisos, columnas


# ------------------------------------------------------------- armado
PAT_RUIDO = re.compile(r"(?i)^\W*(unidades\s+acad|carreras\b|fuente|nuevos\b|egresados\b|cuadro\b)")


def _es_ruido(f):
    """Filas que no son datos: rótulos de columnas, pies de página o filas sin ningún número."""
    if f["es_total"]:
        return False
    return bool(PAT_RUIDO.match(f["nombre"])) or all(pd.isna(f[c]) for c in COLUMNAS)


def extraer_anio_ocr(anio, paginas=None, idioma=None, modo_celdas=True):
    """Lee con OCR todas las tablas del Capítulo 1 de un anuario escaneado.
    Devuelve (tabla, avisos_de_lectura)."""
    paginas = paginas or paginas_con_tablas(anio)
    filas, avisos, lecturas = [], [], []
    cuadro_actual, ambito_actual, sexo = None, None, None

    for pagina in paginas:
        cuadro, ambito, items, av, columnas = leer_pagina(anio, pagina, idioma, modo_celdas)
        avisos += av
        if cuadro is None:                       # título ilegible: seguimos con el anterior
            cuadro, ambito = cuadro_actual, ambito_actual
        if cuadro != cuadro_actual:
            cuadro_actual, ambito_actual, sexo = cuadro, ambito, None
        for it in items:
            if it["tipo"] == "bloque":
                if it["marca"] is not None:
                    sexo = it["marca"]
                else:
                    i = ORDEN_BLOQUES.index(sexo) + 1 if sexo in ORDEN_BLOQUES else 0
                    sexo = ORDEN_BLOQUES[min(i, 2)]
            elif sexo is None:
                sexo = "Total"
            fila = {c: pd.NA for c in COLUMNAS}
            fila.update({c: v for c, v in zip(columnas, it["valores"]) if v is not None})
            filas.append({
                "anio": anio, "pagina": pagina, "cuadro": cuadro, "ambito": ambito,
                "sexo": sexo, "nombre": "TOTAL" if it["tipo"] == "bloque" else it["nombre"],
                "es_total": it["tipo"] == "bloque", **fila,
                "_cand": dict(zip(columnas, it.get("candidatos", []))),
            })
    contador = {}
    for f in filas:
        k = (f["pagina"], f["sexo"])
        contador[k] = contador.get(k, -1) + 1
        f["fila_id"] = f"p{f['pagina']}-{f['sexo'][0]}{contador[k]}"   # ej.: p13-T0 = encabezado Total
    # Se descartan filas de ruido (rótulos de columnas, pies de página, filas sin ningún número
    # legible). Los códigos ya están asignados, así que los de las demás filas no cambian.
    filas = [f for f in filas if not _es_ruido(f)]
    lecturas = [f.pop("_cand") for f in filas]
    df = pd.DataFrame(filas)
    if not df.empty:
        df[COLUMNAS] = df[COLUMNAS].astype("Int64")
        # el título se lee un poco distinto en cada página: usar el de la primera de cada cuadro
        df["ambito"] = df.groupby("cuadro", dropna=False)["ambito"].transform("first")
        # lecturas alternativas de cada celda (las usa la conciliación)
        df.attrs["candidatos"] = {(i, c): v for i, d in enumerate(lecturas) for c, v in d.items()}
    return df, avisos


# ------------------------------------------------ conciliación por sumas
def _distancia(a, b):
    """Cantidad mínima de dígitos a cambiar, agregar o quitar para pasar de a a b."""
    a, b = str(a), str(b)
    previa = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        actual = [i]
        for j, cb in enumerate(b, 1):
            actual.append(min(previa[j] + 1, actual[j - 1] + 1, previa[j - 1] + (ca != cb)))
        previa = actual
    return previa[-1]


def conciliar(df, candidatos=None, confiar_unanimes=True):
    """Corrige errores de LECTURA del OCR usando dos controles que el propio anuario
    trae: (1) en cada carrera, Total = Masculino + Femenino y (2) las filas de cada
    bloque suman el total del bloque (y Total = Masculino + Femenino también en los
    encabezados). Un error de lectura rompe dos controles a la vez y señala la celda.
    Solo se cambia una celda cuando eso arregla al menos dos controles y el valor
    nuevo se parece al leído o salió de otra lectura. Si hay dudas, no se toca nada.
    Devuelve (tabla_corregida, tabla_de_correcciones)."""
    atributos = dict(df.attrs)
    df = df.copy()
    df.attrs.update(atributos)
    candidatos = candidatos if candidatos is not None else atributos.get("candidatos", {})
    log = []
    activas = [c for c in COLUMNAS if df[c].notna().any()]

    for cuadro, g in df.groupby("cuadro", dropna=True):
        det = {s: list(g[(g.sexo == s) & (~g.es_total)].index) for s in ORDEN_BLOQUES}
        cab = {s: (g[(g.sexo == s) & (g.es_total)].index[0] if ((g.sexo == s) & (g.es_total)).any() else None)
               for s in ORDEN_BLOQUES}
        k = len(det["Total"])
        if not (k == len(det["Masculino"]) == len(det["Femenino"]) and k > 0):
            continue                                   # faltan filas en algún bloque: revisión manual
        for c in [x for x in activas if g[x].notna().any()]:
            # celdas: ("d", sexo, pos) para el detalle y ("h", sexo, None) para los encabezados
            val = {}
            for s in ORDEN_BLOQUES:
                for pos, i in enumerate(det[s]):
                    val[("d", s, pos)] = None if pd.isna(df.at[i, c]) else int(df.at[i, c])
                val[("h", s, None)] = (None if cab[s] is None or pd.isna(df.at[cab[s], c])
                                       else int(df.at[cab[s], c]))

            def violaciones(v):
                malas = 0
                for pos in range(k):
                    t, m, f = (v[("d", s, pos)] for s in ORDEN_BLOQUES)
                    if None in (t, m, f) or t != m + f:
                        malas += 1
                for s in ORDEN_BLOQUES:
                    h = v[("h", s, None)]
                    suma = [v[("d", s, pos)] for pos in range(k)]
                    if h is None or None in suma or h != sum(suma):
                        malas += 1
                ht, hm, hf = (v[("h", s, None)] for s in ORDEN_BLOQUES)
                if None in (ht, hm, hf) or ht != hm + hf:
                    malas += 1
                return malas

            def propuestas(celda, v):
                """Valores posibles para una celda: otras lecturas y lo que imponen los controles."""
                tipo, s, pos = celda
                out = set(candidatos.get((det[s][pos] if tipo == "d" else cab[s], c), []))
                if tipo == "d":
                    t, m, f = (v[("d", x, pos)] for x in ORDEN_BLOQUES)
                    if s == "Total" and m is not None and f is not None:
                        out.add(m + f)
                    if s == "Masculino" and t is not None and f is not None:
                        out.add(t - f)
                    if s == "Femenino" and t is not None and m is not None:
                        out.add(t - m)
                    resto = [v[("d", s, p)] for p in range(k) if p != pos]
                    if v[("h", s, None)] is not None and None not in resto:
                        out.add(v[("h", s, None)] - sum(resto))
                else:
                    suma = [v[("d", s, p)] for p in range(k)]
                    if None not in suma:
                        out.add(sum(suma))
                    ht, hm, hf = (v[("h", x, None)] for x in ORDEN_BLOQUES)
                    if s == "Total" and hm is not None and hf is not None:
                        out.add(hm + hf)
                    if s == "Masculino" and ht is not None and hf is not None:
                        out.add(ht - hf)
                    if s == "Femenino" and ht is not None and hm is not None:
                        out.add(ht - hm)
                return {x for x in out if x is not None and x >= 0}

            actual = violaciones(val)
            for _ in range(6 * (k + 1)):               # busca mejoras de a una celda
                if actual == 0:
                    break
                mejores, mejora_max = [], 0
                for celda in val:
                    viejo = val[celda]
                    clave = (det[celda[1]][celda[2]] if celda[0] == "d" else cab[celda[1]], c)
                    if confiar_unanimes and viejo is not None and len(candidatos.get(clave, [])) == 1:
                        continue          # las tres lecturas coinciden: es lo que dice el anuario impreso
                    for nuevo in propuestas(celda, val):
                        if nuevo == viejo:
                            continue
                        parecido = viejo is None or _distancia(viejo, nuevo) <= 2 \
                            or nuevo in candidatos.get((det[celda[1]][celda[2]] if celda[0] == "d"
                                                        else cab[celda[1]], c), [])
                        if not parecido:
                            continue
                        val[celda] = nuevo
                        mejora = actual - violaciones(val)
                        val[celda] = viejo
                        if mejora > mejora_max:
                            mejores, mejora_max = [(celda, nuevo)], mejora
                        elif mejora == mejora_max and mejora > 0:
                            mejores.append((celda, nuevo))
                if mejora_max < 2 or len(mejores) != 1:
                    break                              # sin mejora clara o ambigua: se deja para revisar
                celda, nuevo = mejores[0]
                tipo, s, pos = celda
                i = det[s][pos] if tipo == "d" else cab[s]
                log.append({"anio": df.at[i, "anio"], "pagina": df.at[i, "pagina"], "cuadro": cuadro,
                            "sexo": s, "nombre": df.at[i, "nombre"], "columna": c,
                            "leido": val[celda], "corregido": nuevo,
                            "motivo": "arregla %d controles (Total = M + F y sumas)" % mejora_max})
                df.at[i, c] = nuevo
                val[celda] = nuevo
                actual -= mejora_max
    out = pd.DataFrame(log)
    df.attrs.update(atributos)
    return df, out


def conciliar_completo(df, candidatos=None):
    """Como `conciliar`, pero para escaneos viejos (2001-2008), donde el OCR falla más. Además de
    (1) Total = Masculino + Femenino y (2) las filas de cada bloque suman su encabezado, usa
    (3) en cada fila: Alumnos = Nuevos inscriptos + Reinscriptos. Un número mal leído rompe varios
    controles a la vez y los controles dicen cuál debería ser. Solo se cambia una celda si eso
    arregla al menos dos controles, es la única mejor opción y el valor nuevo se parece al leído
    (o salió de otra lectura). No se confía en una lectura solo porque se repitió igual: puede
    estar igual de mal en todas. Cada cambio queda anotado para revisarlo contra el PDF."""
    atributos = dict(df.attrs)
    df = df.copy()
    df.attrs.update(atributos)
    candidatos = candidatos if candidatos is not None else atributos.get("candidatos", {})
    log = []
    activas = [c for c in COLUMNAS if df[c].notna().any()]
    ident = all(c in activas for c in ("alumnos", "nuevos_inscriptos", "reinscriptos"))

    for cuadro, g in df.groupby("cuadro", dropna=True):
        det = {s: list(g[(g.sexo == s) & (~g.es_total)].index) for s in ORDEN_BLOQUES}
        cab = {s: (g[(g.sexo == s) & (g.es_total)].index[0] if ((g.sexo == s) & (g.es_total)).any() else None)
               for s in ORDEN_BLOQUES}
        k = len(det["Total"])
        if not (k == len(det["Masculino"]) == len(det["Femenino"]) and k > 0):
            continue
        filas = [("d", s, pos) for s in ORDEN_BLOQUES for pos in range(k)] + [("h", s, None) for s in ORDEN_BLOQUES]
        indice = lambda f: det[f[1]][f[2]] if f[0] == "d" else cab[f[1]]
        val = {}
        for f in filas:
            i = indice(f)
            for c in activas:
                val[(c,) + f] = None if i is None or pd.isna(df.at[i, c]) else int(df.at[i, c])

        def violaciones(v):
            """Conjunto de controles que no se cumplen (cada uno con un código)."""
            malas = set()
            for c in activas:
                for pos in range(k):
                    t, m, f_ = (v[(c, "d", s, pos)] for s in ORDEN_BLOQUES)
                    if None in (t, m, f_) or t != m + f_:
                        malas.add(("tmf", c, pos))
                for s in ORDEN_BLOQUES:
                    h = v[(c, "h", s, None)]
                    suma = [v[(c, "d", s, pos)] for pos in range(k)]
                    if h is None or None in suma or h != sum(suma):
                        malas.add(("suma", c, s))
                ht, hm, hf = (v[(c, "h", s, None)] for s in ORDEN_BLOQUES)
                if None in (ht, hm, hf) or ht != hm + hf:
                    malas.add(("enc", c))
            if ident:
                for f in filas:
                    a, n, r = (v[(c,) + f] for c in ("alumnos", "nuevos_inscriptos", "reinscriptos"))
                    if None in (a, n, r) or a != n + r:
                        malas.add(("fila",) + f)
            return malas

        def propuestas(celda, v):
            c, tipo, s, pos = celda
            out = set(candidatos.get((indice((tipo, s, pos)), c), []))
            if tipo == "d":
                t, m, f_ = (v[(c, "d", x, pos)] for x in ORDEN_BLOQUES)
                if s == "Total" and m is not None and f_ is not None:
                    out.add(m + f_)
                if s == "Masculino" and t is not None and f_ is not None:
                    out.add(t - f_)
                if s == "Femenino" and t is not None and m is not None:
                    out.add(t - m)
                resto = [v[(c, "d", s, p)] for p in range(k) if p != pos]
                if v[(c, "h", s, None)] is not None and None not in resto:
                    out.add(v[(c, "h", s, None)] - sum(resto))
            else:
                suma = [v[(c, "d", s, p)] for p in range(k)]
                if None not in suma:
                    out.add(sum(suma))
                ht, hm, hf = (v[(c, "h", x, None)] for x in ORDEN_BLOQUES)
                if s == "Total" and hm is not None and hf is not None:
                    out.add(hm + hf)
                if s == "Masculino" and ht is not None and hf is not None:
                    out.add(ht - hf)
                if s == "Femenino" and ht is not None and hm is not None:
                    out.add(ht - hm)
            if ident and c in ("alumnos", "nuevos_inscriptos", "reinscriptos"):
                a, n, r = (v[(x, tipo, s, pos)] for x in ("alumnos", "nuevos_inscriptos", "reinscriptos"))
                if c == "alumnos" and None not in (n, r):
                    out.add(n + r)
                if c == "nuevos_inscriptos" and None not in (a, r):
                    out.add(a - r)
                if c == "reinscriptos" and None not in (a, n):
                    out.add(a - n)
            return {x for x in out if x is not None and x >= 0}

        actual = violaciones(val)
        for _ in range(4 * len(val)):
            if not actual:
                break
            opciones = []                                  # (cantidad_que_arregla, celda, valor_nuevo, controles_que_arregla)
            for celda in val:
                viejo = val[celda]
                clave = (indice(celda[1:]), celda[0])
                for nuevo in propuestas(celda, val):
                    if nuevo == viejo:
                        continue
                    if not (viejo is None or _distancia(viejo, nuevo) <= 2 or nuevo in candidatos.get(clave, [])):
                        continue
                    val[celda] = nuevo
                    despues = violaciones(val)
                    val[celda] = viejo
                    arregla = actual - despues
                    if len(arregla) - len(despues - actual) >= 2:
                        opciones.append((len(arregla) - len(despues - actual), celda, nuevo, frozenset(arregla)))
            # Dos opciones que arreglan los mismos controles son alternativas (¿cuál de las celdas está mal?):
            # ahí hay duda y no se toca. Las que no comparten controles con ninguna otra son claras.
            claras = [o for o in opciones
                      if not any(o2 is not o and (o2[3] & o[3]) for o2 in opciones)]
            if not claras:
                break
            mejora, celda, nuevo, _ = max(claras, key=lambda o: o[0])
            c, tipo, s, pos = celda
            i = indice((tipo, s, pos))
            log.append({"anio": df.at[i, "anio"], "pagina": df.at[i, "pagina"], "cuadro": cuadro,
                        "sexo": s, "nombre": df.at[i, "nombre"], "columna": c,
                        "leido": val[celda], "corregido": nuevo,
                        "motivo": "arregla %d controles (Total = M + F, sumas y Alumnos = Nuevos + Reinscriptos)" % mejora})
            df.at[i, c] = nuevo
            val[celda] = nuevo
            actual = violaciones(val)
    out = pd.DataFrame(log)
    df.attrs.update(atributos)
    return df, out


# ------------------------------------------------- revisión manual
def hoja_de_revision(df):
    """Lista las celdas que conviene mirar en el PDF. Solo entran:
    - las celdas que no se pudieron leer,
    - las de una fila que no suma (alumnos = nuevos + reinscriptos), y
    - las de un bloque cuyas filas no suman el total impreso.
    Dentro de esos casos se priorizan las celdas donde las lecturas no coincidieron.
    Puede ser un error de lectura o un error del propio anuario impreso."""
    cand = df.attrs.get("candidatos", {})
    activas = [c for c in COLUMNAS if df[c].notna().any()]
    marcadas = {}                                         # (índice, columna) -> motivo

    def varias(i, c):
        return len(cand.get((i, c), [])) > 1

    # columnas que existen en cada página (2009: el Cuadro 1 no trae "No Reinscriptos")
    columnas_de = {p: [c for c in activas if g[c].notna().any()] for p, g in df.groupby("pagina")}

    for i, r in df.iterrows():                            # 1) sin leer y 2) fila que no suma
        encabezado_en_blanco = r["es_total"] and all(pd.isna(r[c]) for c in activas)
        for c in columnas_de.get(r["pagina"], activas):
            if pd.isna(r[c]) and not encabezado_en_blanco:    # un encabezado en blanco ya viene así
                marcadas[(i, c)] = "celda sin leer"
        nums = [r[c] for c in ("alumnos", "nuevos_inscriptos", "reinscriptos")]
        if all(pd.notna(x) for x in nums) and nums[0] != nums[1] + nums[2]:
            elegidas = [c for c in columnas_de.get(r["pagina"], activas) if varias(i, c)] or columnas_de.get(r["pagina"], activas)
            for c in elegidas:
                marcadas.setdefault((i, c), "la fila no suma (¿error impreso?)")

    for (cuadro, sexo), g in df.groupby(["cuadro", "sexo"], dropna=True):   # 3) bloque que no suma
        cab = g[g.es_total]
        det = g[~g.es_total]
        if len(cab) != 1:
            continue
        for c in activas:
            if pd.notna(cab[c].iloc[0]) and det[c].notna().all() and int(det[c].sum()) != int(cab[c].iloc[0]):
                marcadas.setdefault((cab.index[0], c), "el bloque no suma el total")
                for i in det.index:
                    if varias(i, c):
                        marcadas.setdefault((i, c), "el bloque no suma el total")

    filas = []
    for (i, c), motivo in marcadas.items():
        r = df.loc[i]
        filas.append({"fila_id": r["fila_id"], "anio": r["anio"], "pagina_pdf": r["pagina"],
                      "cuadro": r["cuadro"], "bloque": r["sexo"], "fila": r["nombre"], "columna": c,
                      "valor_leido": None if pd.isna(r[c]) else int(r[c]),
                      "otras_lecturas": "/".join(str(x) for x in cand.get((i, c), [])),
                      "motivo": motivo, "valor_correcto": ""})
    out = pd.DataFrame(filas)
    return out.sort_values(["pagina_pdf", "fila_id"]).reset_index(drop=True) if len(out) else out


def _normal(texto):
    """Minúsculas, sin tildes ni signos: sirve para comparar nombres leídos con OCR."""
    import unicodedata
    t = unicodedata.normalize("NFD", str(texto).lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9 ]", " ", t).split()


def _parecido(a, b):
    from difflib import SequenceMatcher
    return SequenceMatcher(None, " ".join(_normal(a)), " ".join(_normal(b))).ratio()


def aplicar_manuales(df, ruta):
    """Aplica los valores que confirmaste a mano (columna valor_correcto).
    Cada fila del archivo se ubica por su código (fila_id) y, si ese código no existe o
    apunta a otra fila, por la página, el bloque y el nombre de la fila (parecido).
    Devuelve (tabla, cantidad_aplicada, filas_no_encontradas)."""
    ruta = Path(ruta)
    if not ruta.exists():
        return df, 0, []
    man = pd.read_csv(ruta, dtype=str, keep_default_na=False)
    man = man[man["valor_correcto"].str.strip() != ""]
    atributos = dict(df.attrs)
    df = df.copy()
    n, faltan = 0, []
    for _, m in man.iterrows():
        col = m["columna"]
        if col not in df.columns:
            faltan.append(f"{m.get('fila_id', '?')} {col}")
            continue
        nombre = m.get("fila", "")
        elegido = None
        por_id = df.index[df["fila_id"] == m.get("fila_id", "")]
        if len(por_id) == 1:
            i = por_id[0]
            if not nombre or df.at[i, "es_total"] or str(nombre).upper() == "TOTAL" \
                    or _parecido(df.at[i, "nombre"], nombre) >= 0.5:
                elegido = i
        if elegido is None and nombre and "pagina_pdf" in m and "bloque" in m:
            cand = df[(df["pagina"].astype(str) == str(m["pagina_pdf"])) & (df["sexo"] == m["bloque"])]
            if str(nombre).upper() == "TOTAL":
                cand = cand[cand["es_total"]]
                if len(cand) == 1:
                    elegido = cand.index[0]
            else:
                cand = cand[~cand["es_total"]]
                if len(cand):
                    notas = cand["nombre"].map(lambda x: _parecido(x, nombre))
                    mejor = notas.sort_values(ascending=False)
                    if mejor.iloc[0] >= 0.6 and (len(mejor) == 1 or mejor.iloc[0] - mejor.iloc[1] >= 0.05):
                        elegido = mejor.index[0]
        if elegido is None:
            faltan.append(f"{m.get('fila_id', '?')} {nombre} {col}")
        else:
            df.at[elegido, col] = int(float(m["valor_correcto"]))
            n += 1
    df.attrs.update(atributos)
    return df, n, faltan

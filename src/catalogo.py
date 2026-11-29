"""Catálogo único de unidades académicas y carreras (2001-2025).

Los anuarios escriben el mismo nombre de muchas formas ("Licenciado en…", "Licenciatura en…",
errores del OCR). Acá se llevan todas a un nombre canónico con un identificador estable.
Las reglas están a la vista para que se puedan revisar y corregir.
"""
import re
import unicodedata
from difflib import SequenceMatcher

# --------------------------------------------------------------- unidades académicas
UNIDADES = {
    "UNCA": "Universidad Nacional de Catamarca",
    "ARQ": "Escuela de Arqueología",
    "AGR": "Facultad de Ciencias Agrarias",
    "ECO": "Facultad de Ciencias Económicas y de Administración",
    "EXA": "Facultad de Ciencias Exactas y Naturales",
    "SAL": "Facultad de Ciencias de la Salud",
    "DER": "Facultad de Derecho",
    "HUM": "Facultad de Humanidades",
    "TEC": "Facultad de Tecnología y Ciencias Aplicadas",
}
_CLAVES_UNIDAD = [("ARQ", "arq"), ("ARQ", "arg"), ("AGR", "agr"), ("SAL", "salud"), ("SAL", "sal"),
                  ("HUM", "huma"), ("EXA", "exact"), ("EXA", "xact"), ("ECO", "econ"),
                  ("DER", "derech"), ("TEC", "tecn"), ("TEC", "aplic"), ("UNCA", "univ")]
_TEXTO_UNIDAD = {
    "UNCA": "universidad nacional de catamarca", "ARQ": "escuela de arqueologia",
    "AGR": "facultad de ciencias agrarias", "ECO": "facultad de cs economicas y de administracion",
    "EXA": "facultad de ciencias exactas y naturales", "SAL": "facultad de ciencias de la salud",
    "DER": "facultad de derecho", "HUM": "facultad de humanidades",
    "TEC": "facultad de tecnologia y cs aplicadas",
}


def sin_acentos(s):
    s = unicodedata.normalize("NFD", s)
    return "".join(c for c in s if not unicodedata.combining(c))


def unidad_id(texto):
    """Código de la unidad académica a partir del nombre leído (con errores de OCR)."""
    c = re.sub(r"[^a-z ]", "", sin_acentos(str(texto).lower()))
    for codigo, clave in _CLAVES_UNIDAD:
        if clave in c:
            return codigo
    return max(_TEXTO_UNIDAD, key=lambda k: SequenceMatcher(None, c[:60], _TEXTO_UNIDAD[k]).ratio())


# --------------------------------------------------------------- nombres de carreras
def clave(nombre):
    """Forma normalizada de un nombre: sin acentos, sin ruido de OCR y con los grados unificados."""
    s = sin_acentos(str(nombre).lower())
    s = re.sub(r"\(\*[^)]*\)|\(\*?\d*\)", " ", s)
    s = re.sub(r"/[ao]\b", "", s)                                  # Licenciado/a, Técnico/a
    s = s.replace("-", " ")
    s = re.sub(r"[^a-z ]", " ", s)
    s = re.sub(r"\bplan\b", " ", s)
    s = re.sub(r"\b(licenciado|licenciada)\b", "licenciatura", s)
    s = re.sub(r"\bprofesor\b", "profesorado", s)
    s = re.sub(r"\b(ingeniero|ingeniera)\b", "ingenieria", s)
    s = re.sub(r"\b(tecnico|tecnica)\b", "tecnicatura", s)
    s = re.sub(r"\btecnicatura (universitaria|universitario)\b", "tecnicatura", s)
    s = re.sub(r"\bcs\b", "ciencias", s)
    s = re.sub(r"\bciencia de datos\b|\bciencias de los datos\b", "ciencias de datos", s)
    s = re.sub(r"\btraductor publico nacional\b", "traductorado publico nacional", s)
    # ciclos: se separan para tratarlos como carreras distintas ("... (Ciclo)")
    ciclo = bool(re.search(r"\bciclo\b", s))
    s = re.sub(r"\bciclo\b.*$", " ", s) if ciclo else s
    s = re.sub(r"\b[^y\W]\b", " ", s)                              # letras sueltas (ruido), salvo la "y"
    s = re.sub(r"\s+", " ", s).strip()
    return s + (" |ciclo" if ciclo else "")


# Nombre canónico -> claves normalizadas que lo identifican (la primera es la preferida).
# La segunda parte, "continuidad", marca dónde el anuario cambió el nombre y hay que confirmar con
# la Subsecretaría que sigue siendo la misma carrera.
_CARRERAS = {
    "ARQ": [
        ("Licenciatura en Arqueología", ["licenciatura en arqueologia"]),
        ("Licenciatura en Patrimonio Cultural", ["licenciatura en patrimonio cultural"]),
        ("Licenciatura en Antropología Social y Cultural", ["licenciatura en antropologica social y cultural", "licenciatura en antropologia social y cultural"]),
        ("Licenciatura en Arqueología (plan anterior a 2014)", []),
    ],
    "AGR": [
        ("Técnico en Parques y Jardines", ["tecnicatura en parques y jardines"]),
        ("Ingeniería de Paisajes", ["ingenieria de paisajes"]),
        ("Ingeniería Agronómica", ["ingenieria agronomica", "ingenieria agronomo", "ingenieria a gronomo", "ingenieria agrenomo"]),
        ("Técnico en Procesamiento Agroalimentario", ["tecnicatura en procesamiento agroalimentario"]),
        ("Técnico en Emprendimientos Comunitarios Rurales", ["tecnicatura en emprendimientos comunitarios rurales"]),
        ("Técnico en Producción Animal de Zonas Áridas y Semiáridas", ["tecnicatura en produccion animal de zonas aridas y semiaridas"]),
        ("Técnico en Producción Vegetal de Zonas Áridas y Semiáridas", ["tecnicatura en produccion vegetal de zonas aridas y semiaridas"]),
    ],
    "ECO": [
        ("Contador Público Nacional", ["contador publico nacional", "contador publico"]),
        ("Licenciatura en Administración", ["licenciatura en administracion"]),
        ("Técnico en Administración de la Educación Superior", ["tecnicatura en administracion de educacion superior", "tecnicatura en administracion de la educacion superior"]),
        ("Licenciatura en Gestión Pública", ["licenciatura en gestion publica", "licenciatura e gestion publica"]),
        ("Licenciatura en Gestión de la Educación Superior", ["licenciatura en gestion de educacion superior", "licenciatura en gestion de eduacion superior"]),
        ("Técnico en Administración Pública", ["tecnicatura en administracion publica"]),
        ("Técnico en Administración de la Comercialización Digital", ["tecnicatura en administracion de la comercializacion digital"]),
        ("Técnico en Contabilidad", ["tecnicatura en contabilidad"]),
        ("Contador Público Nacional (plan anterior)", []),
    ],
    "EXA": [
        ("Profesorado en Química", ["profesorado en quimica"]),
        ("Profesorado en Matemática", ["profesorado en matematica"]),
        ("Profesorado en Física", ["profesorado de fisica", "profesorado en fisica"]),
        ("Profesorado en Biología", ["profesorado en biologia", "profesorado de biologia"]),
        ("Profesorado en Ciencias Biológicas", ["profesorado en ciencias biologicas"]),
        ("Profesorado en Computación", ["profesorado en computacion", "profesorado de computacion"]),
        ("Profesorado en Computación (Ciclo de Profesorado)", ["profesorado en computacion |ciclo", "profesorado de computacion |ciclo"]),
        ("Profesorado en Tecnología", ["profesorado en tecnologia"]),
        ("Profesorado en Ciencias Naturales", ["profesorado en ciencias naturales"]),
        ("Licenciatura en Química", ["licenciatura en quimica"]),
        ("Licenciatura en Matemática", ["licenciatura en matematica"]),
        ("Licenciatura en Matemática Aplicada", ["licenciatura en matematica aplicada"]),
        ("Licenciatura en Física", ["licenciatura en fisica"]),
        ("Licenciatura en Ciencias Biológicas", ["licenciatura en ciencias biologicas"]),
        ("Licenciatura en Estadística", ["licenciatura en estadistica"]),
        ("Licenciatura en Tecnología Educativa", ["licenciatura en tecnologia educativa"]),
        ("Licenciatura en Tecnología Educativa (Ciclo Complementario)", ["licenciatura en tecnologia educativa |ciclo"]),
        ("Licenciatura en Tecnología", ["licenciatura en tecnologia"]),
        ("Licenciatura en Ciencias Ambientales", ["licenciatura en ciencias ambientales"]),
        ("Licenciatura en Enseñanza de la Matemática", ["licenciatura en ensenanza de la matematica"]),
        ("Licenciatura en Enseñanza de la Matemática (Ciclo de Licenciatura)", ["licenciatura en ensenanza de la matematica |ciclo"]),
        ("Licenciatura en Enseñanza de la Computación", ["licenciatura en ensenanza de la computacion"]),
        ("Licenciatura en Enseñanza de la Computación (Ciclo de Licenciatura)", ["licenciatura en ensenanza de la computacion |ciclo"]),
        ("Licenciatura en Enseñanza de las Ciencias Experimentales", ["licenciatura en ensenanza de las ciencias experimentales"]),
        ("Licenciatura en Enseñanza de las Ciencias Experimentales (Ciclo de Licenciatura)", ["licenciatura en ensenanza de las ciencias experimentales |ciclo"]),
        ("Licenciatura en Energías Renovables", ["licenciatura en energias renovables"]),
        ("Licenciatura en Ciberseguridad", ["licenciatura en ciberseguridad"]),
        ("Licenciatura en Ciencias de Datos", ["licenciatura en ciencias de datos"]),
        ("Técnico Químico Universitario", ["tecnicatura quimico universitario", "tecnicatura quimica universitaria", "tecnicatura quimico universitaria"]),
        ("Técnico en Informática", ["tecnicatura en informatica"]),
        ("Técnico en Informática con Orientación en Diseño Web", ["tecnicatura en informatica con orientacion en diseno web"]),
        ("Técnico en Informática con Orientación en Mantenimiento de Equipos", ["tecnicatura en informatica con orientacion en mantenimiento de equipos"]),
        ("Técnico en Informática con Orientación en Redes", ["tecnicatura en informatica con orientacion en redes"]),
        ("Técnico en Tecnología Educativa", ["tecnicatura en tecnologia educativa"]),
        ("Técnico en Estadísticas", ["tecnicatura en estadisticas", "tecnicatura estadisticas", "tecnicatura estadiudcas"]),
        ("Técnico en Laboratorio de Biología", ["tecnicatura en laboratorio de biologia"]),
        ("Técnico en Física Médica", ["tecnicatura en fisica medica"]),
        ("Técnico en Energías Renovables", ["tecnicatura en energias renovables"]),
        ("Técnico en Ciencias Ambientales", ["tecnicatura en ciencias ambientales"]),
        ("Técnico en Ciberseguridad", ["tecnicatura en ciberseguridad"]),
        ("Técnico en Ciencias de Datos", ["tecnicatura en ciencias de datos"]),
        ("Licenciatura en Química (Plan 2011)", []),
        ("Técnico Químico Universitario (plan anterior)", []),
    ],
    "SAL": [
        ("Licenciatura en Educación Física", ["licenciatura en educacion fisica"]),
        ("Licenciatura en Enfermería", ["licenciatura en enfermeria"]),
        ("Licenciatura en Bromatología", ["licenciatura en bromatologia"]),
        ("Técnico en Hemoterapia", ["tecnicatura en hemoterapia"]),
        ("Licenciatura en Hemoterapia", ["licenciatura en hemoterapia"]),
        ("Licenciatura en Nutrición", ["licenciatura en nutricion"]),
        ("Obstetricia (Obstetra)", ["obstetricia", "obstetra"]),
        ("Técnico en Inspección Bromatológica", ["tecnicatura en inspeccion bromatologica"]),
        ("Técnico en Instrumentación Quirúrgica", ["tecnicatura en instrumentacion quirurgica"]),
        ("Educador Sanitario", ["educador sanitario"]),
        ("Enfermera/o Universitaria/o", ["enfermera universitaria", "enfermera universitarialo"]),
        ("Licenciatura en Obstetricia", ["licenciatura en obstetricia", "licenciatura en obtetricia"]),
    ],
    "DER": [
        ("Abogacía", ["abogacia", "abogado"]),
        ("Perito en Criminalística", ["perito en criminalistica", "perito en ciencias criminalisticas", "perito en ciencias criminalistica"]),
        ("Licenciatura en Seguridad", ["licenciatura en seguridad", "en seguridad", "licenciatura en seguridad |ciclo"]),
        ("Licenciatura en Criminalística", ["licenciatura en criminalistica"]),
        ("Licenciatura en Relaciones Internacionales", ["licenciatura en relaciones internacionales"]),
        ("Notariado (Ciclo de Complementación Curricular)", ["notario |ciclo", "notariado |ciclo", "notarido |ciclo"]),
        ("Ciclo de Complementación Curricular (carrera no indicada)", ["|ciclo"]),
    ],
    "HUM": [
        ("Profesorado en Geografía", ["profesorado en geografia"]),
        ("Licenciatura en Geografía", ["licenciatura en geografia"]),
        ("Profesorado en Filosofía y Ciencias de la Educación", ["profesorado en filosofia y ciencias de la educacion"]),
        ("Profesorado en Ciencias de la Educación", ["profesorado en ciencias de la educacion"]),
        ("Profesorado en Filosofía", ["profesorado en filosofia"]),
        ("Licenciatura en Ciencias de la Educación", ["licenciatura en ciencias de la educacion"]),
        ("Licenciatura en Filosofía", ["licenciatura en filosofia"]),
        ("Profesorado en Inglés", ["profesorado en ingles"]),
        ("Licenciatura en Inglés", ["licenciatura en ingles"]),
        ("Profesorado Superior en Inglés", ["profesorado superior en ingles"]),
        ("Traductorado Público Nacional en Inglés", ["traductorado publico nacional en ingles"]),
        ("Profesorado en Francés", ["profesorado en frances"]),
        ("Licenciatura en Francés", ["licenciatura en frances"]),
        ("Traductorado Público Nacional en Francés", ["traductorado publico nacional en frances"]),
        ("Profesorado en Letras", ["profesorado en letras"]),
        ("Licenciatura en Letras", ["licenciatura en letras"]),
        ("Licenciatura en Letras (Ciclo de Complementación Curricular)", ["licenciatura en letras |ciclo"]),
        ("Profesorado en Historia", ["profesorado en historia"]),
        ("Licenciatura en Historia", ["licenciatura en historia"]),
        ("Licenciatura en Trabajo Social", ["licenciatura en trabajo social"]),
        ("Licenciatura en Trabajo Social (Ciclo de Licenciatura)", ["licenciatura en trabajo social |ciclo"]),
        ("Licenciatura en Nivel Inicial", ["licenciatura en nivel inicial"]),
        ("Licenciatura en Psicopedagogía", ["licenciatura en psicopedagogia"]),
        ("Licenciatura en Gestión Educativa", ["licenciatura en gestion educativa"]),
        ("Licenciatura en Gestión Educativa (Ciclo de Complementación)", ["licenciatura en gestion educativa |ciclo"]),
        ("Licenciatura en Comunicación Social", ["licenciatura en comunicacion social"]),
        ("Licenciatura en Educación Especial", ["licenciatura en educacion especial"]),
        ("Licenciatura en Turismo", ["licenciatura en turismo"]),
        ("Profesorado para Nivel Inicial", ["profesorado para nivel inicial"]),
        ("Profesorado en Educación General Básica", ["profesorado en educacion general basica", "profesorado en egb"]),
        ("Profesorado en Enseñanza Primaria", ["profesorado ensenanza primaria"]),
        ("Profesorado en Enseñanza Pre-Primaria", ["profesorado ensenanza pre primaria"]),
        ("Profesorado en Educación Primaria para Adultos", ["profesorado en educacion primaria para adulto"]),
    ],
    "TEC": [
        ("Licenciatura en Geología", ["licenciatura en geologia"]),
        ("Licenciatura en Sistemas de Información", ["licenciatura en sistemas de informacion", "licenciatura en sistema de informacion"]),
        ("Ingeniería Electrónica", ["ingenieria electronica", "ingenieria electronico"]),
        ("Ingeniería en Informática", ["ingenieria en informatica"]),
        ("Ingeniería de Minas", ["ingenieria de minas", "ingenieria en minas"]),
        ("Ingeniería en Agrimensura", ["ingenieria en agrimensura", "ingenieria agrimensor", "agrimensor"]),
        ("Ingeniería Civil", ["ingenieria civil"]),
        ("Arquitectura", ["arquitectura", "arquitecto"]),
        ("Técnico en Minas", ["tecnicatura en minas"]),
        ("Técnico Industrial", ["tecnicatura industrial", "tecnicatura universttario industrial"]),
        ("Técnico en Higiene y Seguridad", ["tecnicatura en higiene y seguridad"]),
        ("Técnico en Diseño de Software", ["tecnicatura en diseno de software"]),
        ("Técnico en Procesamiento de Litio", ["tecnicatura en procesamiento de litio"]),
    ],
}

# Casos en que el nombre cambió entre años y la continuidad es una suposición a confirmar.
CONTINUIDAD_A_CONFIRMAR = {
    "Abogacía": "El anuario dice «Abogado» hasta 2001-2005 y «Abogacía» después; se tratan como la misma carrera.",
    "Obstetricia (Obstetra)": "Hasta 2006 el anuario solo dice «Obstetricia». Entre 2007 y 2017 aparece junto a «Licenciatura en Obstetricia» (dos filas distintas) y se tratan como dos carreras. Confirmar cuál es la de 2001-2006.",
    "Arquitectura": "«Arquitectura» (2018-2023) y «Arquitecto» (2024-2025); se tratan como la misma carrera.",
    "Contador Público Nacional": "En 2024 aparece como «Contador Público»; se trata como la misma carrera.",
    "Profesorado en Ciencias Biológicas": "Hasta 2003 se llamaba así; desde 2004 aparece «Profesorado en Biología». NO se unificaron: confirmar.",
    "Licenciatura en Seguridad": "Desde 2023 el anuario agrega «Ciclo Compl. Curricular» al nombre; se trata como la misma carrera (los totales cierran).",
    "Ciclo de Complementación Curricular (carrera no indicada)": "En 2021 el anuario no dice de qué carrera es el ciclo (probablemente Notariado, que aparece con ese nombre desde 2022). Confirmar.",
    "Licenciatura en Gestión Educativa (Ciclo de Complementación)": "Aparece desde 2024, cuando deja de figurar «Licenciatura en Gestión Educativa»; NO se unificaron: confirmar.",
    "Licenciatura en Tecnología": "Aparece 2010-2017 junto a «Licenciatura en Tecnología Educativa»; NO se unificaron: confirmar.",
}


# Filas que el anuario imprime DOS VECES en el mismo año con distinto plan (una sin ingresantes).
# Para que (año, carrera_id, sexo) sea único, la fila del plan viejo recibe su propio id.
# (año, unidad, nombre tal cual está impreso) -> nombre de la carrera en el catálogo
_VARIANTES = {
    (2016, "ARQ", "Licenciado en Arqueología"): "Licenciatura en Arqueología (plan anterior a 2014)",
    (2025, "EXA", "Licenciado en Química - Plan 2011"): "Licenciatura en Química (Plan 2011)",
    (2025, "EXA", "Técnico Químico Universitario"): "Técnico Químico Universitario (plan anterior)",
    (2024, "ECO", "Contador Público Nacional"): "Contador Público Nacional (plan anterior)",
}
# nombre de la variante -> nombre de la carrera principal (para agrupar planes)
PRINCIPAL = {
    "Licenciatura en Arqueología (plan anterior a 2014)": "Licenciatura en Arqueología",
    "Licenciatura en Química (Plan 2011)": "Licenciatura en Química",
    "Técnico Químico Universitario (plan anterior)": "Técnico Químico Universitario",
    "Contador Público Nacional (plan anterior)": "Contador Público Nacional",
}


def construir():
    """Devuelve (carreras, indice): carreras = lista de dicts; indice = {(unidad, clave): carrera_id}."""
    carreras, indice = [], {}
    for unidad, lista in _CARRERAS.items():
        for i, (nombre, claves) in enumerate(lista, start=1):
            cid = f"{unidad}-{i:02d}"
            carreras.append({"carrera_id": cid, "unidad_id": unidad, "nombre": nombre,
                             "continuidad_a_confirmar": CONTINUIDAD_A_CONFIRMAR.get(nombre, "")})
            for k in claves:
                indice[(unidad, k)] = cid
    por_nombre = {c["nombre"]: c["carrera_id"] for c in carreras}
    for c in carreras:
        c["carrera_principal_id"] = por_nombre[PRINCIPAL[c["nombre"]]] if c["nombre"] in PRINCIPAL else c["carrera_id"]
    return carreras, indice


_CARRERAS_LISTA, _INDICE = construir()
_ID_POR_NOMBRE = {c["nombre"]: c["carrera_id"] for c in _CARRERAS_LISTA}


# Nombres que el anuario imprime en blanco o cortados; la carrera se deduce porque el Total del
# bloque solo cierra con ella (ver docs/errores_impresos.md).
_INFERIDOS = {
    (2016, "AGR", "(SIN NOMBRE EN EL PDF)"): ("AGR", "tecnicatura en procesamiento agroalimentario"),
    (2023, "DER", "Licenciatura en"): ("DER", "licenciatura en criminalistica"),
    (2024, "DER", "Licenciatura en"): ("DER", "licenciatura en criminalistica"),
}


def carrera_id(nombre, unidad, umbral=0.80, anio=None):
    """(carrera_id, metodo, parecido). metodo: 'exacto', 'aproximado', 'inferido' o 'sin_asignar'."""
    var = _VARIANTES.get((anio, unidad, str(nombre).strip()))
    if var:
        return _ID_POR_NOMBRE[var], "exacto", 1.0
    inf = _INFERIDOS.get((anio, unidad, str(nombre).strip()))
    if inf:
        return _INDICE[inf], "inferido", 1.0
    k = clave(nombre)
    cid = _INDICE.get((unidad, k))
    if cid:
        return cid, "exacto", 1.0
    mejor, r_mejor = None, 0.0
    for (u, kk), c in _INDICE.items():
        if u != unidad or k.endswith("|ciclo") != kk.endswith("|ciclo"):
            continue
        r = SequenceMatcher(None, k, kk).ratio()
        if r > r_mejor:
            mejor, r_mejor = c, r
    if mejor and r_mejor >= umbral:
        return mejor, "aproximado", round(r_mejor, 3)
    return None, "sin_asignar", round(r_mejor, 3)

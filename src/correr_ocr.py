import sys
import pandas as pd
import ocr_extractor as O
from extractor import validar

# Se usa así:   python src/correr_ocr.py 2013
# (opcional, para probar sin el paquete de español:   python src/correr_ocr.py 2013 eng)
anio = int(sys.argv[1])
if len(sys.argv) > 2:
    O.IDIOMA = sys.argv[2]

paginas = O.paginas_con_tablas(anio)
print(f"Año {anio}: {len(paginas)} páginas con tablas -> {paginas}")
print("Leyendo con OCR (la primera vez tarda; después usa lo ya leído)...")

print("Idioma de Tesseract:", O.IDIOMA or O.idioma_disponible())
df, avisos = O.extraer_anio_ocr(anio, paginas)
if df.empty:
    sys.exit("No se leyó ninguna fila. Revisá que Tesseract esté instalado y mostrame este mensaje.")
print(f"\nFilas leídas: {len(df)} | cuadros: {df.cuadro.nunique()}")

# 2001-2008 (escaneos más borrosos): se usa la conciliación completa, que además de las sumas usa
# Alumnos = Nuevos + Reinscriptos en cada fila y no da por buena una lectura solo porque se repitió.
# Cada cambio queda anotado en ocr_correcciones_AAAA.csv para revisarlo contra el PDF.
if anio <= 2008:
    df, correcciones = O.conciliar_completo(df)
else:
    df, correcciones = O.conciliar(df)   # usa las lecturas alternativas que guardó el OCR
print(f"Correcciones automáticas por sumas: {len(correcciones)}")

# valores que confirmaste a mano en data/manual/revision_AAAA.csv (si existe)
df, n_manual, faltan = O.aplicar_manuales(df, f"data/manual/revision_{anio}.csv")
print(f"Valores confirmados a mano y aplicados: {n_manual}")
if faltan:
    print("  No encontré estas filas (avisame): " + ", ".join(faltan))

problemas = validar(df)
print(f"Problemas que quedan para revisar a mano: {len(problemas)}")
for p in problemas[:15]:
    print(" -", p)
if len(problemas) > 15:
    print(f"   ... y {len(problemas) - 15} más (están en el archivo de pendientes)")

correcciones.to_csv(f"data/interim/ocr_correcciones_{anio}.csv", index=False)
with open(f"data/interim/ocr_pendientes_{anio}.txt", "w", encoding="utf-8") as f:
    f.write("CELDAS QUE EL OCR NO PUDO LEER\n" + "\n".join(avisos))
    f.write("\n\nPROBLEMAS DE LOS CONTROLES (pueden ser errores de lectura o errores del propio "
            "anuario impreso, que se dejan como están)\n" + "\n".join(problemas))

revision = O.hoja_de_revision(df)
revision.to_csv(f"data/interim/ocr_revision_{anio}.csv", index=False)
print(f"Celdas para revisar en el PDF: {len(revision)} (archivo ocr_revision_{anio}.csv)")

df.attrs.clear()          # metadatos internos de la lectura: no se guardan
df.to_csv(f"data/interim/poblacion_{anio}.csv", index=False)
df.to_parquet(f"data/processed/poblacion_{anio}.parquet", index=False)
print(f"\nGuardado en data/interim: poblacion_{anio}.csv, ocr_correcciones_{anio}.csv y ocr_pendientes_{anio}.txt")

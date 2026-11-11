from pathlib import Path
import pdfplumber
import pandas as pd

RAW = Path("data/raw")
SALIDA = Path("data/interim")
SALIDA.mkdir(parents=True, exist_ok=True)

filas = []

for ruta in sorted(RAW.glob("*.pdf")):
    print("Revisando", ruta.name, "...")
    with pdfplumber.open(ruta) as pdf:
        total = len(pdf.pages)

        # Elijo 10 páginas repartidas a lo largo del PDF
        paso = max(total // 10, 1)
        muestra = list(range(0, total, paso))[:10]

        # Cuento cuántas de esas páginas tienen texto real
        con_texto = 0
        for i in muestra:
            if len(pdf.pages[i].chars) > 100:
                con_texto += 1

    proporcion = con_texto / len(muestra)
    if proporcion >= 0.7:
        tipo = "texto"
    elif proporcion <= 0.2:
        tipo = "escaneado"
    else:
        tipo = "mixto"

    filas.append({
        "archivo": ruta.name,
        "paginas": total,
        "paginas_con_texto_de_10": con_texto,
        "tipo_probable": tipo,
    })

inventario = pd.DataFrame(filas)
print()
print(inventario.to_string(index=False))
inventario.to_csv(SALIDA / "inventario.csv", index=False)
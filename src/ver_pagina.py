import sys
import pdfplumber

anio, pagina = int(sys.argv[1]), int(sys.argv[2])
with pdfplumber.open(f"data/raw/{anio}.pdf") as pdf:
    print(pdf.pages[pagina - 1].extract_text())
    
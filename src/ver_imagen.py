import os
import sys
import pdfplumber

# Se usa así:   python src/ver_imagen.py 2013 16
# Guarda la página como imagen y la abre con el visor de imágenes de Windows.
anio, pagina = int(sys.argv[1]), int(sys.argv[2])
with pdfplumber.open(f"data/raw/{anio}.pdf") as pdf:
    imagen = pdf.pages[pagina - 1].to_image(resolution=130).original

ruta = os.path.abspath(os.path.join("data", "interim", "vistas", f"{anio}_p{pagina}.png"))
os.makedirs(os.path.dirname(ruta), exist_ok=True)
imagen.save(ruta)
print("Imagen guardada en", ruta)
try:
    os.startfile(ruta)          # Windows: la abre con el visor de imágenes
except (AttributeError, OSError):
    print("No pude abrirla sola: abrila a mano desde esa ruta (en VS Code, clic en el archivo).")

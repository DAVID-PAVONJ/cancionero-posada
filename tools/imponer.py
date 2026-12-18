"""Imposición del cuadernillo: 8 págs media carta -> 2 hojas carta horizontales a doble cara.
Orden de impresión (4 caras): [8|1] [2|7] [6|3] [4|5]. Imprimir a doble cara volteando por el BORDE CORTO."""
import sys, pypdf
from pypdf import Transformation, PageObject
src, dst = sys.argv[1], sys.argv[2]
r = pypdf.PdfReader(src); assert len(r.pages) == 8, len(r.pages)
W, H = 792, 612
w = pypdf.PdfWriter()
for L, R in [(8, 1), (2, 7), (6, 3), (4, 5)]:
    p = PageObject.create_blank_page(width=W, height=H)
    p.merge_transformed_page(r.pages[L - 1], Transformation().translate(0, 0))
    p.merge_transformed_page(r.pages[R - 1], Transformation().translate(396, 0))
    w.add_page(p)
w.add_metadata({"/Title": "Cuadernillo imposicion"}); w.write(dst)

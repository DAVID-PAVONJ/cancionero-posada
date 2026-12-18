#!/usr/bin/env python3
"""importar_letras.py · Camino 2 (respaldo, ECO-MIN-0010).
Lee tu documento de letras (.docx, .txt o .md), acomoda cada canción sin repeticiones
(misma lógica que el botón «Acomodar automáticamente»), actualiza datos.js y genera los 21 PDF.

USO (en la carpeta del repo):
    python tools/importar_letras.py LETRAS_POSADA_DAMAS --pdf
  - Si el archivo no está en la carpeta actual, se busca en Descargas / Downloads (cualquier extensión admitida).
  - Cada canción empieza con su TÍTULO en una línea aparte (puede llevar número: "1. ES NAVIDAD").
    Los títulos deben coincidir con los de datos.js (sin importar mayúsculas ni acentos).
  - Las canciones de datos.js que NO estén en el documento se OCULTAN (no se imprimen).
    Usa --conservar-faltantes para dejarlas (saldrán marcadas «TEXTO DE MUESTRA · NO IMPRIMIR»).
  - --revisar : solo muestra el resultado y el reporte; no cambia nada.
  - --site-url: dirección del QR (por defecto la de GitHub Pages).
Antes de escribir se guarda una copia: datos.js.respaldo-AAAAMMDD-HHMMSS
"""
import argparse, json, os, pathlib, re, subprocess, sys, zipfile, datetime, html
from xml.etree import ElementTree as ET

T = pathlib.Path(__file__).resolve().parent
R = T.parent
sys.path.insert(0, str(T))
from acomodo import acomodar, norm  # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

EXT = (".docx", ".txt", ".md")
SITE = "https://david-pavonj.github.io/cancionero-posada/"


def encontrar(nombre):
    p = pathlib.Path(nombre).expanduser()
    if p.is_file():
        return p
    home = pathlib.Path.home()
    carpetas = [pathlib.Path.cwd(), home / "Downloads", home / "Descargas"]
    if os.environ.get("USERPROFILE"):
        carpetas.append(pathlib.Path(os.environ["USERPROFILE"]) / "Downloads")
    for c in carpetas:
        for e in ("",) + EXT:
            q = c / (p.name + e)
            if q.is_file() and q.suffix.lower() in EXT:
                return q
    sys.exit(f"ERROR: no encontré «{nombre}» (.docx/.txt/.md) en: " + ", ".join(str(c) for c in carpetas))


def leer_docx(p):
    W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    with zipfile.ZipFile(p) as z:
        root = ET.fromstring(z.read("word/document.xml"))
    lineas = []
    for par in root.iter(W + "p"):
        buf = []
        for el in par.iter():
            if el.tag == W + "t" and el.text:
                buf.append(el.text)
            elif el.tag in (W + "br", W + "cr"):
                buf.append("\n")
            elif el.tag == W + "tab":
                buf.append(" ")
        lineas.extend("".join(buf).split("\n"))
    return lineas


def leer(p):
    if p.suffix.lower() == ".docx":
        return leer_docx(p)
    for enc in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            return p.read_text(encoding=enc).replace("\r\n", "\n").split("\n")
        except UnicodeDecodeError:
            continue


def cargar_datos():
    out = subprocess.run(["node", "-e", "global.window={};require(process.argv[1]);process.stdout.write(JSON.stringify(window.CANCIONERO))",
                          str(R / "datos.js")], capture_output=True, text=True, encoding="utf-8", check=True).stdout
    return json.loads(out)


def es_titulo(linea, canciones):
    t = re.sub(r"^\s*\d+\s*[.)\-–:]?\s*", "", linea)
    n = norm(t)
    if not n or len(n) > 80:
        return None
    for c in canciones:
        nt = norm(c["titulo"])
        if n == nt or (n.startswith(nt + " ") and len(n) <= len(nt) + 40):
            return c["id"]
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("documento")
    ap.add_argument("--pdf", action="store_true", help="generar los 21 PDF al terminar")
    ap.add_argument("--revisar", action="store_true", help="no escribir nada; solo mostrar")
    ap.add_argument("--conservar-faltantes", action="store_true")
    ap.add_argument("--site-url", default=SITE)
    a = ap.parse_args()

    doc = encontrar(a.documento)
    D = cargar_datos()
    lineas = leer(doc)
    print(f"Documento: {doc}  ({len(lineas)} líneas)")

    partes, actual, previas = {}, None, []
    for l in lineas:
        cid = es_titulo(l, D["canciones"])
        if cid:
            if cid in partes:
                sys.exit(f"ERROR: el título de «{cid}» aparece dos veces en el documento.")
            actual = cid; partes[cid] = []; continue
        (partes[actual] if actual else previas).append(l)
    if not partes:
        sys.exit("ERROR: no encontré ningún título. Títulos esperados: " + "; ".join(c["titulo"] for c in D["canciones"]))
    if any(x.strip() for x in previas):
        print(f"AVISO: se ignoraron {sum(1 for x in previas if x.strip())} líneas antes del primer título.")

    reporte = [f"Reporte de acomodo · {datetime.datetime.now():%Y-%m-%d %H:%M} · {doc.name}", ""]
    for c in D["canciones"]:
        if c["id"] in partes:
            texto, rep = acomodar("\n".join(partes[c["id"]]), c["titulo"])
            if not texto.strip():
                sys.exit(f"ERROR: «{c['titulo']}» quedó vacía después del acomodo; revisa el documento.")
            c["letra"], c["muestra"] = texto, False
            c.pop("oculta", None)
            estado = "OK" if rep["lineasSalida"] <= 34 else "REVISAR (más de 34 líneas; se achica la letra o pasa a 2 columnas)"
            reporte += [f"== {c['titulo']}: {estado}", "   " + json.dumps(rep, ensure_ascii=False), "", texto, ""]
        elif not a.conservar_faltantes:
            c["oculta"] = True
            reporte += [f"== {c['titulo']}: NO está en el documento → OCULTA (no se imprime)", ""]
        else:
            reporte += [f"== {c['titulo']}: NO está en el documento → se conserva con texto de muestra", ""]
    # orden = el del documento; las ocultas/faltantes van al final
    pos = {cid: i for i, cid in enumerate(partes)}
    D["canciones"].sort(key=lambda c: pos.get(c["id"], 999))
    D["urlPublica"] = a.site_url
    D["version"] = f"{D.get('version', '0').split(' ')[0]}+letras ({datetime.date.today():%d-%m-%Y})"

    rtxt = "\n".join(reporte)
    print(rtxt)
    if a.revisar:
        print("Modo --revisar: no se escribió nada."); return
    (R / "acomodo_reporte.txt").write_text(rtxt, encoding="utf-8")
    dj = R / "datos.js"
    respaldo = R / f"datos.js.respaldo-{datetime.datetime.now():%Y%m%d-%H%M%S}"
    respaldo.write_text(dj.read_text(encoding="utf-8"), encoding="utf-8")
    dj.write_text("// datos.js generado por tools/importar_letras.py — " + f"{datetime.datetime.now():%Y-%m-%d %H:%M}\n"
                  "// Para editar: botón Editar del cancionero, o vuelve a correr el importador.\n"
                  "window.CANCIONERO = " + json.dumps(D, ensure_ascii=False, indent=2) + ";\n", encoding="utf-8")
    # verificación de vuelta: el archivo escrito se puede leer y trae lo esperado
    D2 = cargar_datos()
    assert [c.get("letra") for c in D2["canciones"]] == [c.get("letra") for c in D["canciones"]], "La lectura de vuelta de datos.js no coincide"
    print(f"datos.js actualizado y verificado (respaldo: {respaldo.name}); reporte: acomodo_reporte.txt")
    if a.pdf:
        env = dict(os.environ, SITE_URL=a.site_url)
        subprocess.run([sys.executable, str(T / "generar_todo.py")], check=True, env=env)


if __name__ == "__main__":
    main()

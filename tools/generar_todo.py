#!/usr/bin/env python3
"""Genera el sitio (_site) y los 21 PDF desde datos.js. Funciona en Windows, Mac, Linux y GitHub Actions.
Uso:  python tools/generar_todo.py            (URL del QR = SITE_URL o datos.js > urlPublica)
Requiere: Node, Python 3 (pip install qrcode pypdf), Google Chrome, y 'npm install' en la carpeta del repo."""
import os, sys, json, shutil, subprocess, pathlib, platform

R = pathlib.Path(__file__).resolve().parent.parent
T = R / "tools"
OUT = R / os.environ.get("OUT", "_site")
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass


def chrome():
    if os.environ.get("CHROME"):
        return os.environ["CHROME"]
    for n in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome"):
        p = shutil.which(n)
        if p:
            return p
    cands = []
    if platform.system() == "Windows":
        for base in (os.environ.get("PROGRAMFILES", r"C:\Program Files"), os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)"), os.environ.get("LOCALAPPDATA", "")):
            cands.append(pathlib.Path(base) / "Google/Chrome/Application/chrome.exe")
            cands.append(pathlib.Path(base) / "Microsoft/Edge/Application/msedge.exe")
    elif platform.system() == "Darwin":
        cands += [pathlib.Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")]
    for c in cands:
        if c.exists():
            return str(c)
    sys.exit("ERROR: no encontré Google Chrome (o Edge). Instálalo o define la variable CHROME con su ruta.")


def main():
    if not (R / "node_modules/@fontsource").exists():
        print("Instalando tipografías (npm install)…")
        subprocess.run("npm install --no-audit --no-fund", shell=True, cwd=R, check=True)
    for d in (OUT, T / "html", T / "pdf"):
        shutil.rmtree(d, ignore_errors=True)
    (OUT / "impresos").mkdir(parents=True); (T / "pdf").mkdir()
    # datos.js -> datos.json (una sola fuente de datos)
    subprocess.run(["node", "-e", "global.window={};require(process.argv[1]);require('fs').writeFileSync(process.argv[2],JSON.stringify(window.CANCIONERO))",
                    str(R / "datos.js"), str(T / "datos.json")], check=True)
    subprocess.run([sys.executable, str(T / "build.py")], check=True, cwd=T)
    ch = chrome()
    htmls = sorted((T / "html").glob("*.html"))
    for i, f in enumerate(htmls, 1):
        pdf = T / "pdf" / (f.stem + ".pdf")
        print(f"  PDF {i}/{len(htmls)}: {pdf.name}")
        subprocess.run([ch, "--headless=new", "--no-sandbox", "--disable-gpu", "--no-pdf-header-footer", "--virtual-time-budget=8000",
                        f"--print-to-pdf={pdf}", f.as_uri()], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    imp = OUT / "impresos"
    for v in ("V1", "V2", "V3", "V4", "V5"):
        subprocess.run([sys.executable, str(T / "imponer.py"), str(T / f"pdf/cuadernillo_{v}.pdf"), str(imp / f"Cuadernillo_{v}_imprimir.pdf")], check=True)
        shutil.copy(T / f"pdf/cuadernillo_{v}.pdf", imp / f"Cuadernillo_{v}_pantalla.pdf")
        shutil.copy(T / f"pdf/triptico_a_{v}.pdf", imp / f"Triptico_A_{v}.pdf")
        shutil.copy(T / f"pdf/triptico_c_{v}.pdf", imp / f"Triptico_C_{v}.pdf")
    shutil.copy(T / "pdf/separadores.pdf", imp / "Separadores_5_variantes.pdf")
    for f in ("index.html", "datos.js", "acomodo.js", "manifest.json", "sw.js", "icon.svg", "LEEME_impresion.md"):
        shutil.copy(R / f, OUT / f)
    pdfs = sorted(imp.glob("*.pdf"))
    if len(pdfs) != 21:  # poka-yoke EVT-MIN-0005
        sys.exit(f"ERROR: se esperaban 21 PDF y hay {len(pdfs)}")
    # target=_blank: en la app instalada el PDF abre en el navegador y la app no se queda atrapada en el visor (ECO-MIN-0019)
    li = "".join(f'<li><a href="{p.name}" target="_blank" rel="noopener">{p.name}</a></li>' for p in pdfs)
    (imp / "index.html").write_text('<!DOCTYPE html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>Impresos · Posada Navideña</title><body style="font:17px/1.6 system-ui;max-width:640px;margin:24px auto;padding:0 16px">'
        '<h1>Impresos</h1><p>Imprime a 100 %, doble cara volteando por el borde corto. Guía: <a href="../LEEME_impresion.md">LEEME_impresion.md</a></p>'
        f'<ul>{li}</ul><p><a href="../">← Volver al cancionero</a></p></body></html>', encoding="utf-8")
    d = json.loads((T / "datos.json").read_text(encoding="utf-8"))
    muestra = [c["titulo"] for c in d["canciones"] if not c.get("oculta") and c.get("muestra")]
    print(f"OK: {len(pdfs)} PDF en {imp}")
    if muestra:
        print("ATENCIÓN: con TEXTO DE MUESTRA (salen marcadas NO IMPRIMIR):", ", ".join(muestra))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Genera los impresos (cuadernillo, separadores, trípticos) desde datos.json.
Una sola fuente de datos (datos.js del cancionero digital) -> HTML -> PDF (Chrome headless)."""
import json, random, math, html, pathlib, os, io
import qrcode, qrcode.image.svg

ROOT = pathlib.Path(__file__).parent
D = json.loads((ROOT / "datos.json").read_text())
E = D["evento"]
CANC = [c for c in D["canciones"] if not c.get("oculta")]
assert 1 <= len(CANC) <= 4, f"Se esperan de 1 a 4 canciones visibles y hay {len(CANC)}"
for _k, _c in enumerate(CANC):
    _c["n"] = _k + 1
MUESTRA = [c["titulo"] for c in CANC if c.get("muestra")]
# Opciones de impresos (ECO-MIN-0018): impresos.json en la raíz del repo; datos.js > "impresos" tiene prioridad.
_OPC = {}
_pj = ROOT.parent / "impresos.json"
if _pj.exists():
    _OPC.update(json.loads(_pj.read_text(encoding="utf-8")))
_OPC.update(D.get("impresos") or {})
MOSTRAR_ENLACE = bool(_OPC.get("mostrarEnlaceQR", True))
TEXTO_ENLACE = str(_OPC.get("textoEnlaceQR") or "").strip()
# URL del QR: SITE_URL (lo pone GitHub Actions con la dirección de GitHub Pages) o datos.js > urlPublica
URL = (os.environ.get("SITE_URL") or D.get("urlPublica") or "").strip()
_q = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_Q, border=2); _q.add_data(URL); _q.make(fit=True)
_b = io.BytesIO(); _q.make_image(image_factory=qrcode.image.svg.SvgPathImage).save(_b)
QR = _b.getvalue().decode().split("?>", 1)[-1]
FD = next(p for p in (ROOT / "node_modules/@fontsource", ROOT.parent / "node_modules/@fontsource") if p.exists())
esc = html.escape

FONTS = f"""
@font-face{{font-family:GV;src:url('file://{FD}/great-vibes/files/great-vibes-latin-400-normal.woff2')}}
@font-face{{font-family:CG;font-weight:600;src:url('file://{FD}/cormorant-garamond/files/cormorant-garamond-latin-600-normal.woff2')}}
@font-face{{font-family:CG;font-weight:700;src:url('file://{FD}/cormorant-garamond/files/cormorant-garamond-latin-700-normal.woff2')}}
@font-face{{font-family:SS;font-weight:400;src:url('file://{FD}/source-sans-3/files/source-sans-3-latin-400-normal.woff2')}}
@font-face{{font-family:SS;font-weight:600;src:url('file://{FD}/source-sans-3/files/source-sans-3-latin-600-normal.woff2')}}
"""

# ---------- 5 variantes de fondo (vector, originales, bajo consumo de tinta) ----------
V = [
  dict(id="V1", nombre="Luces doradas", ink="#5b4610", acc="#b8860b", tint="#fbf3dc", accent2="#123528"),
  dict(id="V2", nombre="Bayas de invierno", ink="#123528", acc="#b3262e", tint="#eef4ee", accent2="#b3262e"),
  dict(id="V3", nombre="Esferas colgantes", ink="#7a1a20", acc="#b3262e", tint="#fbeeee", accent2="#c9a227"),
  dict(id="V4", nombre="Estrella de Belén", ink="#14264a", acc="#c9a227", tint="#edf0f7", accent2="#c9a227"),
  dict(id="V5", nombre="Rosa y plata", ink="#7d3b55", acc="#c27b98", tint="#f8eef2", accent2="#8b95a1"),
]

def bokeh(rng, n, w, h, cols, rmin, rmax, op=(0.25, 0.7)):
    out = []
    for i in range(n):
        x, y, r = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(rmin, rmax)
        c = rng.choice(cols)
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{c}" opacity="{rng.uniform(*op):.2f}"/>')
    return "".join(out)

def star(cx, cy, r, fill, inner=0.22, pts=4, rot=-90):
    p = []
    for i in range(pts * 2):
        rr = r if i % 2 == 0 else r * inner
        a = math.radians(rot + i * 180 / pts)
        p.append(f"{cx + rr * math.cos(a):.1f},{cy + rr * math.sin(a):.1f}")
    return f'<polygon points="{" ".join(p)}" fill="{fill}"/>'

def ornament(cx, cy, r, col, hi, string_top=0, cap="#c9a227"):
    s = f'<line x1="{cx}" y1="{string_top}" x2="{cx}" y2="{cy - r - 6}" stroke="{cap}" stroke-width="1.2"/>' if string_top is not None else ""
    return (s + f'<rect x="{cx - r * 0.22:.1f}" y="{cy - r - 7:.1f}" width="{r * 0.44:.1f}" height="8" rx="2" fill="{cap}"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{col}"/>'
            f'<ellipse cx="{cx - r * 0.35:.1f}" cy="{cy - r * 0.35:.1f}" rx="{r * 0.28:.1f}" ry="{r * 0.18:.1f}" fill="{hi}" opacity=".55" transform="rotate(-35 {cx - r * 0.35:.1f} {cy - r * 0.35:.1f})"/>'
            f'<path d="M{cx - r} {cy} Q{cx} {cy + r * 0.35} {cx + r} {cy}" stroke="{hi}" stroke-width="1.5" fill="none" opacity=".5"/>')

def sprig(x, y, ang, ln, col="#1f5a3f", needles=14):
    a = math.radians(ang)
    x2, y2 = x + ln * math.cos(a), y + ln * math.sin(a)
    out = [f'<line x1="{x:.1f}" y1="{y:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#5b3a1e" stroke-width="2"/>']
    for i in range(1, needles):
        t = i / needles
        px, py = x + (x2 - x) * t, y + (y2 - y) * t
        nl = 16 * (1 - t * 0.5)
        for s in (-1, 1):
            b = a + s * math.radians(55)
            out.append(f'<line x1="{px:.1f}" y1="{py:.1f}" x2="{px + nl * math.cos(b):.1f}" y2="{py + nl * math.sin(b):.1f}" stroke="{col}" stroke-width="2.2" stroke-linecap="round"/>')
    return "".join(out)

def berries(x, y, s=1):
    out = []
    for dx, dy in ((0, 0), (9, 5), (-6, 8), (4, -8)):
        out.append(f'<circle cx="{x + dx * s:.1f}" cy="{y + dy * s:.1f}" r="{6 * s:.1f}" fill="#b3262e"/><circle cx="{x + dx * s - 2:.1f}" cy="{y + dy * s - 2:.1f}" r="{1.8 * s:.1f}" fill="#fff" opacity=".7"/>')
    return "".join(out)

def flake(cx, cy, r, col):
    out = []
    for k in range(6):
        a = math.radians(k * 60)
        x2, y2 = cx + r * math.cos(a), cy + r * math.sin(a)
        out.append(f'<line x1="{cx}" y1="{cy}" x2="{x2:.1f}" y2="{y2:.1f}"/>')
        for t in (0.55,):
            mx, my = cx + r * t * math.cos(a), cy + r * t * math.sin(a)
            for s in (-1, 1):
                b = a + s * math.radians(45)
                out.append(f'<line x1="{mx:.1f}" y1="{my:.1f}" x2="{mx + r * .3 * math.cos(b):.1f}" y2="{my + r * .3 * math.sin(b):.1f}"/>')
    return f'<g stroke="{col}" stroke-width="1.4" stroke-linecap="round">{"".join(out)}</g>'

def art(v, w, h, kind="cover", seed=1):
    """kind: cover (ilustración principal), band (cenefa superior), strip (separador)."""
    rng = random.Random(seed * 31 + int(v["id"][1]))
    i = v["id"]; g = []
    if i == "V1":
        g.append(f'<rect width="{w}" height="{h}" fill="#fbf3dc"/>')
        g.append(bokeh(rng, int(w * h / 2200) + 8, w, h, ["#e9b949", "#f6d77a", "#d99a2b", "#fff1c1"], 4, 26 if kind != "band" else 12))
        # guirnalda de luces
        for row in ([0.18] if kind == "band" else [0.12, 0.30]):
            y0 = h * row; pts = []
            path = f'M0 {y0} Q{w / 2} {y0 + h * 0.16 if kind != "band" else y0 + h * .4} {w} {y0}'
            g.append(f'<path d="{path}" stroke="#6b5313" stroke-width="1.3" fill="none"/>')
            n = max(6, int(w / 38))
            for k in range(n + 1):
                t = k / n; dy = (h * 0.16 if kind != "band" else h * .4)
                x = w * t; y = (1 - t) ** 2 * y0 + 2 * (1 - t) * t * (y0 + dy) + t * t * y0
                c = ["#f6d77a", "#e8734a", "#f6d77a", "#9fd3a8"][k % 4]
                g.append(f'<circle cx="{x:.1f}" cy="{y + 5:.1f}" r="9" fill="{c}" opacity=".35"/><ellipse cx="{x:.1f}" cy="{y + 5:.1f}" rx="3.2" ry="4.5" fill="{c}"/>')
    elif i == "V2":
        g.append(f'<rect width="{w}" height="{h}" fill="#f4f8f3"/>')
        g.append(bokeh(rng, int(w * h / 5000) + 4, w, h, ["#f6d77a", "#ffe9a8"], 3, 10))
        L = min(w, h) * (0.55 if kind != "band" else 0.9)
        g.append(sprig(-10, -10, 35, L)); g.append(sprig(-10, -10, 60, L * .8)); g.append(sprig(-10, -10, 10, L * .7))
        g.append(sprig(w + 10, -10, 145, L)); g.append(sprig(w + 10, -10, 120, L * .8)); g.append(sprig(w + 10, -10, 170, L * .7))
        g.append(berries(L * .28, L * .26, 1.2 if kind != "band" else .8)); g.append(berries(w - L * .28, L * .26, 1.2 if kind != "band" else .8))
        if kind == "cover":
            g.append(sprig(-10, h + 10, -30, L * .8)); g.append(sprig(w + 10, h + 10, -150, L * .8))
            g.append(berries(L * .25, h - L * .2)); g.append(berries(w - L * .25, h - L * .2))
    elif i == "V3":
        g.append(f'<rect width="{w}" height="{h}" fill="#fff7f4"/>')
        g.append(bokeh(rng, int(w * h / 4000) + 5, w, h, ["#f6d77a", "#f2b5b5"], 3, 12, (0.2, 0.5)))
        cols = [("#b3262e", "#ffb3b3"), ("#c9a227", "#fff3c0"), ("#1f5a3f", "#bfe6cf"), ("#b3262e", "#ffb3b3"), ("#c9a227", "#fff3c0")]
        n = 5 if w > 300 else 3
        for k in range(n):
            cx = w * (k + .5) / n
            depth = (0.18 + 0.2 * ((k * 7) % 3) / 2) * (h if kind != "band" else h * 2.2)
            r = (min(w / n * .36, 34) if kind != "band" else min(h * .28, 16))
            cy = min(depth, h - r - 4)
            c, hi = cols[k % 5]
            g.append(ornament(round(cx, 1), round(cy, 1), round(r, 1), c, hi, 0))
        for k in range(10 if kind != "band" else 4):
            g.append(star(rng.uniform(0, w), rng.uniform(h * .05, h * .9), rng.uniform(3, 7), "#c9a227", .3))
    elif i == "V4":
        g.append(f'<defs><linearGradient id="n{seed}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0d1a36"/><stop offset="1" stop-color="#25407a"/></linearGradient>'
                 f'<radialGradient id="gl{seed}"><stop offset="0" stop-color="#f6d77a" stop-opacity=".9"/><stop offset="1" stop-color="#f6d77a" stop-opacity="0"/></radialGradient></defs>')
        H0 = h  # en portada el azul ocupa solo ~60 % (ahorro de tinta en papel bond de 90 g)
        if kind == "cover":
            g.append(f'<rect width="{w}" height="{h}" fill="#eef1f8"/>')
            for k in range(6):
                g.append(flake(rng.uniform(20, w - 20), rng.uniform(h * .66, h * .97), rng.uniform(5, 10), "#b9c3d8"))
            h = h * .6
        g.append(f'<rect width="{w}" height="{h}" fill="url(#n{seed})"/>')
        for k in range(int(w * h / 1500) + 10):
            g.append(f'<circle cx="{rng.uniform(0, w):.1f}" cy="{rng.uniform(0, h * .8):.1f}" r="{rng.uniform(.6, 1.8):.1f}" fill="#fff" opacity="{rng.uniform(.4, 1):.2f}"/>')
        sx, sy = w * .5, h * (0.38 if kind != "band" else .45)
        sr = min(w, h) * (0.16 if kind != "band" else .32)
        g.append(f'<circle cx="{sx}" cy="{sy}" r="{sr * 2.2:.1f}" fill="url(#gl{seed})"/>')
        g.append(star(sx, sy, sr, "#fbe29a", .16)); g.append(star(sx, sy, sr * .55, "#fff6d6", .2, 4, -45))
        if kind != "band":
            base = h * .86
            hill = f'M0 {h} L0 {base} Q{w * .25} {base - h * .06} {w * .5} {base} T{w} {base - h * .03} L{w} {h}Z'
            g.append(f'<path d="{hill}" fill="#0a1428"/>')
            # Belén: casitas
            x = w * .12
            for k in range(7):
                bw = rng.uniform(w * .05, w * .09); bh = rng.uniform(h * .04, h * .09)
                g.append(f'<rect x="{x:.1f}" y="{base - bh:.1f}" width="{bw:.1f}" height="{bh + 6:.1f}" fill="#0a1428"/>')
                if k % 3 == 1:
                    g.append(f'<path d="M{x:.1f} {base - bh:.1f} a{bw / 2:.1f} {bw / 2:.1f} 0 0 1 {bw:.1f} 0z" fill="#0a1428"/>')
                g.append(f'<rect x="{x + bw * .35:.1f}" y="{base - bh * .6:.1f}" width="{bw * .22:.1f}" height="{bh * .22:.1f}" fill="#f6d77a" opacity=".85"/>')
                x += bw + rng.uniform(2, w * .03)
        h = H0
    elif i == "V5":
        g.append(f'<rect width="{w}" height="{h}" fill="#fbf3f6"/>')
        g.append(bokeh(rng, int(w * h / 2600) + 6, w, h, ["#e8b7c8", "#d9dde3", "#f3d6df", "#c9ced6"], 4, 22 if kind != "band" else 10))
        for k in range(8 if kind != "band" else 3):
            g.append(flake(rng.uniform(10, w - 10), rng.uniform(10, h - 10), rng.uniform(6, 14 if kind != "band" else 8), "#9aa3ad"))
        n = 3 if kind != "strip" else 2
        cols = [("#d68fab", "#fff"), ("#aeb6c1", "#fff"), ("#e7c3d1", "#fff")]
        for k in range(n):
            cx = w * (k + .5) / n
            r = min(w / n * .3, 30) if kind != "band" else min(h * .28, 15)
            cy = (h * (0.22 + 0.12 * (k % 2))) if kind != "band" else min(h * .55, h - r - 3)
            c, hi = cols[k % 3]
            g.append(ornament(round(cx, 1), round(cy, 1), round(r, 1), c, hi, 0, "#aeb6c1"))
    return f'<svg viewBox="0 0 {w} {h}" width="100%" height="100%" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg">{"".join(g)}</svg>'

# ---------- texto ----------
import re as _re
_ENC = _re.compile(r"^(orden|secuencia|coro|estrofa|verso|pre-?coro|puente|final|intro|outro|estribillo|interludio)\b[^\n]{0,24}$", _re.I)


def bloques(t):
    out = []
    for b in t.strip().split("\n\n"):
        l = b.split("\n"); h = ""
        if l[0].startswith("# "):
            h = l.pop(0)[2:]
        elif len(l) > 1 and _ENC.match(l[0].strip()):  # encabezado escrito sin "# " (ECO-MIN-0017)
            h = l.pop(0).strip()
        out.append(f'<div class="blk">{f"<h4>{esc(h)}</h4>" if h else ""}<p>{"<br>".join(esc(x) for x in l)}</p></div>')
    return "".join(out)

def song(c, v):
    tag = '<span class="tag">texto de muestra</span>' if c.get("muestra") else ""
    wm = '<div class="wm">TEXTO DE MUESTRA · NO IMPRIMIR</div>' if c.get("muestra") else ""
    return (f'<div class="song"><div class="sn" style="color:{v["acc"]}">{c["n"]}</div><h2 style="color:{v["ink"]}">{esc(c["titulo"])}</h2>'
            f'<div class="by">{esc(c["interprete"])}{tag}</div><div class="lyr">{bloques(c["letra"])}</div>{wm}</div>')

def verse(vv, v, cls="vs"):
    k = vv["elegida"]
    return (f'<div class="{cls}"><q>{esc(vv["versiones"][k])}</q><div class="ref" style="color:{v["ink"]}">{esc(vv["cita"])} '
            f'<span>({esc(k)} · {esc(D["nombresVersion"].get(k, k))})</span></div></div>')

def qrbox(size_in, v, caption=True):
    """El QR y, si la opción está activa, el enlace impreso debajo (texto editable)."""
    cap = f'<div class="qrcap">{esc(TEXTO_ENLACE or URL.replace("https://", ""))}</div>' if MOSTRAR_ENLACE else ""
    return f'<div class="qr" style="width:{size_in}in;border-color:{v["acc"]}">{QR}</div>{cap}'

CSS_BASE = FONTS + """
@page{margin:0}
*{box-sizing:border-box}html,body{margin:0;padding:0}
body{font-family:SS,sans-serif;color:#222;-webkit-print-color-adjust:exact;print-color-adjust:exact}
h1,h2,h3{font-family:CG,serif;margin:0;line-height:1.02}
.script{font-family:GV,cursive}
.blk{break-inside:avoid;margin:0 0 .09in}
.blk h4{font:600 7.5pt SS,sans-serif;text-transform:none;letter-spacing:.3px;color:#a23a3a;margin:0 0 1px}
.blk p{margin:0}
.tag{font-size:6.5pt;background:#efe5c4;color:#5b4610;border-radius:3px;padding:0 4px;margin-left:5px;white-space:nowrap}
.qr{border:2px solid;border-radius:8px;padding:4px;background:#fff;margin:0 auto}
.qr svg{display:block;width:100%;height:auto}
.qr svg path{fill:#123528}
.qrcap{text-align:center;font:600 7.5pt SS,sans-serif;color:#222;margin-top:4px;line-height:1.2;overflow-wrap:anywhere}
.vs{margin:0 0 .16in}
.vs q{display:block;font-family:CG,serif;font-weight:600;font-size:12pt;line-height:1.22;quotes:"«" "»"}
.ref{font:600 8pt SS,sans-serif;margin-top:3px}
.ref span{font-weight:400;color:#555}
.fine{font-size:6.8pt;color:#555;line-height:1.3}
.wm{position:absolute;left:-10%;right:-10%;top:45%;transform:rotate(-30deg);text-align:center;font:700 20pt SS,sans-serif;color:rgba(200,0,0,.28);border:3px solid rgba(200,0,0,.28);padding:6px;pointer-events:none}
.notas div{border-bottom:1px solid #ccc;height:.38in}
"""

FIT_JS = """<script>
// Ajuste de letra (EVT-MIN-0008): sin multicolumna en modo 1 columna, y se mide alto Y ancho
// (en multicolumna lo que no cabe se va a columnas ocultas a la derecha, no hacia abajo).
const sobra=el=>el.scrollHeight>el.clientHeight+1||el.scrollWidth>el.clientWidth+1;
document.fonts.ready.then(()=>{document.querySelectorAll('.fit').forEach(el=>{const max=parseFloat(el.dataset.max||12.5),min=parseFloat(el.dataset.min||9);
let fs=max;el.style.columnCount='';el.style.fontSize=fs+'pt';
while(sobra(el)&&fs>min){fs-=0.25;el.style.fontSize=fs+'pt'}
if(sobra(el)){el.style.columnCount=2;el.style.columnFill='auto';fs=max;el.style.fontSize=fs+'pt';
while(sobra(el)&&fs>min){fs-=0.25;el.style.fontSize=fs+'pt'}}
if(sobra(el))el.classList.add('overflow');el.dataset.final=fs;el.dataset.cols=el.style.columnCount||1});document.body.dataset.ready=1});
</script>"""

def doc(title, css, body):
    return f'<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>{esc(title)}</title><style>{CSS_BASE}{css}</style></head><body>{body}{FIT_JS}</body></html>'

# ---------- CUADERNILLO media carta (8 págs, orden de lectura) ----------
def cuadernillo(v):
    S = CANC; VV = D["versiculos"]
    css = f"""
    @page{{size:5.5in 8.5in}}
    .pg{{width:5.5in;height:8.5in;position:relative;overflow:hidden;page-break-after:always;padding:.42in .42in .5in}}
    .pg.odd{{padding-left:.36in;padding-right:.46in}} .pg.even{{padding-left:.46in;padding-right:.36in}}
    .band{{position:absolute;left:.22in;right:.22in;top:.22in;height:.55in;border-radius:8px;overflow:hidden}}
    .folio{{position:absolute;bottom:.25in;left:0;right:0;text-align:center;font-size:7pt;color:#777}}
    .cover .art{{position:absolute;inset:.22in;border-radius:14px;overflow:hidden}}
    .cover .card{{position:absolute;left:.55in;right:.55in;bottom:.6in;background:rgba(255,255,255,.93);border-radius:12px;padding:.22in .2in .2in;text-align:center;box-shadow:0 2px 10px rgba(0,0,0,.12)}}
    .cover .script{{font-size:30pt;color:{v['acc']};line-height:1}}
    .cover h1{{font-size:40pt;color:{v['ink']}}}
    .cover .sub{{font:600 10pt SS;letter-spacing:2px;text-transform:uppercase;color:#555;margin:.06in 0 .1in}}
    .cover .meta{{font-size:10pt;line-height:1.4}}
    .cover .meta b{{color:{v['ink']}}}
    .song{{position:absolute;top:.95in;left:inherit;right:inherit;bottom:.55in}}
    .pg .song{{left:.46in;right:.42in}}
    .sn{{font:700 30pt CG,serif;line-height:.8;float:left;margin-right:.1in}}
    .song h2{{font-size:22pt}}
    .by{{font-size:8pt;color:#666;margin:.03in 0 .14in}}
    .lyr{{position:absolute;top:.62in;bottom:0;left:0;right:0;overflow:hidden;line-height:1.3;column-gap:.25in}}
    .overflow{{outline:2px dashed red}}
    .idx li{{font:600 12pt SS;margin:.05in 0}}
    .idx{{padding-left:.2in}}
    h3{{font-size:20pt;color:{v['ink']};margin:.85in 0 .12in}}
    """
    def pg(n, inner, band=True, cls=""):
        side = "odd" if n % 2 else "even"
        b = f'<div class="band">{art(v, 460, 52, "band", n)}</div>' if band else ""
        f = f'<div class="folio">{n}</div>' if band else ""
        return f'<section class="pg {side} {cls}">{b}{inner}{f}</section>'
    pages = []
    pages.append(pg(1, f'<div class="art">{art(v, 490, 770, "cover", 1)}</div><div class="card"><div class="script">{esc(E["grupo"])}</div><h1>{esc(E["titulo"])}</h1><div class="sub">Cancionero</div><div class="meta"><b>{esc(E["lugar"])}</b><br>{esc(E["fecha"])} · {esc(E["hora"])}</div></div>', False, "cover"))
    lc = next(x for x in VV if x["id"] == "lc211")
    pages.append(pg(2, f'<h3>Bienvenidas</h3><p style="font-size:11pt;line-height:1.45">Gracias por acompañarnos en esta posada. Las letras están escritas una sola vez: cuando una parte se repite, se vuelve a cantar el mismo bloque.</p><h3 style="margin-top:.25in">Canciones</h3><ol class="idx">{"".join(f"<li>{esc(c["titulo"])} <span style=\'font-weight:400;color:#666\'>· pág. {c["n"] + 2}</span></li>" for c in S)}</ol><div style="margin-top:.35in">{verse(lc, v)}</div>'))
    for k, c in enumerate(S):
        pages.append(pg(3 + k, song(c, v).replace('class="lyr"', 'class="lyr fit" data-max="12.5" data-min="9.5"')))
    vs = "".join(verse(x, v) for x in VV if x["id"] != "lc211")
    pages.append(pg(3 + len(S), f'<h3>Versículos</h3>{vs}<p class="fine">Cada cita indica su versión. En la versión digital puedes cambiarla.</p>'))
    while len(pages) < 7:
        pages.append(pg(len(pages) + 1, '<h3>Notas</h3><div class="notas">' + '<div></div>' * 14 + '</div>'))
    fuentes = "".join(f'<li>{esc(c["titulo"])} — {esc(c["interprete"])}{(" · " + esc(c["fuente"].replace("https://", ""))) if c["fuente"] else ""}</li>' for c in S)
    pages.append(pg(8, f'<h3 style="text-align:center">Cancionero en tu celular</h3>{qrbox(2.1, v)}<div style="height:.25in"></div><p class="fine"><b>Fuentes de las letras:</b></p><ol class="fine" style="padding-left:.18in;margin-top:2px">{fuentes}</ol><p class="fine">Las letras de las canciones pertenecen a sus autores. Uso para canto congregacional sin fines de lucro. Diseño: variante {v["id"]} «{esc(v["nombre"])}».</p>'))
    return doc(f"Cuadernillo {v['id']}", css, "".join(pages))

# ---------- SEPARADORES (5 por hoja carta, uno por variante) ----------
def separadores():
    VV = D["versiculos"]
    order = ["lc211", "mc1124", "sal1473", "sal5917", "ro1513"]
    css = """
    @page{size:8.5in 11in}
    .sheet{width:8.5in;height:11in;position:relative;padding:.5in .2in}
    .row{display:flex;gap:.15in;justify-content:center}
    .bm{width:1.5in;height:8in;border:1px solid #ccc;border-radius:10px;overflow:hidden;position:relative;background:#fff}
    .bm .art{height:2.1in}
    .bm .in{padding:.12in .12in}
    .bm .script{font-size:15pt;text-align:center;line-height:1}
    .bm h2{font-size:14pt;text-align:center;margin-bottom:.12in}
    .bm q{font-size:11pt}
    .bm .ref{font-size:7pt}
    .bm .qwrap{position:absolute;bottom:.14in;left:0;right:0}
    .bm .qr{width:.95in;padding:3px;border-width:1.5px}
    .bm .qrcap{font-size:5.4pt;padding:0 .05in}
    .hole{position:absolute;top:.12in;left:50%;width:.16in;height:.16in;margin-left:-.08in;border-radius:50%;background:#fff;border:1px dashed #999}
    .note{position:absolute;bottom:.35in;left:.4in;right:.4in;font-size:7.5pt;color:#666;text-align:center}
    .cut{position:absolute;top:.3in;bottom:2.4in;border-left:1px dashed #bbb}
    """
    items = []
    for k, vid in enumerate(order):
        v = V[k]; vv = next(x for x in VV if x["id"] == vid)
        items.append(f'<div class="bm"><div class="art">{art(v, 144, 202, "strip", 7 + k)}</div><div class="hole"></div><div class="in"><div class="script" style="color:{v["acc"]}">{esc(E["grupo"])}</div><h2 style="color:{v["ink"]}">{esc(E["titulo"])} 2026</h2>{verse(vv, v)}</div><div class="qwrap">{qrbox(0.95, v)}</div></div>')
    body = f'<section class="sheet"><div class="row">{"".join(items)}</div><div class="note">Recorta por el contorno de cada separador (1.5 × 8 in). Opcional: perfora el círculo y agrega un listón. Variantes V1–V5 de izquierda a derecha.</div></section>'
    return doc("Separadores", css, body)

# ---------- TRÍPTICO carta (exterior + interior) ----------
W_FLAP, W_P = 3.625, 3.6875
def triptico(v, modo="a"):
    S = CANC; VV = D["versiculos"]
    css = f"""
    @page{{size:11in 8.5in}}
    .side{{width:11in;height:8.5in;display:flex;page-break-after:always}}
    .p{{height:8.5in;position:relative;overflow:hidden;padding:.85in .3in .35in}}
    .flap{{width:{W_FLAP}in}} .std{{width:{W_P}in}}
    .p+.p{{border-left:1px dotted #e3e3e3}}
    .band{{position:absolute;left:.2in;right:.2in;top:.2in;height:.5in;border-radius:7px;overflow:hidden}}
    .cover{{padding:0}}
    .cover .art{{position:absolute;inset:.22in;border-radius:12px;overflow:hidden}}
    .cover .card{{position:absolute;left:.35in;right:.35in;bottom:.55in;background:rgba(255,255,255,.93);border-radius:10px;padding:.18in .14in;text-align:center;box-shadow:0 2px 10px rgba(0,0,0,.12)}}
    .cover .script{{font-size:24pt;color:{v['acc']};line-height:1}}
    .cover h1{{font-size:31pt;color:{v['ink']}}}
    .cover .sub{{font:600 8pt SS;letter-spacing:2px;text-transform:uppercase;color:#555;margin:.05in 0 .08in}}
    .cover .meta{{font-size:9pt;line-height:1.35}}
    .song{{position:absolute;top:.85in;left:.3in;right:.3in;bottom:.35in}}
    .sn{{font:700 24pt CG,serif;line-height:.8;float:left;margin-right:.08in}}
    .song h2{{font-size:17pt}}
    .by{{font-size:7pt;color:#666;margin:.03in 0 .1in}}
    .lyr{{position:absolute;top:.5in;bottom:0;left:0;right:0;overflow:hidden;line-height:1.28;column-gap:.18in}}
    .overflow{{outline:2px dashed red}}
    h3{{font-size:17pt;color:{v['ink']};margin:0 0 .1in}}
    .steps{{padding-left:.18in;font-size:9.5pt;line-height:1.4}} .steps li{{margin-bottom:.06in}}
    .idx{{padding-left:.18in;font:600 10.5pt SS}}
    """
    band = lambda n: f'<div class="band">{art(v, 330, 48, "band", n)}</div>'
    cover = f'<div class="p std cover"><div class="art">{art(v, 330, 770, "cover", 2)}</div><div class="card"><div class="script">{esc(E["grupo"])}</div><h1>{esc(E["titulo"])}</h1><div class="sub">{"Cancionero" if modo == "a" else "Cantos y versículos"}</div><div class="meta"><b style="color:{v["ink"]}">{esc(E["lugar"])}</b><br>{esc(E["fecha"])}<br>{esc(E["hora"])}</div></div></div>'
    fuentes = "".join(f'<li>{esc(c["titulo"])} — {esc(c["interprete"])}</li>' for c in S)
    vsel = [x for x in VV if x["id"] != "lc211"]
    lc = next(x for x in VV if x["id"] == "lc211")
    if modo == "a":
        fit = lambda c: song(c, v).replace('class="lyr"', 'class="lyr fit" data-max="11" data-min="8.5"')
        pan = [fit(c) for c in S] + [f'<h3>Versículos</h3>{"".join(verse(x, v) for x in vsel[:3])}']
        while len(pan) < 4:
            pan.append('<h3>Notas</h3><div class="notas">' + '<div></div>' * 14 + '</div>')
        back = f'<div class="p std">{band(3)}<h3 style="text-align:center">Cancionero en tu celular</h3>{qrbox(1.7, v)}<div style="height:.2in"></div>{verse(vsel[3], v)}<p class="fine"><b>Fuentes:</b> letras en LaCuerda.net (ver versión digital).</p><ol class="fine" style="padding-left:.16in">{fuentes}</ol><p class="fine">Las letras pertenecen a sus autores. Uso congregacional sin fines de lucro.</p></div>'
        outside = f'<div class="side"><div class="p flap">{band(1)}{pan[0]}</div>{back}{cover}</div>'
        inside = f'<div class="side"><div class="p std">{band(4)}{pan[1]}</div><div class="p std">{band(5)}{pan[2]}</div><div class="p flap">{band(6)}{pan[3]}</div></div>'
    else:
        flap = f'<div class="p flap">{band(1)}<h3>Versículos</h3>{"".join(verse(x, v) for x in vsel[:2])}</div>'
        back = f'<div class="p std">{band(3)}<h3>Versículos</h3>{"".join(verse(x, v) for x in vsel[2:])}<div style="margin-top:.25in">{qrbox(1.1, v)}</div><p class="fine" style="margin-top:.2in">Fuentes de las letras: LaCuerda.net. Las letras pertenecen a sus autores. Uso congregacional sin fines de lucro.</p></div>'
        outside = f'<div class="side">{flap}{back}{cover}</div>'
        p1 = f'<div class="p std">{band(4)}<h3>Bienvenidas</h3><p style="font-size:10pt;line-height:1.45">Esta noche cantaremos juntas. Las letras completas, en letra grande y con modo noche, están en tu celular.</p>{verse(lc, v)}<h3 style="margin-top:.2in">Canciones</h3><ol class="idx">{"".join(f"<li>{esc(c["titulo"])}</li>" for c in S)}</ol></div>'
        p2 = f'<div class="p std" style="text-align:center">{band(5)}<h3>Escanea aquí</h3><p style="font-size:9.5pt;margin:0 0 .15in">Letras de las {len(S)} canciones</p>{qrbox(2.6, v)}</div>'
        p3 = f'<div class="p flap">{band(6)}<h3>Cómo abrirlo</h3><ol class="steps"><li>Abre la <b>cámara</b> del celular.</li><li>Apunta al código, sin tocar el botón de foto.</li><li>Toca el aviso con la liga que aparece.</li><li>Elige la canción; usa <b>A+</b> para agrandar la letra y <b>Modo noche</b> si hay poca luz.</li><li>¿Sin cámara o sin datos? Comparte el celular con quien esté a tu lado.</li></ol></div>'
        inside = f'<div class="side">{p1}{p2}{p3}</div>'
    return doc(f"Triptico {modo} {v['id']}", css, outside + inside)

if __name__ == "__main__":
    assert URL.startswith("https://"), "Falta urlPublica en datos.js o SITE_URL"
    if MUESTRA:
        print("AVISO: estas canciones aún tienen TEXTO DE MUESTRA y salen marcadas 'NO IMPRIMIR':", ", ".join(MUESTRA))
    out = ROOT / "html"; out.mkdir(exist_ok=True)
    for v in V:
        (out / f"cuadernillo_{v['id']}.html").write_text(cuadernillo(v))
        (out / f"triptico_a_{v['id']}.html").write_text(triptico(v, "a"))
        (out / f"triptico_c_{v['id']}.html").write_text(triptico(v, "c"))
    (out / "separadores.html").write_text(separadores())
    print("ok", len(list(out.glob("*.html"))))

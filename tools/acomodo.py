"""acomodo.py · Misma lógica que acomodo.js (ECO-MIN-0010). Si cambias una, cambia la otra
y corre tools/probar_acomodo.py: ambas deben dar exactamente el mismo resultado."""
import re, unicodedata

VOC = re.compile(r"^((oh|uh|ah|eh|o+h|u+h|yeah|hey|na|la|uo+)[\s,.!¡?¿-]*)+$", re.I)
ETIQ = re.compile(r"^#?\s*(coro|estrofa|verso|pre-?coro|puente|final|intro|outro|estribillo|interludio|orden)\b[^a-z]{0,8}\s*(\d+|[ivx]+)?\s*:?\s*$", re.I)
X = re.compile(r" \(×(\d+)\)$")
SEP = "\u0001"
ORDEN = re.compile(r"^#?\s*(orden|secuencia)\b\s*[:：.\-–—]?\s*(.*)$", re.I)


def sin_num(t):
    return re.sub(r"^\s*\d+\s*[.)\-–:]?\s*", "", t)


def norm(s):
    s = "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn").lower()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", " ", s)).strip()


def limpiar(lineas, rep):
    out = []
    for l in lineas:
        t = l.replace("\t", " ").strip()
        if not t:
            out.append(""); continue
        if ETIQ.match(t):
            rep["etiquetas"] += 1; out.append(""); continue
        if re.match(r"^\(.*\)$", t):
            rep["ecos"] += 1; continue
        t2 = re.sub(r"\s+", " ", re.sub(r"\s*\([^)]*\)\s*", " ", t)).strip()
        if t2 != t:
            rep["ecos"] += 1; t = t2
        if not t:
            continue
        if VOC.match(t):
            rep["vocalizaciones"] += 1; continue
        out.append(t)
    return out


def colapsar(lineas, rep):
    out = []
    for t in lineas:
        last = out[-1] if out else None
        if t != "" and last and last != "" and norm(X.sub("", last)) == norm(t):
            m = X.search(last); n = int(m.group(1)) + 1 if m else 2
            out[-1] = X.sub("", last) + f" (×{n})"; rep["lineasJuntadas"] += 1
        else:
            out.append(t)
    return out


def detectar(L):
    seq = [{"t": t, "k": norm(t)} for t in L]
    bloques = []
    while True:
        n = len(seq); best = None
        ln = n // 2
        while ln >= 2 and not best:
            vistos = {}
            for i in range(0, n - ln + 1):
                ks = []; ok = True
                for j in range(i, i + ln):
                    if "b" in seq[j]:
                        ok = False; break
                    ks.append(seq[j]["k"])
                if not ok:
                    continue
                arr = vistos.setdefault(SEP.join(ks), [])
                if not arr or i >= arr[-1] + ln:
                    arr.append(i)
            for pos in vistos.values():
                if len(pos) >= 2:
                    best = (ln, pos); break
            ln -= 1
        if not best:
            break
        ln, pos = best
        bid = len(bloques)
        bloques.append([x["t"] for x in seq[pos[0]:pos[0] + ln]])
        for p in reversed(pos):
            seq[p:p + ln] = [{"b": bid}]
    orden, tmp = [], []
    def cierra():
        nonlocal tmp
        if tmp:
            bloques.append(tmp); orden.append(len(bloques) - 1); tmp = []
    for x in seq:
        if "b" in x:
            cierra(); orden.append(x["b"])
        else:
            tmp.append(x["t"])
    cierra()
    return bloques, orden


def por_parrafos(L):
    parrafos, cur = [], []
    for t in L:
        if t == "":
            if cur: parrafos.append(cur)
            cur = []
        else:
            cur.append(t)
    if cur: parrafos.append(cur)
    bloques, claves, orden = [], [], []
    clave = lambda b: SEP.join(norm(x) for x in b)
    for p in parrafos:
        k = clave(p)
        if k in claves:
            orden.append(claves.index(k)); continue
        base = -1
        for j, kb in enumerate(claves):
            if len(bloques[j]) < len(p) and k.startswith(kb + SEP):
                base = j; break
        if base >= 0:
            orden.append(base)
            extra = p[len(bloques[base]):]; ke = clave(extra)
            if ke in claves:
                i = claves.index(ke)
            else:
                bloques.append(extra); claves.append(ke); i = len(bloques) - 1
            orden.append(i)
        else:
            bloques.append(p); claves.append(k); orden.append(len(bloques) - 1)
    return bloques, orden


def nombrar(bloques, orden):
    veces = [sum(1 for k, x in enumerate(orden) if x == i and (k == 0 or orden[k - 1] != i)) for i in range(len(bloques))]
    coro = -1
    for i, v in enumerate(veces):
        if v >= 2 and (coro < 0 or v > veces[coro] or (v == veces[coro] and len(bloques[i]) > len(bloques[coro]))):
            coro = i
    nombres = [None] * len(bloques); e = 0; p = 0
    idx = sorted(range(len(bloques)), key=lambda i: orden.index(i))
    ultimo = orden[-1]
    for i in idx:
        if i == coro:
            nombres[i] = "Coro"
        elif veces[i] >= 2:
            antes = sum(1 for k, x in enumerate(orden) if x == i and k + 1 < len(orden) and orden[k + 1] == coro)
            if antes >= veces[i] / 2 and coro >= 0:
                if p:
                    p += 1; nombres[i] = f"Precoro {p}"
                else:
                    p += 1; nombres[i] = "Precoro"
            else:
                p += 1; nombres[i] = f"Estribillo {p}"
        elif i == ultimo and len(bloques[i]) <= 3 and len(orden) > 1:
            nombres[i] = "Final"
        else:
            e += 1; nombres[i] = f"Estrofa {e}"
    if e == 1:
        nombres = ["Estrofa" if n == "Estrofa 1" else n for n in nombres]
    return nombres, idx


def es_acomodado(L):
    t = [x.strip() for x in L if x.strip()]
    return any(ORDEN.match(x) for x in t) and sum(1 for x in t if ETIQ.match(x) and not ORDEN.match(x)) >= 2


def formatear(L, titulo, rep):
    """Texto YA acomodado: solo convierte el formato (no quita, junta ni reordena nada)."""
    bloques, cur = [], None
    for raw in L:
        t = raw.replace("\t", " ").strip()
        if not t:
            continue
        if titulo and norm(sin_num(t)) == norm(titulo):
            rep["etiquetas"] += 1; continue
        m = ORDEN.match(t)
        if m:
            cur = {"n": "Orden", "l": [m.group(2)] if m.group(2) else []}; bloques.append(cur); continue
        if ETIQ.match(t):
            n = re.sub(r"\s*:\s*$", "", re.sub(r"^#\s*", "", t))
            cur = {"n": n[:1].upper() + n[1:], "l": []}; bloques.append(cur); continue
        if cur is None:
            cur = {"n": "", "l": []}; bloques.append(cur)
        cur["l"].append(t)
    return "\n\n".join((f"# {b['n']}\n" if b["n"] else "") + "\n".join(b["l"]) for b in bloques if b["l"] or b["n"])


def acomodar(texto, titulo=None):
    rep = dict(modo="acomodo", lineasEntrada=0, ecos=0, vocalizaciones=0, etiquetas=0, lineasJuntadas=0, bloquesRepetidosQuitados=0, lineasSalida=0)
    crudas = texto.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    rep["lineasEntrada"] = sum(1 for x in crudas if x.strip())
    if es_acomodado(crudas):
        rep["modo"] = "formato"
        salida = formatear(crudas, titulo, rep)
        rep["lineasSalida"] = sum(1 for x in salida.split("\n") if x.strip())
        return salida, rep
    L = colapsar(limpiar(crudas, rep), rep)
    while L and L[0] == "": L.pop(0)
    while L and L[-1] == "": L.pop()
    if "" in L:
        bloques, orden = por_parrafos(L)
    else:
        bloques, orden = detectar([x for x in L if x != ""])
    rep["bloquesRepetidosQuitados"] = len(orden) - len(bloques)
    nombres, idx = nombrar(bloques, orden)
    sec = []
    for i in orden:
        if sec and sec[-1][0] == i: sec[-1][1] += 1
        else: sec.append([i, 1])
    linea_orden = " · ".join(nombres[i] + (f" ×{n}" if n > 1 else "") for i, n in sec)
    partes = []
    if len(bloques) > 1:
        partes.append("# Orden\n" + linea_orden)
    for i in idx:
        partes.append(f"# {nombres[i]}\n" + "\n".join(bloques[i]))
    salida = "\n\n".join(partes)
    rep["lineasSalida"] = sum(1 for x in salida.split("\n") if x.strip())
    return salida, rep

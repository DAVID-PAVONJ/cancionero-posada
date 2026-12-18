// acomodo.js · Acomoda una letra pegada en bloques, sin repeticiones (ECO-MIN-0009).
// La misma lógica existe en tools/acomodo.py (ECO-MIN-0010); ambas deben dar el mismo resultado.
// Reglas: quita ecos entre paréntesis y vocalizaciones; junta líneas iguales seguidas "(×N)";
// cada bloque se escribe una sola vez; agrega "# Orden" con la secuencia para cantar.
(function (g) {
  const norm = s => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase()
    .replace(/[^a-z0-9 ]+/g, " ").replace(/\s+/g, " ").trim();
  const VOC = /^((oh|uh|ah|eh|o+h|u+h|yeah|hey|na|la|uo+)[\s,.!¡?¿-]*)+$/i;
  const ETIQ = /^#?\s*(coro|estrofa|verso|pre-?coro|puente|final|intro|outro|estribillo|interludio|orden)\b[^a-z]{0,8}\s*(\d+|[ivx]+)?\s*:?\s*$/i;
  const X = / \(×(\d+)\)$/;
  const ORDEN = /^#?\s*(orden|secuencia)\b\s*[:：.\-–—]?\s*(.*)$/i;
  const sinNum = t => t.replace(/^\s*\d+\s*[.)\-–:]?\s*/, "");

  // Texto YA acomodado (trae línea "Orden" y encabezados de sección): solo se convierte el formato.
  // No se quita, junta ni reordena nada. Se descarta solo la línea del título si coincide.
  function esAcomodado(L) {
    const t = L.map(x => x.trim()).filter(Boolean);
    return t.some(x => ORDEN.test(x)) && t.filter(x => ETIQ.test(x) && !ORDEN.test(x)).length >= 2;
  }
  function formatear(L, titulo, rep) {
    const bloques = []; let cur = null;
    for (const raw of L) {
      const t = raw.replace(/\t/g, " ").trim();
      if (!t) continue;
      if (titulo && norm(sinNum(t)) === norm(titulo)) { rep.etiquetas++; continue; }
      const m = t.match(ORDEN);
      if (m) { cur = { n: "Orden", l: m[2] ? [m[2]] : [] }; bloques.push(cur); continue; }
      if (ETIQ.test(t)) {
        const n = t.replace(/^#\s*/, "").replace(/\s*:\s*$/, "");
        cur = { n: n.charAt(0).toUpperCase() + n.slice(1), l: [] }; bloques.push(cur); continue;
      }
      if (!cur) { cur = { n: "", l: [] }; bloques.push(cur); }
      cur.l.push(t);
    }
    return bloques.filter(b => b.l.length || b.n).map(b => (b.n ? `# ${b.n}\n` : "") + b.l.join("\n")).join("\n\n");
  }

  function limpiar(lineas, rep) {
    const out = [];
    for (const l of lineas) {
      let t = l.replace(/\t/g, " ").trim();
      if (!t) { out.push(""); continue; }
      if (ETIQ.test(t)) { rep.etiquetas++; out.push(""); continue; }
      if (/^\(.*\)$/.test(t)) { rep.ecos++; continue; }
      const t2 = t.replace(/\s*\([^)]*\)\s*/g, " ").replace(/\s+/g, " ").trim();
      if (t2 !== t) { rep.ecos++; t = t2; }
      if (!t) continue;
      if (VOC.test(t)) { rep.vocalizaciones++; continue; }
      out.push(t);
    }
    return out;
  }

  function colapsar(lineas, rep) {
    const out = [];
    for (const t of lineas) {
      const last = out[out.length - 1];
      if (t !== "" && last && last !== "" && norm(last.replace(X, "")) === norm(t)) {
        const m = last.match(X); const n = m ? +m[1] + 1 : 2;
        out[out.length - 1] = last.replace(X, "") + ` (×${n})`; rep.lineasJuntadas++;
      } else out.push(t);
    }
    return out;
  }

  // Sin líneas vacías: detecta tramos repetidos (el más largo primero) y los convierte en bloques.
  function detectar(L) {
    let seq = L.map(t => ({ t, k: norm(t) }));
    const bloques = [];
    for (;;) {
      const n = seq.length; let best = null;
      for (let len = Math.floor(n / 2); len >= 2 && !best; len--) {
        const vistos = new Map();
        for (let i = 0; i + len <= n; i++) {
          let ok = true; const ks = [];
          for (let j = i; j < i + len; j++) { if (seq[j].b !== undefined) { ok = false; break; } ks.push(seq[j].k); }
          if (!ok) continue;
          const key = ks.join("\u0001");
          if (!vistos.has(key)) vistos.set(key, []);
          const arr = vistos.get(key);
          if (!arr.length || i >= arr[arr.length - 1] + len) arr.push(i);
        }
        for (const pos of vistos.values()) if (pos.length >= 2) { best = { len, pos }; break; }
      }
      if (!best) break;
      const id = bloques.length;
      bloques.push(seq.slice(best.pos[0], best.pos[0] + best.len).map(x => x.t));
      for (const p of best.pos.slice().reverse()) seq.splice(p, best.len, { b: id });
    }
    // agrupa líneas sueltas consecutivas como bloques únicos
    const orden = []; let tmp = [];
    const cierra = () => { if (tmp.length) { bloques.push(tmp); orden.push(bloques.length - 1); tmp = []; } };
    for (const x of seq) { if (x.b !== undefined) { cierra(); orden.push(x.b); } else tmp.push(x.t); }
    cierra();
    return { bloques, orden };
  }

  // Con líneas vacías: cada párrafo es un bloque; iguales se escriben una vez;
  // si un párrafo repite otro y agrega líneas al final, solo se escriben las líneas nuevas.
  function porParrafos(L) {
    const parrafos = []; let cur = [];
    for (const t of L) { if (t === "") { if (cur.length) parrafos.push(cur); cur = []; } else cur.push(t); }
    if (cur.length) parrafos.push(cur);
    const bloques = [], claves = [], orden = [];
    const clave = b => b.map(norm).join("\u0001");
    for (const p of parrafos) {
      const k = clave(p); let i = claves.indexOf(k);
      if (i >= 0) { orden.push(i); continue; }
      let base = -1;
      for (let j = 0; j < bloques.length; j++) {
        const kb = claves[j];
        if (bloques[j].length < p.length && k.startsWith(kb + "\u0001")) { base = j; break; }
      }
      if (base >= 0) {
        orden.push(base);
        const extra = p.slice(bloques[base].length), ke = clave(extra);
        i = claves.indexOf(ke);
        if (i < 0) { bloques.push(extra); claves.push(ke); i = bloques.length - 1; }
        orden.push(i);
      } else { bloques.push(p); claves.push(k); orden.push(bloques.length - 1); }
    }
    return { bloques, orden };
  }

  function nombrar(bloques, orden) {
    // "veces" cuenta apariciones separadas: un bloque repetido seguido (A A) cuenta 1 (estrofa que se repite)
    const veces = bloques.map((_, i) => orden.filter((x, k) => x === i && orden[k - 1] !== i).length);
    let coro = -1;
    veces.forEach((v, i) => { if (v >= 2 && (coro < 0 || v > veces[coro] || (v === veces[coro] && bloques[i].length > bloques[coro].length))) coro = i; });
    const nombres = []; let e = 0, p = 0;
    const primera = i => orden.indexOf(i);
    const idx = bloques.map((_, i) => i).sort((a, b) => primera(a) - primera(b));
    const ultimo = orden[orden.length - 1];
    for (const i of idx) {
      if (i === coro) nombres[i] = "Coro";
      else if (veces[i] >= 2) {
        const antes = orden.filter((x, k) => x === i && orden[k + 1] === coro).length;
        nombres[i] = antes >= veces[i] / 2 && coro >= 0 ? (p++ ? `Precoro ${p}` : "Precoro") : `Estribillo ${++p}`;
      } else if (i === ultimo && bloques[i].length <= 3 && orden.length > 1) nombres[i] = "Final";
      else nombres[i] = `Estrofa ${++e}`;
    }
    if (e === 1) for (const i of idx) if (nombres[i] === "Estrofa 1") nombres[i] = "Estrofa";
    return { nombres, idx };
  }

  function acomodar(texto, titulo) {
    const rep = { modo: "acomodo", lineasEntrada: 0, ecos: 0, vocalizaciones: 0, etiquetas: 0, lineasJuntadas: 0, bloquesRepetidosQuitados: 0, lineasSalida: 0 };
    const crudas = texto.replace(/\r\n?/g, "\n").split("\n");
    rep.lineasEntrada = crudas.filter(x => x.trim()).length;
    if (esAcomodado(crudas)) {
      rep.modo = "formato";
      const salida = formatear(crudas, titulo, rep);
      rep.lineasSalida = salida.split("\n").filter(x => x.trim()).length;
      return { texto: salida, reporte: rep };
    }
    let L = colapsar(limpiar(crudas, rep), rep);
    while (L.length && L[0] === "") L.shift();
    while (L.length && L[L.length - 1] === "") L.pop();
    const hayParrafos = L.includes("");
    const { bloques, orden } = hayParrafos ? porParrafos(L) : detectar(L.filter(x => x !== ""));
    rep.bloquesRepetidosQuitados = orden.length - bloques.length;
    const { nombres, idx } = nombrar(bloques, orden);
    const sec = []; for (const i of orden) {
      const last = sec[sec.length - 1];
      if (last && last.i === i) last.n++; else sec.push({ i, n: 1 });
    }
    const lineaOrden = sec.map(s => nombres[s.i] + (s.n > 1 ? ` ×${s.n}` : "")).join(" · ");
    const partes = [];
    if (bloques.length > 1) partes.push("# Orden\n" + lineaOrden);
    for (const i of idx) partes.push(`# ${nombres[i]}\n` + bloques[i].join("\n"));
    const salida = partes.join("\n\n");
    rep.lineasSalida = salida.split("\n").filter(x => x.trim()).length;
    return { texto: salida, reporte: rep };
  }

  g.Acomodo = { acomodar, norm };
  if (typeof module !== "undefined") module.exports = g.Acomodo;
})(typeof window !== "undefined" ? window : globalThis);

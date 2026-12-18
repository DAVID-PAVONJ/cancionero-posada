# Cancionero · Posada Navideña 2026 (ECO-MIN-0005)

Sitio web instalable (PWA) + generador automático de impresos. **Una sola fuente: `datos.js`.**
Cada vez que cambias `datos.js` en GitHub, en 1–2 minutos se actualizan solos:
- el cancionero digital: `https://david-pavonj.github.io/cancionero-posada/`
- los 21 PDF para imprimir: `https://david-pavonj.github.io/cancionero-posada/impresos/`
- el QR de todos los impresos (apunta siempre a la dirección de GitHub Pages)

## Puesta en marcha (una sola vez, ~10 min, desde el navegador)
1. GitHub › **New repository** › nombre exacto `cancionero-posada` › **Public** › Create.
   (GitHub Pages gratis requiere repositorio público. Si usas otro nombre, la dirección y el QR cambian solos.)
2. **Add file › Upload files** › arrastra TODO el contenido de esta carpeta (excepto `.github`) › Commit.
3. **Add file › Create new file** › escribe la ruta `.github/workflows/pages.yml` › pega el contenido del archivo
   `pages.yml` incluido en esta carpeta › Commit. (Así no se pierde la carpeta oculta `.github`).
4. **Settings › Pages › Build and deployment › Source: GitHub Actions**.
5. Pestaña **Actions**: espera la palomita verde ✓ (~2 min). Abre la dirección de arriba en el celular.

## Pegar las letras (lo haces tú)
1. Abre el cancionero › botón **Editar** › pega la letra de cada canción en su cuadro:
   - cada bloque **una sola vez** (sin repetir coros ni ecos entre paréntesis);
   - una línea vacía entre bloques; primera línea del bloque `# Coro`, `# Estrofa 1`, `# Precoro`, `# Final`…
   - **Guardar en este teléfono** para revisar cómo queda.
2. Abajo: **Copiar datos.js completo**.
3. En GitHub abre `datos.js` › lápiz ✎ › selecciona todo › pega › **Commit changes**.
4. Espera el ✓ en Actions → página y PDF actualizados.

## Probar en tu PC (opcional)
`npm install && pip install qrcode pypdf && SITE_URL=https://david-pavonj.github.io/cancionero-posada/ bash tools/build_all.sh`
(requiere Node, Python 3 y Google Chrome). Resultado en `_site/`.

## Escalabilidad (siguiente fase)
- Un `datos.js` por evento (`eventos/2026-posada.js`) con la misma plantilla.
- Integrar al tablero ECOS-CONSOLA como módulo de la categoría MIN.
- Dominio propio: los QR quedan permanentes aunque cambie el alojamiento.

Licencia de letras: pertenecen a sus autores; uso congregacional sin fines de lucro. Verifica si tu iglesia cuenta con licencia para reproducir letras.

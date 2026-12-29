// Muros, fachadas, vallas y árboles de la zona de fuera que están de pie DENTRO de la calzada que pisa el coche.
// Usa el propio cálculo del juego (anillo_nucleo.ts, «losa»), no el eje de red.json: fuera, el eje no va por el medio de la calle.
//   node muros_fuera.mjs VERSION SALIDA.json
import { readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import path from 'node:path'; import { fileURLToPath, pathToFileURL } from 'node:url';
// el cálculo es el del juego (JUEGO_DIR, o drive-your-tesla al lado de esta carpeta), y la versión, una de listo\ (la monta mundo/publica_barrio.py)
const RAIZ = path.join(path.dirname(fileURLToPath(import.meta.url)), '../..'), JUEGO = process.env.JUEGO_DIR ?? path.join(RAIZ, '../drive-your-tesla');
const { aparte } = await import(pathToFileURL(path.join(JUEGO, 'src/barrio/anillo_nucleo.ts')).href);
const [ver, sal] = process.argv.slice(2), B = path.join(RAIZ, 'listo', ver, 'barrio') + '/', NB = 1001, LADO = 250;
const T = { u8: Uint8Array, u16: Uint16Array, f32: Float32Array, u32: Uint32Array, i32: Int32Array };
const lee = f => { const b = readFileSync(f), k = b.readUInt32LE(4), h = JSON.parse(b.subarray(8, 8 + k).toString('utf8')), o = {}; const lista = Object.entries(h.arrays); for (const [n, a] of lista) { let q = b.subarray(8 + k + a.offset, 8 + k + a.offset + a.bytes); if (a.codec === 'gz') q = gunzipSync(q); o[n] = new Uint8Array(q); } return { meta: h.meta, o }; };
const ind = JSON.parse(readFileSync(B + 'indice_lejos.json', 'utf8')), malos = [], t0 = Date.now(); let nm = 0, no = 0, nt = 0, mal = 0;
const CL = ['muro', 'valla', 'fachada', 'coche'];
for (const f of readdirSync(B + 'anillo_suelo').filter(x => x.endsWith('.pack'))) {
  const [tx, ty] = f.slice(0, -5).split('_').map(Number); let p, r;
  try { p = lee(B + 'anillo_suelo/' + f); r = await aparte('losa', { zb: p.meta.zb, x0: tx * LADO, y0: ty * LADO, s: p.o }); } catch (e) { mal++; if (mal < 4) console.log('no se deja leer', f, String(e).slice(0, 200)); continue; }
  nt++; const { borde, muros, clase, objetos } = r, hondo = (x, y) => { const i = Math.round((x - tx * LADO) * 4), j = Math.round((y - ty * LADO) * 4); return i < 0 || j < 0 || i >= NB || j >= NB ? -9 : (128 - borde[j * NB + i]) / 100; };
  for (let k = 0; k < clase.length; k++) { nm++; const [ax, ay, bx, by] = muros.subarray(k * 5, k * 5 + 4), L = Math.hypot(bx - ax, by - ay), n = Math.max(1, Math.ceil(L / .5)); let d = 0; for (let q = 0; q < n; q++) { const t = (q + .5) / n; if (hondo(ax + (bx - ax) * t, ay + (by - ay) * t) >= 1.2) d++; } const m = d * L / n; if (m >= .8) malos.push({ x: +((ax + bx) / 2).toFixed(1), y: +((ay + by) / 2).toFixed(1), que: CL[clase[k]] ?? 'clase ' + clase[k], metros: +m.toFixed(1), a: [ax, ay, bx, by].map(v => +v.toFixed(1)) }); }
  for (let k = 0; k < objetos.length / 5; k++) { no++; const [x, y] = objetos.subarray(k * 5, k * 5 + 2), c = objetos[k * 5 + 4]; if (hondo(x, y) >= 1.2) malos.push({ x: +x.toFixed(1), y: +y.toFixed(1), que: r.tipos?.[c] ?? p.meta.tipos[c] ?? 'objeto ' + c, metros: 0 }); }
}
const g = {}; for (const q of malos) { const e = g[q.que] ??= { trozos: 0, metros: 0 }; e.trozos++; e.metros += q.metros; }
console.log(`${ver} · ${nt} teselas de fuera (${mal} sin leer) · ${nm} trozos de pared, ${no} objetos · ${((Date.now() - t0) / 1000).toFixed(0)} s`);
for (const [k, e] of Object.entries(g).sort((a, b) => b[1].metros - a[1].metros || b[1].trozos - a[1].trozos)) console.log(`   ${k.padEnd(12)} ${e.trozos} a más de 1,2 m por dentro del bordillo · ${e.metros.toFixed(0)} m`);
malos.sort((a, b) => b.metros - a.metros); writeFileSync(sal, JSON.stringify(malos)); console.log(malos.slice(0, 24).map(q => `${q.que} (${q.x}, ${q.y}) ${q.metros} m`).join(' | '));

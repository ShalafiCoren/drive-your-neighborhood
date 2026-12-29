// Abre paquetes VPK1 como los abre el navegador y los saca por la salida, tabla a tabla. Lo llama mira_secretos.py; no mira nada, solo abre.
//   node abre_packs.mjs CARPETA_DEL_JUEGO   y por la entrada, una línea por paquete: ruta[|ruta de la parte 2|…]
// Sale: por cada tabla, [u32 largo del texto][texto: "n.º de paquete \t tabla \t dtype \t codec"][u32 largo][bytes]
import fs from 'node:fs'; import path from 'node:path'; import zlib from 'node:zlib'; import readline from 'node:readline'; import { pathToFileURL } from 'node:url';
const { MeshoptDecoder: D } = await import(pathToFileURL(path.join(process.argv[2], 'node_modules/meshoptimizer/meshopt_decoder.mjs')).href); await D.ready;
const di = b => new Promise(r => process.stdout.write(b) ? r() : process.stdout.once('drain', r));
const pon = async (t, b) => { const x = Buffer.from(t), h = Buffer.alloc(4), g = Buffer.alloc(4); h.writeUInt32LE(x.length); g.writeUInt32LE(b.length); await di(Buffer.concat([h, x, g])); if (b.length) await di(Buffer.from(b.buffer, b.byteOffset, b.length)); };
function abre(e, b) {
  if (e.codec === 'raw') return b; let z; try { z = new Uint8Array(zlib.gunzipSync(b)); } catch { return b; } if (e.codec === 'gz') return z; const o = new Uint8Array(e.count * e.stride);
  if (e.codec === 'mvgz') D.decodeVertexBuffer(o, e.count, e.stride, z); else if (e.codec === 'migz') D.decodeIndexBuffer(o, e.count, e.stride, z);
  else if (e.codec === 'planos') { for (let k = 0, n = z.length / e.stride; k < e.stride; k++) for (let i = 0, v = 0; i < n; i++) o[i * e.stride + k] = v = v + z[k * n + i] & 255; } else return z;                                       /* un codificador que no conoce (el de la luz de la ciudad): sin el gzip, y se mira así */ return o;
}
let i = 0;
for await (const l of readline.createInterface({ input: process.stdin })) {
  if (!l.trim()) continue; const d = Buffer.concat(l.split('|').map(f => fs.readFileSync(f)));
  if (d.toString('latin1', 0, 4) !== 'VPK1') { await pon(`${i}\t!\tu8\traw\t{}`, d); i++; continue; }
  const n = d.readUInt32LE(4), h = JSON.parse(d.toString('utf8', 8, 8 + n)); await pon(`${i}\t#\tu8\tcabecera\t{}`, d.subarray(8, 8 + n)); let fin = 0;
  for (const [k, e] of Object.entries(h.arrays)) { await pon(`${i}\t${k}\t${e.dtype}\t${e.codec}\t${JSON.stringify(e)}`, abre(e, new Uint8Array(d.subarray(8 + n + e.offset, 8 + n + e.offset + e.bytes)))); fin = Math.max(fin, e.offset + e.bytes); }
  const resto = d.subarray(8 + n + fin); await pon(`${i}\t>\tu8\tcola\t{}`, resto); i++;                       // lo que haya después de la última tabla
}

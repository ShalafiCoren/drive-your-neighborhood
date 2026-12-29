// El juego con MIS teselas sin tocar mundo\: sirve casas\teselas\ si la hay, y todo lo demas, tal cual, del Vite del juego.
//   node servidor.mjs [--puerto 5497] [--vite 5199]      se cierra con GET /adios o a las 3 horas sin uso
//   JUEGO_DIR: la carpeta del juego (por defecto, drive-your-tesla al lado de esta)
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { spawn } from 'node:child_process'; import { fileURLToPath } from 'node:url';
const AQUI = path.dirname(fileURLToPath(import.meta.url)), CASA = path.resolve(AQUI, '..'), JUEGO = path.resolve(process.env.JUEGO_DIR ?? path.join(CASA, '../drive-your-tesla')), arg = (n, si) => { const i = process.argv.indexOf('--' + n); return i > 0 ? process.argv[i + 1] : si; };
const PUERTO = Number(arg('puerto', 5497)); let WEB = Number(arg('vite', 5199)), mio = null, ultimo = Date.now();
const vivo = async p => { try { return (await fetch(`http://127.0.0.1:${p}/calle.html`, { signal: AbortSignal.timeout(4000) })).ok; } catch { return false; } };
async function vite() { if (await vivo(WEB)) return; if (mio && mio.exitCode === null) return; WEB = 5496; if (await vivo(WEB)) return; mio = spawn(process.execPath, [path.join(JUEGO, 'node_modules/vite/bin/vite.js'), '--port', '5496', '--strictPort', '--host', '127.0.0.1'], { cwd: JUEGO, windowsHide: true, stdio: 'ignore' }); for (let k = 0; k < 120 && !(await vivo(WEB)); k++) await new Promise(r => setTimeout(r, 500)); }
const tipos = { '.json': 'application/json', '.jpg': 'image/jpeg', '.webp': 'image/webp' };
const srv = http.createServer(async (req, res) => {
  ultimo = Date.now(); const u = decodeURIComponent((req.url ?? '').split('?')[0]);
  if (u === '/adios') { res.end('adios'); return cierra(); }
  if (u === '/quien') { res.end(JSON.stringify({ web: WEB, pid: process.pid })); return; }
  if (u.endsWith('/barrio.wgsl') && /[?&]raw/.test(req.url ?? '') && fs.existsSync(path.join(AQUI, 'barrio.wgsl'))) { res.writeHead(200, { 'content-type': 'text/javascript', 'cache-control': 'no-store' }); return res.end('export default ' + JSON.stringify(fs.readFileSync(path.join(AQUI, 'barrio.wgsl'), 'utf8'))); }      // mi copia del sombreador, para probar un cambio antes de pedirlo
  if (u.startsWith('/barrio/') && !u.includes('..')) {
    const r = u.slice(8), l = [path.join(AQUI, r), path.join(CASA, r.startsWith('datos/') ? '' : r.startsWith('orto/') ? 'datos' : 'mundo', r)].filter((f, i) => i || /^(teselas|materiales)\//.test(r)), hay = l.filter(f => fs.existsSync(f) && fs.statSync(f).isFile()), f = hay.length > 1 && /^teselas\//.test(r) && fs.statSync(hay[1]).mtimeMs > fs.statSync(hay[0]).mtimeMs ? hay[1] : hay[0];      // de una tesela, la mas nueva: la mia de prueba o la del mapa
    if (!f) { res.statusCode = 404; return res.end(); } const b = fs.readFileSync(f); res.writeHead(200, { 'content-type': tipos[path.extname(f)] ?? 'application/octet-stream', 'content-length': b.length, 'cache-control': 'no-store' }); return res.end(b);
  }
  const q = http.request({ host: '127.0.0.1', port: WEB, path: req.url, method: req.method, headers: { ...req.headers, host: '127.0.0.1:' + WEB } }, r => { res.writeHead(r.statusCode ?? 502, r.headers); r.pipe(res); }); q.on('error', async () => { await vite(); res.statusCode = 503; res.end(); }); req.pipe(q);
});
function cierra() { mio?.kill(); srv.close(); setTimeout(() => process.exit(0), 200); }
await vite(); srv.listen(PUERTO, '127.0.0.1', () => console.log('listo en', PUERTO, 'juego en', WEB)); setInterval(() => { if (Date.now() - ultimo > 3 * 3600e3) cierra(); }, 30e3);

#!/usr/bin/env node
// Resumable frame renderer.
//   node render.mjs <outdir> "<frames>" [--scale 1] [--ss 1] [--budget 240] [--gpu] [--force] [--quality 0.95] [--png]
// <frames>  e.g. "0-389"  or  "5,40,100-120"
// --budget  stop cleanly after ~N seconds (exit code 3 = partial, run the same command again to continue).
//           Needed in chat sandboxes where one shell call is killed after 300 s.
// Existing, valid frame files are skipped (resume). --force re-renders them.
import http from 'http'; import fs from 'fs'; import path from 'path'; import { createRequire } from 'module'; import { execSync } from 'child_process'; import { fileURLToPath } from 'url';

const args = process.argv.slice(2); const pos = []; const opt = {};
for (let i = 0; i < args.length; i++) { if (args[i].startsWith('--')) { const k = args[i].slice(2); if (['gpu', 'force', 'png'].includes(k)) opt[k] = true; else opt[k] = args[++i]; } else pos.push(args[i]); }
if (pos.length < 2) { console.error('usage: node render.mjs <outdir> "<frames e.g. 0-389>" [--scale 1] [--ss 1] [--budget 240] [--gpu] [--force] [--quality 0.95] [--png]'); process.exit(64); }
const PROJECT = path.resolve(process.env.PROJECT_DIR || process.cwd());
const outDir = path.resolve(pos[0]); fs.mkdirSync(outDir, { recursive: true });
const scale = +(opt.scale || 1), ss = +(opt.ss || 1), budget = +(opt.budget || 0), quality = +(opt.quality || 0.95), ext = opt.png ? 'png' : 'jpg';
const W = Math.round(1080 * scale), H = Math.round(1920 * scale);

function parseFrames(s) { const out = []; for (const part of s.split(',')) { const m = part.trim().match(/^(\d+)(?:-(\d+))?$/); if (!m) throw new Error(`Bad frame spec "${part}". Use e.g. 0-389 or 5,40,100-120`); const a = +m[1], b = m[2] === undefined ? a : +m[2]; for (let f = a; f <= b; f++) out.push(f); } return out; }
const frames = parseFrames(pos[1]);

function loadPlaywright() {
  const tries = [() => createRequire(path.join(PROJECT, 'x.js'))('playwright'), () => createRequire(import.meta.url)('playwright'),
    () => createRequire(path.join(execSync('npm root -g').toString().trim(), 'x.js'))('playwright'), () => createRequire('/opt/npm-tools/node_modules/x.js')('playwright')];
  for (const t of tries) { try { return t(); } catch { /* next */ } }
  console.error('ERROR: Node package "playwright" not found. Install with: npm i -g playwright && npx playwright install chromium'); process.exit(2);
}
const { chromium } = loadPlaywright();

const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg' };
const webRoot = process.env.ENGINE_WEB || path.join(PROJECT, 'web');
const server = http.createServer((req, res) => {
  const u = decodeURIComponent(req.url.split('?')[0]); let file = u.startsWith('/web/') ? path.join(webRoot, u.slice(5)) : path.join(PROJECT, u);
  if (!path.resolve(file).startsWith(path.resolve(PROJECT)) && !path.resolve(file).startsWith(path.resolve(webRoot))) { res.writeHead(403); return res.end(); }
  fs.readFile(file, (e, d) => { if (e) { res.writeHead(404); return res.end('not found'); } res.writeHead(200, { 'Content-Type': MIME[path.extname(file)] || 'application/octet-stream', 'Cache-Control': 'no-store' }); res.end(d); });
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const port = server.address().port;

const isValid = (f) => { try { const b = fs.readFileSync(f); if (b.length < 1500) return false; return ext === 'jpg' ? (b[b.length - 2] === 0xff && b[b.length - 1] === 0xd9) : b.slice(-8).toString('latin1').includes('IEND'); } catch { return false; } };
const name = (f) => path.join(outDir, `f${String(f).padStart(4, '0')}.${ext}`);
const todo = opt.force ? frames : frames.filter((f) => !isValid(name(f)));
const t0 = Date.now(); const elapsed = () => (Date.now() - t0) / 1000;
console.log(`[render] ${frames.length} requested, ${frames.length - todo.length} already valid, ${todo.length} to render at ${W}x${H} ss=${ss}${budget ? ` budget=${budget}s` : ''}`);
if (!todo.length) { console.log('[render] DONE nothing to do'); await server.close(); process.exit(0); }

const args2 = ['--ignore-gpu-blocklist', '--enable-webgl', '--allow-file-access-from-files'];
if (!opt.gpu) args2.push('--use-angle=swiftshader', '--use-gl=angle', '--enable-unsafe-swiftshader');
const browser = await chromium.launch({ headless: true, args: args2 });
const page = await browser.newPage({ viewport: { width: 540, height: 960 } });
const errors = []; page.on('pageerror', (e) => errors.push(String(e))); page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
await page.goto(`http://127.0.0.1:${port}/web/index.html?w=${W}&h=${H}&ss=${ss}`);
try { await page.waitForFunction('window.ready===true||window.initError', null, { timeout: 90000 }); } catch { console.error('ERROR: engine did not become ready in 90 s.\n' + errors.join('\n')); await browser.close(); server.close(); process.exit(2); }
const initError = await page.evaluate('window.initError||null');
if (initError) { console.error('ERROR: engine failed to initialise:\n' + initError + (errors.length ? '\n' + errors.join('\n') : '')); await browser.close(); server.close(); process.exit(2); }
const total = await page.evaluate('window.TOTAL'); console.log(`[render] engine ready (${elapsed().toFixed(1)}s). story frames=${total}`);

let done = 0, avg = 0, code = 0;
for (const f of todo) {
  if (budget && elapsed() + avg * 1.5 + 2 > budget) { console.log(`[render] PARTIAL budget reached: rendered ${done}/${todo.length}. Re-run the same command to continue.`); code = 3; break; }
  const ts = Date.now(); let url;
  for (let attempt = 0; attempt < 2; attempt++) { try { url = await page.evaluate(([fr, q, t]) => window.renderFrameDataURL(fr, q, t), [f, quality, ext === 'png' ? 'image/png' : 'image/jpeg']); break; } catch (e) { if (attempt) { console.error(`ERROR frame ${f}: ${e.message}\n${errors.slice(-5).join('\n')}`); await browser.close(); server.close(); process.exit(1); } } }
  const tmp = name(f) + '.tmp'; fs.writeFileSync(tmp, Buffer.from(url.split(',')[1], 'base64')); fs.renameSync(tmp, name(f));
  done++; const dt = (Date.now() - ts) / 1000; avg = avg ? avg * 0.8 + dt * 0.2 : dt;
  if (done % 5 === 0 || done === todo.length) console.log(`[render] ${done}/${todo.length} frame ${f} ${dt.toFixed(1)}s (avg ${avg.toFixed(1)}s) elapsed ${elapsed().toFixed(0)}s`);
}
if (errors.length) console.log(`[render] page console errors (${errors.length}), first: ${errors[0]}`);
if (code === 0) console.log(`[render] DONE ${done} frames in ${elapsed().toFixed(0)}s`);
await browser.close(); server.close(); process.exit(code);

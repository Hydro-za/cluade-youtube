// Cartoon Short Studio - runs entirely in the browser (no Node, no ffmpeg, no install).
// Flow: project JSON (Claude writes it in chat) + your voiceover -> timing -> sound -> preview -> H.264 MP4 export.
import { init } from '../kit/engine/web/runtime.js';
import { buildFromSpec, LIGHTS } from '../kit/engine/web/worldlib.js';
import { POSES } from '../kit/engine/web/motion.js';
import { FACE } from '../kit/engine/web/toon.js';
import { analyze } from './timing_js.js';
import { renderSfx, renderMusic, mixStems, masterize, SR, SFX_NAMES } from './audiojs.js';
import { Mp4Muxer } from './mp4mux.js';
import { makeCharacterArt } from './charart.js';
import { DEMO } from './demo_project.js';

const $ = (id) => document.getElementById(id);
const S = { story: null, chars: null, world: null, script: '', voice: null, voice16: null, timing: null, sound: null, version: 0, imgs: {} };
let rt = null, rtKey = '', playing = null;
const log = (m, cls = '') => { const l = $('log'); l.textContent += (cls ? `[${cls}] ` : '') + m + '\n'; l.scrollTop = l.scrollHeight; };
const setBusy = (b) => document.querySelectorAll('button').forEach((x) => { if (!x.dataset.keep) x.disabled = b; });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const fmt = (o) => JSON.stringify(o, null, 1);
const stash = (obj) => JSON.stringify(obj, (k, v) => { if (typeof v === 'string' && v.startsWith('data:image')) { const id = `@img:${Object.keys(S.imgs).length + 1}`; const ex = Object.entries(S.imgs).find(([, u]) => u === v); if (ex) return ex[0]; S.imgs[id] = v; return id; } return v; }, 1);
const unstash = (txt) => JSON.parse(txt, (k, v) => (typeof v === 'string' && v.startsWith('@img:') ? S.imgs[v] || v : v));

export function validate() {
  const E = [], W = []; const st = S.story, ch = S.chars; if (!st || !ch) return { E: ['No project loaded'], W };
  const shots = st.shots || [], total = st.meta?.frames || (shots.length ? shots[shots.length - 1].f[1] + 1 : 0); let prev = -1; const seen = new Set();
  if (S.timing && Math.abs(S.timing.frames - total) > 1) E.push(`meta.frames=${total} but the voiceover is ${S.timing.frames} frames. Press "Set story length to voice".`);
  for (const s of shots) {
    const id = s.id || '?'; if (seen.has(id)) E.push(`duplicate shot id ${id}`); seen.add(id); const [f0, f1] = s.f || []; if (f0 == null || f1 < f0) { E.push(`${id}: bad frame range`); continue; }
    if (f0 !== prev + 1) E.push(`${id}: starts at ${f0} but the previous shot ended at ${prev} (shots must be contiguous)`); prev = f1;
    const cam = s.camera?.keys || []; if (!cam.length) E.push(`${id}: camera.keys missing`); else if (!cam[0].pos || !cam[0].look) E.push(`${id}: first camera key needs pos and look`); if (cam.length < 2 && f1 - f0 > 24 && !s.camera?.kicks) W.push(`${id}: static camera for ${f1 - f0 + 1} frames - add a second camera key`);
    const L = typeof s.light === 'string' ? s.light : s.light?.preset || 'day'; if (!LIGHTS[L]) E.push(`${id}: unknown light "${L}". Available: ${Object.keys(LIGHTS).join(', ')}`);
    for (const [aid, tr] of Object.entries(s.actors || {})) { if (!ch[aid]) { E.push(`${id}: actor "${aid}" is not in characters (${Object.keys(ch).join(', ')})`); continue; } for (const k of tr.keys || []) { if (typeof k.pose === 'string' && !POSES[k.pose]) E.push(`${id}: unknown pose "${k.pose}". Available: ${Object.keys(POSES).join(', ')}`); if (k.expr && !FACE[k.expr]) E.push(`${id}: unknown expr "${k.expr}". Available: ${Object.keys(FACE).join(', ')}`); } }
    for (const c of s.sfx || []) if (!SFX_NAMES.includes(c.name)) E.push(`${id}: unknown sfx "${c.name}". Available: ${SFX_NAMES.join(', ')}`);
    if (S.timing?.phrases?.length && f0 > 0) { const ws = S.timing.phrases.flatMap((p) => p.words).map((w) => Math.round(w.start * 30)); const d = Math.min(...ws.map((x) => Math.abs(x - f0))); if (d > 8) W.push(`${id}: cut at frame ${f0} is ${d} frames from the nearest word start (aim to cut 0-3 frames BEFORE a word)`); }
  }
  if (shots.length && shots[0].f[0] !== 0) E.push('first shot must start at frame 0'); if (shots.length && prev !== total - 1) E.push(`shots end at frame ${prev} but the video has ${total} frames`);
  return { E, W };
}
function showValidation() { const { E, W } = validate(); const el = $('valid'); el.innerHTML = (E.length ? E.map((e) => `<div class="err">ERROR ${e}</div>`).join('') : '<div class="ok">Project valid.</div>') + W.map((e) => `<div class="warn">warn ${e}</div>`).join(''); return E.length === 0; }

export function applyProject() {
  try { S.story = JSON.parse($('story').value); S.chars = unstash($('chars').value); S.world = JSON.parse($('world').value); S.script = $('script').value; S.version++; rt = null; log('Project applied.'); return showValidation(); }
  catch (e) { log('Project JSON error: ' + e.message, 'ERROR'); $('valid').innerHTML = `<div class="err">ERROR ${e.message}</div>`; return false; }
}
function fillForm() { $('story').value = fmt(S.story); $('chars').value = stash(S.chars); $('world').value = JSON.stringify(S.world); $('script').value = S.script; }
export function loadDemo() { S.story = JSON.parse(JSON.stringify(DEMO.story)); S.chars = JSON.parse(JSON.stringify(DEMO.chars)); S.world = DEMO.world; S.script = DEMO.script; S.version++; rt = null; fillForm(); showValidation(); log('Demo project loaded (fictional "The Shovel Seller", synthetic test voice available).'); }
export async function loadDemoVoice() { const b = Uint8Array.from(atob(DEMO.voiceB64), (c) => c.charCodeAt(0)); await setVoice(b.buffer, 'demo synthetic voice'); }

async function setVoice(arrayBuffer, name) {
  const ctx48 = new OfflineAudioContext(2, 1, SR), ctx16 = new OfflineAudioContext(1, 1, 16000);
  S.voice = await ctx48.decodeAudioData(arrayBuffer.slice(0)); const b16 = await ctx16.decodeAudioData(arrayBuffer.slice(0)); S.voice16 = b16.getChannelData(0); S.timing = null; S.sound = null;
  $('voiceinfo').textContent = `${name}: ${S.voice.duration.toFixed(2)} s`; log(`Voice loaded: ${name}, ${S.voice.duration.toFixed(2)} s, ${S.voice.numberOfChannels} ch`);
}
export async function runTiming() {
  if (!S.voice16) throw new Error('Load a voiceover first.'); if (!$('script').value.trim()) throw new Error('Paste the exact script text first (the words you speak).');
  S.timing = analyze(S.voice16, $('script').value, 30); S.version++; rt = null; const t = S.timing;
  $('timing').innerHTML = `<div class="ok">${t.duration}s = ${t.frames} frames, ${t.phrases.length} phrases, ${t.alignment ? `${t.alignment.anchors}/${t.alignment.boundaries} punctuation boundaries snapped to real pauses` : ''}</div>` + t.phrases.map((p) => `<div class="ph"><b>${p.f0}-${p.f1}</b> <i>pause ${p.pause_after}s</i> ${p.text}${p.kind === 'sentence_end' && p.pause_after < 0.2 && p.i < t.phrases.length - 1 ? ' <span class="warn">no pause found after this sentence end - does the script match the recording?</span>' : ''}</div>`).join('');
  log(`Timing done: ${t.frames} frames.`); showValidation();
}
export function setLengthToVoice() { if (!S.timing || !S.story) throw new Error('Run timing first.'); S.story.meta ||= {}; S.story.meta.frames = S.timing.frames; const last = S.story.shots[S.story.shots.length - 1]; if (last.f[1] !== S.timing.frames - 1) last.f[1] = S.timing.frames - 1; $('story').value = fmt(S.story); S.version++; rt = null; log(`meta.frames set to ${S.timing.frames}; last shot extended/trimmed to end at frame ${S.timing.frames - 1}.`); showValidation(); }

export async function buildSound() {
  if (!S.voice || !S.timing) throw new Error('Load the voice and run timing first.'); if (!validate().E.length === false) log('Project has validation errors; sound will still be built.', 'warn');
  const n = S.timing.frames, dur = n / 30, [m, s] = await Promise.all([renderMusic(S.story, dur), renderSfx(S.story, dur)]);
  const mix = mixStems(S.voice, m.buffer, s.buffer, n, 30), master = masterize(mix.L, mix.R, { targetLufs: -14, ceilingDb: -2 }); S.sound = { L: master.L, R: master.R, mix: mix.report, master: master.report, cues: s.cues };
  $('soundinfo').innerHTML = `<div class="ok">music: ${m.style}${m.stop != null ? ' (stops at frame ' + S.story.meta.music.stopAt + ')' : ''}; ${s.cues.length} sfx cues</div><pre>${fmt({ ...mix.report, ...master.report })}</pre>`; log(`Sound built: ${master.report.lufs_after} LUFS, peak ${master.report.peak_after}.`);
}

async function ensureRuntime(w, h, ss = 1) {
  const key = `${w}x${h}x${ss}|${S.version}`; if (rt && rtKey === key) return rt;
  if (!applyProjectSilently()) throw new Error('Project has errors - see the Validation box.');
  const c = document.createElement('canvas'); const holder = $('stage'); holder.innerHTML = ''; holder.appendChild(c);
  rt = await init({ canvas: c, width: w, height: h, ss, story: S.story, chars: S.chars, env: S.timing ? { level: S.timing.envelope } : null, phrases: S.timing, build: (W) => buildFromSpec(W, S.world), imageBase: '' }); rtKey = key; return rt;
}
function applyProjectSilently() { if (!S.story) return false; try { S.story = JSON.parse($('story').value); S.chars = unstash($('chars').value); S.world = JSON.parse($('world').value); return validate().E.length === 0; } catch { return false; } }

export async function preview(frame) { const r = await ensureRuntime(540, 960); const f = Math.max(0, Math.min(r.total - 1, frame | 0)); r.renderFrame(f); $('frame').value = f; $('fl').textContent = `frame ${f} / ${r.total - 1}  (${(f / 30).toFixed(2)}s)`; return f; }
export async function play() {
  if (playing) { playing.stop(); return; } const r = await ensureRuntime(540, 960); let src = null, ctx = null;
  if (S.sound) { ctx = new AudioContext({ sampleRate: SR }); const b = ctx.createBuffer(2, S.sound.L.length, SR); b.copyToChannel(S.sound.L, 0); b.copyToChannel(S.sound.R, 1); src = ctx.createBufferSource(); src.buffer = b; src.connect(ctx.destination); src.start(); }
  const t0 = performance.now(); let alive = true; $('play').textContent = 'Stop'; playing = { stop: () => { alive = false; try { src?.stop(); ctx?.close(); } catch { /* */ } playing = null; $('play').textContent = 'Play preview'; } };
  const tick = () => { if (!alive) return; const f = Math.floor(((performance.now() - t0) / 1000) * 30); if (f >= r.total) { playing?.stop(); return; } r.renderFrame(f); $('frame').value = f; $('fl').textContent = `frame ${f} / ${r.total - 1}`; requestAnimationFrame(tick); }; tick();
}

export async function exportMp4({ width = 1080, height = 1920, from = 0, to = null, audioCodec = 'auto', bitrate = 12e6 } = {}) {
  if (typeof VideoEncoder === 'undefined') throw new Error('This browser has no WebCodecs (VideoEncoder). Use desktop Chrome or Edge (or recent Safari) and open the page over https.');
  if (!S.timing) throw new Error('Run timing first so the video length matches your voiceover.'); if (!S.sound) await buildSound();
  const r = await ensureRuntime(width, height), N = to == null ? r.total : Math.min(to, r.total), cvs = r.canvas; if (N <= from) throw new Error('empty frame range');
  const total = N - from, FPS = 30; let avcCfg = { codec: width * height > 1000000 ? 'avc1.640028' : 'avc1.64001f', width, height, bitrate, framerate: FPS, avc: { format: 'avc' }, latencyMode: 'quality' };
  if (!(await VideoEncoder.isConfigSupported(avcCfg)).supported) throw new Error(`This browser cannot encode H.264 at ${width}x${height}. Try Chrome/Edge desktop, or the Draft 540x960 size.`);
  let acfg = null; for (const c of audioCodec === 'opus' ? ['opus'] : ['aac', 'opus']) { const cfg = c === 'aac' ? { codec: 'mp4a.40.2', sampleRate: SR, numberOfChannels: 2, bitrate: 192000 } : { codec: 'opus', sampleRate: SR, numberOfChannels: 2, bitrate: 160000 }; if (typeof AudioEncoder !== 'undefined' && (await AudioEncoder.isConfigSupported(cfg)).supported) { acfg = { name: c, cfg }; break; } }
  if (!acfg) throw new Error('This browser cannot encode audio (AudioEncoder). Use desktop Chrome or Edge.');
  log(`Export ${width}x${height} frames ${from}-${N - 1} (${total}), H.264 + ${acfg.name === 'aac' ? 'AAC' : 'Opus (this browser has no AAC encoder; the MP4 will have Opus audio)'}`);
  const mux = new Mp4Muxer({ width, height, audio: { codec: acfg.name, sampleRate: SR, channels: 2 } }); let err = null;
  const venc = new VideoEncoder({ output: (c, m) => mux.addVideo(c, m), error: (e) => (err = e) }); venc.configure(avcCfg);
  const aenc = new AudioEncoder({ output: (c, m) => mux.addAudio(c, m), error: (e) => (err = e) }); aenc.configure(acfg.cfg);
  const t0 = performance.now(); const bar = $('bar');
  for (let i = 0; i < total; i++) {
    if (err) throw err; r.renderFrame(from + i); const vf = new VideoFrame(cvs, { timestamp: Math.round((i * 1e6) / FPS), duration: Math.round(1e6 / FPS) }); venc.encode(vf, { keyFrame: i % 60 === 0 }); vf.close();
    while (venc.encodeQueueSize > 6) await sleep(2); if (i % 3 === 0) { bar.value = (i + 1) / total; $('prog').textContent = `frame ${i + 1}/${total}  ${((performance.now() - t0) / 1000).toFixed(0)}s elapsed`; await sleep(0); }
  }
  await venc.flush(); venc.close();
  const a0 = Math.round((from / FPS) * SR), a1 = Math.min(S.sound.L.length, Math.round((N / FPS) * SR)), CH = acfg.name === 'aac' ? 1024 : 960;
  for (let p = a0; p < a1; p += CH) { const n = Math.min(CH, a1 - p), d = new Float32Array(n * 2); d.set(S.sound.L.subarray(p, p + n), 0); d.set(S.sound.R.subarray(p, p + n), n); const ad = new AudioData({ format: 'f32-planar', sampleRate: SR, numberOfFrames: n, numberOfChannels: 2, timestamp: Math.round(((p - a0) * 1e6) / SR), data: d }); aenc.encode(ad); ad.close(); while (aenc.encodeQueueSize > 20) await sleep(2); }
  await aenc.flush(); aenc.close(); if (err) throw err;
  const bytes = mux.finish(), blob = new Blob([bytes], { type: 'video/mp4' }), url = URL.createObjectURL(blob);
  $('result').innerHTML = `<video controls playsinline src="${url}" style="width:100%;max-width:360px"></video><div><a id="dl" href="${url}" download="short.mp4"><button data-keep="1">Download short.mp4 (${(bytes.length / 1e6).toFixed(1)} MB)</button></a></div><div class="warn">If the download button does nothing (some sandboxed viewers block downloads), long-press / right-click the video and choose "Save video", or open this page in its own tab.</div>`;
  bar.value = 1; $('prog').textContent = `done in ${((performance.now() - t0) / 1000).toFixed(0)}s`; log(`MP4 ready: ${(bytes.length / 1e6).toFixed(1)} MB`); window.__lastMp4 = bytes; return { bytes, audio: acfg.name };
}

async function addCharacter() {
  const f = $('artfile').files[0], id = $('artid').value.trim(), nm = $('artname').value.trim() || id, h = parseFloat($('arth').value) || 1.7; if (!f) throw new Error('Choose an image first.'); if (!/^[A-Za-z0-9_-]+$/.test(id)) throw new Error('Character id: letters/digits/_/- only (e.g. hero).');
  const r = await makeCharacterArt(f), chars = unstash($('chars').value), variant = $('artvar').value || 'neutral'; const c = (chars[id] ||= { name: nm, type: 'sprite', height: h, imgH: 935, blob: 0.5, images: {} }); if (c.type !== 'sprite') throw new Error(`"${id}" already exists as a built-in character. Use another id.`); c.images[variant] = r.dataUrl;
  S.chars = chars; $('chars').value = stash(chars); applyProject(); log(`Character "${id}" (${variant}) added: ${r.width}x${r.height}, ${r.mode}.${r.wide ? ' WARNING: wide drawing - a full-body, narrower pose fits the card better.' : ''}`);
}

const run = (fn) => async (...a) => { setBusy(true); try { await fn(...a); } catch (e) { log(e.message || String(e), 'ERROR'); console.error(e); } finally { setBusy(false); } };
export function mount() {
  document.body.innerHTML = `<style>
  body{font:15px/1.4 system-ui,sans-serif;background:#16141c;color:#eee;margin:0;padding:12px;max-width:760px;margin:auto}h1{font-size:20px;margin:4px 0}h2{font-size:15px;margin:18px 0 6px;color:#ffd27a}
  textarea{width:100%;box-sizing:border-box;background:#0f0e14;color:#cde;border:1px solid #333;border-radius:6px;font:12px monospace}button,select,input{font:inherit;padding:8px 12px;margin:3px 3px 3px 0;border-radius:8px;border:1px solid #555;background:#2a2740;color:#fff}button:disabled{opacity:.4}
  .ok{color:#8fe3a0}.err{color:#ff8f8f}.warn{color:#ffd27a}#log{height:130px;overflow:auto;background:#0b0a10;padding:6px;font:11px monospace;white-space:pre-wrap;border-radius:6px}.ph{font-size:12px;margin:2px 0}#stage canvas{width:100%;max-width:340px;height:auto;border-radius:8px;background:#000}details{margin:6px 0}pre{font-size:11px;white-space:pre-wrap}progress{width:100%}
  </style><h1>Cartoon Short Studio</h1><div style="font-size:12px;opacity:.7">Runs in your browser - nothing is uploaded, nothing to install. Needs desktop Chrome / Edge (WebCodecs) to export MP4.</div>
  <h2>1 &middot; Project</h2><button id="b_demo">Load demo project</button><label><button data-keep="1" onclick="document.getElementById('pf').click()">Open project.json</button><input id="pf" type="file" accept=".json" style="display:none"></label><button id="b_save">Save project.json</button><button id="b_apply">Apply &amp; validate</button>
  <details open><summary>Script (exact words you speak)</summary><textarea id="script" rows="4"></textarea></details><details><summary>story.json (shots, cameras, actors)</summary><textarea id="story" rows="10"></textarea></details><details><summary>characters.json</summary><textarea id="chars" rows="6"></textarea></details><details><summary>world.json (set description)</summary><textarea id="world" rows="6"></textarea></details>
  <div id="valid"></div><details><summary>Add my own character art</summary><div style="font-size:12px">Full-body drawing on a plain background (or transparent PNG).</div><input id="artfile" type="file" accept="image/*"><br><input id="artid" placeholder="id e.g. hero" size="10"><input id="artname" placeholder="name" size="10"><input id="arth" placeholder="height m" size="6" value="1.7"><select id="artvar"><option value="neutral">neutral</option><option>happy</option><option>shock</option><option>sad</option><option>angry</option><option>talk</option></select><button id="b_art">Add character</button></details>
  <h2>2 &middot; Voiceover</h2><input id="vf" type="file" accept="audio/*"><button id="b_dv">Use demo voice</button> <span id="voiceinfo"></span><br><button id="b_time">Analyse timing</button><button id="b_len">Set story length to voice</button><div id="timing"></div>
  <h2>3 &middot; Sound</h2><button id="b_snd">Build music + sfx + mix</button><div id="soundinfo"></div>
  <h2>4 &middot; Preview</h2><div id="stage"></div><input id="frame" type="range" min="0" max="370" value="0" style="width:100%"><div id="fl" style="font-size:12px"></div><button id="b_prev">Show frame</button><button id="play">Play preview</button>
  <h2>5 &middot; Export MP4</h2><select id="q"><option value="1080x1920">Final 1080&times;1920, 30 fps</option><option value="540x960">Draft 540&times;960 (fast)</option></select><select id="ac"><option value="auto">Audio: AAC if available</option><option value="opus">Audio: Opus</option></select><button id="b_exp">Render MP4</button><progress id="bar" value="0" max="1"></progress><div id="prog" style="font-size:12px"></div><div id="result"></div>
  <h2>Log</h2><div id="log"></div>`;
  $('b_demo').onclick = run(async () => { loadDemo(); await loadDemoVoice(); });
  $('pf').onchange = run(async (e) => { const t = await e.target.files[0].text(), p = JSON.parse(t); S.story = p.story; S.chars = p.chars; S.world = p.world; S.script = p.script || ''; fillForm(); applyProject(); });
  $('b_save').onclick = () => { applyProject(); const b = new Blob([JSON.stringify({ story: S.story, chars: S.chars, world: S.world, script: $('script').value })], { type: 'application/json' }); const a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = 'project.json'; a.click(); };
  $('b_apply').onclick = run(async () => { applyProject(); });
  $('vf').onchange = run(async (e) => { const f = e.target.files[0]; if (f) await setVoice(await f.arrayBuffer(), f.name); });
  $('b_dv').onclick = run(loadDemoVoice); $('b_time').onclick = run(runTiming); $('b_len').onclick = run(async () => setLengthToVoice()); $('b_snd').onclick = run(buildSound);
  $('b_prev').onclick = run(async () => { applyProject(); await preview($('frame').value); }); $('frame').oninput = () => { if (rt) { rt.renderFrame(+$('frame').value); $('fl').textContent = `frame ${$('frame').value}`; } }; $('play').onclick = () => { play().catch((e) => log(e.message, 'ERROR')); };
  $('b_exp').onclick = run(async () => { const [w, h] = $('q').value.split('x').map(Number); applyProject(); await exportMp4({ width: w, height: h, audioCodec: $('ac').value }); });
  $('b_art').onclick = run(addCharacter);
  window.studio = { S, validate, applyProject, loadDemo, loadDemoVoice, runTiming, setLengthToVoice, buildSound, preview, exportMp4, play };
}
mount(); log('Ready. Press "Load demo project" to try it, or paste your own project.');

// Browser audio pipeline (no ffmpeg): synthesise SFX + music stems with OfflineAudioContext, mix them against the
// voice with the same rule as tools/mix.py (gated RMS: music 50%, sfx 50%, sfx peaks <= 70% of voice peak, no ducking,
// voice never edited), then ONE linear master gain to -14 LUFS (BS.1770 K-weighted, gated) and a -2 dBFS peak limiter.
export const SR = 48000;
export const SFX_NAMES = ['whoosh', 'thunk', 'ting', 'bell', 'chime', 'creak', 'crash', 'rumble', 'sting', 'pop', 'boing', 'chirp', 'snap', 'scrape', 'splash', 'tick', 'ratchet'];

function rngf(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
function noiseBuf(ctx, d, seed = 3) { const n = Math.ceil(d * ctx.sampleRate), b = ctx.createBuffer(1, n, ctx.sampleRate), r = rngf(seed), a = b.getChannelData(0); for (let i = 0; i < n; i++) a[i] = r() * 2 - 1; return b; }
function out(ctx, pan = 0) { const g = ctx.createGain(), p = ctx.createStereoPanner(); p.pan.value = pan; g.connect(p); p.connect(ctx.destination); return g; }
function tone(ctx, dst, t, { type = 'sine', f0 = 440, f1 = null, dur = 0.3, gain = 1, atk = 0.004, decay = null, vib = 0 }) {
  const o = ctx.createOscillator(), g = ctx.createGain(); o.type = type; o.frequency.setValueAtTime(f0, t); if (f1) o.frequency.exponentialRampToValueAtTime(f1, t + dur);
  if (vib) { const l = ctx.createOscillator(), lg = ctx.createGain(); l.frequency.value = vib; lg.gain.value = f0 * 0.3; l.connect(lg); lg.connect(o.frequency); l.start(t); l.stop(t + dur + 0.05); }
  g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(gain, t + atk); g.gain.exponentialRampToValueAtTime(0.0001, t + (decay ?? dur)); o.connect(g); g.connect(dst); o.start(t); o.stop(t + dur + 0.05);
}
function nz(ctx, dst, t, { dur = 0.3, ft = 'bandpass', f0 = 1000, f1 = null, q = 1, gain = 1, shape = 'decay', seed = 3, am = 0 }) {
  const s = ctx.createBufferSource(); s.buffer = noiseBuf(ctx, dur + 0.05, seed); const f = ctx.createBiquadFilter(); f.type = ft; f.Q.value = q; f.frequency.setValueAtTime(f0, t); if (f1) f.frequency.exponentialRampToValueAtTime(f1, t + dur);
  const g = ctx.createGain(); if (shape === 'bell') { g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(gain, t + dur * 0.5); g.gain.linearRampToValueAtTime(0.0001, t + dur); } else { g.gain.setValueAtTime(gain, t); g.gain.exponentialRampToValueAtTime(0.0001, t + dur); }
  s.connect(f); f.connect(g); if (am) { const m = ctx.createGain(); m.gain.value = 0.5; const l = ctx.createOscillator(); l.frequency.value = am; const lg = ctx.createGain(); lg.gain.value = 0.5; l.connect(lg); lg.connect(m.gain); g.connect(m); m.connect(dst); l.start(t); l.stop(t + dur + 0.05); } else g.connect(dst); s.start(t); s.stop(t + dur + 0.05);
}
const SFX = {
  whoosh: (c, d, t) => nz(c, d, t, { dur: 0.55, f0: 400, f1: 3000, q: 0.8, gain: 1.4, shape: 'bell' }),
  thunk: (c, d, t) => { tone(c, d, t, { f0: 140, f1: 45, dur: 0.3, gain: 1.2, decay: 0.28 }); nz(c, d, t, { dur: 0.06, ft: 'highpass', f0: 800, gain: 0.5 }); },
  ting: (c, d, t) => { tone(c, d, t, { f0: 1760, dur: 0.9, gain: 0.5, decay: 0.9 }); tone(c, d, t, { f0: 2637, dur: 0.9, gain: 0.25, decay: 0.7 }); },
  bell: (c, d, t) => [[1, 1, 2.2], [2.76, 0.6, 1.6], [5.4, 0.35, 1.0], [8.9, 0.2, 0.6]].forEach(([m, a, k]) => tone(c, d, t, { f0: 330 * m, dur: k, gain: 0.5 * a, decay: k })),
  creak: (c, d, t) => { tone(c, d, t, { type: 'sawtooth', f0: 260, f1: 180, dur: 0.8, gain: 0.3, vib: 3.2, decay: 0.8, atk: 0.2 }); nz(c, d, t, { dur: 0.8, f0: 900, q: 2, gain: 0.25, shape: 'bell' }); },
  crash: (c, d, t) => { nz(c, d, t, { dur: 1.6, ft: 'lowpass', f0: 3500, gain: 1.2 }); nz(c, d, t, { dur: 1.6, ft: 'lowpass', f0: 160, gain: 1.6, seed: 9 }); },
  rumble: (c, d, t) => nz(c, d, t, { dur: 1.8, ft: 'lowpass', f0: 110, gain: 2.2, shape: 'bell' }),
  sting: (c, d, t) => [82.4, 123.5, 164.8].forEach((f) => tone(c, d, t, { type: 'sawtooth', f0: f, dur: 1.4, gain: 0.18, decay: 1.4 })),
  pop: (c, d, t) => tone(c, d, t, { f0: 700, f1: 180, dur: 0.12, gain: 1, decay: 0.12 }),
  boing: (c, d, t) => tone(c, d, t, { f0: 220, f1: 330, dur: 0.6, gain: 0.8, vib: 7, decay: 0.6 }),
  chirp: (c, d, t) => [0, 0.14, 0.28].forEach((o, i) => tone(c, d, t + o, { f0: 3200 + i * 300, f1: 4200 + i * 300, dur: 0.1, gain: 0.45, vib: 14, decay: 0.1 })),
  snap: (c, d, t) => nz(c, d, t, { dur: 0.08, ft: 'highpass', f0: 1500, gain: 1 }),
  scrape: (c, d, t) => nz(c, d, t, { dur: 0.7, f0: 2400, q: 0.7, gain: 0.8, shape: 'bell', am: 14 }),
  splash: (c, d, t) => nz(c, d, t, { dur: 0.7, ft: 'lowpass', f0: 4000, gain: 1 }),
  tick: (c, d, t) => nz(c, d, t, { dur: 0.05, ft: 'highpass', f0: 2500, gain: 0.8 }),
  ratchet: (c, d, t) => { for (let k = 0; k < 17; k++) nz(c, d, t + k / 11, { dur: 0.05, ft: 'highpass', f0: 2500, gain: 0.5 * Math.sin((Math.PI * k) / 17) + 0.1, seed: k + 1 }); },
};
SFX.chime = SFX.bell;

function autoWhooshes(story) {
  const cues = []; if (story.meta?.autoWhoosh === false) return cues;
  for (const s of story.shots) { let prev = null; for (const k of s.camera.keys) if (k.pos) { if (prev && k.f - prev.f <= 28 && Math.hypot(k.pos[0] - prev.pos[0], k.pos[1] - prev.pos[1], k.pos[2] - prev.pos[2]) > 2.5) cues.push({ f: Math.max(0, prev.f + 2), name: 'whoosh', gain: 0.8, auto: true }); prev = k; } }
  return cues;
}
export async function renderSfx(story, dur, fps = 30) {
  const ctx = new OfflineAudioContext(2, Math.ceil(dur * SR), SR), cues = autoWhooshes(story);
  for (const s of story.shots) for (const c of s.sfx || []) { if (!SFX[c.name]) throw new Error(`shot ${s.id}: unknown sfx "${c.name}". Available: ${SFX_NAMES.join(', ')}`); cues.push(c); }
  for (const c of cues) { const g = out(ctx, c.pan || 0); g.gain.value = c.gain ?? 1; SFX[c.name](ctx, g, c.f / fps); }
  return { buffer: await ctx.startRendering(), cues };
}
export async function renderMusic(story, dur, fps = 30) {
  const m = story.meta?.music || { style: 'whimsy' }, style = m.style || 'whimsy', stop = m.stopAt == null ? null : m.stopAt / fps, end = stop ?? dur, ctx = new OfflineAudioContext(2, Math.ceil(dur * SR), SR), R = rngf(m.seed ?? 3);
  const bpm = m.bpm || { march: 112, whimsy: 100, drone: 60 }[style] || 100, beat = 60 / bpm, root = 130.81, scale = { march: [0, 2, 4, 5, 7, 9, 11], whimsy: [0, 2, 4, 7, 9], drone: [0, 3, 7] }[style] || [0, 2, 4, 7, 9], prog = [0, 5, 3, 4];
  const master = ctx.createGain(); master.connect(ctx.destination); master.gain.setValueAtTime(0.0001, 0); master.gain.linearRampToValueAtTime(1, 0.25);
  if (stop != null) { master.gain.setValueAtTime(1, Math.max(0.3, stop - 6 / fps)); master.gain.linearRampToValueAtTime(0.0001, stop); } else { master.gain.setValueAtTime(1, Math.max(0.3, dur - 0.6)); master.gain.linearRampToValueAtTime(0.0001, dur); }
  const bus = (pan = 0, g = 1) => { const n = ctx.createGain(), p = ctx.createStereoPanner(); n.gain.value = g; p.pan.value = pan; n.connect(p); p.connect(master); return n; };
  const note = (semis, oct = 0) => root * 2 ** ((semis + 12 * oct) / 12), pl = (f, t, d, g, dec = 6) => { const b = bus((R() - 0.5) * 0.5, g); tone(ctx, b, t, { type: 'triangle', f0: f, dur: d, gain: 0.5, decay: d, atk: 0.003 }); tone(ctx, b, t, { type: 'sine', f0: f * 2, dur: d * 0.6, gain: 0.15, decay: d * 0.6 }); };
  const pad = (f, t, d, g) => { for (const dt of [-0.004, 0, 0.004]) { const o = ctx.createOscillator(), lp = ctx.createBiquadFilter(), e = ctx.createGain(); o.type = 'sawtooth'; o.frequency.value = f * (1 + dt); lp.type = 'lowpass'; lp.frequency.value = 1100; e.gain.setValueAtTime(0.0001, t); e.gain.linearRampToValueAtTime(g * 0.12, t + 0.08); e.gain.setValueAtTime(g * 0.12, t + d - 0.12); e.gain.linearRampToValueAtTime(0.0001, t + d); o.connect(lp); lp.connect(e); e.connect(bus(0, 1)); o.start(t); o.stop(t + d + 0.05); } };
  const nb = Math.floor(end / beat) + 1;
  for (let b = 0; b < nb; b++) {
    const t = b * beat, deg = prog[Math.floor(b / 4) % 4], ch = scale[deg % scale.length]; if (t >= end) break;
    if (style === 'march') { if (b % 2 === 0) tone(ctx, bus(0, 0.9), t, { f0: 120, f1: 42, dur: 0.22, gain: 1, decay: 0.2 }); else nz(ctx, bus(0, 0.5), t, { dur: 0.18, f0: 3000, q: 0.6, gain: 0.7 }); pl(note(ch, -1), t, beat * 0.9, b % 2 ? 0.5 : 0.8); pl(note(ch, -1) * 1.5, t + beat * 0.5, beat * 0.45, 0.4); if (b % 4 === 0) { pad(note(ch, 0), t, beat * 4, 0.35); pad(note(ch + 4, 0), t, beat * 4, 0.25); } if (b % 4 === 0 || b % 4 === 2) pl(note(scale[Math.floor(R() * scale.length)], 1), t + (R() > 0.6 ? beat / 2 : 0), beat * 0.9, 0.35); }
    else if (style === 'whimsy') { if (b % 3 === 0) pl(note(ch, -1), t, beat * 0.8, 0.7); else pl(note(ch + 7, 0), t, beat * 0.4, 0.35); if (R() > 0.35) pl(note(scale[Math.floor(R() * scale.length)], 1), t + (R() > 0.5 ? beat / 2 : 0), beat * 0.6, 0.45); if (b % 8 === 0) pad(note(ch, 0), t, beat * 8, 0.22); }
    else { if (b % 4 === 0) pad(note(0, -1), t, beat * 4.5, 0.6); if (b % 2 === 0) tone(ctx, bus(0, 0.5), t, { f0: 90, f1: 40, dur: 0.25, gain: 0.8, decay: 0.2 }); }
  }
  if (stop != null && stop < dur - 0.2) { const o = ctx.createOscillator(), lp = ctx.createBiquadFilter(), g = ctx.createGain(); o.type = 'sawtooth'; o.frequency.value = 65.4; lp.type = 'lowpass'; lp.frequency.value = 200; g.gain.setValueAtTime(0.0001, stop); g.gain.linearRampToValueAtTime(0.5 * 0.3, stop + 0.4); o.connect(lp); lp.connect(g); g.connect(ctx.destination); o.start(stop); o.stop(dur); }
  return { buffer: await ctx.startRendering(), style, stop };
}

// ---------- mixing (port of tools/mix.py) ----------
export function gatedRmsDb(L, R) {
  const w = Math.round(0.4 * SR), h = Math.round(0.1 * SR), p = []; if (L.length < w) return -120;
  for (let i = 0; i + w < L.length; i += h) { let s = 0; for (let k = 0; k < w; k++) { const m = (L[i + k] + R[i + k]) / 2; s += m * m; } p.push(s / w); }
  const db = p.map((v) => 10 * Math.log10(v + 1e-12)), a = p.filter((_, i) => db[i] > -55); if (!a.length) return -120;
  const ref = 10 * Math.log10(a.reduce((x, y) => x + y, 0) / a.length + 1e-12), b = p.filter((_, i) => db[i] > -55 && db[i] > ref - 10); return b.length ? 10 * Math.log10(b.reduce((x, y) => x + y, 0) / b.length + 1e-12) : -120;
}
const fit = (a, n) => { const o = new Float32Array(n); o.set(a.subarray(0, Math.min(n, a.length))); return o; };
export function chans(buf, n) { const L = buf.getChannelData(0), R = buf.numberOfChannels > 1 ? buf.getChannelData(1) : L; return [fit(L, n), fit(R, n)]; }
export function mixStems(voiceBuf, musicBuf, sfxBuf, frames, fps = 30, o = {}) {
  const n = Math.round((frames / fps) * SR), [vl, vr] = chans(voiceBuf, n), vdb = gatedRmsDb(vl, vr); let vpk = 0; for (let i = 0; i < n; i++) vpk = Math.max(vpk, Math.abs(vl[i]), Math.abs(vr[i]));
  if (vdb < -60) throw new Error('The voiceover looks silent.');
  const L = Float32Array.from(vl), R = Float32Array.from(vr), rep = { voice_gated_rms_db: +vdb.toFixed(2), voice_peak: +vpk.toFixed(3) }, mr = o.musicRatio ?? 0.5, sr_ = o.sfxRatio ?? 0.5;
  if (musicBuf && !o.noMusic) { const [ml, mr2] = chans(musicBuf, n), mdb = gatedRmsDb(ml, mr2), g = 10 ** ((vdb + 20 * Math.log10(mr) - mdb) / 20); for (let i = 0; i < n; i++) { L[i] += ml[i] * g; R[i] += mr2[i] * g; } rep.music_gain = +g.toFixed(4); }
  if (sfxBuf) { const [sl, sr2] = chans(sfxBuf, n), sdb = gatedRmsDb(sl, sr2); if (sdb > -100) { let spk = 0; for (let i = 0; i < n; i++) spk = Math.max(spk, Math.abs(sl[i]), Math.abs(sr2[i])); let g = 10 ** ((vdb + 20 * Math.log10(sr_) - sdb) / 20); const cap = ((o.sfxPeakCap ?? 0.7) * vpk) / (spk || 1); rep.sfx_peak_capped = g > cap; g = Math.min(g, cap); for (let i = 0; i < n; i++) { L[i] += sl[i] * g; R[i] += sr2[i] * g; } rep.sfx_gain = +g.toFixed(4); } }
  return { L, R, report: rep };
}

// ---------- loudness (ITU-R BS.1770-4, 48 kHz) + limiter ----------
function biquad(x, b, a) { const y = new Float64Array(x.length); let x1 = 0, x2 = 0, y1 = 0, y2 = 0; for (let i = 0; i < x.length; i++) { const v = b[0] * x[i] + b[1] * x1 + b[2] * x2 - a[1] * y1 - a[2] * y2; x2 = x1; x1 = x[i]; y2 = y1; y1 = v; y[i] = v; } return y; }
const kw = (x) => biquad(biquad(x, [1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, 0.73248077421585]), [1, -2, 1], [1, -1.99004745483398, 0.99007225036621]);
export function integratedLufs(L, R) {
  const a = kw(L), b = kw(R), w = Math.round(0.4 * SR), h = Math.round(0.1 * SR), z = []; for (let i = 0; i + w <= a.length; i += h) { let s1 = 0, s2 = 0; for (let k = 0; k < w; k++) { s1 += a[i + k] ** 2; s2 += b[i + k] ** 2; } z.push((s1 + s2) / w); }
  const lk = (v) => -0.691 + 10 * Math.log10(v + 1e-12), g1 = z.filter((v) => lk(v) > -70); if (!g1.length) return -70; const rel = lk(g1.reduce((x, y) => x + y, 0) / g1.length) - 10, g2 = g1.filter((v) => lk(v) > rel); return lk(g2.reduce((x, y) => x + y, 0) / g2.length);
}
export function masterize(L, R, { targetLufs = -14, ceilingDb = -2 } = {}) {
  const lufs = integratedLufs(L, R), gainDb = Math.max(-12, Math.min(20, targetLufs - lufs)), g = 10 ** (gainDb / 20), n = L.length, ceil = 10 ** (ceilingDb / 20);
  const need = new Float32Array(n); for (let i = 0; i < n; i++) { const p = Math.max(Math.abs(L[i]), Math.abs(R[i])) * g; need[i] = p > ceil ? ceil / p : 1; }
  const win = Math.round(0.005 * SR), mn = new Float32Array(n); { const dq = []; for (let i = n - 1; i >= -win; i--) { if (i >= 0) { while (dq.length && need[dq[dq.length - 1]] >= need[i]) dq.pop(); dq.push(i); } while (dq.length && dq[0] > i + win) dq.shift(); if (i >= 0) mn[i] = need[dq[0]]; } }
  const rel = Math.exp(-1 / (0.06 * SR)); let cur = 1; const oL = new Float32Array(n), oR = new Float32Array(n); let pk = 0;
  for (let i = 0; i < n; i++) { cur = mn[i] < cur ? mn[i] : cur * rel + mn[i] * (1 - rel); if (cur > mn[i]) cur = mn[i]; oL[i] = L[i] * g * cur; oR[i] = R[i] * g * cur; pk = Math.max(pk, Math.abs(oL[i]), Math.abs(oR[i])); }
  return { L: oL, R: oR, report: { lufs_before: +lufs.toFixed(2), master_gain_db: +gainDb.toFixed(2), peak_after: +pk.toFixed(3), lufs_after: +integratedLufs(oL, oR).toFixed(2) } };
}

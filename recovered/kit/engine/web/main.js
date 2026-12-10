// Page controller. Loads story.json + characters.json (+ work/envelope.json), builds the world from
// the project's world.js, and exposes window.renderFrame(f) / window.renderFrameDataURL(f).
// Every frame is a PURE function of f, so renders are resumable and order-independent.
import { Engine } from './engine.js';
import { World, lightFor, hex } from './worldlib.js';
import { paint } from './paint.js';
import * as TOON from './toon.js';
import * as MO from './motion.js';

const qs = new URLSearchParams(location.search);
const W_ = +qs.get('w') || 1080, H_ = +qs.get('h') || 1920, SS = +qs.get('ss') || 1;
const seedOf = (id) => [...id].reduce((a, c) => a * 31 + c.charCodeAt(0), 7) % 1000;
const jfetch = async (u, opt = false) => { const r = await fetch(u); if (!r.ok) { if (opt) return null; throw new Error(`Cannot load ${u} (HTTP ${r.status})`); } return r.json(); };

let story, chars, env, eng, world, worldMod, ctxWorld;
const cards = {}, fxTex = {};

function shotAt(f) { return story.shots.find((s) => f >= s.f[0] && f <= s.f[1]) || (f < story.shots[0].f[0] ? story.shots[0] : story.shots[story.shots.length - 1]); }

function getCard(id) {
  if (!cards[id]) { const c = document.createElement('canvas'); c.width = TOON.DESIGN.w; c.height = TOON.DESIGN.h; cards[id] = { canvas: c, ctx: c.getContext('2d'), tex: eng.makeTexture(c, { repeat: false }), key: null }; }
  return cards[id];
}
const strideDist = {}; // cache: per actor+shot cumulative path distance
function pathDist(id, shot, keys, f) {
  const k = id + shot.id; const c = (strideDist[k] ||= { f: shot.f[0], d: 0 });
  if (f < c.f) { c.f = shot.f[0]; c.d = 0; }
  while (c.f < f) { const a = MO.trackProp(keys, c.f, 'pos', [0, 0, 0]), b = MO.trackProp(keys, c.f + 1, 'pos', [0, 0, 0]); c.d += Math.hypot(b[0] - a[0], b[2] - a[2]); c.f++; }
  return c.d;
}

function evalActor(id, tr, shot, f) {
  const spec = chars[id]; if (!spec) throw new Error(`Shot "${shot.id}" uses unknown character "${id}". Defined in characters.json: ${Object.keys(chars).join(', ')}`);
  const K = tr.keys; if (!K || !K.length) throw new Error(`Shot "${shot.id}" actor "${id}" has no keys`);
  const seed = seedOf(id), pos = MO.trackProp(K, f, 'pos', [0, 0, 0]), scaleK = MO.trackProp(K, f, 'scale', 1);
  const an = MO.animAt(tr.anims, f), idl = MO.idle(f, seed);
  const speed = (() => { const a = MO.trackProp(K, f - 1, 'pos', pos); return Math.hypot(pos[0] - a[0], pos[2] - a[2]); })();
  const walking = tr.walk !== false && speed > 0.004; const amt = walking ? Math.min(1, speed / 0.02) : 0;
  const phase = (pathDist(id, shot, K, f) / 0.62) * Math.PI;
  const stepBob = amt * Math.abs(Math.sin(phase)) * 0.045;
  const poseName = MO.trackDiscrete(K, f, 'pose', 'hang');
  const speaks = MO.trackDiscrete(K, f, 'speaks', false);
  const mouthK = MO.trackProp(K, f, 'mouth', 0);
  const st = {
    arms: MO.armsAt(K, f), expr: MO.trackDiscrete(K, f, 'expr', 'neutral'), mouth: Math.max(mouthK, speaks ? MO.mouthAt(env?.level, f) : 0),
    blink: MO.blinkAt(f, seed), look: [(MO.trackProp(K, f, 'look', [0, 0])[0]) + an.lookX, MO.trackProp(K, f, 'look', [0, 0])[1]],
    tilt: MO.trackProp(K, f, 'tilt', 0) + idl.sway + an.tilt, bob: an.bob + (idl.breath * 300), lean: MO.trackProp(K, f, 'lean', 0) + an.lean + (amt ? 3 : 0),
    sq: an.sq + idl.breath, walk: { phase, amt }, prop: MO.trackDiscrete(K, f, 'prop', 'none'),
    wave: poseName === 'wave' ? Math.sin(f * 0.55) * 24 : 0, flap: Math.max(0, Math.sin(f * 0.95)) * MO.trackProp(K, f, 'flapAmt', 0),
  };
  const visH = spec.type === 'bird' ? 320 : 935, cardH = (spec.height || 1.7) * (1000 / visH) * scaleK;
  const gy = pos[1], y = gy + an.y + idl.bob + stepBob;
  return { id, spec, st, base: [pos[0] + an.x, y, pos[2]], ground: [pos[0], gy, pos[2]], size: [cardH * 0.6, cardH], flip: MO.trackDiscrete(K, f, 'facing', 1) < 0, cardH, air: an.y, headY: y + (spec.height || 1.7) * 0.82 * scaleK };
}

const FX = {
  puff: { tex: 'puff', rise: 0.5, grow: 2.4, alpha: 0.9, size: 0.5 }, spark: { tex: 'spark', rise: 0.1, grow: 1.4, alpha: 1, size: 0.35, spin: false },
  zzz: { tex: 'zzz', rise: 0.9, grow: 1.5, alpha: 1, size: 0.25 }, leaf: { tex: 'leaf', rise: -1.2, grow: 1, alpha: 1, size: 0.2 }, drop: { tex: 'drop', rise: -0.8, grow: 1, alpha: 1, size: 0.15 },
};
function fxDecals(shot, f) {
  const out = [];
  for (const fx of shot.fx || []) {
    const d = FX[fx.type]; if (!d) throw new Error(`Shot "${shot.id}": unknown fx type "${fx.type}". Available: ${Object.keys(FX).join(', ')}`);
    const dur = fx.dur || 24, u = (f - fx.f) / dur; if (u < 0 || u > 1) continue;
    const n = fx.count || (fx.type === 'puff' ? 3 : 1);
    for (let i = 0; i < n; i++) {
      const o = (i - (n - 1) / 2) * (fx.spread ?? 0.35), uu = Math.min(1, Math.max(0, u - i * 0.06));
      const s = (fx.size || d.size) * (1 + (d.grow - 1) * MO.E.out(uu)), rise = (fx.rise ?? d.rise) * MO.E.out(uu);
      fxTex[d.tex] ||= eng.makeTexture(paint(d.tex), { repeat: false });
      out.push({ tex: fxTex[d.tex], c: [fx.pos[0] + o, fx.pos[1] + rise + (fx.type === 'zzz' ? i * 0.25 : 0), fx.pos[2] + 0.05 * i], size: [s, s], billboard: true, alpha: d.alpha * (1 - MO.E.in(uu)) });
    }
  }
  return out;
}

function evalDof(shot, f, camPos, actors) {
  const d = shot.dof; if (!d) return { focus: 20, cInf: 0 };
  const K = d.keys || [{ f: shot.f[0], focus: d.focus, cInf: d.cInf }];
  const resolve = (fo) => { if (typeof fo === 'number') return fo; if (Array.isArray(fo)) return Math.hypot(fo[0] - camPos[0], fo[1] - camPos[1], fo[2] - camPos[2]);
    if (typeof fo === 'string' && fo.startsWith('actor:')) { const a = actors.find((x) => x.id === fo.slice(6)); if (!a) return 8; return Math.hypot(a.base[0] - camPos[0], a.headY - camPos[1], a.base[2] - camPos[2]); } return 8; };
  const rk = K.map((k) => ({ ...k, focusM: resolve(k.focus ?? K[0].focus) }));
  const filled = MO.fillKeys(rk.map((k) => ({ f: k.f, ease: k.ease, focusM: k.focusM, cInf: k.cInf ?? d.cInf ?? 10 })));
  return { focus: MO.trackProp(filled, f, 'focusM', 8), cInf: MO.trackProp(filled, f, 'cInf', 10) };
}

function flashAt(shot, f) {
  let a = 0; if (shot.transition === 'flash' || shot.transition?.in === 'flash') { const n = shot.transition?.frames || 6, u = (f - shot.f[0]) / n; if (u >= 0 && u < 1) a = Math.max(a, 1 - u); }
  for (const fl of shot.flashes || []) { const u = (f - fl.f) / (fl.dur || 6); if (u >= 0 && u <= 1) a = Math.max(a, u < 0.35 ? u / 0.35 : 1 - (u - 0.35) / 0.65); }
  return a;
}

function buildFrame(f) {
  const shot = shotAt(f);
  if (shot.set) world.setGroups(shot.set); else world.setGroups(null);
  worldMod.update?.(f, shot, world, ctxWorld);
  const cam = MO.camFromKeys(shot.camera.keys, f, { creep: shot.camera.creep ?? 0.012, kicks: shot.camera.kicks || [], seed: seedOf(shot.id) % 7 + 1 });
  const L = typeof shot.light === 'string' ? lightFor(shot.light) : lightFor(shot.light?.preset || 'day', shot.light || {});
  const actors = Object.entries(shot.actors || {}).map(([id, tr]) => evalActor(id, tr, shot, f));
  const cardsOut = [], decals = [];
  for (const a of actors) {
    const c = getCard(a.id), key = JSON.stringify(a.st, (k, v) => (typeof v === 'number' ? Math.round(v * 50) / 50 : v)) + (a.spec._k ||= JSON.stringify(a.spec));
    if (c.key !== key) { TOON.drawCharacter(c.ctx, a.spec, a.st); eng.updateTexture(c.tex, c.canvas); c.key = key; }
    cardsOut.push({ tex: c.tex, base: a.base, size: a.size, flip: a.flip, tint: shot.cardTint || L.tint });
    const r = (a.spec.blob ?? (a.spec.type === 'bird' ? 0.25 : 0.55)) * (a.cardH / 2.4) * 1.6;
    if (a.spec.blobOn !== false) decals.push({ tex: blobTex, c: [a.ground[0], a.ground[1] + 0.03, a.ground[2]], size: [r, r * 0.7], alpha: Math.max(0.25, 1 - a.air * 1.2), billboard: false });
  }
  decals.push(...fxDecals(shot, f));
  const dof = evalDof(shot, f, cam.pos, actors);
  let sc = [cam.look[0], 0, cam.look[2]]; if (actors.length) sc = [actors.reduce((s, a) => s + a.base[0], 0) / actors.length, 0, actors.reduce((s, a) => s + a.base[2], 0) / actors.length];
  return { cam, light: L, dof, cards: cardsOut, decals, flash: flashAt(shot, f), shadowCenter: shot.shadowCenter || sc, shot };
}
let blobTex;

window.renderFrame = (f) => { const fr = buildFrame(f); eng.render(fr); return { shot: fr.shot.id }; };
window.renderFrameDataURL = (f, q = 0.95, type = 'image/jpeg') => { try { window.renderFrame(f); return eng.gl.canvas.toDataURL(type, q); } catch (e) { throw new Error(`Frame ${f}: ${e.message}`); } };

(async () => {
  try {
    [story, chars] = await Promise.all([jfetch('/story.json'), jfetch('/characters.json')]);
    env = await jfetch('/work/envelope.json', true);
    if (!story.shots?.length) throw new Error('story.json has no shots');
    for (const k of Object.keys(chars)) chars[k] = TOON.normalizeSpec(chars[k]);
    eng = new Engine(document.getElementById('c'), { width: W_, height: H_, ss: SS });
    blobTex = eng.makeTexture(paint('blob'), { repeat: false });
    world = new World(eng);
    worldMod = await import('/world.js');
    if (typeof worldMod.build !== 'function') throw new Error('world.js must export function build(W, ctx)');
    ctxWorld = { story, chars, hex };
    worldMod.build(world, ctxWorld);
    window.TOTAL = story.meta?.frames || story.shots[story.shots.length - 1].f[1] + 1;
    window.ready = true;
  } catch (e) { window.initError = String((e && e.stack) || e); }
})();

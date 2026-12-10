// World-building helpers: materials, prefabs, groups, light presets.
import { BUILDERS } from './geo.js';
import { paint, rng } from './paint.js';

export const hex = (h) => { if (Array.isArray(h)) return h; const n = parseInt(h.replace('#', ''), 16); return [(n >> 16) / 255, ((n >> 8) & 255) / 255, (n & 255) / 255]; };

export const LIGHTS = {
  day: { az: 55, el: 50, sun: [0.62, 0.58, 0.48], sky: [0.50, 0.55, 0.64], gnd: [0.38, 0.34, 0.30], fog: [0.80, 0.88, 0.96], fogNear: 70, fogFar: 520, top: [0.33, 0.60, 0.92], hor: [0.80, 0.90, 0.97], tint: [1, 1, 1], grade: { sat: 1.15, gain: 1.03, lift: 0, vig: 0.16 } },
  golden: { az: 250, el: 17, sun: [0.80, 0.55, 0.30], sky: [0.50, 0.46, 0.52], gnd: [0.38, 0.28, 0.26], fog: [0.98, 0.74, 0.52], fogNear: 50, fogFar: 460, top: [0.46, 0.50, 0.78], hor: [0.99, 0.72, 0.46], tint: [1.04, 0.96, 0.88], grade: { sat: 1.2, gain: 1.02, lift: 0, vig: 0.22 } },
  dusk: { az: 280, el: 6, sun: [0.60, 0.32, 0.30], sky: [0.40, 0.36, 0.52], gnd: [0.28, 0.22, 0.30], fog: [0.80, 0.50, 0.55], fogNear: 40, fogFar: 380, top: [0.20, 0.22, 0.48], hor: [0.95, 0.52, 0.42], tint: [0.98, 0.88, 0.92], grade: { sat: 1.18, gain: 1.0, lift: 0, vig: 0.26 } },
  night: { az: 40, el: 38, sun: [0.28, 0.36, 0.66], sky: [0.22, 0.27, 0.46], gnd: [0.12, 0.13, 0.24], fog: [0.10, 0.13, 0.28], fogNear: 40, fogFar: 340, top: [0.03, 0.05, 0.16], hor: [0.12, 0.17, 0.36], tint: [0.80, 0.86, 1.0], grade: { sat: 1.1, gain: 1.08, lift: 0.01, vig: 0.28 } },
  overcast: { az: 90, el: 62, sun: [0.34, 0.34, 0.36], sky: [0.56, 0.58, 0.62], gnd: [0.40, 0.40, 0.42], fog: [0.72, 0.75, 0.78], fogNear: 40, fogFar: 380, top: [0.58, 0.62, 0.68], hor: [0.78, 0.80, 0.83], tint: [0.97, 0.98, 1.0], grade: { sat: 0.95, gain: 1.04, lift: 0, vig: 0.2 } },
  interior: { az: 30, el: 42, sun: [0.52, 0.42, 0.30], sky: [0.46, 0.40, 0.36], gnd: [0.32, 0.26, 0.22], fog: [0.30, 0.24, 0.20], fogNear: 25, fogFar: 140, top: [0.24, 0.19, 0.18], hor: [0.30, 0.24, 0.20], tint: [1.03, 0.96, 0.88], shadowSize: 10, grade: { sat: 1.1, gain: 1.05, lift: 0, vig: 0.3 } },
};
export function lightFor(name, over = {}) { const b = LIGHTS[name]; if (!b) throw new Error(`Unknown light preset "${name}". Available: ${Object.keys(LIGHTS).join(', ')}`); return { ...b, ...over, grade: { ...b.grade, ...(over.grade || {}) } }; }

export class World {
  constructor(eng) { this.eng = eng; this.geoCache = {}; this.texCache = {}; this.groups = {}; this.named = {}; this.R = rng(1234); }
  geo(kind, ...a) { const k = kind + ':' + a.join(','); if (!this.geoCache[k]) { const b = BUILDERS[kind]; if (!b) throw new Error('Unknown geometry ' + kind); this.geoCache[k] = this.eng.makeMesh(b(...a)); } return this.geoCache[k]; }
  tex(name, opts = {}, texOpts = {}) { const k = name + JSON.stringify(opts) + JSON.stringify(texOpts); if (!this.texCache[k]) this.texCache[k] = this.eng.makeTexture(paint(name, opts), texOpts); return this.texCache[k]; }
  // mat: {color, tex:'planks'|{name,opts}, tile (metres per texture tile), emit}
  mat(o = {}) {
    const m = { color: hex(o.color || '#ffffff'), emit: o.emit || 0 };
    if (o.tex) { const t = typeof o.tex === 'string' ? { name: o.tex, opts: o.texOpts || {} } : o.tex; m.tex = this.tex(t.name, t.opts, o.texParams || {}); const tl = o.tile || 2; m.uvScale = [1 / tl, 1 / tl]; }
    if (o.uvScale) m.uvScale = o.uvScale;
    return m;
  }
  // node: add a mesh. kind: box|sphere|cylinder|cone|prism|plane|panel, args: geometry args
  node(kind, args, mat, { pos = [0, 0, 0], rot = [0, 0, 0], scale = [1, 1, 1], parent = null, group = null, cast = true, name = null } = {}) {
    const n = this.eng.add({ mesh: this.geo(kind, ...args), mat: typeof mat === 'object' && mat.color && Array.isArray(mat.color) ? mat : this.mat(mat), pos: [...pos], rot: [...rot], scale: [...scale], cast }, parent);
    if (group) (this.groups[group] ||= []).push(n); if (name) this.named[name] = n; return n;
  }
  empty({ pos = [0, 0, 0], rot = [0, 0, 0], scale = [1, 1, 1], parent = null, group = null, name = null } = {}) {
    const n = this.eng.add({ mesh: null, pos: [...pos], rot: [...rot], scale: [...scale] }, parent); if (group) (this.groups[group] ||= []).push(n); if (name) this.named[name] = n; return n;
  }
  setGroups(names) { // names: array of group names to show; others hidden. null = show all.
    for (const [g, ns] of Object.entries(this.groups)) { const vis = !names || names.includes(g) || g === 'always'; for (const n of ns) if (!n.parent || !ns.includes(n.parent)) n.visible = vis; }
  }

  // ---------- prefabs (all return the root node) ----------
  ground({ size = 600, color = '#6fba4a', tex = 'grass', tile = 6, y = 0, group = 'main' } = {}) { return this.node('plane', [size, size], { color: '#ffffff', tex, tile, texOpts: tex === 'grass' ? { a: color } : {} }, { pos: [0, y, 0], group, cast: false }); }
  disc({ r = 10, y = 0.02, tex = 'cobble', tile = 2.5, color = '#ffffff', group = 'main' } = {}) { return this.node('cylinder', [r, r, 0.08, 40], { color, tex, tile }, { pos: [0, y, 0], group, cast: false }); }
  hill({ x, z, r = 40, h = 14, color = '#5aa840', group = 'main' }) { return this.node('sphere', [1, 24, 14], { color, tex: 'grass', tile: 30 }, { pos: [x, 0, z], scale: [r, h, r], group, cast: false }); }
  mountain({ x, z, r = 60, h = 90, color = '#7d7aa0', snow = true, group = 'main' }) { const root = this.empty({ pos: [x, 0, z], group }); this.node('cone', [r, h, 7], { color, tex: 'stone', tile: 40, texOpts: { base: '#8a86ae', rows: 3, cols: 3 } }, { parent: root, cast: false }); if (snow) this.node('cone', [r * 0.32, h * 0.32, 7], { color: '#f4f6ff' }, { parent: root, pos: [0, h * 0.68, 0], cast: false }); return root; }
  pine({ x, z, s = 1, group = 'main' }) { const root = this.empty({ pos: [x, 0, z], scale: [s, s, s], group }); this.node('cylinder', [0.18, 0.24, 1.2, 8], { color: '#7a4a24' }, { parent: root }); for (let i = 0; i < 3; i++) this.node('cone', [1.5 - i * 0.32, 1.9, 9], { color: ['#2e7d4a', '#348a52', '#3d9a5c'][i] }, { parent: root, pos: [0, 0.9 + i * 1.05, 0] }); return root; }
  roundTree({ x, z, s = 1, color = '#4aa840', group = 'main' }) { const root = this.empty({ pos: [x, 0, z], scale: [s, s, s], group }); this.node('cylinder', [0.22, 0.3, 2.0, 8], { color: '#7a4a24' }, { parent: root }); this.node('sphere', [1.5, 14, 10], { color }, { parent: root, pos: [0, 3.0, 0], scale: [1, 0.9, 1] }); this.node('sphere', [1.0, 12, 8], { color: '#5cba50' }, { parent: root, pos: [0.9, 2.5, 0.4] }); return root; }
  house({ x, z, w = 5, d = 5, h = 3.4, wall = '#f0dcc0', roof = '#c0503a', rotY = 0, door = true, windows = true, group = 'main', roofTex = true }) {
    const root = this.empty({ pos: [x, 0, z], rot: [0, rotY, 0], group });
    this.node('box', [w, h, d], { color: '#ffffff', tex: 'plaster', tile: 3, texOpts: { base: wall } }, { parent: root });
    this.node('prism', [w + 0.7, h * 0.55, d + 0.5], roofTex ? { color: '#ffffff', tex: 'roof', tile: 2, texOpts: { base: roof } } : { color: roof }, { parent: root, pos: [0, h, 0], rot: [0, 0, 0] });
    if (door) this.node('box', [1.0, 1.9, 0.12], { color: '#7a4a24', tex: 'planks', tile: 1.2 }, { parent: root, pos: [0, 0, d / 2 + 0.04] });
    if (windows) for (const sx of [-1, 1]) this.node('box', [0.9, 0.9, 0.1], { color: '#ffe9a8', emit: 0.7 }, { parent: root, pos: [sx * w * 0.3, h * 0.45, d / 2 + 0.04] });
    return root;
  }
  clockTower({ x, z, w = 3.2, h = 12, wall = '#d9c8a8', roof = '#9a3a30', group = 'main', name = 'tower' }) {
    const root = this.empty({ pos: [x, 0, z], group, name });
    this.node('box', [w, h, w], { color: '#ffffff', tex: 'stone', tile: 2.5, texOpts: { base: wall } }, { parent: root });
    this.node('box', [w + 0.5, 0.5, w + 0.5], { color: '#8a7a68' }, { parent: root, pos: [0, h, 0] });
    this.node('cone', [w * 0.85, 3.6, 4], { color: roof }, { parent: root, pos: [0, h + 0.5, 0], rot: [0, 45, 0] });
    const face = this.node('panel', [w * 0.78, w * 0.78], { color: '#ffffff', tex: { name: 'clockFace', opts: {} }, uvScale: [1, 1], emit: 0.55 }, { parent: root, pos: [0, h * 0.62, w / 2 + 0.03], cast: false });
    const hands = this.empty({ parent: root, pos: [0, h * 0.62 + w * 0.39, w / 2 + 0.07] });
    const mh = this.empty({ parent: hands }); this.node('box', [0.1, w * 0.3, 0.05], { color: '#3b1f3f' }, { parent: mh, cast: false, rot: [0, 0, 180] });
    const hh = this.empty({ parent: hands }); this.node('box', [0.14, w * 0.2, 0.05], { color: '#3b1f3f' }, { parent: hh, cast: false, rot: [0, 0, 180] });
    root.minuteHand = mh; root.hourHand = hh; root.face = face;
    root.setTime = (hours) => { hh.rot = [0, 0, -(hours % 12) * 30]; mh.rot = [0, 0, -(hours % 1) * 360]; };
    root.setTime(12);
    return root;
  }
  fountain({ x, z, r = 2.2, group = 'main' }) { const root = this.empty({ pos: [x, 0, z], group }); this.node('cylinder', [r, r + 0.2, 0.7, 24], { color: '#ffffff', tex: 'stone', tile: 2, texOpts: { base: '#b8b8c4' } }, { parent: root }); this.node('cylinder', [r - 0.25, r - 0.25, 0.1, 24], { color: '#ffffff', tex: 'water', tile: 2 }, { parent: root, pos: [0, 0.62, 0], cast: false }); this.node('cylinder', [0.25, 0.35, 1.8, 10], { color: '#b8b8c4' }, { parent: root }); this.node('sphere', [0.55, 12, 8], { color: '#b8b8c4' }, { parent: root, pos: [0, 1.9, 0], scale: [1, 0.5, 1] }); return root; }
  fence({ x0, z0, x1, z1, h = 1, group = 'main', color = '#a9774a' }) { const len = Math.hypot(x1 - x0, z1 - z0), ang = (Math.atan2(x1 - x0, z1 - z0) * 180) / Math.PI - 90, root = this.empty({ pos: [x0, 0, z0], rot: [0, ang + 180 + 180, 0], group }); const n = Math.max(2, Math.round(len / 1.1)); for (let i = 0; i <= n; i++) this.node('box', [0.14, h, 0.14], { color }, { parent: root, pos: [(i / n) * len, 0, 0] }); for (const yy of [h * 0.35, h * 0.75]) this.node('box', [len, 0.1, 0.07], { color }, { parent: root, pos: [len / 2, yy, 0] }); return root; }
  lamp({ x, z, h = 3.4, group = 'main', glow = true }) { const root = this.empty({ pos: [x, 0, z], group }); this.node('cylinder', [0.07, 0.1, h, 8], { color: '#2f2f3c' }, { parent: root }); this.node('sphere', [0.28, 10, 8], { color: glow ? '#ffe9a8' : '#dddddd', emit: glow ? 0.9 : 0 }, { parent: root, pos: [0, h + 0.15, 0] }); return root; }
  crate({ x, z, s = 0.8, rotY = 0, group = 'main' }) { return this.node('box', [s, s, s], { color: '#ffffff', tex: 'planks', tile: 0.8 }, { pos: [x, 0, z], rot: [0, rotY, 0], group }); }
  stall({ x, z, rotY = 0, cloth = '#d94f4f', group = 'main' }) { const root = this.empty({ pos: [x, 0, z], rot: [0, rotY, 0], group }); this.node('box', [2.6, 1.0, 1.1], { color: '#ffffff', tex: 'planks', tile: 1.4 }, { parent: root }); for (const sx of [-1.2, 1.2]) this.node('cylinder', [0.06, 0.06, 2.3, 6], { color: '#7a4a24' }, { parent: root, pos: [sx, 0, -0.5] }); this.node('prism', [3.0, 0.5, 1.6], { color: cloth }, { parent: root, pos: [0, 2.3, -0.3], rot: [0, 90, 0] }); return root; }
  cloud({ x, y, z, s = 1, group = 'always' }) { /* painted sky cards are made via ctx.sky in main; this places a flat alpha plane facing +z */ return this.node('panel', [1, 1], { color: '#ffffff', tex: { name: 'cloud', opts: {} }, uvScale: [1, 1], emit: 1 }, { pos: [x, y, z], scale: [60 * s, 30 * s, 1], group, cast: false }); }
  sign({ text, x, y = 0, z, w = 2, h = 1, rotY = 0, group = 'main', bg, fg }) { const root = this.empty({ pos: [x, y, z], rot: [0, rotY, 0], group }); this.node('cylinder', [0.05, 0.05, h + 0.6, 6], { color: '#7a4a24' }, { parent: root }); this.node('panel', [w, h], { color: '#ffffff', tex: { name: 'sign', opts: { text, bg, fg } }, uvScale: [1, 1] }, { parent: root, pos: [0, 0.6, 0.05] }); return root; }
  scatter(fn, { n = 20, x0 = -40, x1 = 40, z0 = -40, z1 = 40, avoid = [], seed = 5 } = {}) { const R = rng(seed); let c = 0, tries = 0; while (c < n && tries++ < n * 30) { const x = x0 + R() * (x1 - x0), z = z0 + R() * (z1 - z0); if (avoid.some(([ax, az, ar]) => Math.hypot(x - ax, z - az) < ar)) continue; fn(x, z, R); c++; } }
}

// Motion helpers. Everything is a PURE function of the frame number (deterministic, resumable).
export const E = {
  lin: (t) => t,
  smoother: (t) => t * t * t * (t * (t * 6 - 15) + 10),
  inOut: (t) => (t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2),
  out: (t) => 1 - Math.pow(1 - t, 3),
  in: (t) => t * t * t,
  back: (t) => { const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2); },
  spring: (t) => 1 - Math.exp(-6 * t) * Math.cos(t * 11),
  hold: (t) => (t < 1 ? 0 : 1),
};
export const ease = (name, t) => (E[name] || E.smoother)(Math.max(0, Math.min(1, t)));
const lerpv = (a, b, t) => (Array.isArray(a) ? a.map((v, i) => v + (b[i] - v) * t) : a + (b - a) * t);

// Fill missing props in keys from the previous key so every key is complete.
export function fillKeys(keys) {
  const out = []; let prev = {};
  for (const k of keys) { const n = { ...prev, ...k }; delete n.path; if (k.path) n.path = k.path; out.push(n); prev = { ...prev, ...k }; delete prev.path; }
  return out;
}
function bracket(K, f) {
  if (f <= K[0].f) return [K[0], K[0], 0];
  if (f >= K[K.length - 1].f) return [K[K.length - 1], K[K.length - 1], 1];
  let i = 0; while (i < K.length - 2 && f >= K[i + 1].f) i++;
  const a = K[i], b = K[i + 1]; return [a, b, (f - a.f) / Math.max(1, b.f - a.f)];
}
// Interpolate numeric/array property `prop` across keys. Ease comes from the destination key.
export function trackProp(keys, f, prop, fallback) {
  const K = fillKeys(keys); if (!K.length) return fallback;
  const [a, b, t] = bracket(K, f); const A = a[prop] ?? fallback, B = b[prop] ?? A;
  if (A === undefined) return fallback; if (a === b) return A;
  return lerpv(A, B, ease(b.ease || 'smoother', t));
}
export function trackDiscrete(keys, f, prop, fallback) { let v = fallback; for (const k of keys) { if (k.f <= f && k[prop] !== undefined) v = k[prop]; } return v; }

function catmull(p0, p1, p2, p3, t) { const t2 = t * t, t3 = t2 * t; return p1.map((_, i) => 0.5 * ((2 * p1[i]) + (-p0[i] + p2[i]) * t + (2 * p0[i] - 5 * p1[i] + 4 * p2[i] - p3[i]) * t2 + (-p0[i] + 3 * p1[i] - 3 * p2[i] + p3[i]) * t3)); }

// Camera from keys: {f,pos,look,fov,roll,ease,path:[via points]}
export function camFromKeys(keys, f, { creep = 0.012, kicks = [], seed = 1 } = {}) {
  const K = fillKeys(keys); const [a, b, t0] = bracket(K, f); const t = a === b ? 1 : ease(b.ease || 'smoother', t0);
  let pos;
  if (a !== b && b.path && b.path.length) {
    const pts = [a.pos, ...b.path, b.pos], n = pts.length - 1, x = t * n, i = Math.min(n - 1, Math.floor(x)), u = x - i;
    pos = catmull(pts[Math.max(0, i - 1)], pts[i], pts[i + 1], pts[Math.min(n, i + 2)], u);
  } else pos = a === b ? [...a.pos] : lerpv(a.pos, b.pos, t);
  let look = a === b ? [...a.look] : lerpv(a.look, b.look, t);
  let fov = a === b ? a.fov : lerpv(a.fov ?? 40, b.fov ?? 40, t), roll = a === b ? (a.roll || 0) : lerpv(a.roll || 0, b.roll || 0, t);
  const s = seed * 1.7;
  pos = [pos[0] + Math.sin(f * 0.031 + s) * creep, pos[1] + Math.sin(f * 0.023 + s * 2) * creep * 0.6, pos[2] + Math.cos(f * 0.027 + s) * creep];
  look = [look[0] + Math.sin(f * 0.019 + s) * creep * 0.5, look[1] + Math.cos(f * 0.021 + s) * creep * 0.3, look[2]];
  for (const k of kicks) {
    const dur = k.dur || 7, u = f - k.f; if (u < 0 || u >= dur) continue;
    const dec = 1 - u / dur, sg = u % 2 ? 1 : -1, amp = k.amp ?? 0.05;
    pos = [pos[0] + sg * amp * dec, pos[1] - sg * amp * 0.7 * dec, pos[2]]; roll += sg * (k.roll ?? 1.2) * dec;
  }
  return { pos, look, fov: fov ?? 40, roll };
}

export const idle = (f, seed = 0) => ({ bob: Math.sin(f * 0.11 + seed) * 0.004, sway: Math.sin(f * 0.07 + seed * 1.7) * 0.8, breath: Math.sin(f * 0.1 + seed * 2.3) * 0.006 });
export function blinkAt(f, seed = 0) {
  const p = 84 + (Math.abs(seed) % 5) * 13, ph = (f + Math.abs(seed) * 17) % p;
  return ph < 6 ? 1 - Math.abs(ph - 3) / 3 : 0;
}

// Additive action offsets. Types: hop, jump, nod, shake, laugh, stamp, tremble, lean, flinch
export function animAt(list, f) {
  const o = { y: 0, x: 0, tilt: 0, bob: 0, lookX: 0, sq: 0, lean: 0 };
  for (const a of list || []) {
    const dur = a.dur || 12, u = (f - a.f) / dur; if (u < 0 || u > 1) continue;
    switch (a.type) {
      case 'hop': case 'jump': { const h = a.h ?? (a.type === 'jump' ? 0.5 : 0.25); o.y += h * 4 * u * (1 - u); o.sq -= 0.08 * Math.max(0, (u - 0.85) / 0.15); break; }
      case 'nod': o.bob += Math.sin(u * Math.PI * 2 * (a.count || 2)) * 7; break;
      case 'shake': o.lookX += Math.sin(u * Math.PI * 2 * (a.count || 2)) * 0.9; o.tilt += Math.sin(u * Math.PI * 2 * (a.count || 2)) * 3; break;
      case 'laugh': { const s = Math.sin(u * Math.PI * 2 * Math.max(2, dur / 6)); o.tilt += s * 7; o.bob += Math.abs(s) * 7; break; }
      case 'stamp': o.y -= 0.07 * (u < 0.15 ? u / 0.15 : Math.max(0, 1 - (u - 0.15) / 0.3)); o.sq += 0.05 * (u < 0.15 ? 1 : 0); break;
      case 'tremble': o.x += Math.sin(f * 3.1) * 0.012; o.tilt += Math.sin(f * 2.3) * 1.5; break;
      case 'lean': o.lean += (a.amp ?? 10) * Math.sin(Math.PI * Math.min(1, u * 1.2)); break;
      case 'flinch': o.lean -= (a.amp ?? 12) * (1 - ease('spring', u)); o.sq -= 0.04 * (1 - u); break;
    }
  }
  return o;
}

// Arm poses: [upperAngle, foreAngle] in degrees; 0 = hanging down, 90 = out horizontal, 180 = straight up.
// Negative = toward the body. Angles are mirrored automatically for the other arm.
export const POSES = {
  hang: [[8, 4], [8, 4]], point: [[8, 4], [95, 95]], up: [[8, 4], [165, 175]], wave: [[8, 4], [150, 125]], hip: [[40, -28], [40, -28]],
  belly: [[18, -62], [18, -62]], cross: [[14, -96], [14, -96]], cheek: [[8, 4], [48, -150]], temple: [[8, 4], [52, -168]], shrug: [[36, -8], [36, -8]],
  cheer: [[160, 172], [160, 172]], reach: [[8, 4], [70, 78]], lift: [[40, 105], [40, 105]], present: [[60, 85], [60, 85]], hands_up: [[130, 150], [130, 150]], clutch: [[24, -120], [24, -120]],
};
export const poseNames = Object.keys(POSES);
export function armsAt(keys, f) {
  // keys carry `pose` (name or [[L],[R]]) ; returns [[Lu,Lf],[Ru,Rf]] interpolated with the key's ease
  const K = fillKeys(keys.map((k) => ({ f: k.f, ease: k.ease, pose: k.pose ?? undefined }))).filter((k) => k.pose !== undefined);
  const get = (p) => (typeof p === 'string' ? POSES[p] || POSES.hang : p);
  if (!K.length) return POSES.hang;
  const [a, b, t0] = bracket(K, f); const A = get(a.pose), B = get(b.pose);
  const t = a === b ? 1 : ease(b.ease || 'smoother', t0);
  return A.map((arm, i) => arm.map((v, j) => v + (B[i][j] - v) * t));
}

// Speech envelope (0..1 per frame) -> mouth opening
export function mouthAt(env, f) { if (!env) return 0; const v = env[Math.max(0, Math.min(env.length - 1, f))] || 0; return Math.min(1, v * 1.3); }
export const q = (v, s = 0.02) => Math.round(v / s) * s;

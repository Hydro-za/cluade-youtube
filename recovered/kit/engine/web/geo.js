// Procedural geometry. UVs are in METRES (so textures keep constant texel density);
// the material's uvScale = 1 / metres-per-tile. Base of box/cylinder/cone/prism sits at y=0.
// Each builder returns { p, n, uv, i } typed arrays.
const G = () => ({ p: [], n: [], uv: [], i: [] });
function quad(g, a, b, c, d, n, uw, uh) {
  const o = g.p.length / 3;
  for (const v of [a, b, c, d]) { g.p.push(v[0], v[1], v[2]); g.n.push(n[0], n[1], n[2]); }
  g.uv.push(0, 0, uw, 0, uw, uh, 0, uh);
  g.i.push(o, o + 1, o + 2, o, o + 2, o + 3);
}
const fin = (g) => ({ p: new Float32Array(g.p), n: new Float32Array(g.n), uv: new Float32Array(g.uv), i: new Uint32Array(g.i) });

export function box(w = 1, h = 1, d = 1) {
  const g = G(), x0 = -w / 2, x1 = w / 2, y0 = 0, y1 = h, z0 = -d / 2, z1 = d / 2;
  quad(g, [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1], [0, 0, 1], w, h);
  quad(g, [x1, y0, z0], [x0, y0, z0], [x0, y1, z0], [x1, y1, z0], [0, 0, -1], w, h);
  quad(g, [x1, y0, z1], [x1, y0, z0], [x1, y1, z0], [x1, y1, z1], [1, 0, 0], d, h);
  quad(g, [x0, y0, z0], [x0, y0, z1], [x0, y1, z1], [x0, y1, z0], [-1, 0, 0], d, h);
  quad(g, [x0, y1, z1], [x1, y1, z1], [x1, y1, z0], [x0, y1, z0], [0, 1, 0], w, d);
  quad(g, [x0, y0, z0], [x1, y0, z0], [x1, y0, z1], [x0, y0, z1], [0, -1, 0], w, d);
  return fin(g);
}

export function sphere(r = 1, seg = 20, rings = 14) {
  const g = G();
  for (let y = 0; y <= rings; y++) {
    const v = y / rings, phi = v * Math.PI;
    for (let x = 0; x <= seg; x++) {
      const u = x / seg, th = u * Math.PI * 2;
      const nx = Math.cos(th) * Math.sin(phi), ny = Math.cos(phi), nz = Math.sin(th) * Math.sin(phi);
      g.p.push(nx * r, ny * r, nz * r); g.n.push(nx, ny, nz); g.uv.push(u * 2 * Math.PI * r, v * Math.PI * r);
    }
  }
  for (let y = 0; y < rings; y++) for (let x = 0; x < seg; x++) {
    const a = y * (seg + 1) + x, b = a + seg + 1; g.i.push(a, b, a + 1, b, b + 1, a + 1);
  }
  return fin(g);
}

export function cylinder(rTop = 0.5, rBot = 0.5, h = 1, seg = 20, capped = true) {
  const g = G(), avg = (rTop + rBot) / 2;
  for (let s = 0; s < seg; s++) {
    const t0 = (s / seg) * Math.PI * 2, t1 = ((s + 1) / seg) * Math.PI * 2;
    const ring = (t, r, y) => [Math.cos(t) * r, y, Math.sin(t) * r];
    const nrm = (t) => { const v = [Math.cos(t), (rBot - rTop) / h, Math.sin(t)]; const l = Math.hypot(...v); return [v[0] / l, v[1] / l, v[2] / l]; };
    const o = g.p.length / 3;
    const pts = [ring(t0, rBot, 0), ring(t0, rTop, h), ring(t1, rTop, h), ring(t1, rBot, 0)];
    const ns = [nrm(t0), nrm(t0), nrm(t1), nrm(t1)];
    pts.forEach((p, k) => { g.p.push(...p); g.n.push(...ns[k]); });
    const u0 = t0 * avg, u1 = t1 * avg;
    g.uv.push(u0, 0, u0, h, u1, h, u1, 0);
    g.i.push(o, o + 1, o + 2, o, o + 2, o + 3);
  }
  if (capped) for (const [r, y, ny] of [[rTop, h, 1], [rBot, 0, -1]]) {
    if (r <= 0) continue;
    const c0 = g.p.length / 3; g.p.push(0, y, 0); g.n.push(0, ny, 0); g.uv.push(0, 0);
    for (let s = 0; s <= seg; s++) {
      const t = (s / seg) * Math.PI * 2; g.p.push(Math.cos(t) * r, y, Math.sin(t) * r); g.n.push(0, ny, 0); g.uv.push(Math.cos(t) * r, Math.sin(t) * r);
    }
    for (let s = 0; s < seg; s++) g.i.push(c0, c0 + 1 + s, c0 + 2 + s);
  }
  return fin(g);
}
export const cone = (r = 0.5, h = 1, seg = 20) => cylinder(0, r, h, seg, true);

// Gable roof. Cross-section triangle in XY (base width w, height h), extruded along Z (depth d).
export function prism(w = 1, h = 0.5, d = 1) {
  const g = G(), z0 = -d / 2, z1 = d / 2, hw = w / 2, sl = Math.hypot(hw, h);
  const nl = V3n([-h, hw, 0]), nr = V3n([h, hw, 0]);
  quad(g, [-hw, 0, z1], [0, h, z1], [0, h, z0], [-hw, 0, z0], nl, d, sl);
  quad(g, [hw, 0, z0], [0, h, z0], [0, h, z1], [hw, 0, z1], nr, d, sl);
  for (const [z, nz] of [[z1, 1], [z0, -1]]) {
    const o = g.p.length / 3;
    g.p.push(-hw, 0, z, hw, 0, z, 0, h, z); for (let k = 0; k < 3; k++) g.n.push(0, 0, nz);
    g.uv.push(-hw, 0, hw, 0, 0, h); g.i.push(o, o + 1, o + 2);
  }
  return fin(g);
}
function V3n(v) { const l = Math.hypot(...v); return [v[0] / l, v[1] / l, v[2] / l]; }

// Horizontal plane at y=0, centred, normal +y.
export function plane(w = 1, d = 1) {
  const g = G(); quad(g, [-w / 2, 0, d / 2], [w / 2, 0, d / 2], [w / 2, 0, -d / 2], [-w / 2, 0, -d / 2], [0, 1, 0], w, d);
  return fin(g);
}
// Vertical panel facing +z, UV 0..1 (for painted signs / clock faces). Base at y=0.
export function panel(w = 1, h = 1) {
  const g = G(); quad(g, [-w / 2, 0, 0], [w / 2, 0, 0], [w / 2, h, 0], [-w / 2, h, 0], [0, 0, 1], 1, 1);
  return fin(g);
}

export const BUILDERS = { box, sphere, cylinder, cone, prism, plane, panel };

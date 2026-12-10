// Painted canvas textures in a flat-colour-with-dark-seams style. All tileable ones wrap.
export function rng(seed = 1) {
  let a = seed >>> 0;
  return () => { a |= 0; a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
const cv = (w = 256, h = w) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; };
function shade(hex, k) { // k>0 lighten, k<0 darken
  const n = parseInt(hex.slice(1), 16); let r = n >> 16, g = (n >> 8) & 255, b = n & 255;
  const f = (v) => Math.max(0, Math.min(255, Math.round(k >= 0 ? v + (255 - v) * k : v * (1 + k))));
  return `rgb(${f(r)},${f(g)},${f(b)})`;
}
function wrap(S, x, y, r, fn) { for (const dx of [-S, 0, S]) for (const dy of [-S, 0, S]) if (x + dx > -r && x + dx < S + r && y + dy > -r && y + dy < S + r) fn(x + dx, y + dy); }

export const painters = {
  planks({ base = '#b07a45', seam = '#4a2c14', seed = 1, n = 8 } = {}) {
    const S = 256, c = cv(S), x = c.getContext('2d'), R = rng(seed), w = S / n;
    for (let i = 0; i < n; i++) { x.fillStyle = shade(base, (R() - 0.5) * 0.28); x.fillRect(i * w, 0, w, S); }
    x.strokeStyle = shade(seam, 0.1); x.globalAlpha = 0.35; x.lineWidth = 2;
    for (let i = 0; i < 26; i++) { const px = R() * S, py = R() * S; x.beginPath(); x.moveTo(px, py); x.lineTo(px + (R() - 0.5) * 6, py + 30 + R() * 50); x.stroke(); }
    x.globalAlpha = 1; x.fillStyle = seam;
    for (let i = 0; i < n; i++) x.fillRect(i * w - 2, 0, 4, S);
    return c;
  },
  stone({ base = '#9a9aa6', seam = '#2d2a38', seed = 2, rows = 4, cols = 4 } = {}) {
    const S = 256, c = cv(S), x = c.getContext('2d'), R = rng(seed), rh = S / rows, cw = S / cols;
    x.fillStyle = seam; x.fillRect(0, 0, S, S);
    for (let r = 0; r < rows; r++) for (let q = 0; q < cols; q++) {
      const off = r % 2 ? cw / 2 : 0, px = q * cw + off;
      x.fillStyle = shade(base, (R() - 0.5) * 0.3);
      for (const dx of [-S, 0]) { x.beginPath(); x.roundRect(px + dx + 3, r * rh + 3, cw - 6, rh - 6, 8); x.fill(); }
    }
    return c;
  },
  brick(o = {}) { return painters.stone({ base: '#b5573d', seam: '#4a2420', seed: 3, rows: 8, cols: 4, ...o }); },
  cobble({ base = '#a79c8e', seam = '#3a3228', seed = 4 } = {}) {
    const S = 256, c = cv(S), x = c.getContext('2d'), R = rng(seed);
    x.fillStyle = seam; x.fillRect(0, 0, S, S);
    for (let i = 0; i < 70; i++) { const px = R() * S, py = R() * S, r = 14 + R() * 12; x.fillStyle = shade(base, (R() - 0.5) * 0.35); wrap(S, px, py, r, (ax, ay) => { x.beginPath(); x.ellipse(ax, ay, r, r * 0.8, R() * 3, 0, 7); x.fill(); }); }
    return c;
  },
  grass({ a = '#5fae45', b = '#4a9a3a', seed = 5 } = {}) {
    const S = 256, c = cv(S), x = c.getContext('2d'), R = rng(seed);
    x.fillStyle = a; x.fillRect(0, 0, S, S);
    for (let i = 0; i < 60; i++) { const px = R() * S, py = R() * S, r = 10 + R() * 22; x.fillStyle = R() > 0.5 ? b : shade(a, 0.12); wrap(S, px, py, r, (ax, ay) => { x.beginPath(); x.ellipse(ax, ay, r, r * 0.7, 0, 0, 7); x.fill(); }); }
    x.strokeStyle = shade(b, -0.25); x.lineWidth = 2;
    for (let i = 0; i < 90; i++) { const px = R() * S, py = R() * S; wrap(S, px, py, 8, (ax, ay) => { x.beginPath(); x.moveTo(ax, ay); x.lineTo(ax - 3, ay - 9); x.moveTo(ax, ay); x.lineTo(ax + 3, ay - 8); x.stroke(); }); }
    return c;
  },
  dirt({ base = '#a9774a', seed = 6 } = {}) {
    const S = 256, c = cv(S), x = c.getContext('2d'), R = rng(seed);
    x.fillStyle = base; x.fillRect(0, 0, S, S);
    for (let i = 0; i < 120; i++) { const px = R() * S, py = R() * S, r = 2 + R() * 7; x.fillStyle = shade(base, (R() - 0.5) * 0.4); wrap(S, px, py, r, (ax, ay) => { x.beginPath(); x.arc(ax, ay, r, 0, 7); x.fill(); }); }
    return c;
  },
  plaster({ base = '#f0dcc0', seed = 7 } = {}) {
    const S = 256, c = cv(S), x = c.getContext('2d'), R = rng(seed);
    x.fillStyle = base; x.fillRect(0, 0, S, S);
    for (let i = 0; i < 30; i++) { const px = R() * S, py = R() * S, r = 14 + R() * 30; x.fillStyle = shade(base, (R() - 0.5) * 0.16); wrap(S, px, py, r, (ax, ay) => { x.beginPath(); x.ellipse(ax, ay, r, r * 0.8, 0, 0, 7); x.fill(); }); }
    x.fillStyle = shade(base, -0.3); x.fillRect(0, 0, S, 3);
    return c;
  },
  roof({ base = '#c0503a', seam = '#4a1d18', seed = 8, rows = 6 } = {}) {
    const S = 256, c = cv(S), x = c.getContext('2d'), R = rng(seed), rh = S / rows, cols = 6, cw = S / cols;
    x.fillStyle = seam; x.fillRect(0, 0, S, S);
    for (let r = rows - 1; r >= 0; r--) for (let q = -1; q <= cols; q++) {
      const off = r % 2 ? cw / 2 : 0, px = q * cw + off + cw / 2, py = r * rh + rh * 0.55;
      x.fillStyle = shade(base, (R() - 0.5) * 0.25); x.beginPath(); x.arc(px, py, cw * 0.52, 0, Math.PI); x.rect(px - cw * 0.52, r * rh, cw * 1.04, rh * 0.55); x.fill();
      x.strokeStyle = seam; x.lineWidth = 3; x.beginPath(); x.arc(px, py, cw * 0.52, 0, Math.PI); x.stroke();
    }
    return c;
  },
  marble({ base = '#ece8e2', seam = '#8a8a96', seed = 9 } = {}) {
    const S = 256, c = cv(S), x = c.getContext('2d'), R = rng(seed);
    x.fillStyle = base; x.fillRect(0, 0, S, S); x.strokeStyle = seam; x.globalAlpha = 0.4; x.lineWidth = 2;
    for (let i = 0; i < 8; i++) { x.beginPath(); let px = R() * S, py = 0; x.moveTo(px, py); for (let k = 0; k < 6; k++) { px += (R() - 0.5) * 50; py += S / 6; x.lineTo(px, py); } x.stroke(); }
    x.globalAlpha = 1; x.fillStyle = seam; x.fillRect(0, 0, S, 3); x.fillRect(0, 0, 3, S);
    return c;
  },
  water({ base = '#3c8fd0', seed = 10 } = {}) {
    const S = 256, c = cv(S), x = c.getContext('2d'), R = rng(seed);
    x.fillStyle = base; x.fillRect(0, 0, S, S); x.strokeStyle = shade(base, 0.45); x.lineWidth = 3; x.lineCap = 'round';
    for (let i = 0; i < 18; i++) { const px = R() * S, py = R() * S, l = 20 + R() * 30; wrap(S, px, py, l, (ax, ay) => { x.beginPath(); x.moveTo(ax - l / 2, ay); x.quadraticCurveTo(ax, ay - 6, ax + l / 2, ay); x.stroke(); }); }
    return c;
  },
  solid({ base = '#ffffff' } = {}) { const c = cv(8), x = c.getContext('2d'); x.fillStyle = base; x.fillRect(0, 0, 8, 8); return c; },
  // painted cloud with alpha (not tileable)
  cloud({ seed = 11 } = {}) {
    const c = cv(512, 256), x = c.getContext('2d'), R = rng(seed);
    const blobs = []; for (let i = 0; i < 9; i++) blobs.push([90 + i * 42 + R() * 20, 150 - Math.sin(i / 8 * Math.PI) * 50 + R() * 16, 38 + R() * 30]);
    x.fillStyle = '#d6e4f2'; for (const [bx, by, r] of blobs) { x.beginPath(); x.arc(bx, by + 10, r, 0, 7); x.fill(); }
    x.fillStyle = '#ffffff'; for (const [bx, by, r] of blobs) { x.beginPath(); x.arc(bx, by - 4, r * 0.95, 0, 7); x.fill(); }
    return c;
  },
  clockFace({ face = '#fff4d8', rim = '#3b1f3f', mark = '#3b1f3f' } = {}) {
    const S = 512, c = cv(S), x = c.getContext('2d'); x.fillStyle = rim; x.beginPath(); x.arc(256, 256, 250, 0, 7); x.fill();
    x.fillStyle = face; x.beginPath(); x.arc(256, 256, 226, 0, 7); x.fill(); x.fillStyle = mark; x.strokeStyle = mark; x.lineCap = 'round';
    for (let i = 0; i < 12; i++) { const a = i / 12 * Math.PI * 2; x.lineWidth = i % 3 === 0 ? 14 : 7; x.beginPath(); x.moveTo(256 + Math.sin(a) * 190, 256 - Math.cos(a) * 190); x.lineTo(256 + Math.sin(a) * 214, 256 - Math.cos(a) * 214); x.stroke(); }
    return c;
  },
  // Diegetic text. Drawn upright, so on a +z-facing panel it reads correctly (not mirrored).
  sign({ text = 'TEXT', bg = '#f2e3b8', fg = '#3b1f3f', w = 512, h = 256, font = 'bold 96px sans-serif', border = '#3b1f3f' } = {}) {
    const c = cv(w, h), x = c.getContext('2d'); x.fillStyle = border; x.fillRect(0, 0, w, h); x.fillStyle = bg; x.fillRect(12, 12, w - 24, h - 24);
    x.fillStyle = fg; x.font = font; x.textAlign = 'center'; x.textBaseline = 'middle';
    const lines = String(text).split('\n'); lines.forEach((l, i) => x.fillText(l, w / 2, h / 2 + (i - (lines.length - 1) / 2) * 100));
    return c;
  },
  blob() { const c = cv(128), x = c.getContext('2d'), g = x.createRadialGradient(64, 64, 4, 64, 64, 62); g.addColorStop(0, 'rgba(30,10,40,.55)'); g.addColorStop(1, 'rgba(30,10,40,0)'); x.fillStyle = g; x.fillRect(0, 0, 128, 128); return c; },
  puff() { const c = cv(128), x = c.getContext('2d'); for (const [px, py, r, col] of [[44, 74, 30, '#fff'], [78, 70, 34, '#fff'], [62, 48, 30, '#fff'], [60, 78, 36, '#f1e6d6']]) { x.fillStyle = col; x.strokeStyle = '#8c7a8a'; x.lineWidth = 3; x.beginPath(); x.arc(px, py, r, 0, 7); x.fill(); x.stroke(); } return c; },
  spark() { const c = cv(128), x = c.getContext('2d'); x.fillStyle = '#ffe36a'; x.strokeStyle = '#7a4a10'; x.lineWidth = 4; x.beginPath(); for (let i = 0; i < 8; i++) { const a = i / 8 * Math.PI * 2, r = i % 2 ? 22 : 56; x.lineTo(64 + Math.sin(a) * r, 64 - Math.cos(a) * r); } x.closePath(); x.fill(); x.stroke(); return c; },
  zzz() { const c = cv(128), x = c.getContext('2d'); x.fillStyle = '#ffffff'; x.strokeStyle = '#3b1f3f'; x.lineWidth = 5; x.font = 'bold 84px sans-serif'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.strokeText('Z', 64, 68); x.fillText('Z', 64, 68); return c; },
  leaf() { const c = cv(128), x = c.getContext('2d'); x.fillStyle = '#7bbf3d'; x.strokeStyle = '#2f5a1a'; x.lineWidth = 4; x.beginPath(); x.ellipse(64, 64, 40, 20, -0.6, 0, 7); x.fill(); x.stroke(); return c; },
  drop() { const c = cv(128), x = c.getContext('2d'); x.fillStyle = '#7fc4ff'; x.strokeStyle = '#1d4f86'; x.lineWidth = 4; x.beginPath(); x.moveTo(64, 14); x.quadraticCurveTo(104, 70, 64, 104); x.quadraticCurveTo(24, 70, 64, 14); x.fill(); x.stroke(); return c; },
};
export function paint(name, opts) {
  const f = painters[name]; if (!f) throw new Error(`Unknown painter "${name}". Available: ${Object.keys(painters).join(', ')}`);
  return f(opts);
}

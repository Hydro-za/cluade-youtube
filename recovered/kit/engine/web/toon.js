// Flat 2D "bean-head" character cards, drawn on a 600x1000 design canvas (soles at y=975).
// A character is fully described by its spec in characters.json, so the same spec ALWAYS
// draws the same character (consistency lock). The pose/expression state comes from the story.
export const OUT = '#3b1f3f';           // plum outline
export const HEAD = { x: 300, y: 320 }; // head centre (design units)
export const DESIGN = { w: 600, h: 1000, soles: 975, cardH: 2.25 };
export const FACE = {
  neutral: { eye: 'open', brow: [0, 0], mouth: 'flat' }, happy: { eye: 'open', brow: [-5, -4], mouth: 'smile' },
  grin: { eye: 'happy', brow: [-8, -6], mouth: 'grin' }, laugh: { eye: 'happy', brow: [-8, -8], mouth: 'laugh' },
  shock: { eye: 'wide', brow: [0, -16], mouth: 'o' }, worried: { eye: 'open', brow: [16, -6], mouth: 'wobble' },
  sad: { eye: 'open', brow: [18, -2], mouth: 'frown' }, angry: { eye: 'squint', brow: [-20, 4], mouth: 'frown' },
  smug: { eye: 'half', brow: [-10, -4], mouth: 'smirk' }, stubborn: { eye: 'half', brow: [-16, 2], mouth: 'tight' },
  squint: { eye: 'squint', brow: [-4, 0], mouth: 'flat' }, snore: { eye: 'closed', brow: [0, 0], mouth: 'small' },
  think: { eye: 'open', brow: [10, -8], mouth: 'side' }, surprised: { eye: 'wide', brow: [0, -12], mouth: 'open' },
  proud: { eye: 'happy', brow: [-4, -8], mouth: 'smile' },
};
export const SKIN = { peach: '#f3c9a0', tan: '#d9a070', brown: '#a8693f', deep: '#6f4328', pale: '#f8dcc4', olive: '#caa070' };

function path(ctx, pts, close = false) { ctx.beginPath(); pts.forEach((p, i) => (i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]))); if (close) ctx.closePath(); }
function fillOut(ctx, fill, lw = 10) { ctx.fillStyle = fill; ctx.fill(); ctx.lineWidth = lw; ctx.strokeStyle = OUT; ctx.lineJoin = 'round'; ctx.lineCap = 'round'; ctx.stroke(); }
function limb(ctx, pts, w, fill) {
  ctx.lineCap = 'round'; ctx.lineJoin = 'round'; path(ctx, pts); ctx.strokeStyle = OUT; ctx.lineWidth = w + 14; ctx.stroke();
  path(ctx, pts); ctx.strokeStyle = fill; ctx.lineWidth = w; ctx.stroke();
}
function cel(ctx, drawShape, amt = 0.14) { // flat shadow band clipped to the shape
  ctx.save(); drawShape(); ctx.clip(); ctx.fillStyle = `rgba(59,31,63,${amt})`; ctx.translate(26, 20); drawShape(); ctx.globalCompositeOperation = 'source-over';
  // fill the complement: big rect minus shifted shape
  ctx.restore();
}
function celBand(ctx, shapeFn, w, h, x0, y0) { // lower-right shadow crescent
  ctx.save(); shapeFn(); ctx.clip(); ctx.beginPath(); ctx.rect(x0 - 50, y0 - 50, w + 100, h + 100); shapeFn(); ctx.translate(-22, -16);
  ctx.fillStyle = 'rgba(59,31,63,0.16)'; ctx.beginPath(); ctx.rect(x0 - 200, y0 - 200, w + 400, h + 400); ctx.save(); ctx.translate(0, 0); ctx.restore();
  ctx.restore();
}

function beanHead(ctx, cx, cy, rx, ry) {
  ctx.beginPath();
  for (let i = 0; i <= 72; i++) {
    const t = (i / 72) * Math.PI * 2, c = Math.cos(t), s = Math.sin(t), jaw = 1 - 0.13 * Math.max(0, -c) * Math.max(0, -c);
    const x = cx + rx * s * jaw, y = cy - ry * c; i ? ctx.lineTo(x, y) : ctx.moveTo(x, y);
  }
  ctx.closePath();
}

function drawEyes(ctx, hx, hy, f, st, spec) {
  const look = st.look || [0, 0], blink = st.blink || 0;
  for (const sx of [-1, 1]) {
    const ex = hx + sx * 50, ey = hy - 8;
    const wide = f.eye === 'wide', rx = wide ? 25 : 21, ry = wide ? 33 : 27;
    if (f.eye === 'happy' || f.eye === 'closed') {
      ctx.strokeStyle = OUT; ctx.lineWidth = 9; ctx.lineCap = 'round'; ctx.beginPath();
      if (f.eye === 'happy') ctx.arc(ex, ey + 8, 20, Math.PI * 1.1, Math.PI * 1.9); else ctx.arc(ex, ey - 6, 20, Math.PI * 0.12, Math.PI * 0.88);
      ctx.stroke(); continue;
    }
    ctx.save(); ctx.beginPath(); ctx.ellipse(ex, ey, rx, ry, 0, 0, 7); ctx.fillStyle = '#fff'; ctx.fill(); ctx.clip();
    ctx.fillStyle = spec.eyeColor || OUT; ctx.beginPath(); ctx.arc(ex + look[0] * 7, ey + look[1] * 8, wide ? 7 : 10.5, 0, 7); ctx.fill();
    ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(ex + look[0] * 7 + 3.5, ey + look[1] * 8 - 4, 3, 0, 7); ctx.fill();
    let lidTop = f.eye === 'half' ? 0.5 : f.eye === 'squint' ? 0.55 : 0, lidBot = f.eye === 'squint' ? 0.22 : 0;
    lidTop = Math.max(lidTop, blink);
    if (lidTop > 0) { ctx.fillStyle = spec._skin; ctx.fillRect(ex - rx - 2, ey - ry - 2, rx * 2 + 4, ry * 2 * lidTop + 2); ctx.fillStyle = OUT; ctx.fillRect(ex - rx - 2, ey - ry + ry * 2 * lidTop - 2, rx * 2 + 4, 5); }
    if (lidBot > 0) { ctx.fillStyle = spec._skin; ctx.fillRect(ex - rx - 2, ey + ry - ry * 2 * lidBot, rx * 2 + 4, ry * 2 * lidBot + 2); }
    ctx.restore();
    ctx.beginPath(); ctx.ellipse(ex, ey, rx, ry, 0, 0, 7); ctx.strokeStyle = OUT; ctx.lineWidth = 6; ctx.stroke();
  }
}
function drawBrows(ctx, hx, hy, f, spec) {
  const [ang, raise] = f.brow; ctx.strokeStyle = spec.browColor || spec.hair?.color || OUT; ctx.lineWidth = 10; ctx.lineCap = 'round';
  for (const sx of [-1, 1]) {
    const cx = hx + sx * 50, cy = hy - 52 + raise, a = (ang * Math.PI) / 180, dx = 24, inner = [cx - sx * dx, cy + Math.sin(-a) * dx * 0.9 * -1], outer = [cx + sx * dx, cy + Math.sin(-a) * dx * 0.9];
    ctx.beginPath(); ctx.moveTo(inner[0], inner[1] - ang * 0.35 * -1 * 0); ctx.lineTo(outer[0], outer[1]); ctx.stroke();
  }
}
function drawMouth(ctx, hx, hy, f, st) {
  const m = st.mouth || 0, mx = hx, my = hy + 80, shape = f.mouth;
  ctx.strokeStyle = OUT; ctx.lineWidth = 8; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
  const openE = (w, h) => { ctx.beginPath(); ctx.ellipse(mx, my + h * 0.2, w, h, 0, 0, 7); ctx.fillStyle = '#6a1f35'; ctx.fill(); ctx.stroke(); ctx.save(); ctx.clip(); ctx.fillStyle = '#e9707f'; ctx.beginPath(); ctx.ellipse(mx, my + h * 0.9, w * 0.6, h * 0.5, 0, 0, 7); ctx.fill(); ctx.restore(); };
  if (m > 0.08 && !['o', 'laugh', 'open'].includes(shape)) { openE(18 + m * 12 + (shape === 'smile' || shape === 'grin' ? 8 : 0), 7 + m * 30); return; }
  switch (shape) {
    case 'smile': ctx.beginPath(); ctx.moveTo(mx - 28, my - 4); ctx.quadraticCurveTo(mx, my + 26, mx + 28, my - 4); ctx.stroke(); break;
    case 'grin': ctx.beginPath(); ctx.moveTo(mx - 38, my - 6); ctx.quadraticCurveTo(mx, my + 44, mx + 38, my - 6); ctx.closePath(); ctx.fillStyle = '#fff'; ctx.fill(); ctx.stroke(); break;
    case 'laugh': openE(36, 30 + m * 10); break;
    case 'o': openE(14, 19); break;
    case 'open': openE(24, 28); break;
    case 'small': openE(11, 15); break;
    case 'frown': ctx.beginPath(); ctx.moveTo(mx - 26, my + 12); ctx.quadraticCurveTo(mx, my - 14, mx + 26, my + 12); ctx.stroke(); break;
    case 'smirk': ctx.beginPath(); ctx.moveTo(mx - 24, my + 4); ctx.quadraticCurveTo(mx + 6, my + 10, mx + 34, my - 10); ctx.stroke(); break;
    case 'wobble': ctx.beginPath(); ctx.moveTo(mx - 28, my + 4); for (let i = 1; i <= 6; i++) ctx.lineTo(mx - 28 + i * 9.3, my + (i % 2 ? -5 : 7)); ctx.stroke(); break;
    case 'tight': ctx.beginPath(); ctx.moveTo(mx - 16, my + 2); ctx.lineTo(mx + 16, my + 2); ctx.stroke(); break;
    case 'side': ctx.beginPath(); ctx.moveTo(mx - 10, my + 6); ctx.lineTo(mx + 26, my - 4); ctx.stroke(); break;
    default: ctx.beginPath(); ctx.moveTo(mx - 22, my); ctx.lineTo(mx + 22, my); ctx.stroke();
  }
}

function drawHairBack(ctx, spec, hx, hy, rx, ry) {
  const h = spec.hair || {}; if (h.style === 'long') { ctx.beginPath(); ctx.roundRect(hx - rx - 14, hy - ry * 0.8, rx * 2 + 28, ry * 2.1, 60); fillOut(ctx, h.color || '#4a2a14'); }
}
function drawHairFront(ctx, spec, hx, hy, rx, ry) {
  const h = spec.hair || {}, col = h.color || '#4a2a14', st = h.style || 'short'; if (st === 'bald') return;
  const cap = () => { ctx.beginPath(); ctx.moveTo(hx - rx * 1.0, hy - 6); ctx.bezierCurveTo(hx - rx * 1.15, hy - ry * 1.25, hx + rx * 1.15, hy - ry * 1.25, hx + rx * 1.0, hy - 6); ctx.bezierCurveTo(hx + rx * 0.8, hy - 60, hx + rx * 0.2, hy - 78, hx - rx * 0.3, hy - 74); ctx.bezierCurveTo(hx - rx * 0.7, hy - 70, hx - rx * 0.9, hy - 40, hx - rx * 1.0, hy - 6); ctx.closePath(); fillOut(ctx, col); };
  if (st === 'curly') { for (let i = 0; i < 7; i++) { const a = Math.PI + (i / 6) * Math.PI; ctx.beginPath(); ctx.arc(hx + Math.cos(a) * rx * 1.02, hy - 20 + Math.sin(a) * ry * 0.98, 34, 0, 7); fillOut(ctx, col, 8); } return; }
  cap(); if (st === 'bun') { ctx.beginPath(); ctx.arc(hx, hy - ry - 18, 40, 0, 7); fillOut(ctx, col); }
  if (st === 'tuft') { ctx.beginPath(); ctx.moveTo(hx - 12, hy - ry + 6); ctx.quadraticCurveTo(hx + 4, hy - ry - 44, hx + 26, hy - ry - 30); ctx.quadraticCurveTo(hx + 10, hy - ry - 14, hx + 14, hy - ry + 8); ctx.closePath(); fillOut(ctx, col, 8); }
}
function drawHat(ctx, spec, hx, hy, rx, ry) {
  const t = spec.hat?.type; if (!t || t === 'none') return; const col = spec.hat.color || '#c0392b', top = hy - ry;
  if (t === 'cap') { ctx.beginPath(); ctx.ellipse(hx, top + 40, rx * 1.02, 62, 0, Math.PI, 0); ctx.closePath(); fillOut(ctx, col); ctx.beginPath(); ctx.roundRect(hx - rx * 1.05, top + 28, rx * 2.1, 26, 12); fillOut(ctx, spec.hat.accent || col); }
  if (t === 'chef') { for (const [dx, dy, r] of [[-52, 0, 48], [52, 0, 48], [0, -22, 56]]) { ctx.beginPath(); ctx.arc(hx + dx, top + 4 + dy, r, 0, 7); fillOut(ctx, col); } ctx.beginPath(); ctx.roundRect(hx - rx * 0.95, top + 8, rx * 1.9, 46, 10); fillOut(ctx, col); }
  if (t === 'tall') { ctx.beginPath(); ctx.roundRect(hx - rx * 0.62, top - 118, rx * 1.24, 150, 12); fillOut(ctx, col); ctx.beginPath(); ctx.roundRect(hx - rx * 0.62, top - 18, rx * 1.24, 28, 4); fillOut(ctx, spec.hat.accent || '#e1b04a'); ctx.beginPath(); ctx.ellipse(hx, top + 30, rx * 1.15, 16, 0, 0, 7); fillOut(ctx, col); }
  if (t === 'helmet') { ctx.beginPath(); ctx.ellipse(hx, top + 56, rx * 1.05, 78, 0, Math.PI, 0); ctx.closePath(); fillOut(ctx, col); ctx.beginPath(); ctx.roundRect(hx - rx * 1.1, top + 46, rx * 2.2, 22, 8); fillOut(ctx, spec.hat.accent || '#8d8d99'); ctx.beginPath(); ctx.roundRect(hx - 9, top - 34, 18, 52, 8); fillOut(ctx, spec.hat.accent || '#c0392b'); }
  if (t === 'crown') { ctx.beginPath(); ctx.moveTo(hx - rx * 0.8, top + 40); for (let i = 0; i < 5; i++) { ctx.lineTo(hx - rx * 0.8 + i * rx * 0.4 + rx * 0.2, top - 34); ctx.lineTo(hx - rx * 0.8 + (i + 1) * rx * 0.4, top + 10); } ctx.lineTo(hx + rx * 0.8, top + 40); ctx.closePath(); fillOut(ctx, col || '#e1b04a'); }
  if (t === 'beanie') { ctx.beginPath(); ctx.ellipse(hx, top + 50, rx * 1.02, 70, 0, Math.PI, 0); ctx.closePath(); fillOut(ctx, col); ctx.beginPath(); ctx.roundRect(hx - rx * 1.04, top + 36, rx * 2.08, 32, 14); fillOut(ctx, spec.hat.accent || '#f4efe4'); ctx.beginPath(); ctx.arc(hx, top - 24, 24, 0, 7); fillOut(ctx, spec.hat.accent || '#f4efe4'); }
}
function drawBeard(ctx, spec, hx, hy, rx, ry) {
  const b = spec.beard; if (!b || !b.type || b.type === 'none') return; const col = b.color || '#4a2a14';
  if (b.type === 'full') { ctx.beginPath(); ctx.moveTo(hx - rx * 0.95, hy + 5); ctx.bezierCurveTo(hx - rx * 1.0, hy + ry * 1.05, hx + rx * 1.0, hy + ry * 1.05, hx + rx * 0.95, hy + 5); ctx.bezierCurveTo(hx + rx * 0.7, hy + 40, hx + rx * 0.4, hy + 56, hx, hy + 56); ctx.bezierCurveTo(hx - rx * 0.4, hy + 56, hx - rx * 0.7, hy + 40, hx - rx * 0.95, hy + 5); ctx.closePath(); fillOut(ctx, col); }
  if (b.type === 'goatee') { ctx.beginPath(); ctx.moveTo(hx - 34, hy + ry * 0.62); ctx.quadraticCurveTo(hx, hy + ry * 1.22, hx + 34, hy + ry * 0.62); ctx.quadraticCurveTo(hx, hy + ry * 0.7, hx - 34, hy + ry * 0.62); ctx.closePath(); fillOut(ctx, col, 8); }
}
function drawMustache(ctx, spec, hx, hy) {
  const b = spec.beard; if (!b || (b.type !== 'mustache' && b.type !== 'full')) return;
  ctx.beginPath(); ctx.moveTo(hx, hy + 60); ctx.bezierCurveTo(hx - 20, hy + 48, hx - 62, hy + 52, hx - 70, hy + 74); ctx.bezierCurveTo(hx - 40, hy + 66, hx - 18, hy + 74, hx, hy + 66); ctx.bezierCurveTo(hx + 18, hy + 74, hx + 40, hy + 66, hx + 70, hy + 74); ctx.bezierCurveTo(hx + 62, hy + 52, hx + 20, hy + 48, hx, hy + 60); ctx.closePath(); fillOut(ctx, b.color || '#4a2a14', 7);
}

function drawHead(ctx, spec, st) {
  const hx = HEAD.x, hy = HEAD.y, hs = spec.headScale || 1, rx = 118 * hs, ry = 140 * hs, skin = spec._skin, f = FACE[st.expr] || FACE.neutral;
  drawHairBack(ctx, spec, hx, hy, rx, ry);
  for (const sx of [-1, 1]) { ctx.beginPath(); ctx.ellipse(hx + sx * rx * 0.98, hy + 6, 18, 26, 0, 0, 7); fillOut(ctx, skin, 8); }
  beanHead(ctx, hx, hy, rx, ry); fillOut(ctx, skin, 11);
  ctx.save(); beanHead(ctx, hx, hy, rx, ry); ctx.clip(); ctx.fillStyle = 'rgba(59,31,63,0.13)'; ctx.beginPath(); ctx.ellipse(hx + rx * 1.15, hy + ry * 0.2, rx * 0.55, ry * 1.2, 0, 0, 7); ctx.fill(); ctx.restore();
  drawBeard(ctx, spec, hx, hy, rx, ry);
  ctx.beginPath(); ctx.arc(hx, hy + 36, 12, 0, 7); fillOut(ctx, spec.noseColor || 'rgba(0,0,0,0)', 0); ctx.fillStyle = 'rgba(160,80,60,0.45)'; ctx.fill(); ctx.strokeStyle = OUT; ctx.lineWidth = 5; ctx.beginPath(); ctx.arc(hx + 4, hy + 40, 11, 0.2, 2.2); ctx.stroke();
  if (spec.cheeks !== false) { ctx.fillStyle = 'rgba(230,100,100,0.22)'; for (const sx of [-1, 1]) { ctx.beginPath(); ctx.ellipse(hx + sx * 78, hy + 50, 20, 13, 0, 0, 7); ctx.fill(); } }
  drawEyes(ctx, hx, hy, f, st, spec); drawBrows(ctx, hx, hy, f, spec);
  drawMustache(ctx, spec, hx, hy); drawMouth(ctx, hx, hy, f, st);
  drawHairFront(ctx, spec, hx, hy, rx, ry); drawHat(ctx, spec, hx, hy, rx, ry);
}

function drawProp(ctx, prop, hx, hy) {
  if (!prop || prop === 'none') return;
  if (prop === 'loaf') { ctx.beginPath(); ctx.ellipse(hx + 6, hy - 16, 52, 26, -0.2, 0, 7); fillOut(ctx, '#d99b4a', 8); ctx.strokeStyle = '#8a5a22'; ctx.lineWidth = 5; for (const dx of [-20, 4, 28]) { ctx.beginPath(); ctx.moveTo(hx + dx, hy - 34); ctx.lineTo(hx + dx + 10, hy - 6); ctx.stroke(); } }
  if (prop === 'mallet') { ctx.beginPath(); ctx.roundRect(hx - 8, hy - 100, 16, 100, 6); fillOut(ctx, '#a9774a', 8); ctx.beginPath(); ctx.roundRect(hx - 36, hy - 126, 72, 44, 8); fillOut(ctx, '#8d8d99', 8); }
  if (prop === 'scroll') { ctx.beginPath(); ctx.roundRect(hx - 44, hy - 34, 88, 56, 10); fillOut(ctx, '#f2e3b8', 7); ctx.strokeStyle = OUT; ctx.lineWidth = 4; for (const y of [-18, -6, 6]) { ctx.beginPath(); ctx.moveTo(hx - 30, hy + y); ctx.lineTo(hx + 30, hy + y); ctx.stroke(); } }
  if (prop === 'bag') { ctx.beginPath(); ctx.ellipse(hx, hy + 14, 42, 50, 0, 0, 7); fillOut(ctx, '#c79a58', 8); ctx.beginPath(); ctx.roundRect(hx - 22, hy - 44, 44, 18, 6); fillOut(ctx, '#7a5530', 6); }
  if (prop === 'key') { ctx.beginPath(); ctx.arc(hx, hy - 50, 18, 0, 7); fillOut(ctx, '#e1b04a', 7); ctx.beginPath(); ctx.roundRect(hx - 5, hy - 36, 10, 60, 3); fillOut(ctx, '#e1b04a', 7); }
}

export function drawPerson(ctx, spec, st) {
  const cx = 300, soles = 975, o = spec.outfit || {}, skin = spec._skin, main = o.main || '#3d7ab8', accent = o.accent || '#f2e3b8', pants = o.pants || '#3b3f58', shoes = o.shoes || '#4a2a14';
  const build = spec.build === 'round' ? 205 : spec.build === 'slim' ? 150 : 175, wk = st.walk || { phase: 0, amt: 0 };
  ctx.save(); ctx.translate(cx, soles); ctx.rotate(((st.lean || 0) * Math.PI) / 180); ctx.scale(1 - (st.sq || 0) * 0.8, 1 + (st.sq || 0)); ctx.translate(-cx, -soles);
  const covered = o.type === 'robe' || o.type === 'dress';
  // legs
  for (const sx of [-1, 1]) {
    const ph = wk.phase + (sx > 0 ? Math.PI : 0), sw = Math.sin(ph) * 34 * wk.amt, lift = Math.max(0, Math.cos(ph)) * 22 * wk.amt;
    const hip = [cx + sx * 36, 740], foot = [cx + sx * 44 + sw, soles - 18 - lift];
    if (!covered || o.type === 'dress') limb(ctx, [hip, [foot[0], foot[1] - 20]], 36, o.type === 'dress' ? skin : pants);
    ctx.beginPath(); ctx.ellipse(foot[0] + sx * 10, foot[1] + 6, 46, 22, 0, 0, 7); fillOut(ctx, shoes, 9);
  }
  // torso / outfit
  const top = 490, bot = o.type === 'robe' ? 930 : o.type === 'dress' ? 860 : 770, wT = build * 0.92, wB = o.type === 'robe' ? build * 1.5 : o.type === 'dress' ? build * 1.55 : build;
  const torso = () => { ctx.beginPath(); ctx.moveTo(cx - wT / 2 + 14, top); ctx.lineTo(cx + wT / 2 - 14, top); ctx.quadraticCurveTo(cx + wT / 2, top, cx + wT / 2 + 2, top + 24); ctx.lineTo(cx + wB / 2, bot - 18); ctx.quadraticCurveTo(cx + wB / 2, bot, cx + wB / 2 - 20, bot); ctx.lineTo(cx - wB / 2 + 20, bot); ctx.quadraticCurveTo(cx - wB / 2, bot, cx - wB / 2, bot - 18); ctx.lineTo(cx - wT / 2 - 2, top + 24); ctx.quadraticCurveTo(cx - wT / 2, top, cx - wT / 2 + 14, top); ctx.closePath(); };
  torso(); fillOut(ctx, main, 11);
  ctx.save(); torso(); ctx.clip(); ctx.fillStyle = 'rgba(59,31,63,0.14)'; ctx.fillRect(cx + build * 0.18, top, build, bot - top); ctx.restore();
  if (o.type === 'tunic' || o.type === 'dress') { ctx.beginPath(); ctx.roundRect(cx - wB / 2 + 6, o.type === 'dress' ? 610 : 700, wB - 12, 30, 8); fillOut(ctx, accent, 8); }
  if (o.type === 'apron') { ctx.beginPath(); ctx.moveTo(cx - build * 0.33, 540); ctx.lineTo(cx + build * 0.33, 540); ctx.lineTo(cx + build * 0.4, bot - 8); ctx.lineTo(cx - build * 0.4, bot - 8); ctx.closePath(); fillOut(ctx, accent, 9); ctx.beginPath(); ctx.roundRect(cx - 34, 650, 68, 50, 8); fillOut(ctx, accent, 7); }
  if (o.type === 'suit') { ctx.beginPath(); ctx.moveTo(cx - 40, top); ctx.lineTo(cx + 40, top); ctx.lineTo(cx, 640); ctx.closePath(); fillOut(ctx, '#fff', 7); ctx.beginPath(); ctx.moveTo(cx - 12, 520); ctx.lineTo(cx + 12, 520); ctx.lineTo(cx + 16, 640); ctx.lineTo(cx, 665); ctx.lineTo(cx - 16, 640); ctx.closePath(); fillOut(ctx, accent, 6); ctx.strokeStyle = OUT; ctx.lineWidth = 6; ctx.beginPath(); ctx.moveTo(cx, bot); ctx.lineTo(cx, 665); ctx.stroke(); for (const y of [690, 730]) { ctx.beginPath(); ctx.arc(cx + 18, y, 6, 0, 7); ctx.fillStyle = OUT; ctx.fill(); } }
  if (o.type === 'robe') { ctx.beginPath(); ctx.roundRect(cx - wT / 2 + 8, 640, wT - 16, 26, 8); fillOut(ctx, accent, 8); }
  // arms
  const arms = st.arms || [[8, 4], [8, 4]]; let rHand = [0, 0];
  [-1, 1].forEach((s, i) => {
    const [a1, a2] = arms[i], r1 = (a1 * Math.PI) / 180, r2 = ((a2 + (i === 1 ? st.wave || 0 : 0)) * Math.PI) / 180;
    const S = [cx + s * (wT / 2 - 6), top + 34], E = [S[0] + s * Math.sin(r1) * 105, S[1] + Math.cos(r1) * 105], H = [E[0] + s * Math.sin(r2) * 100, E[1] + Math.cos(r2) * 100];
    limb(ctx, [S, E, H], 28, o.sleeve || main); ctx.beginPath(); ctx.arc(H[0], H[1], 22, 0, 7); fillOut(ctx, skin, 8); if (i === 1) rHand = H;
  });
  drawProp(ctx, st.prop, rHand[0], rHand[1]);
  // head (bob + tilt about the neck)
  ctx.save(); ctx.translate(HEAD.x, 480); ctx.rotate(((st.tilt || 0) * Math.PI) / 180); ctx.translate(-HEAD.x, -480 + (st.bob || 0)); drawHead(ctx, spec, st); ctx.restore();
  ctx.restore();
}

export function drawBird(ctx, spec, st) {
  const body = spec.color || '#9a6b43', belly = spec.belly || '#efe0c0', wing = spec.wing || '#6e4a2c', beak = spec.beak || '#f0a030', m = st.mouth || 0, flap = st.flap || 0;
  const f = FACE[st.expr] || FACE.neutral;
  ctx.save(); ctx.translate(300, 975); ctx.rotate(((st.tilt || 0) * Math.PI) / 180); ctx.scale(1 - (st.sq || 0) * 0.8, 1 + (st.sq || 0)); ctx.translate(-300, -975 + (st.bob || 0));
  ctx.strokeStyle = OUT; ctx.lineWidth = 9; ctx.lineCap = 'round'; for (const x of [286, 322]) { ctx.beginPath(); ctx.moveTo(x, 905); ctx.lineTo(x + 2, 970); ctx.stroke(); ctx.beginPath(); ctx.moveTo(x - 12, 972); ctx.lineTo(x + 14, 972); ctx.stroke(); }
  ctx.beginPath(); ctx.moveTo(236, 840); ctx.lineTo(150, 880); ctx.lineTo(170, 820); ctx.closePath(); fillOut(ctx, wing, 9);
  ctx.beginPath(); ctx.ellipse(300, 840, 120, 98, 0, 0, 7); fillOut(ctx, body, 11);
  ctx.save(); ctx.beginPath(); ctx.ellipse(300, 840, 120, 98, 0, 0, 7); ctx.clip(); ctx.fillStyle = belly; ctx.beginPath(); ctx.ellipse(340, 890, 90, 66, -0.2, 0, 7); ctx.fill(); ctx.restore();
  ctx.save(); ctx.translate(270, 836); ctx.rotate((-0.25 - flap * 0.9)); ctx.beginPath(); ctx.ellipse(0, 0, 72, 40, 0, 0, 7); fillOut(ctx, wing, 9); ctx.restore();
  ctx.beginPath(); ctx.arc(368, 760, 70, 0, 7); fillOut(ctx, body, 11);
  ctx.beginPath(); ctx.moveTo(424, 746); ctx.lineTo(480, 760 - m * 10); ctx.lineTo(424, 770 - m * 4); ctx.closePath(); fillOut(ctx, beak, 8);
  if (m > 0.1) { ctx.beginPath(); ctx.moveTo(424, 772); ctx.lineTo(472, 774 + m * 16); ctx.lineTo(424, 786); ctx.closePath(); fillOut(ctx, beak, 8); }
  const ex = 392, ey = 746;
  if (f.eye === 'happy' || f.eye === 'closed' || (st.blink || 0) > 0.6) { ctx.strokeStyle = OUT; ctx.lineWidth = 7; ctx.beginPath(); ctx.arc(ex, ey, 13, Math.PI * 1.1, Math.PI * 1.9); ctx.stroke(); }
  else { const w = f.eye === 'wide'; ctx.beginPath(); ctx.ellipse(ex, ey, w ? 22 : 17, w ? 25 : 20, 0, 0, 7); fillOut(ctx, '#fff', 6); ctx.fillStyle = OUT; ctx.beginPath(); ctx.arc(ex + 4 + (st.look?.[0] || 0) * 4, ey, w ? 6 : 9, 0, 7); ctx.fill(); }
  if (f.brow[0] < -8) { ctx.strokeStyle = OUT; ctx.lineWidth = 8; ctx.beginPath(); ctx.moveTo(ex - 22, ey - 32); ctx.lineTo(ex + 18, ey - 20); ctx.stroke(); }
  ctx.restore();
}

export function normalizeSpec(spec) {
  const s = { ...spec }; s._skin = SKIN[s.skin] || s.skin || SKIN.peach; return s;
}
export function drawCharacter(ctx, spec, st) {
  ctx.clearRect(0, 0, DESIGN.w, DESIGN.h);
  const s = spec._skin ? spec : normalizeSpec(spec);
  if (s.type === 'bird') drawBird(ctx, s, st); else drawPerson(ctx, s, st);
}

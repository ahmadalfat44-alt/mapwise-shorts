// Tur peta: turun dari angkasa ke satu pulau, garis pantai menyala, citra satelit muncul di atas terrain 3D,
// pembanding ukuran digeser menimpa pulau, lalu kamera miring dan mengitari. Dipakai lewat record.mjs --page tour.html.
import * as maplibre from '/node_modules/maplibre-gl/dist/maplibre-gl.mjs';

const ml = maplibre.default ?? maplibre;
const S = await (await fetch('/scene.json')).json(), D = await (await fetch('/data/wrangel.json')).json();
const q = new URLSearchParams(location.search);
const W = +q.get('w') || 1920, H = +q.get('h') || 1080, U = Math.min(W, H) / 1080, RAD = Math.PI / 180;
const clamp = x => Math.min(1, Math.max(0, x)), lerp = (a, b, k) => a + (b - a) * k;
const ease = (t, a, b) => { const x = clamp((t - a) / (b - a)); return x * x * x * (x * (6 * x - 15) + 10); };
const show = (t, [a, b]) => ease(t, a, a + 0.5) * (1 - ease(t, b - 0.4, b));

// kamera: Hermite monoton (tidak pernah melewati kunci); zoom ditulis untuk khatulistiwa, lintang dikoreksi di sini
const K = S.camera;
function track(t, p) {
  let i = 0; while (i < K.length - 2 && t > K[i + 1].t) i++;
  const a = K[i], b = K[i + 1], h = b.t - a.t, x = clamp((t - a.t) / h), d = n => (K[n + 1][p] - K[n][p]) / (K[n + 1].t - K[n].t);
  const m = n => { if (n <= 0 || n >= K.length - 1) return 0; const l = d(n - 1), r = d(n); return l * r <= 0 ? 0 : 2 * l * r / (l + r); };
  return (2 * x ** 3 - 3 * x * x + 1) * a[p] + (x ** 3 - 2 * x * x + x) * h * m(i) + (3 * x * x - 2 * x ** 3) * b[p] + (x ** 3 - x * x) * h * m(i + 1);
}
const camera = t => { const lat = track(t, 'lat'); return { center: [track(t, 'lng'), lat], zoom: track(t, 'zoom') + Math.log2(Math.cos(lat * RAD)), pitch: Math.max(0, track(t, 'pitch')), bearing: track(t, 'bearing') }; };

const [w0, s0, e0, n0] = D.bounds;
const box = document.getElementById('map'); box.style.cssText = `width:${W}px;height:${H}px`;
const dem = { type: 'raster-dem', tiles: [location.origin + '/dem/{z}/{x}/{y}.png'], encoding: 'terrarium', tileSize: 512, maxzoom: 9 };
const map = new ml.Map({
  container: box, interactive: false, fadeDuration: 0, attributionControl: false, pixelRatio: 1, maxPitch: 80,
  canvasContextAttributes: { preserveDrawingBuffer: true, antialias: true }, ...camera(0),
  style: {
    version: 8, transition: { duration: 0, delay: 0 }, projection: { type: 'globe' },
    sources: {
      base: { type: 'raster', tiles: [location.origin + '/base/{z}/{x}/{y}.jpg'], tileSize: 256, maxzoom: 6 }, dem, shade: dem,
      satW: { type: 'image', url: location.origin + '/data/wrangel_w.png', coordinates: [[w0, n0], [180, n0], [180, s0], [w0, s0]] },   // citra dipotong di garis 180°
      satE: { type: 'image', url: location.origin + '/data/wrangel_e.png', coordinates: [[-180, n0], [e0 - 360, n0], [e0 - 360, s0], [-180, s0]] },
    },
    layers: [
      { id: 'bg', type: 'background', paint: { 'background-color': '#03080f' } },
      { id: 'base', type: 'raster', source: 'base', paint: { 'raster-fade-duration': 0 } },
      ...['satW', 'satE'].map(id => ({ id, type: 'raster', source: id, paint: { 'raster-fade-duration': 0, 'raster-opacity': 0, 'raster-contrast': 0.15, 'raster-saturation': 0.15, 'raster-brightness-min': 0.02 } })),
      { id: 'shade', type: 'hillshade', source: 'shade', paint: { 'hillshade-exaggeration': 0.5, 'hillshade-illumination-direction': 250, 'hillshade-illumination-anchor': 'map', 'hillshade-shadow-color': '#02060e', 'hillshade-highlight-color': 'rgba(255,208,150,0.5)', 'hillshade-accent-color': '#05070c' } },
    ],
    sky: { 'atmosphere-blend': 0.25, 'sky-color': '#0a1a33', 'horizon-color': '#6fa3d6', 'fog-color': '#122238', 'sky-horizon-blend': 0.6, 'horizon-fog-blend': 0.6, 'fog-ground-blend': 0.7 },
  },
});
map.on('error', e => console.log('MAPERR', e.error?.message));

const cv = document.createElement('canvas'); cv.width = W; cv.height = H; const g = cv.getContext('2d');
const sm = document.createElement('canvas'); sm.width = W >> 2; sm.height = H >> 2; const sg = sm.getContext('2d');
let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const stars = Array.from({ length: 1100 }, () => [rnd(), rnd(), 0.35 + rnd() ** 6 * 1.7, 0.2 + rnd() * 0.8]);
const P = ([lng, lat]) => { const p = map.project([lng, lat]); return [p.x, p.y]; };
const path = pts => { g.beginPath(); pts.forEach((p, i) => i ? g.lineTo(...p) : g.moveTo(...p)); };
const glow = (color, width, blur) => { g.strokeStyle = color; g.lineWidth = width * U; g.shadowColor = color; g.shadowBlur = blur * U; g.lineJoin = g.lineCap = 'round'; g.stroke(); g.shadowBlur = 0; };
const text = (s, x, y, size, weight, color, space = 0, align = 'center') => { g.font = `${weight} ${size * U}px Inter`; g.letterSpacing = `${space * U}px`; g.textAlign = align; g.shadowColor = 'rgba(0,0,0,.95)'; g.shadowBlur = 14 * U; g.fillStyle = color; g.fillText(s, x, y); g.shadowBlur = 0; };

// meter dari pusat -> lng/lat di sekitar titik mana pun (ukuran asli tetap)
const place = (rel, [lng, lat]) => rel.map(([x, y]) => { const la = lat + y / 111195; return [lng + x / (111195 * Math.cos(la * RAD)), la]; });

function island(t) {
  const u = ease(t, ...S.outline); if (u <= 0) return;
  const flash = show(t, [S.outline[0] + 0.5, S.satellite[1] + 0.3]), tilt = ease(t, 7.4, 9.4);
  const pts = D.outline.slice(0, Math.max(2, Math.ceil(D.outline.length * u))).map(P);
  if (flash > 0) { path(D.outline.map(P)); g.fillStyle = `rgba(255,186,70,${0.34 * flash})`; g.fill(); }
  path(pts); const a = 1 - 0.85 * tilt;
  glow(`rgba(255,170,50,${0.55 * a})`, 9, 26); path(pts); glow(`rgba(255,236,190,${0.95 * a})`, 2.4, 6);
  if (u < 1) { const [x, y] = pts.at(-1); const r = g.createRadialGradient(x, y, 0, x, y, 40 * U); r.addColorStop(0, 'rgba(255,245,220,1)'); r.addColorStop(1, 'rgba(255,170,50,0)'); g.fillStyle = r; g.fillRect(x - 40 * U, y - 40 * U, 80 * U, 80 * U); }
}
function compare(t) {
  const C = S.compare, k = ease(t, ...C.in), a = ease(t, C.in[0], C.in[0] + 0.35) * (1 - ease(t, ...C.out)); if (a <= 0) return;
  const at = [D.center[0] + C.offset[0] * (1 - k), D.center[1] + C.offset[1] * (1 - k)], pts = place(D.crete, at).map(P);
  const lift = Math.sin(Math.PI * Math.min(1, k)) * 34 * U + 6 * U;
  g.globalAlpha = a;
  path(pts.map(([x, y]) => [x + lift * 0.6, y + lift])); g.fillStyle = 'rgba(0,0,0,.45)'; g.fill();
  path(pts); g.fillStyle = 'rgba(70,220,255,.42)'; g.fill(); glow('rgba(110,230,255,1)', 3.2, 22);
  const [x] = P(at), bottom = Math.max(...pts.map(p => p[1]));
  text(C.text, x, bottom + 74 * U, 40, 900, '#ffffff', 5); text(C.sub, x, bottom + 110 * U, 24, 500, '#9fe8ff', 1.5);
  g.globalAlpha = 1;
}
function labels(t) {
  const F = S.from, a = show(t, F.show);
  if (a > 0) {                                                                  // titik berangkat dan garis pelayaran (skematis)
    const [x, y] = P([F.lng, F.lat]); g.globalAlpha = a;
    g.fillStyle = '#ffb347'; g.beginPath(); g.arc(x, y, 8 * U, 0, 7); g.fill();
    g.beginPath(); g.arc(x, y, (16 + 6 * Math.sin(t * 7)) * U, 0, 7); glow('#ffb347', 2, 8);
    text(F.text, x + 28 * U, y - 6 * U, 34, 900, '#ffffff', 2, 'left'); text(F.sub, x + 28 * U, y + 28 * U, 22, 500, '#ffd9a0', 1, 'left');
    const u = ease(t, 1.0, 2.8), end = D.center, n = 60;
    g.setLineDash([14 * U, 12 * U]); path(Array.from({ length: Math.max(2, Math.ceil(n * u)) }, (_, i) => { const s = i / (n - 1); return P([lerp(F.lng, end[0], s), lerp(F.lat, end[1], s) + 1.6 * Math.sin(Math.PI * s)]); })); glow('rgba(255,205,130,.95)', 3, 10); g.setLineDash([]);
    g.globalAlpha = 1;
  }
  const b = show(t, S.title.show) * (1 - show(t, [S.compare.in[0] + 0.1, S.compare.out[1]]));
  if (b > 0) {
    const [x, y] = P(D.center), k = ease(t, 7.6, 9.4), px = lerp(x, W / 2, k), py = lerp(y - 4 * U, H * 0.16, k);
    g.globalAlpha = b; text(S.title.text, px, py, 76, 900, '#ffffff', 14 * ease(t, S.title.show[0], S.title.show[0] + 1.5)); text(S.title.sub, px, py + 46 * U, 27, 500, '#ffd9a0', 2); g.globalAlpha = 1;
  }
}
function compose(t, cam) {
  g.globalCompositeOperation = 'source-over'; g.globalAlpha = 1; g.fillStyle = '#01030a'; g.fillRect(0, 0, W, H);
  g.fillStyle = '#dfe9ff'; for (const [x, y, r, a] of stars) { g.globalAlpha = a * 0.7; g.beginPath(); g.arc((((x - cam.bearing / 200) % 1 + 1) % 1) * W, y * H, r * U, 0, 7); g.fill(); }
  g.globalAlpha = 1; g.drawImage(map.getCanvas(), 0, 0, W, H);
  island(t); compare(t);
  sg.filter = `blur(${6 * U}px) brightness(.8) contrast(2.4)`; sg.drawImage(cv, 0, 0, sm.width, sm.height);
  g.globalCompositeOperation = 'screen'; g.globalAlpha = 0.3; g.drawImage(sm, 0, 0, W, H); g.globalCompositeOperation = 'source-over'; g.globalAlpha = 1;
  const v = g.createRadialGradient(W / 2, H / 2, Math.min(W, H) * 0.45, W / 2, H / 2, Math.hypot(W, H) * 0.56);
  v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, 'rgba(0,0,0,.66)'); g.fillStyle = v; g.fillRect(0, 0, W, H);
  labels(t);
  g.globalAlpha = 0.62; text(S.note, W - 36 * U, H - 30 * U, 16, 500, '#c5d0df', 0, 'right'); g.globalAlpha = 1;
}

window.ready = (async () => {
  await Promise.all([500, 700, 900].map(w => document.fonts.load(`${w} 30px Inter`)));
  await new Promise(r => map.once('load', r));
  map.setTerrain({ source: 'dem', exaggeration: S.terrain });
  const rtt = map.painter.renderToTexture, diff = rtt?._textureDifference;      // lihat engine.js (maplibre-gl 6.23.1)
  if (diff) rtt._textureDifference = function (...a) { return diff.apply(this, a) === 'none' ? 'none' : 'recording'; };
  return { duration: S.duration, fps: S.fps };
})();
let sat = -1;
window.frame = async t => {
  const cam = camera(t), o = Math.round(ease(t, ...S.satellite) * 100) / 100;
  if (o !== sat) { sat = o; for (const id of ['satW', 'satE']) map.setPaintProperty(id, 'raster-opacity', o); }
  const idle = new Promise(r => map.once('idle', r)); map.jumpTo(cam); map.triggerRepaint(); const t0 = performance.now(); await idle; const t1 = performance.now();
  compose(t, cam); window.timing = [t1 - t0, performance.now() - t1].map(Math.round); return cv.toDataURL('image/jpeg', 0.95);
};

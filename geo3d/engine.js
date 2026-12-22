// Mesin adegan geo3d: globe + terrain MapLibre, jejak dan pesawat 3D di ketinggian, label, dan grading.
// Setiap frame hanya bergantung pada waktu t, jadi hasil render selalu sama dan bisa dibagi ke beberapa proses.
import * as maplibre from '/node_modules/maplibre-gl/dist/maplibre-gl.mjs';

const ml = maplibre.default ?? maplibre;
const RAD = Math.PI / 180, R = 6371008.8;
const S = await (await fetch('/scene.json')).json();
const q = new URLSearchParams(location.search);
const W = +q.get('w') || 1920, H = +q.get('h') || 1080, U = Math.min(W, H) / 1080;
const clamp = x => Math.min(1, Math.max(0, x));
const ease = (t, a, b) => { const x = clamp((t - a) / (b - a)); return x * x * x * (x * (6 * x - 15) + 10); };
const lerp = (a, b, k) => a + (b - a) * k;

// ---------- geometri bola (satuan jari-jari bumi, sumbu sama dengan MapLibre) ----------
const vec = (lng, lat, h = 0) => {
  const r = 1 + h / R, c = Math.cos(lat * RAD);
  return [Math.sin(lng * RAD) * c * r, Math.sin(lat * RAD) * r, Math.cos(lng * RAD) * c * r];
};
const add = (a, b, k = 1) => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k];
const norm = a => { const l = Math.hypot(...a) || 1; return a.map(x => x / l); };
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];

function spline(pts, per = 60) {           // Catmull-Rom, lalu disampel ulang agar kecepatannya rata
  const g = i => pts[Math.min(pts.length - 1, Math.max(0, i))], raw = [];
  for (let i = 0; i < pts.length - 1; i++) for (let k = 0; k < per; k++) {
    const u = k / per, [a, b, c, d] = [g(i - 1), g(i), g(i + 1), g(i + 2)];
    raw.push([0, 1].map(j => 0.5 * (2 * b[j] + (c[j] - a[j]) * u + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * u * u
      + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * u ** 3)));
  }
  raw.push(pts.at(-1));
  const cum = [0];
  for (let i = 1; i < raw.length; i++) cum.push(cum[i - 1] + Math.hypot(...add(vec(...raw[i]), vec(...raw[i - 1]), -1)));
  return { at(u) {
    const d = clamp(u) * cum.at(-1); let i = 1;
    while (i < cum.length - 1 && cum[i] < d) i++;
    const k = (d - cum[i - 1]) / (cum[i] - cum[i - 1] || 1);
    return [lerp(raw[i - 1][0], raw[i][0], k), lerp(raw[i - 1][1], raw[i][1], k)];
  } };
}
const flown = spline(S.route.flown), planned = spline(S.route.planned);
const ALT = S.route.altitude;
const progress = t => ease(t, ...S.route.fly) * 0.35 + clamp((t - S.route.fly[0]) / (S.route.fly[1] - S.route.fly[0])) * 0.65;
const climb = u => ALT * ease(u, 0, 0.13);

// ---------- kamera: kunci {t, u|lng/lat, zoom, pitch, bearing}, kurva Hermite ----------
const keys = S.camera.map(k => { const p = k.u != null ? flown.at(k.u) : [k.lng, k.lat]; return [k.t, p[0], p[1], k.zoom, k.pitch, k.bearing]; });
function camera(t) {
  let i = 0; while (i < keys.length - 2 && t > keys[i + 1][0]) i++;
  const a = keys[i], b = keys[i + 1], h = b[0] - a[0], x = clamp((t - a[0]) / h);
  const slope = (n, j) => n <= 0 || n >= keys.length - 1 ? 0 : (keys[n + 1][j] - keys[n - 1][j]) / (keys[n + 1][0] - keys[n - 1][0]);
  const f = j => (2 * x ** 3 - 3 * x * x + 1) * a[j] + (x ** 3 - 2 * x * x + x) * h * slope(i, j)
    + (3 * x * x - 2 * x ** 3) * b[j] + (x ** 3 - x * x) * h * slope(i + 1, j);
  // zoom ditulis untuk khatulistiwa; koreksi lintang menjaga jarak kamera tetap
  return { center: [f(1), f(2)], zoom: f(3) + Math.log2(Math.cos(f(2) * RAD)), pitch: Math.max(0, f(4)), bearing: f(5) };
}

// ---------- lapisan WebGL: tirai, pita menyala, pesawat ----------
const VS = `#version 300 es
uniform mat4 m; uniform vec4 clip; uniform vec2 view; in vec3 p; in vec3 n; in vec4 c; in vec2 o; out vec4 vc; out float vo; out float vs;
void main(){ vec4 a=m*vec4(p,1.); 
 if(o.y>0.){ vec4 b=m*vec4(p+n*.0005,1.); vec2 d=normalize((b.xy/b.w-a.xy/a.w)*view+1e-9); a.xy+=vec2(-d.y,d.x)*o.x*o.y/view*2.*a.w; }
 vc=c; vo=o.x; vs=dot(p,clip.xyz)+clip.w; gl_Position=a; }`;
const FS = `#version 300 es
precision highp float; in vec4 vc; in float vo; in float vs; uniform float soft; out vec4 f;
void main(){ if(vs<0.) discard; float k=soft>0.?pow(max(0.,1.-abs(vo)),soft):1.; f=vec4(vc.rgb*vc.a*k, soft>0.?0.:vc.a); }`;
let M = null, clipPlane = null, now = 0, cam = null;
const layer = {
  id: 'fx', type: 'custom', renderingMode: '3d',
  onAdd(_, gl) {
    const sh = (type, src) => { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(s)); return s; };
    const P = this.P = gl.createProgram();
    gl.attachShader(P, sh(gl.VERTEX_SHADER, VS)); gl.attachShader(P, sh(gl.FRAGMENT_SHADER, FS));
    ['p', 'n', 'c', 'o'].forEach((a, i) => gl.bindAttribLocation(P, i, a));
    gl.linkProgram(P); this.vao = gl.createVertexArray(); this.buf = gl.createBuffer();
  },
  draw(gl, v, soft) {
    if (!v.length) return;
    gl.bindBuffer(gl.ARRAY_BUFFER, this.buf); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(v), gl.DYNAMIC_DRAW);
    [[3, 0], [3, 12], [4, 24], [2, 40]].forEach(([n, off], i) => { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, n, gl.FLOAT, false, 48, off); });
    gl.uniform1f(gl.getUniformLocation(this.P, 'soft'), soft);
    gl.drawArrays(gl.TRIANGLES, 0, v.length / 12);
  },
  render(gl, o) {
    const d = o.defaultProjectionData; M = Array.from(d.mainMatrix); clipPlane = Array.from(d.clippingPlane);
    const u = n => gl.getUniformLocation(this.P, n);
    gl.useProgram(this.P); gl.bindVertexArray(this.vao);
    gl.uniformMatrix4fv(u('m'), false, new Float32Array(M)); gl.uniform4fv(u('clip'), clipPlane); gl.uniform2f(u('view'), W, H);
    gl.disable(gl.CULL_FACE); gl.disable(gl.STENCIL_TEST); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    gl.disable(gl.DEPTH_TEST); gl.depthMask(false);
    for (const [v, soft] of geometry(now)) if (soft >= 0) this.draw(gl, v, soft);
    const mesh = plane(now);
    if (mesh.length) { gl.enable(gl.DEPTH_TEST); gl.depthMask(true); gl.depthFunc(gl.LESS); gl.clearDepth(1); gl.clear(gl.DEPTH_BUFFER_BIT); this.draw(gl, mesh, 0); }
    gl.bindVertexArray(null);
  },
};
const hex = (h, a) => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16) / 255).concat(a);
function ribbon(pts, width, colorAt) {      // pts: posisi 3D; pita selalu menghadap kamera, lebar dalam piksel
  const v = [];
  for (let i = 0; i < pts.length - 1; i++) {
    const A = pts[i], B = pts[i + 1], d = norm(add(B, A, -1)), ca = colorAt(i / (pts.length - 1)), cb = colorAt((i + 1) / (pts.length - 1));
    const q1 = s => [...A, ...d, ...ca, s, width * U], q2 = s => [...B, ...d, ...cb, s, width * U];
    v.push(...q1(-1), ...q1(1), ...q2(1), ...q1(-1), ...q2(1), ...q2(-1));
  }
  return v;
}
function geometry(t) {
  const out = [], u = progress(t), C = S.colors, hit = S.hit.t, n = 160;
  if (t > S.route.fly[0]) {
    const pts = [], low = [], N = Math.max(2, Math.ceil(n * u));
    for (let i = 0; i <= N; i++) { const k = u * i / N, p = flown.at(k); pts.push(vec(...p, climb(k))); low.push(vec(...p, 0)); }
    const fade = 1 - 0.45 * ease(t, S.reveal[0], S.reveal[1]);
    const cur = [], z = [0, 0, 0], a1 = hex(C.trail, 0.30 * fade), a0 = hex(C.trail, 0.03);
    for (let i = 0; i < N; i++) for (const [p, c] of [[low[i], a0], [pts[i], a1], [pts[i + 1], a1], [low[i], a0], [pts[i + 1], a1], [low[i + 1], a0]]) cur.push(...p, ...z, ...c, 0, 0);
    out.push([cur, 0.0001]);                                                     // tirai cahaya dari tanah ke jejak
    out.push([ribbon(low, 5, () => hex('#000000', 0.55)), 0]);                   // bayangan jejak di tanah
    const tail = k => 0.35 + 0.65 * k ** 3;
    out.push([ribbon(pts, 26, k => hex(C.trail, 0.34 * tail(k))), 2.4]);
    out.push([ribbon(pts, 4.2, k => hex(C.core, tail(k))), 0.8]);
  }
  const r = ease(t, ...S.reveal);
  if (r > 0) for (let i = 0; i < 90; i++) {                                      // rencana yang tak pernah selesai
    const a = i / 90, b = (i + 0.55) / 90; if (b > r) break;
    const seg = [0, 0.5, 1].map(k => vec(...planned.at(lerp(a, b, k)), ALT * 0.7));
    out.push([ribbon(seg, 3.6, () => hex(C.plan, 0.85)), 0.6], [ribbon(seg, 14, () => hex(C.plan, 0.16)), 2]);
  }
  const P = S.route.flown.at(-1);
  for (let k = 0; k < 3; k++) {                                                  // jejak roket SA-2 (salvo tiga rudal)
    const a = clamp((t - hit + 1.0 - k * 0.12) / 0.9); if (a <= 0 || t > hit + 1.4) continue;
    const from = [P[0] + 5.2 + k * 0.7, P[1] - 0.6 + k * 0.8], pts = [];
    for (let i = 0; i <= 24; i++) { const s = a * i / 24; pts.push(vec(lerp(from[0], P[0], s), lerp(from[1], P[1], s), ALT * Math.sin(s * Math.PI / 2))); }
    const dim = 1 - ease(t, hit + 0.2, hit + 1.4);
    out.push([ribbon(pts, 3, s => hex('#ffffff', s * s * dim)), 0.8], [ribbon(pts, 18, s => hex(C.hit, 0.6 * s ** 3 * dim)), 2]);
  }
  for (let k = 0; k < 3; k++) {                                                  // gelombang di permukaan
    const a = (t - hit - k * 0.45) / 2.6; if (a <= 0 || a >= 1) continue;
    const c = [], rad = 3.2 * (1 - (1 - a) ** 3);
    for (let i = 0; i <= 72; i++) { const g = i * 5 * RAD; c.push(vec(P[0] + rad * Math.cos(g) / Math.cos(P[1] * RAD), P[1] + rad * Math.sin(g), 800)); }
    out.push([ribbon(c, 9, () => hex(C.hit, 0.7 * (1 - a) ** 1.5)), 1.6]);
  }
  return out;
}
// Siluet U-2 sederhana: badan ramping, sayap sangat panjang (kira-kira 80 kaki bentang, 50 kaki panjang)
function plane(t) {
  const u = progress(t), dead = t > (S.plane.hide ?? S.hit.t + 0.08); if (t < S.route.fly[0] || dead) return [];
  const p = flown.at(u), h = climb(u), a = vec(...p, h), up = norm(a), f0 = add(vec(...flown.at(Math.min(1, u + 0.004)), h), vec(...flown.at(Math.max(0, u - 0.004)), h), -1);
  const f = norm(add(f0, up, -dot(f0, up))), r = cross(f, up), appear = ease(t, S.route.fly[0], S.route.fly[0] + 0.6);
  const size = appear * S.plane.px * U * 2 * Math.PI / (512 * 2 ** cam.zoom) * Math.cos(cam.center[1] * RAD), v = [];
  const bank = 0.10 * Math.sin(t * 0.9), rb = norm(add(r, up, bank)), ub = norm(cross(rb, f));
  const P3 = ([x, y, z]) => add(add(add(a, rb, x * size), f, y * size), ub, z * size);
  const sun = norm(add(add(up, r, 0.9), f, 0.3));
  const tri = (A, B, C, base) => {
    const [x, y, z] = [A, B, C].map(P3); let nrm = norm(cross(add(y, x, -1), add(z, x, -1))); if (dot(nrm, up) < 0) nrm = nrm.map(k => -k);
    const l = 0.28 + 0.9 * Math.max(0, dot(nrm, sun)) ** 1.5, c = base.map(k => Math.min(1, k * l));
    for (const k of [x, y, z]) v.push(...k, 0, 0, 0, ...c, 1, 0, 0);
  };
  const body = [[-0.31, 0.004], [-0.2, 0.024], [0.0, 0.034], [0.16, 0.032], [0.26, 0.018], [0.32, 0.002]], G = [0.62, 0.66, 0.72];
  for (let i = 0; i < body.length - 1; i++) for (let k = 0; k < 10; k++) {
    const g = [k, k + 1].map(j => j * Math.PI / 5), [y0, r0] = body[i], [y1, r1] = body[i + 1];
    const A = [Math.cos(g[0]) * r0, y0, Math.sin(g[0]) * r0], B = [Math.cos(g[1]) * r0, y0, Math.sin(g[1]) * r0];
    const C = [Math.cos(g[0]) * r1, y1, Math.sin(g[0]) * r1], D = [Math.cos(g[1]) * r1, y1, Math.sin(g[1]) * r1];
    tri(A, B, C, G); tri(B, D, C, G);
  }
  for (const s of [-1, 1]) {
    tri([0, 0.07, 0.005], [s * 0.5, 0.0, 0.03], [s * 0.5, -0.03, 0.03], G); tri([0, 0.07, 0.005], [s * 0.5, -0.03, 0.03], [0, -0.06, 0.005], G);
    tri([0, -0.25, 0.02], [s * 0.13, -0.285, 0.025], [s * 0.13, -0.305, 0.025], G); tri([0, -0.25, 0.02], [s * 0.13, -0.305, 0.025], [0, -0.31, 0.02], G);
  }
  tri([0, -0.22, 0.02], [0, -0.30, 0.11], [0, -0.32, 0.02], G);
  return v;
}

// ---------- peta ----------
const box = document.getElementById('map'); box.style.cssText = `width:${W}px;height:${H}px`;
const dem = { type: 'raster-dem', tiles: [location.origin + '/dem/{z}/{x}/{y}.png'], encoding: 'terrarium', tileSize: 512, maxzoom: 9 };
const map = new ml.Map({
  container: box, interactive: false, fadeDuration: 0, attributionControl: false, pixelRatio: 1, maxPitch: 80,
  canvasContextAttributes: { preserveDrawingBuffer: true, antialias: true }, ...camera(0),
  style: {
    version: 8, transition: { duration: 0, delay: 0 }, projection: { type: 'globe' },
    sources: { base: { type: 'raster', tiles: [location.origin + '/base/{z}/{x}/{y}.jpg'], tileSize: 256, maxzoom: 6 }, dem, shade: dem, region: { type: 'geojson', data: S.region.data, tolerance: 0.2 } },
    layers: [
      { id: 'bg', type: 'background', paint: { 'background-color': '#03080f' } },
      { id: 'base', type: 'raster', source: 'base', paint: { 'raster-fade-duration': 0 } },
      { id: 'shade', type: 'hillshade', source: 'shade', paint: { 'hillshade-exaggeration': 0.55, 'hillshade-illumination-direction': 90, 'hillshade-illumination-anchor': 'map', 'hillshade-shadow-color': '#000206', 'hillshade-highlight-color': 'rgba(255,214,160,0.55)', 'hillshade-accent-color': '#05070c' } },
      { id: 'rf', type: 'fill', source: 'region', paint: { 'fill-color': S.colors.region, 'fill-opacity': 0, 'fill-antialias': false } },
      { id: 'rg', type: 'line', source: 'region', layout: { 'line-join': 'round' }, paint: { 'line-color': S.colors.region, 'line-width': 16 * U, 'line-blur': 14 * U, 'line-opacity': 0 } },
      { id: 'rl', type: 'line', source: 'region', layout: { 'line-join': 'round' }, paint: { 'line-color': '#ff9a86', 'line-width': 1.8 * U, 'line-opacity': 0 } },
    ],
    sky: { 'atmosphere-blend': 0.22, 'sky-color': '#071223', 'horizon-color': '#3f74ad', 'fog-color': '#0a1626', 'sky-horizon-blend': 0.6, 'horizon-fog-blend': 0.6, 'fog-ground-blend': 0.75 },
    light: { anchor: 'map', position: [1.5, 100, 55] },
  },
});
window.__map = map;
map.on('error', e => console.log('MAPERR', e.error?.message));

// ---------- komposit 2D ----------
const cv = document.createElement('canvas'); cv.width = W; cv.height = H; const g = cv.getContext('2d');
const sm = document.createElement('canvas'); sm.width = W >> 2; sm.height = H >> 2; const sg = sm.getContext('2d');
let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const stars = Array.from({ length: 1500 }, () => [rnd() * 3, rnd() * 2, 0.35 + rnd() ** 6 * 1.7, 0.2 + rnd() * 0.8]);
const grain = Array.from({ length: 6 }, () => { const c = document.createElement('canvas'); c.width = c.height = 256; const x = c.getContext('2d'), d = x.createImageData(256, 256); for (let i = 0; i < d.data.length; i += 4) { d.data[i] = d.data[i + 1] = d.data[i + 2] = 90 + rnd() * 76; d.data[i + 3] = 255; } x.putImageData(d, 0, 0); return c; });
function project(p) {
  const w = M[3] * p[0] + M[7] * p[1] + M[11] * p[2] + M[15];
  const x = (M[0] * p[0] + M[4] * p[1] + M[8] * p[2] + M[12]) / w, y = (M[1] * p[0] + M[5] * p[1] + M[9] * p[2] + M[13]) / w;
  return w > 0 && dot(p, clipPlane) + clipPlane[3] > 0 ? [(x + 1) / 2 * W, (1 - y) / 2 * H] : null;
}
const show = (t, [a, b]) => ease(t, a, a + 0.5) * (1 - ease(t, b - 0.4, b));
function compose(t) {
  g.globalAlpha = 1; g.filter = 'none'; g.globalCompositeOperation = 'source-over'; g.fillStyle = '#01030a'; g.fillRect(0, 0, W, H);
  g.fillStyle = '#dfe9ff'; const sx = cam.center[0] / 90 + cam.bearing / 120, sy = cam.pitch / 90 + cam.center[1] / 140;
  for (const [x, y, r, a] of stars) { g.globalAlpha = a * 0.75; g.beginPath(); g.arc((((x - sx) % 3 + 3) % 3) * W / 2 , (((y + sy) % 2 + 2) % 2) * H * 0.75, r * U, 0, 7); g.fill(); }
  g.globalAlpha = 1; g.drawImage(map.getCanvas(), 0, 0, W, H);
  const f = t - S.hit.t, P = project(vec(...S.route.flown.at(-1), ALT));
  if (f > 0 && f < 1.6 && P) {                                                   // ledakan
    const k = Math.exp(-f * 4), r = (60 + 340 * (1 - Math.exp(-f * 7))) * U, gr = g.createRadialGradient(...P, 0, ...P, r);
    gr.addColorStop(0, `rgba(255,250,235,${k})`); gr.addColorStop(0.18, `rgba(255,190,110,${0.8 * k})`); gr.addColorStop(0.5, `rgba(230,70,40,${0.3 * k})`); gr.addColorStop(1, 'rgba(120,20,10,0)');
    g.globalCompositeOperation = 'lighter'; g.fillStyle = gr; g.fillRect(P[0] - r, P[1] - r, 2 * r, 2 * r);
  }
  g.globalCompositeOperation = 'source-over'; sg.filter = `blur(${7 * U}px) brightness(.8) contrast(2.6)`; sg.drawImage(cv, 0, 0, sm.width, sm.height);
  g.globalCompositeOperation = 'screen'; g.globalAlpha = 0.38; g.drawImage(sm, 0, 0, W, H);   // bloom
  g.globalCompositeOperation = 'source-over'; g.globalAlpha = 1;
  const v = g.createRadialGradient(W / 2, H / 2, Math.min(W, H) * 0.42, W / 2, H / 2, Math.hypot(W, H) * 0.56);
  v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, 'rgba(0,0,0,.72)'); g.fillStyle = v; g.fillRect(0, 0, W, H);
  g.globalCompositeOperation = 'overlay'; g.globalAlpha = 0.16; g.fillStyle = g.createPattern(grain[Math.round(t * 30) % 6], 'repeat'); g.fillRect(0, 0, W, H);
  g.globalCompositeOperation = 'source-over'; g.globalAlpha = 1; labels(t);
}
const text = (s, x, y, size, weight, color, space = 0, align = 'left') => { g.font = `${weight} ${size * U}px Inter`; g.letterSpacing = `${space * U}px`; g.textAlign = align; g.fillStyle = color; g.fillText(s, x, y); };
function labels(t) {
  g.shadowColor = 'rgba(0,0,0,.9)'; g.shadowBlur = 10 * U;
  for (const L of S.labels) {
    const a = show(t, L.show), p = a > 0 && project(vec(L.lng, L.lat, L.h || 0)); if (!p) continue;
    g.globalAlpha = a; const col = L.color || '#ffffff';
    if (L.kind === 'area') { text(L.text, ...p, L.size || 46, 900, col, 14 * a + 4, 'center'); if (L.sub) text(L.sub, p[0], p[1] + 36 * U, 22, 500, '#e6c5bd', 4, 'center'); continue; }
    const [dx, dy] = (L.offset || [46, -46]).map(k => k * U), e = [p[0] + dx * a, p[1] + dy * a], s = dx < 0 ? -1 : 1;
    g.strokeStyle = col; g.lineWidth = 2 * U; g.beginPath(); g.moveTo(...p); g.lineTo(...e); g.lineTo(e[0] + s * 22 * U, e[1]); g.stroke();
    g.fillStyle = col; g.beginPath(); g.arc(...p, 6 * U, 0, 7); g.fill(); g.lineWidth = 1.5 * U; g.beginPath(); g.arc(...p, (12 + 3 * Math.sin(t * 4)) * U, 0, 7); g.stroke();
    text(L.text, e[0] + s * 32 * U, e[1] + 4 * U, 34, 700, '#ffffff', 1, s < 0 ? 'right' : 'left');
    if (L.sub) text(L.sub, e[0] + s * 32 * U, e[1] + 34 * U, 21, 500, col, 1, s < 0 ? 'right' : 'left');
  }
  for (const c of S.captions || []) { const a = show(t, c.show); if (a <= 0) continue; g.globalAlpha = a; const x = 72 * U, y = H - 110 * U; g.fillStyle = S.colors.trail; g.fillRect(x, y - 62 * U, 5 * U, 84 * U * a); text(c.title, x + 26 * U, y - 22 * U, 46, 900, '#ffffff', 3); text(c.sub, x + 26 * U, y + 18 * U, 23, 500, '#c5d0df', 1); }
  g.globalAlpha = 0.62; g.shadowBlur = 5 * U; text(S.note, W - 40 * U, H - 34 * U, 17, 500, '#c5d0df', 0, 'right'); g.globalAlpha = 1; g.shadowBlur = 0;
}

window.ready = (async () => {
  await Promise.all([500, 700, 900].map(w => document.fonts.load(`${w} 30px Inter`)));
  await new Promise(r => map.once('load', r));
  map.setTerrain({ source: 'dem', exaggeration: S.terrain }); map.addLayer(layer);
  // MapLibre memperbarui satu tekstur terrain per frame layar (hemat untuk interaksi). Saat merekam, itu berarti ~11 render
  // penuh per frame video, jadi semua tekstur yang berubah diperbarui sekaligus. Bergantung pada maplibre-gl 6.23.1 (dikunci).
  const rtt = map.painter.renderToTexture, diff = rtt?._textureDifference;
  if (diff) rtt._textureDifference = function (...a) { return diff.apply(this, a) === 'none' ? 'none' : 'recording'; };
  else console.log('PERINGATAN: optimasi terrain tidak aktif (versi maplibre-gl berbeda?)');
  return { duration: S.duration, fps: S.fps };
})();
const painted = {};                         // mengubah gaya memaksa terrain digambar ulang, jadi hanya bila nilainya berubah
function paint(id, prop, v) { v = Math.round(v * 200) / 200; if (painted[id] !== v) map.setPaintProperty(id, prop, painted[id] = v); }
window.frame = async t => {
  now = t; cam = camera(t); const k = show(t, S.region.show), z = 1 - 0.35 * ease(t, ...S.reveal);
  paint('rf', 'fill-opacity', 0.15 * k * z); paint('rg', 'line-opacity', 0.5 * k); paint('rl', 'line-opacity', 0.85 * k);
  const idle = new Promise(r => map.once('idle', r)); map.jumpTo(cam); map.triggerRepaint(); const t0 = performance.now(); await idle; const t1 = performance.now();
  compose(t); window.timing = [t1 - t0, performance.now() - t1].map(Math.round); return cv.toDataURL('image/jpeg', 0.95);
};

// Mesin film: menyusun satu video dokumenter dari shot meja dokumen 3D, foto arsip berkedalaman, rekonstruksi pesawat,
// dan urutan frame (adegan peta). Setiap frame hanya bergantung pada waktu t, jadi render bisa dibagi dan dilanjutkan.
import * as THREE from 'three';

const F = await (await fetch('/scene.json')).json();
const q = new URLSearchParams(location.search);
const W = +q.get('w') || 1920, H = +q.get('h') || 1080, U = Math.min(W, H) / 1080, TALL = H > W;
const clamp = x => Math.min(1, Math.max(0, x)), lerp = (a, b, k) => a + (b - a) * k;
const ease = (t, a, b) => { const x = clamp((t - a) / (b - a)); return x * x * x * (x * (6 * x - 15) + 10); };
const seeded = s => () => (s = (s * 16807) % 2147483647) / 2147483647;

// kunci {t, ...angka}: kurva Hermite, sama halusnya dengan kamera peta
function track(keys, t, def = {}) {
  const K = keys.map(k => ({ ...def, ...k })), out = {};
  let i = 0; while (i < K.length - 2 && t > K[i + 1].t) i++;
  if (K.length < 2) return K[0];
  const a = K[i], b = K[i + 1], h = b.t - a.t, x = clamp((t - a.t) / h);
  for (const p in a) {
    const s = n => n <= 0 || n >= K.length - 1 ? (K.length === 2 ? (K[1][p] - K[0][p]) / h : 0) : (K[n + 1][p] - K[n - 1][p]) / (K[n + 1].t - K[n - 1].t);
    out[p] = (2 * x ** 3 - 3 * x * x + 1) * a[p] + (x ** 3 - 2 * x * x + x) * h * s(i) + (3 * x * x - 2 * x ** 3) * b[p] + (x ** 3 - x * x) * h * s(i + 1);
  }
  return out;
}

const gl = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
gl.setPixelRatio(1); gl.setSize(W, H, false); gl.shadowMap.enabled = true; gl.shadowMap.type = THREE.PCFShadowMap;
gl.toneMapping = THREE.ACESFilmicToneMapping; gl.autoClear = false;
const textures = {};
async function tex(name, color = true) {
  if (textures[name]) return textures[name];
  const t = await new THREE.TextureLoader().loadAsync('/files/' + name);
  if (color) t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 4; return textures[name] = t;
}

// ---------- meja dokumen ----------
function deskTexture() {
  const n = 1024, c = document.createElement('canvas'); c.width = c.height = n; const g = c.getContext('2d'), r = seeded(11);
  g.fillStyle = '#2a1a10'; g.fillRect(0, 0, n, n);
  for (let i = 0; i < 900; i++) {                                   // serat kayu
    const y = r() * n, a = 0.05 + r() * 0.16; g.strokeStyle = r() < .5 ? `rgba(8,4,2,${a})` : `rgba(116,72,38,${a * .8})`; g.lineWidth = .6 + r() * 2.4;
    g.beginPath(); for (let x = 0; x <= n; x += 64) g.lineTo(x, y + Math.sin(x / n * 6.283 + i) * (2 + r() * 2)); g.stroke();
  }
  for (let k = 1; k < 3; k++) { g.fillStyle = 'rgba(0,0,0,.6)'; g.fillRect(0, k * n / 3, n, 3); }
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(3, 3); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t;
}
let wood = null;
async function buildDesk(S) {
  const scene = new THREE.Scene(); scene.background = new THREE.Color('#050302');
  wood ??= deskTexture();
  const table = new THREE.Mesh(new THREE.PlaneGeometry(14, 14), new THREE.MeshStandardMaterial({ map: wood, roughness: .62, metalness: 0 }));
  table.rotation.x = -Math.PI / 2; table.receiveShadow = true; scene.add(table);
  scene.add(new THREE.HemisphereLight('#5b7499', '#1a0f08', .55));
  const L = S.light || {}, lamp = new THREE.SpotLight('#ffd9a6', L.power || 62, 0, L.angle || .62, .75, 2);
  lamp.position.set(...(L.at || [-2.4, 3.6, -1.6])); lamp.target.position.set(...(L.to || [0, 0, 0])); lamp.castShadow = true;
  lamp.shadow.mapSize.set(1024, 1024); lamp.shadow.radius = 5; lamp.shadow.bias = -.0012; lamp.shadow.normalBias = .02; lamp.shadow.camera.near = 1; lamp.shadow.camera.far = 9; scene.add(lamp, lamp.target);
  const sheets = [];
  for (const [i, s] of S.sheets.entries()) {
    const map = await tex(s.tex), ar = map.image.height / map.image.width, g = new THREE.PlaneGeometry(s.w, s.w * ar, 40, 40), p = g.attributes.position;
    const curl = s.curl ?? .05, y = .004 + i * .012;
    for (let k = 0; k < p.count; k++) { const u = p.getX(k) / s.w * 2, v = p.getY(k) / (s.w * ar) * 2; p.setZ(k, curl * (Math.max(0, u * v * (s.flip || 1)) ** 3 * .9 + Math.abs(u) ** 8 * .25 + Math.abs(v) ** 10 * .3)); }
    g.computeVertexNormals();
    const m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ map, roughness: s.gloss ? .35 : .9, side: THREE.DoubleSide }));
    const box = new THREE.Group(); m.rotation.x = -Math.PI / 2; m.castShadow = m.receiveShadow = true; box.add(m);
    box.position.set(s.x || 0, y, s.z || 0); box.rotation.y = -(s.rot || 0) * Math.PI / 180; scene.add(box);
    sheets.push({ s, box, y, h: s.w * ar });
  }
  const marks = (S.marks || []).map(k => {                            // stabilo: digambar dari kiri ke kanan
    const o = sheets[k.sheet || 0], w = (k.x1 - k.x0) * o.s.w, hh = k.h * o.h;
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, hh), new THREE.MeshBasicMaterial({ color: k.color || '#ffd83a', blending: THREE.MultiplyBlending, premultipliedAlpha: true, transparent: true, toneMapped: false, depthWrite: false }));
    m.rotation.x = -Math.PI / 2; m.position.set((k.x0 - .5) * o.s.w, .006, (k.y - .5) * o.h); o.box.add(m); return { k, m, w };
  });
  const stamps = await Promise.all((S.stamps || []).map(async k => {
    const map = await tex(k.tex), o = sheets[k.sheet || 0], m = new THREE.Mesh(new THREE.PlaneGeometry(k.w, k.w * map.image.height / map.image.width), new THREE.MeshBasicMaterial({ map, transparent: true, depthWrite: false }));
    m.rotation.x = -Math.PI / 2; m.position.set((k.u - .5) * o.s.w, .012, (k.v - .5) * o.h); o.box.add(m); return { k, m };
  }));
  const r = seeded(5), n = 260, pos = new Float32Array(n * 3); for (let i = 0; i < n * 3; i++) pos[i] = i % 3 === 1 ? r() * 2.2 + .1 : (r() - .5) * 5;
  const dg = new THREE.BufferGeometry(); dg.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  const dust = new THREE.Points(dg, new THREE.PointsMaterial({ color: '#ffd9a8', size: .011, transparent: true, opacity: .4, depthWrite: false, blending: THREE.AdditiveBlending, map: softDot() })); scene.add(dust);
  const cam = new THREE.PerspectiveCamera(34, W / H, .05, 40);
  return { focus: true, draw(t) {
    const c = track(S.cam, t, { x: 0, z: 0, d: 2.4, tilt: 30, az: 0, roll: 0 }), a = c.tilt * Math.PI / 180, b = c.az * Math.PI / 180, d = c.d * (TALL ? (S.tall || 1.55) : 1);
    const sway = .006 * c.d; cam.position.set(c.x + Math.sin(a) * Math.sin(b) * d + sway * Math.sin(t * .7), Math.cos(a) * d + sway * Math.sin(t * .9 + 1), c.z + Math.sin(a) * Math.cos(b) * d);
    cam.up.set(-Math.sin(b) * Math.cos(a), Math.sin(a), -Math.cos(b) * Math.cos(a)); cam.lookAt(c.x, 0, c.z); cam.rotateZ(c.roll * Math.PI / 180);
    lamp.intensity = (L.power || 62) * (.94 + .04 * Math.sin(t * 5.1) * Math.sin(t * 2.3) + .03 * Math.sin(t * .8)) * ease(t, -.6, L.on ?? 0.01);
    const at = L.at || [-2.4, 3.6, -1.6], to = L.to || [0, 0, 0], fx = L.follow ? c.x : 0, fz = L.follow ? c.z : 0;
    lamp.position.set(at[0] + .35 * Math.sin(t * .35) + fx, at[1], at[2] + fz); lamp.target.position.set(to[0] + fx, 0, to[2] + fz);
    for (const { k, m, w } of marks) { const p = ease(t, k.t, k.t + (k.dur || .9)); m.visible = p > .001; m.scale.x = Math.max(.001, p); m.position.x = (k.x0 - .5) * sheets[k.sheet || 0].s.w + w * p / 2; }
    for (const { k, m } of stamps) { const p = clamp((t - k.t) / .16); m.visible = p > 0; m.scale.setScalar(lerp(1.7, 1, p ** 2)); m.material.opacity = p; }
    for (const o of sheets) if (o.s.slide) { const [t0, dx, dz, dr] = o.s.slide, p = 1 - (1 - clamp((t - t0) / .8)) ** 4; o.box.visible = t > t0; o.box.position.set((o.s.x || 0) + dx * (1 - p), o.y + .25 * (1 - p), (o.s.z || 0) + dz * (1 - p)); o.box.rotation.y = -((o.s.rot || 0) + (dr || 0) * (1 - p)) * Math.PI / 180; }
    dust.position.set(.12 * Math.sin(t * .21), .05 * Math.sin(t * .4), .02 * t); dust.rotation.y = t * .012;
    gl.toneMappingExposure = S.exposure || 1.15; gl.clear(); gl.render(scene, cam);
  } };
}
let dot = null;
function softDot() {
  if (dot) return dot; const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d'), r = g.createRadialGradient(32, 32, 0, 32, 32, 32);
  r.addColorStop(0, 'rgba(255,255,255,1)'); r.addColorStop(.4, 'rgba(255,255,255,.45)'); r.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = r; g.fillRect(0, 0, 64, 64); return dot = new THREE.CanvasTexture(c);
}

// ---------- foto arsip dengan kedalaman (parallax per piksel; isi foto tidak diubah) ----------
const quad = new THREE.PlaneGeometry(2, 2), flat = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
const VERT = 'varying vec2 v; void main(){ v=uv; gl_Position=vec4(position.xy,0.,1.); }';
async function buildPhoto(S) {
  const map = await tex(S.tex + '.jpg'), dep = await tex(S.tex + '_d.png', false), ar = map.image.width / map.image.height;
  const m = new THREE.ShaderMaterial({ depthTest: false, uniforms: { map: { value: map }, dep: { value: dep }, c: { value: new THREE.Vector4() }, k: { value: new THREE.Vector3() }, asp: { value: new THREE.Vector2() }, t: { value: 0 }, tint: { value: new THREE.Color(S.tint || '#ffffff') }, mono: { value: S.mono ?? 1 }, tv: { value: new THREE.Vector4(...(S.tv || [0, 0, 0, 0])) } },
    vertexShader: VERT, fragmentShader: `varying vec2 v; uniform sampler2D map, dep; uniform vec4 c; uniform vec3 k; uniform vec2 asp; uniform float t, mono; uniform vec3 tint; uniform vec4 tv;
    vec2 at(float d){ vec2 p=(v-.5)*asp; return c.xy + p/(c.z*(1.+d*c.w)) - k.xy*d; }
    void main(){ float d=1.; for(int i=0;i<18;i++){ if(texture2D(dep,at(d)).r>=d-.03) break; d-=1./18.; } d=max(d,0.); float e=texture2D(dep,at(d)).r; d=mix(d,e,.5);
      vec2 u=at(d); vec3 x=texture2D(map,clamp(u,.001,.999)).rgb; float l=dot(x,vec3(.3,.59,.11)); x=mix(x,vec3(l),mono);
      x=pow(x,vec3(1.18))*tint; x*=.9+.1*k.z;
      vec2 q=(u-tv.xy)/max(tv.zw,vec2(.0001)); float s=tv.z>0.?1.-smoothstep(.9,1.,pow(pow(abs(q.x),4.)+pow(abs(q.y),4.),.25)):0.;
      x*=1.+s*(.10*sin(u.y*900.)+.16*smoothstep(.0,.25,fract(u.y*.8+t*.35))*(1.-smoothstep(.25,.5,fract(u.y*.8+t*.35)))+.06*sin(t*47.)+.35);
      gl_FragColor=vec4(x,1.);
      #include <colorspace_fragment>
    }` });
  const scene = new THREE.Scene(); scene.add(new THREE.Mesh(quad, m)); const fit = W / H > ar ? [1, ar * H / W] : [W / H / ar, 1];
  return { draw(t) {
    const c = track(S.cam, t, { x: .5, y: .5, zoom: 1.08, push: 0, px: 0, py: 0 }), f = .92 + .08 * Math.sin(t * 2.1) * Math.sin(t * 5.3), wx = .0007 * Math.sin(t * 9.1) + .0006 * Math.sin(t * 23), wy = .0008 * Math.sin(t * 7.7 + 1);
    m.uniforms.asp.value.set(...fit); m.uniforms.c.value.set(c.x + wx, 1 - c.y + wy, c.zoom, c.push); m.uniforms.k.value.set(c.px, -c.py, f); m.uniforms.t.value = t; gl.toneMappingExposure = 1; gl.clear(); gl.render(scene, flat);
  } };
}

// ---------- langit stratosfer dan pesawat ----------
const NOISE = `float h(vec2 p){ p=fract(p*vec2(.1031,.1030)); p+=dot(p,p.yx+33.33); return fract((p.x+p.y)*p.x*17.); }
float n(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y); }
float fbm(vec2 p,int o){ float a=.5,s=0.; for(int i=0;i<o;i++){ s+=a*n(p); p=mat2(1.6,1.2,-1.2,1.6)*p+7.3; a*=.5; } return s; }`;
function sky() {
  const m = new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, uniforms: { inv: { value: new THREE.Matrix4() }, alt: { value: 16 }, off: { value: new THREE.Vector2() }, sun: { value: new THREE.Vector3() }, glare: { value: 0 }, cover: { value: .5 } },
    vertexShader: VERT, fragmentShader: `varying vec2 v; uniform mat4 inv; uniform float alt, glare, cover; uniform vec2 off; uniform vec3 sun; ${NOISE}
    float cloud(vec2 p,int o){ vec2 w=vec2(fbm(p*.055+3.,3),fbm(p*.055+11.,3)); return fbm(p*.16+w*2.2,o); }
    void main(){ vec4 a=inv*vec4(v*2.-1.,1.,1.); vec3 r=normalize(a.xyz/a.w); float R=1500.; float g=dot(r.xz,r.xz), A=g/(2.*R), D=r.y*r.y-4.*A*alt; float hor=-sqrt(max(0.,2.*alt/R));
      float e=r.y-hor*sqrt(g); float s=max(0.,dot(r,sun)); vec3 c;
      vec3 up=mix(vec3(.58,.72,.86),vec3(.09,.20,.40),smoothstep(0.,.07,e)); up=mix(up,vec3(.010,.022,.062),smoothstep(.03,.20,e)); up=mix(up,vec3(.001,.003,.010),smoothstep(.16,.5,e));
      up+=vec3(1.,.8,.55)*(pow(s,900.)*5.+pow(s,60.)*.35+pow(s,8.)*.10); c=up;
      if(r.y<0.&&D>0.){ float d=(-r.y-sqrt(D))/(2.*A); vec2 p=r.xz*d+off; float far=1.-exp(-d*d/26000.); int o=d<70.?7:5;
        float f=cloud(p,o), f2=cloud(p+normalize(sun.xz)*1.3,4); float k=smoothstep(cover-.14,cover+.16,f);
        float lit=clamp(.62+(f-f2)*3.2,0.,1.); vec3 cl=mix(vec3(.30,.38,.52),vec3(1.,.95,.87),lit)*(.55+.55*smoothstep(cover-.1,cover+.35,f));
        vec3 gr=mix(vec3(.030,.055,.085),vec3(.07,.085,.08),fbm(p*.05+40.,4)); float sh=smoothstep(cover-.12,cover+.12,cloud(p+normalize(sun.xz)*2.4,4)); gr*=1.-.45*sh;
        c=mix(gr,cl,k); c=mix(c,vec3(.55,.70,.88),far*.92); c=mix(c,up,smoothstep(.985,1.,far)); }
      c+=vec3(1.,.36,.08)*glare*(.35+.9*v.y*0.+.7*(1.-length(v-.5)));
      gl_FragColor=vec4(c,1.); }` });
  const s = new THREE.Scene(); s.add(new THREE.Mesh(quad, m)); return { s, m };
}
function loft(sections) {                       // tiap penampang: [[x,y,z],...] jumlah titik sama
  const n = sections[0].length, v = [], idx = []; sections.forEach(s => s.forEach(p => v.push(...p)));
  for (let i = 0; i < sections.length - 1; i++) for (let k = 0; k < n; k++) { const a = i * n + k, b = i * n + (k + 1) % n; idx.push(a, b, a + n, b, b + n, a + n); }
  for (const e of [0, sections.length - 1]) { const c = v.length / 3, m = [0, 1, 2].map(j => sections[e].reduce((s, p) => s + p[j], 0) / n); v.push(...m); for (let k = 0; k < n; k++) idx.push(c, e * n + k, e * n + (k + 1) % n); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(v, 3)); g.setIndex(idx); g.computeVertexNormals(); return g;
}
const foil = Array.from({ length: 20 }, (_, i) => { const a = i / 20 * 2 * Math.PI, x = (1 + Math.cos(a)) / 2; return [x, Math.sign(Math.sin(a)) * .6 * (.2969 * Math.sqrt(x) - .126 * x - .3516 * x * x + .2843 * x ** 3 - .1036 * x ** 4) * (Math.sin(a) > 0 ? 1.25 : .75)]; });
const wing = (root, tip, z0, z1, span, dy, thick, vertical) => loft(Array.from({ length: 9 }, (_, i) => { const k = i / 8, c = lerp(root, tip, k), z = lerp(z0, z1, k); return foil.map(([x, y]) => vertical ? [y * c * thick, k * span, z + x * c] : [k * span, y * c * thick + dy * k * k, z + x * c]); }));
// Bentuk U-2 dari ukuran umum: panjang sekitar 15 m, bentang sekitar 24 m. Hidung menghadap -z.
function aircraft() {
  const paint = new THREE.MeshStandardMaterial({ color: '#30343a', roughness: .5, metalness: .15, side: THREE.DoubleSide }), dark = new THREE.MeshStandardMaterial({ color: '#05070a', roughness: .3, metalness: .4 }), glass = new THREE.MeshStandardMaterial({ color: '#0b1016', roughness: .08, metalness: .9 });
  const G = new THREE.Group(), body = new THREE.Group(), add = (g, m, p = body) => { const x = new THREE.Mesh(g, m); p.add(x); return x; };
  const prof = [[-7.6, .03], [-7.3, .17], [-6.6, .36], [-5.4, .56], [-3.8, .72], [-1.5, .8], [1.5, .8], [3.6, .72], [5.4, .57], [6.8, .46], [7.4, .42]];
  add(loft(prof.map(([z, r]) => Array.from({ length: 24 }, (_, i) => { const a = i / 24 * 2 * Math.PI; return [Math.cos(a) * r, Math.sin(a) * r * 1.04, z]; }))), paint);
  const noz = add(new THREE.CylinderGeometry(.36, .36, .1, 20), dark); noz.rotation.x = Math.PI / 2; noz.position.z = 7.38;
  const can = add(new THREE.SphereGeometry(1, 24, 16), glass); can.scale.set(.42, .42, 1.15); can.position.set(0, .52, -4.6);
  for (const s of [-1, 1]) {
    const pod = add(new THREE.CapsuleGeometry(.42, 2.6, 6, 16), paint); pod.rotation.x = Math.PI / 2; pod.scale.set(.62, 1, .95); pod.position.set(s * .7, .08, -1.6);
    const lip = add(new THREE.CylinderGeometry(.34, .34, .1, 18), dark); lip.rotation.x = Math.PI / 2; lip.scale.x = .62; lip.position.set(s * .76, .08, -3.33);
  }
  const wings = [-1, 1].map(s => { const g = new THREE.Group(), w = add(wing(4.3, 1.35, -1.9, -.35, 11.6, -.28, .72), paint, g); w.scale.x = s; w.position.x = s * .5;
    const tipm = add(new THREE.CapsuleGeometry(.05, .7, 4, 8), paint, g); tipm.rotation.x = Math.PI / 2; tipm.position.set(s * 12.1, -.3, .3); g.position.y = .05; G.add(g); return g; });
  for (const s of [-1, 1]) { const w = add(wing(1.7, .75, 5.0, 5.55, 3.0, 0, .7), paint); w.scale.x = s; w.position.y = .22; }
  const fin = add(wing(2.7, 1.15, 4.3, 5.9, 2.7, 0, .7, true), paint); fin.position.y = .35;
  G.add(body); return { G, body, wings, paint };
}
function chute() {
  const G = new THREE.Group(), c = document.createElement('canvas'); c.width = 512; c.height = 64; const g = c.getContext('2d'); for (let i = 0; i < 16; i++) { g.fillStyle = i % 2 ? '#e9e4d8' : '#cfc8b8'; g.fillRect(i * 32, 0, 32, 64); g.fillStyle = 'rgba(60,50,40,.5)'; g.fillRect(i * 32, 0, 2, 64); }
  const map = new THREE.CanvasTexture(c); map.colorSpace = THREE.SRGBColorSpace;
  const geo = new THREE.SphereGeometry(3.6, 64, 20, 0, 6.2832, 0, 1.35), p = geo.attributes.position; for (let i = 0; i < p.count; i++) { const a = Math.atan2(p.getZ(i), p.getX(i)), y = p.getY(i) / 3.6, k = 1 + .045 * Math.abs(Math.cos(a * 8)) * (1 - y); p.setX(i, p.getX(i) * k); p.setZ(i, p.getZ(i) * k); } geo.computeVertexNormals();
  const top = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ map, roughness: .9, side: THREE.DoubleSide, emissive: '#3b342a', emissiveIntensity: .5 })); top.scale.y = .8; G.add(top);
  const line = []; for (let i = 0; i < 16; i++) { const a = i / 16 * 6.2832; line.push(Math.cos(a) * 3.55, .65, Math.sin(a) * 3.55, Math.cos(a) * .12, -6.2, Math.sin(a) * .12); }
  G.add(new THREE.LineSegments(new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(line, 3)), new THREE.LineBasicMaterial({ color: '#b9b2a4', transparent: true, opacity: .6 })));
  const suit = new THREE.MeshStandardMaterial({ color: '#4a4d42', roughness: .9 }), part = (r, l, x, y, z, rx = 0, rz = 0, mat = suit) => { const m = new THREE.Mesh(new THREE.CapsuleGeometry(r, l, 6, 12), mat); m.position.set(x, y, z); m.rotation.set(rx, 0, rz); G.add(m); };
  part(.19, .5, 0, -6.75, 0); part(.17, .04, 0, -6.2, 0, 0, 0, new THREE.MeshStandardMaterial({ color: '#d9d9d6', roughness: .35 }));
  for (const s of [-1, 1]) { part(.075, .5, s * .2, -6.25, 0, 0, s * -.35); part(.095, .42, s * .12, -7.3, .08, -.35); part(.085, .42, s * .12, -7.8, .02, .3); }
  return G;
}
function smokeTexture() {
  const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d'), r = seeded(21);
  for (let i = 0; i < 46; i++) { const a = r() * 6.283, d = r() * 34, x = 64 + Math.cos(a) * d, y = 64 + Math.sin(a) * d, s = 10 + r() * 20, k = g.createRadialGradient(x, y, 0, x, y, s), v = 150 + r() * 100 | 0; k.addColorStop(0, `rgba(${v},${v},${v},.16)`); k.addColorStop(1, `rgba(${v},${v},${v},0)`); g.fillStyle = k; g.fillRect(0, 0, 128, 128); }
  return new THREE.CanvasTexture(c);
}
let air = null;
async function buildFlight(S) {
  if (!air) {
    const target = new THREE.WebGLRenderTarget(Math.round(W / 2), Math.round(H / 2), { type: THREE.HalfFloatType }), sk = sky(), scene = new THREE.Scene(), A = aircraft();
    const blit = new THREE.Scene(); blit.add(new THREE.Mesh(quad, new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, uniforms: { map: { value: target.texture } }, vertexShader: VERT, fragmentShader: 'varying vec2 v; uniform sampler2D map; void main(){ gl_FragColor=vec4(texture2D(map,v).rgb,1.);\n #include <tonemapping_fragment>\n #include <colorspace_fragment>\n }' })));
    const env = new THREE.Scene(); env.add(new THREE.Mesh(new THREE.SphereGeometry(10, 32, 16), new THREE.ShaderMaterial({ side: THREE.BackSide, vertexShader: 'varying vec3 p; void main(){ p=position; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }', fragmentShader: 'varying vec3 p; void main(){ float y=normalize(p).y; vec3 c=y>0.?mix(vec3(.55,.75,1.),vec3(.02,.05,.14),smoothstep(0.,.35,y)):mix(vec3(.62,.74,.92),vec3(.62,.66,.72),smoothstep(0.,-.4,y)); gl_FragColor=vec4(c,1.); }' })));
    scene.environment = new THREE.PMREMGenerator(gl).fromScene(env).texture; scene.environmentIntensity = .9;
    const sun = new THREE.DirectionalLight('#fff0d8', 3.6), glow = new THREE.PointLight('#ff7a22', 0, 0, 1.2); const fill = new THREE.DirectionalLight('#c3d2e6', 1.0); fill.position.set(-60, 18, 50); scene.add(sun, glow, fill, A.G);
    const par = chute(); scene.add(par);
    const r = seeded(77), bits = Array.from({ length: 70 }, () => { const m = new THREE.Mesh(new THREE.BoxGeometry(.1 + r() * .7, .03, .1 + r() * .5), A.paint); m.v = [(r() - .5) * 16, (r() - .35) * 9, (r() - .3) * 22, r() * 9, r() * 9]; scene.add(m); return m; });
    const st = smokeTexture(), smoke = Array.from({ length: 70 }, (_, i) => { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: st, transparent: true, depthWrite: false, opacity: 0, rotation: r() * 6 })); s.r = [r(), r(), r()]; scene.add(s); return s; });
    air = { target, sk, scene, A, blit, sun, glow, par, bits, smoke };
  }
  const cam = new THREE.PerspectiveCamera(36, W / H, .5, 900), sun = new THREE.Vector3(...(S.sun || [.62, .30, -.72])).normalize(), B = S.breakup ?? 1e9;
  const pose = t => track(S.plane || [{ t: 0 }], t, { x: 0, y: 0, z: 0, pitch: 0, yaw: 0, roll: 0 });
  return { draw(t) {
    const { target, sk, scene, A, blit, glow, par, bits, smoke } = air, c = track(S.cam, t, { az: 0, el: 0, d: 40, tx: 0, ty: 0, tz: 0, alt: 16, fov: 34, roll: 0, shake: 0 }), D = Math.PI / 180;
    const hit = S.hit != null ? t - S.hit : -1, sh = c.shake + (hit > 0 ? 1.6 * Math.exp(-hit * 1.3) : 0), jx = sh * (Math.sin(t * 61) + Math.sin(t * 37 + 2)) * .12, jy = sh * (Math.sin(t * 53 + 1) + Math.sin(t * 43)) * .12;
    cam.fov = c.fov * (TALL ? 1.35 : 1); cam.updateProjectionMatrix();
    cam.position.set(c.tx + Math.sin(c.az * D) * Math.cos(c.el * D) * c.d, c.ty + Math.sin(c.el * D) * c.d, c.tz + Math.cos(c.az * D) * Math.cos(c.el * D) * c.d);
    cam.up.set(0, 1, 0); cam.lookAt(c.tx + jx, c.ty + jy, c.tz); cam.rotateZ((c.roll + sh * .5 * Math.sin(t * 29)) * D); cam.updateMatrixWorld();
    const rot = new THREE.Matrix4().extractRotation(cam.matrixWorld); sk.m.uniforms.inv.value.copy(rot).multiply(cam.projectionMatrixInverse);
    const orange = hit > -.02 ? Math.min(1, (hit + .02) * 9) * (1.5 * Math.exp(-hit * 1.1) + .10 * Math.exp(-hit * .25)) : 0;
    sk.m.uniforms.alt.value = c.alt; sk.m.uniforms.off.value.set((S.at || [0, 0])[0], (S.at || [0, 0])[1] - t * (S.speed ?? 1.5)); sk.m.uniforms.sun.value.copy(sun); sk.m.uniforms.glare.value = orange; sk.m.uniforms.cover.value = S.cover || .47;
    air.sun.position.copy(sun).multiplyScalar(100); glow.intensity = orange * 900; glow.position.set(4, -5, 16);
    const p = pose(t), flying = !S.chute; A.G.visible = flying; par.visible = !!S.chute;
    if (flying) {
      A.G.position.set(p.x, p.y + .12 * Math.sin(t * .8), p.z); A.G.rotation.set(p.pitch * D, p.yaw * D, (p.roll + .8 * Math.sin(t * .6)) * D, 'YXZ');
      const b = t - B; A.wings.forEach((w, i) => { const s = i ? 1 : -1, k = Math.max(0, b - i * .22); w.rotation.set(k * (1.7 + i * .6), 0, s * (.018 * Math.sin(t * 1.7) + k * 2.1)); w.position.set(s * (k * 5 + k * k * 1.5), .05 + k * 4 - k * k * 2.5, k * 7 + k * k * 5); w.visible = k < 4; });
    } else { par.position.set(p.x, p.y, p.z); par.rotation.set(.09 * Math.sin(t * .9), t * .12, .11 * Math.sin(t * .75 + 1)); }
    bits.forEach(m => { const k = t - B; m.visible = k > 0 && k < 4; if (m.visible) { m.position.set(p.x + m.v[0] * k, p.y + m.v[1] * k - 3 * k * k, p.z + 2 + m.v[2] * k); m.rotation.set(m.v[3] * k, m.v[4] * k, 0); } });
    const T0 = S.smoke; smoke.forEach((s, i) => { s.visible = false; if (T0 == null) return; const step = .07, n = Math.floor((t - T0) / step) - i; if (n < 0) return; const born = T0 + n * step, age = t - born, o = pose(born), [wx, wy, wz] = S.wind || [0, 0, 14];
      s.visible = true; s.position.set(o.x + wx * age + (s.r[0] - .5) * (1 + age), o.y + wy * age + (s.r[1] - .5) * (1 + age), o.z + 5 * Math.cos(o.yaw * D) + wz * age); s.scale.setScalar(1.8 + age * 4.2); s.material.opacity = .85 * Math.exp(-age * .55) * Math.min(1, age * 6); s.material.color.set('#6b6e76').lerp(new THREE.Color('#ff8a3a'), Math.exp(-age * 5) * .8); });
    gl.toneMappingExposure = S.exposure || .95; gl.setRenderTarget(target); gl.clear(); gl.render(sk.s, flat); gl.setRenderTarget(null); gl.clear(); gl.render(blit, flat); gl.clearDepth(); gl.render(scene, cam);
  } };
}
// ---------- urutan frame (adegan peta, cuplikan arsip) ----------
function buildFrames(S) {
  const img = new Image(); return { image: img, async draw(t) { const i = Math.min(S.count - 1, Math.max(0, Math.round((t * (S.rate || 1) + (S.from || 0)) * S.fps))); img.src = `/files/${S.dir}/${String(i + (S.base || 0)).padStart(5, '0')}.jpg`; await img.decode(); } };
}
// ---------- globe: pin, jalur, dan jarak (aman di kutub, tempat peta Mercator tidak bisa dipakai) ----------
const onGlobe = (lon, lat, r = 1) => { const a = lon * Math.PI / 180, b = lat * Math.PI / 180; return new THREE.Vector3(Math.cos(b) * Math.sin(a), Math.sin(b), Math.cos(b) * Math.cos(a)).multiplyScalar(r); };
async function buildPlanet(S) {
  const map = await tex(S.tex || 'earth.jpg'), scene = new THREE.Scene(); map.wrapS = THREE.RepeatWrapping; map.anisotropy = 8;
  const geo = new THREE.SphereGeometry(1, 256, 160); geo.rotateY(-Math.PI / 2);          // bujur 0 menghadap +z
  const mat = new THREE.ShaderMaterial({ uniforms: { map: { value: map }, sun: { value: onGlobe(...(S.sun || [-40, -20])) } },
    vertexShader: 'varying vec2 v; varying vec3 n, w; void main(){ v=uv; n=normalize(position); w=position; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: `varying vec2 v; varying vec3 n, w; uniform sampler2D map; uniform vec3 sun;
    void main(){ vec3 c=texture2D(map,v).rgb; float l=dot(c,vec3(.3,.59,.11)), sea=smoothstep(.0,.10,c.b-c.r)*(1.-smoothstep(.42,.56,l));
      vec3 land=mix(vec3(.05,.075,.12),vec3(.40,.50,.64),smoothstep(.12,.95,l)), x=mix(land,vec3(.010,.028,.062)+c*.05,sea);
      float d=.42+.75*max(0.,dot(n,normalize(sun))), rim=pow(1.-max(0.,dot(n,normalize(cameraPosition-w))),3.2);
      gl_FragColor=vec4(x*d+vec3(.10,.30,.62)*rim*.9,1.);
      #include <colorspace_fragment>
    }` });
  scene.add(new THREE.Mesh(geo, mat));
  scene.add(new THREE.Mesh(new THREE.SphereGeometry(1.035, 128, 80), new THREE.ShaderMaterial({ side: THREE.BackSide, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: 'varying vec3 n, w; void main(){ n=normalize(position); w=position; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: 'varying vec3 n, w; void main(){ float k=pow(clamp(-dot(n,normalize(cameraPosition-w))*2.6,0.,1.),2.); gl_FragColor=vec4(vec3(.16,.42,.85)*k*.8,k); }' })));
  const r = seeded(31), sp = []; for (let i = 0; i < 1800; i++) { const a = r() * 6.2832, y = r() * 2 - 1, q = Math.sqrt(1 - y * y); sp.push(Math.cos(a) * q * 60, y * 60, Math.sin(a) * q * 60); }
  scene.add(new THREE.Points(new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(sp, 3)), new THREE.PointsMaterial({ color: '#9fb4d0', size: 1.3, sizeAttenuation: false, transparent: true, opacity: .55 })));
  const arcs = (S.arcs || []).map(k => {
    const P = k.pts.map(p => onGlobe(...p)), pts = [], N = 160, seg = P.length - 1;
    for (let i = 0; i <= N; i++) { const u = i / N * seg, j = Math.min(seg - 1, Math.floor(u)), f = u - j, a = P[j].angleTo(P[j + 1]), q = Math.sin(a) || 1; pts.push(P[j].clone().multiplyScalar(Math.sin((1 - f) * a) / q).addScaledVector(P[j + 1], Math.sin(f * a) / q).normalize().multiplyScalar(1.003 + (k.h || 0) * Math.sin(Math.PI * i / N))); }
    const g3 = new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 320, k.w || .0028, 8), m = new THREE.Mesh(g3, new THREE.MeshBasicMaterial({ color: k.color || '#ffab2e', transparent: true })); scene.add(m); return { k, m, n: g3.index.count };
  });
  const cam = new THREE.PerspectiveCamera(34, W / H, .01, 100);
  return { draw(t) {
    const c = track(S.cam, t, { lon: 0, lat: -80, d: 2, tilt: 0, az: 0 }), o = onGlobe(c.lon, c.lat), n = o.clone(), D = Math.PI / 180;
    const north = new THREE.Vector3(0, 1, 0).addScaledVector(n, -n.y).normalize(), east = new THREE.Vector3().crossVectors(north, n), dir = north.multiplyScalar(Math.cos(c.az * D)).addScaledVector(east, Math.sin(c.az * D));
    cam.position.copy(o).addScaledVector(n, Math.cos(c.tilt * D) * c.d * (TALL ? 1.5 : 1)).addScaledVector(dir, -Math.sin(c.tilt * D) * c.d * (TALL ? 1.5 : 1)); cam.up.copy(dir); cam.lookAt(o); cam.updateMatrixWorld();
    for (const { k, m, n: all } of arcs) { m.geometry.setDrawRange(0, Math.floor(all / 48 * ease(t, k.t[0], k.t[1])) * 48); m.material.opacity = k.until ? 1 - ease(t, k.until, k.until + .4) : 1; }
    gl.toneMappingExposure = 1; gl.setClearColor('#02040a'); gl.clear(); gl.render(scene, cam); gl.setClearColor('#000000');
  }, labels(t) {
    for (const k of S.pins || []) {
      const a = show(t, k.t, k.until ?? 1e9), p = onGlobe(k.lon, k.lat, 1.003); if (a <= 0 || p.clone().normalize().dot(cam.position.clone().sub(p).normalize()) < .02) continue;
      p.project(cam); const x = (p.x + 1) / 2 * W, y = (1 - p.y) / 2 * H, col = k.color || '#ffab2e', z = (k.size || 34) * U, dx = (k.dx ?? 46) * U, dy = (k.dy ?? -46) * U; g.globalAlpha = a; g.shadowColor = 'rgba(0,0,0,.9)'; g.shadowBlur = 10 * U;
      if (!k.bare) { const w = (t * .8 - k.t * .8) % 1; g.strokeStyle = col; g.lineWidth = 2.5 * U; g.globalAlpha = a * (1 - w); g.beginPath(); g.arc(x, y, (10 + 34 * w) * U, 0, 6.2832); g.stroke(); g.globalAlpha = a; g.fillStyle = col; g.beginPath(); g.arc(x, y, 9 * U, 0, 6.2832); g.fill(); g.beginPath(); g.moveTo(x, y); g.lineTo(x + dx * .86, y + dy * .86); g.stroke(); }
      const al = k.bare ? 'center' : dx < 0 ? 'right' : 'left'; type(k.label, x + dx, y + dy, k.size || 34, 900, k.bare ? col : '#ffffff', .5, al); if (k.sub) type(k.sub, x + dx, y + dy + z * .82, k.subsize || 22, 500, '#cfd8e4', .3, al);
    }
    g.globalAlpha = 1; g.shadowBlur = 0;
  } };
}
const BUILD = { desk: buildDesk, photo: buildPhoto, flight: buildFlight, frames: buildFrames, planet: buildPlanet };

// ---------- komposit ----------
const cv = document.createElement('canvas'); cv.width = W; cv.height = H; const g = cv.getContext('2d');
const mk = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return [c, c.getContext('2d')]; };
const [sm, sg] = mk(W >> 2, H >> 2), [bl, bg] = mk(W >> 2, H >> 2);
const rnd = seeded(9), grain = Array.from({ length: 6 }, () => { const [c, x] = mk(256, 256), d = x.createImageData(256, 256); for (let i = 0; i < d.data.length; i += 4) { d.data[i] = d.data[i + 1] = d.data[i + 2] = 82 + rnd() * 92; d.data[i + 3] = 255; } x.putImageData(d, 0, 0); return c; });
const type = (s, x, y, size, weight, color, sp = 0, al = 'left') => { g.font = `${weight} ${size * U}px Inter`; g.letterSpacing = `${sp * U}px`; g.textAlign = al; g.fillStyle = color; g.fillText(s, x, y); };
const show = (t, a, b, f = .45) => ease(t, a, a + f) * (1 - ease(t, b - .35, b));
const built = {};
async function layer(i, t) {
  const S = F.shots[i]; built[i] ??= await BUILD[S.type](S); await built[i].draw(t - S.a);
  g.drawImage(built[i].image || gl.domElement, 0, 0, W, H);
  built[i].labels?.(t - S.a);
  if (built[i].focus) {                                               // fokus sempit: tepi atas dan bawah melembut
    bg.filter = `blur(${3.2 * U}px)`; bg.globalCompositeOperation = 'copy'; bg.drawImage(cv, 0, 0, bl.width, bl.height); bg.filter = 'none'; bg.globalCompositeOperation = 'destination-in';
    const f = bg.createLinearGradient(0, 0, 0, bl.height); f.addColorStop(0, 'rgba(0,0,0,1)'); f.addColorStop(.24, 'rgba(0,0,0,0)'); f.addColorStop(.78, 'rgba(0,0,0,0)'); f.addColorStop(1, 'rgba(0,0,0,1)'); bg.fillStyle = f; bg.fillRect(0, 0, bl.width, bl.height);
    g.drawImage(bl, 0, 0, W, H);
  }
}
async function compose(t) {
  let i = F.shots.findIndex(s => t < s.b - 1e-6); if (i < 0) i = F.shots.length - 1;
  const S = F.shots[i], u = t - S.a, x = S.xf ?? .4;
  g.globalAlpha = 1; g.globalCompositeOperation = 'source-over'; g.filter = 'none';
  if (i && u < x) { await layer(i - 1, t); const [c, k] = mk(W, H); k.drawImage(cv, 0, 0); await layer(i, t); g.globalAlpha = 1 - ease(u, 0, x); g.drawImage(c, 0, 0); g.globalAlpha = 1; } else await layer(i, t);
  if (S.type !== 'frames' || S.grade) {
    g.globalCompositeOperation = 'source-over'; sg.filter = `blur(${7 * U}px) brightness(.75) contrast(2.2)`; sg.drawImage(cv, 0, 0, sm.width, sm.height); g.globalCompositeOperation = 'screen'; g.globalAlpha = .22; g.drawImage(sm, 0, 0, W, H);
    g.globalCompositeOperation = 'source-over'; g.globalAlpha = 1; const v = g.createRadialGradient(W / 2, H / 2, Math.min(W, H) * .45, W / 2, H / 2, Math.hypot(W, H) * .56); v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, 'rgba(0,0,0,.68)'); g.fillStyle = v; g.fillRect(0, 0, W, H);
    g.globalCompositeOperation = 'overlay'; g.globalAlpha = .17; g.fillStyle = g.createPattern(grain[Math.round(t * 30) % 6], 'repeat'); g.save(); g.scale(1.4, 1.4); g.fillRect(0, 0, W, H); g.restore();
  }
  g.globalCompositeOperation = 'source-over'; g.globalAlpha = 1;
  const len = S.b - S.a, dark = Math.max(S.fadeIn ? 1 - ease(u, 0, S.fadeIn) : 0, S.fadeOut ? ease(u, len - S.fadeOut, len) : 0); if (dark) { g.fillStyle = `rgba(0,0,0,${dark})`; g.fillRect(0, 0, W, H); }
  overlay(S, u, len, 1);
  const d = (F.subs || []).find(k => t >= k.t0 && t < k.t1); if (d) subs(d);
  const c = (F.caps || []).find(k => t >= k.t0 && t < k.t1); if (c) {              // teks narasi untuk versi vertikal
    const y = H * (F.capY || .69), z = 74 * U, k = 1 + .10 * (1 - ease(t, c.t0, c.t0 + .16)); g.save(); g.translate(W / 2, y); g.scale(k, k); g.font = `900 ${z}px Inter`; g.letterSpacing = '0px'; g.wordSpacing = `${14 * U}px`; g.textAlign = 'center'; g.lineJoin = 'round';
    const rows = c.s.split('\n'); rows.forEach((r, n) => { const yy = (n - (rows.length - 1) / 2) * z * 1.14; g.strokeStyle = 'rgba(0,0,0,.92)'; g.lineWidth = 15 * U; g.strokeText(r, 0, yy); g.fillStyle = c.hot ? '#ffc24a' : '#ffffff'; g.fillText(r, 0, yy); }); g.wordSpacing = '0px'; g.restore();
  }
}
function subs(d) {                                                   // dua bahasa: Inggris di atas, Indonesia di bawahnya
  g.save(); g.textAlign = 'center'; g.lineJoin = 'round'; g.letterSpacing = '0px'; g.shadowBlur = 0; const font = (w, z) => { g.font = `${w} ${z}px Inter`; };
  if (TALL) {                                                         // Inggris sudah tampil besar lewat caps; di sini hanya terjemahannya, maksimal dua baris
    const z = 44 * U; font(700, z); const words = d.id.split(' '), rows = ['']; for (const w of words) { const s = `${rows.at(-1)} ${w}`.trim(); if (g.measureText(s).width > 830 * U && rows.at(-1)) rows.push(w); else rows[rows.length - 1] = s; }
    rows.forEach((r, n) => { const y = H * (F.capY || .69) + (138 + n * 54) * U; g.strokeStyle = 'rgba(0,0,0,.9)'; g.lineWidth = 10 * U; g.strokeText(r, W / 2, y); g.fillStyle = '#ffe2a8'; g.fillText(r, W / 2, y); });
  } else {
    const a = 46 * U, b = 40 * U, x = W / 2; font(800, a); const wa = g.measureText(d.en).width; font(600, b); const w = Math.max(wa, g.measureText(d.id).width) + 56 * U;
    g.fillStyle = 'rgba(4,8,16,.62)'; g.beginPath(); g.roundRect(x - w / 2, H - 158 * U, w, 128 * U, 12 * U); g.fill();
    font(800, a); g.fillStyle = '#ffffff'; g.fillText(d.en, x, H - 104 * U); font(600, b); g.fillStyle = '#ffd68a'; g.fillText(d.id, x, H - 52 * U);
  }
  g.restore();
}
function overlay(S, u, len) {
  const mX = (TALL ? 60 : 72) * U; g.shadowColor = 'rgba(0,0,0,.85)'; g.shadowBlur = 12 * U;
  if (S.src) { g.globalAlpha = .86 * show(u, .5, len + .4); g.fillStyle = 'rgba(0,0,0,.42)'; g.shadowBlur = 0; g.font = `600 ${28 * U}px Inter`; g.letterSpacing = `${.6 * U}px`; const w = g.measureText(S.src).width, y = TALL ? H - 270 * U : F.subs ? (S.badge ? 154 : 72) * U : H - 52 * U; g.fillRect(W - 40 * U - w - 14 * U, y - 34 * U, w + 28 * U, 48 * U); type(S.src, W - 40 * U, y, 28, 600, '#e6ebf2', .6, 'right'); g.shadowBlur = 12 * U; }
  if (S.badge) { g.globalAlpha = .92 * show(u, .3, len + .4); g.font = `700 ${32 * U}px Inter`; g.letterSpacing = `${2 * U}px`; const w = g.measureText(S.badge).width, y = (TALL ? 184 : 80) * U; g.shadowBlur = 0; g.fillStyle = 'rgba(8,12,20,.6)'; g.fillRect(W - 40 * U - w - 32 * U, y - 42 * U, w + 32 * U, 62 * U); g.strokeStyle = '#ffab2e'; g.lineWidth = 1.5 * U; g.strokeRect(W - 40 * U - w - 32 * U, y - 42 * U, w + 32 * U, 62 * U); type(S.badge, W - 40 * U - 15 * U, y, 32, 700, '#ffcf87', 2, 'right'); g.shadowBlur = 12 * U; }
  if (S.chapter && !TALL) { g.globalAlpha = show(u, .3, 4.2); const y = 92 * U; g.fillStyle = '#ffab2e'; g.fillRect(mX, y - 48 * U, 5 * U, 64 * U); type(`PART ${S.chapter[0]}`, mX + 24 * U, y - 26 * U, 20, 700, '#ffab2e', 4); type(S.chapter[1].toUpperCase(), mX + 24 * U, y + 14 * U, 36, 900, '#ffffff', 2); }
  for (const T of S.texts || []) {
    const a = show(u, T.t[0], T.t[1]); if (a <= 0) continue; g.globalAlpha = a; const al = T.align || 'left', x = (T.x ?? .0375) * W, y = (TALL && T.ty != null ? T.ty : T.y ?? (F.subs ? .77 : .86)) * H, z = T.size || 60, k = 1 - ease(u, T.t[0], T.t[0] + .7);
    const sz = TALL ? z * (T.tk || .8) : z; if (T.bar) { g.fillStyle = T.bar; g.fillRect(x - 24 * U, y - sz * .82 * U, 5 * U, (sz + (T.sub ? 40 : 0)) * U * (1 - k)); }
    type(T.s, x, y + k * 14 * U, sz, T.w || 900, T.color || '#ffffff', (T.sp ?? 1) + k * 5, al); if (T.sub) { const sy = y + (sz * .32 + 26) * U + k * 14 * U, ss = T.subsize || 25; g.save(); g.font = `700 ${ss * U}px Inter`; g.letterSpacing = `${U}px`; g.textAlign = al; g.lineJoin = 'round'; g.lineWidth = 6 * U; g.strokeStyle = 'rgba(5,8,14,.85)'; g.strokeText(T.sub, x, sy); g.restore(); type(T.sub, x, sy, ss, 700, T.subcolor || '#ffffff', 1, al); }
  }
  g.globalAlpha = 1; g.shadowBlur = 0;
}
window.ready = (async () => { await Promise.all([500, 700, 900].map(w => document.fonts.load(`${w} 30px Inter`))); return { duration: F.duration, fps: F.fps }; })();
window.frame = async t => { const a = performance.now(); await compose(t); window.timing = [Math.round(performance.now() - a)]; return cv.toDataURL('image/jpeg', .95); };

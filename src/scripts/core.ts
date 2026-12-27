import * as THREE from 'three';

export type Layer = { n: number; th: number; c: number; t: string; d: string; id: string; e?: 1 };
export type Gap = { from: number; to: number; when: string; why: string };
type Slot = { n: number; to: number; y0: number; y1: number; layer?: Layer; gap?: Gap };

const R = 1.45;
const SEG = 88;
const TILT = 0.035;

const rand = (n: number) => { const s = Math.sin(n * 127.1) * 43758.5453; return s - Math.floor(s); };
/** 沿圆周首尾相接的平滑噪声 */
const ring = (a: number, seed: number) =>
  Math.sin(a * 2 + seed * 1.7) * 0.5 + Math.sin(a * 3 - seed * 0.9) * 0.3 + Math.sin(a * 7 + seed * 2.3) * 0.2;

function grain() {
  const S = 256, h = new Float32Array(S * S), px = new Uint8Array(S * S * 4);
  for (let o = 1; o <= 32; o *= 2) {
    const g = 8 * o; if (g > S) break;
    const v = Array.from({ length: g * g }, (_, i) => rand(i + o * 991));
    for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
      const fx = (x / S) * g, fy = (y / S) * g, x0 = fx | 0, y0 = fy | 0, tx = fx - x0, ty = fy - y0;
      const at = (i: number, j: number) => v[((j + g) % g) * g + ((i + g) % g)];
      h[y * S + x] += ((at(x0, y0) * (1 - tx) + at(x0 + 1, y0) * tx) * (1 - ty) + (at(x0, y0 + 1) * (1 - tx) + at(x0 + 1, y0 + 1) * tx) * ty) / Math.sqrt(o);
    }
  }
  for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
    const i = y * S + x, dx = h[y * S + ((x + 1) % S)] - h[i], dy = h[((y + 1) % S) * S + x] - h[i];
    const l = Math.hypot(dx * 2.2, dy * 2.2, 1);
    px.set([(-dx * 2.2 / l * 0.5 + 0.5) * 255, (-dy * 2.2 / l * 0.5 + 0.5) * 255, (1 / l * 0.5 + 0.5) * 255, 255], i * 4);
  }
  const t = new THREE.DataTexture(px, S, S); t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = 4; t.needsUpdate = true;
  return t;
}

export class Core {
  slots: Slot[] = []; length = 0; dirty = true;
  private r: THREE.WebGLRenderer; private scene = new THREE.Scene(); private cam = new THREE.PerspectiveCamera(26, 1, 0.1, 100);
  private group = new THREE.Group(); private mat: THREE.MeshStandardMaterial; private key: THREE.DirectionalLight; private hemi: THREE.HemisphereLight; private rim: THREE.DirectionalLight;
  private hi = new THREE.Vector2(9, 9); private spin = 0; private spinTo = 0; private y = 0; private yTo = 0; private shift = 0; private pick: THREE.Mesh;

  constructor(private canvas: HTMLCanvasElement, layers: Layer[], gaps: Gap[], colors: string[]) {
    this.r = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'high-performance' });
    this.r.toneMapping = THREE.ACESFilmicToneMapping; this.r.toneMappingExposure = 1.18;
    this.layout(layers, gaps);
    const nm = grain(); this.group.rotation.z = TILT;
    this.mat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.94, metalness: 0, normalMap: nm, normalScale: new THREE.Vector2(1.5, 1.5) });
    this.mat.onBeforeCompile = (s) => {
      s.uniforms.uHi = { value: this.hi };
      s.vertexShader = 'uniform vec2 uHi; attribute float aY; varying float vHi; varying vec3 vP;\n' + s.vertexShader.replace('#include <begin_vertex>',
        `#include <begin_vertex>
         vP = position; vHi = step(uHi.x, -aY) * step(-aY, uHi.y); transformed.xz *= 1.0 + vHi * 0.045;`);
      s.fragmentShader = `varying float vHi; varying vec3 vP;
        float h3(vec3 p) { p = fract(p * vec3(.1031, .1030, .0973)); p += dot(p, p.yxz + 33.33); return fract((p.x + p.y) * p.z); }
        float vn(vec3 p) { vec3 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f);
          return mix(mix(mix(h3(i), h3(i + vec3(1,0,0)), f.x), mix(h3(i + vec3(0,1,0)), h3(i + vec3(1,1,0)), f.x), f.y),
                     mix(mix(h3(i + vec3(0,0,1)), h3(i + vec3(1,0,1)), f.x), mix(h3(i + vec3(0,1,1)), h3(i + vec3(1,1,1)), f.x), f.y), f.z); }
        ` + s.fragmentShader.replace('#include <color_fragment>', `#include <color_fragment>
          vec3 q = vP + .12 * vec3(vn(vP * 2.3), vn(vP * 2.1 + 7.), vn(vP * 2.7 + 3.));
          float lam = vn(vec3(q.x * 1.2, q.y * 85., q.z * 1.2)), mot = vn(q * 3.1) * .6 + vn(q * 9.) * .4, gr = vn(vP * 62.), sp = vn(vP * 118. + 5.);
          vec3 k = diffuseColor.rgb; float lu = dot(k, vec3(.3, .59, .11));
          k = mix(k, vec3(lu), .08 + .3 * mot); k *= .66 + .34 * lam + .36 * mot; k *= .84 + .32 * gr;
          k = mix(k, vec3(.9, .88, .82), smoothstep(.8, .93, sp) * .42); k = mix(k, vec3(.05, .06, .07), smoothstep(.83, .95, vn(vP * 74. + 19.)) * .55);
          diffuseColor.rgb = mix(k, min(k * 1.55 + .1, vec3(1.)), vHi);`);
    };
    this.group.add(new THREE.Mesh(this.build(colors), this.mat));
    this.pick = new THREE.Mesh(new THREE.CylinderGeometry(R, R, this.length, 32, 1), new THREE.MeshBasicMaterial({ visible: false }));
    this.pick.position.y = -this.length / 2; this.group.add(this.pick);
    this.scene.add(this.group);
    this.hemi = new THREE.HemisphereLight(0xffffff, 0x8a9a9a, 1.5); this.key = new THREE.DirectionalLight(0xfff4e2, 3.4); this.rim = new THREE.DirectionalLight(0xbfe0ff, 0.9);
    this.scene.add(this.hemi, this.key, this.key.target, this.rim, this.rim.target);
    this.resize();
  }

  private layout(layers: Layer[], gaps: Gap[]) {
    const m = new Map(layers.map((l) => [l.n, l])); let y = 0;
    for (let n = layers[layers.length - 1].n; n >= 1; n--) {
      const g = gaps.find((k) => n >= k.from && n <= k.to);
      if (g) {
        const h = Math.min(2.6, 0.32 + (g.to - g.from + 1) * 0.0155);
        this.slots.push({ n: g.from, to: g.to, y0: y, y1: y + h, gap: g }); y += h; n = g.from; continue;
      }
      const l = m.get(n); if (!l) continue;
      const h = 0.03 + 0.046 * Math.min(1, (l.c || 5200) / 9500);
      this.slots.push({ n, to: n, y0: y, y1: y + h, layer: l }); y += h;
    }
    this.length = y;
  }

  private build(colors: string[]) {
    const pos: number[] = [], col: number[] = [], uv: number[] = [], ay: number[] = [], idx: number[] = [];
    const rock = new THREE.Color('#8b8a80'), pal = colors.map((k) => new THREE.Color(k).lerp(rock, 0.16)), none = new THREE.Color('#9AA5A4'), c = new THREE.Color();
    const edges = new Set<number>([0, this.length]); this.slots.filter((s) => s.gap).forEach((s) => { edges.add(s.y0); edges.add(s.y1); });
    const E = [...edges];
    const jag = (a: number, seed: number) => {
      let v = 0, amp = 0.55; for (let o = 0, f = 3; o < 4; o++, f *= 2.17, amp *= 0.55) v += amp * (Math.abs(Math.sin(a * Math.round(f) * 0.5 + seed * (o + 1.3))) - 0.6);
      return v;
    };
    const ringAt = (y: number, mid: number, n: number, base: THREE.Color, inset: number) => {
      const start = pos.length / 3; let near = 9, seed = 0; for (const e of E) if (e > 0 && Math.abs(e - y) < near) { near = Math.abs(e - y); seed = e; }
      const brk = Math.max(0, 1 - near / 0.55) ** 1.6, settle = Math.min(1, y / 0.8);
      for (let i = 0; i <= SEG; i++) {
        const a = ((i % SEG) / SEG) * Math.PI * 2;
        const dip = settle * (0.07 * Math.cos(a - y * 0.11) + 0.022 * ring(a, y * 0.5));
        const rr = R * (1 - inset + 0.006 * ring(a, y * 9) - brk * 0.045 * (0.5 + 0.5 * ring(a * 3, seed)));
        pos.push(Math.cos(a) * rr, -y + dip + brk * 0.3 * jag(a, seed), Math.sin(a) * rr);
        const v = 0.82 + 0.3 * rand(n * 7.7); c.copy(base).multiplyScalar(v); col.push(c.r, c.g, c.b); uv.push((i / SEG) * 5, y * 0.55); ay.push(-mid);
      }
      return start;
    };
    const quad = (a: number, b: number) => { for (let i = 0; i < SEG; i++) idx.push(a + i, a + i + 1, b + i, a + i + 1, b + i + 1, b + i); };
    const cap = (y: number, up: boolean, n: number, base: THREE.Color) => {
      const o = ringAt(y, -9, n, base, 0.001), ce = pos.length / 3;
      pos.push(0, -y - (up && y > 0 ? 0.08 : up ? 0 : -0.08), 0); c.copy(base).multiplyScalar(0.92); col.push(c.r, c.g, c.b); uv.push(0.5, 0.5); ay.push(9);
      for (let i = 0; i <= SEG; i++) { uv[(o + i) * 2] = Math.cos((i / SEG) * 6.283) * 1.2; uv[(o + i) * 2 + 1] = Math.sin((i / SEG) * 6.283) * 1.2; }
      for (let i = 0; i < SEG; i++) up ? idx.push(ce, o + i + 1, o + i) : idx.push(ce, o + i, o + i + 1);
    };
    let prev: Slot | undefined;
    for (const s of this.slots) {
      if (s.layer) {
        const base = s.layer.th >= 0 ? pal[s.layer.th] : none, mid = (s.y0 + s.y1) / 2;
        if (!prev || prev.gap) cap(s.y0, true, s.n, base);
        const g0 = rand(s.y0 * 31) > 0.55 ? 0.009 : 0.001, g1 = rand(s.y1 * 31) > 0.55 ? 0.009 : 0.001, q = (s.y1 - s.y0) * 0.12;
        const a = ringAt(s.y0, mid, s.n, base, g0), b = ringAt(s.y0 + q, mid, s.n, base, 0), d = ringAt(s.y1 - q, mid, s.n, base, 0), e = ringAt(s.y1, mid, s.n, base, g1);
        quad(a, b); quad(b, d); quad(d, e);
      } else if (prev?.layer) cap(prev.y1, false, prev.n, prev.layer.th >= 0 ? pal[prev.layer.th] : none);
      prev = s;
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
    g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setAttribute('aY', new THREE.Float32BufferAttribute(ay, 1)); g.setIndex(idx); g.computeVertexNormals();
    return g;
  }

  slotAt(y: number) { let lo = 0, hi = this.slots.length - 1; while (lo < hi) { const m = (lo + hi) >> 1; if (this.slots[m].y1 < y) lo = m + 1; else hi = m; } return this.slots[lo]; }
  yOf(n: number) { const s = this.slots.find((k) => n >= k.n && n <= k.to); return s ? (s.y0 + s.y1) / 2 : 0; }
  goto(y: number) { this.yTo = y; this.dirty = true; }
  turn(d: number) { this.spinTo += d; this.dirty = true; }
  setShift(px: number) { this.shift = px; this.resize(); }
  highlight(s?: Slot) { this.hi.set(s?.layer ? s.y0 : 99, s?.layer ? s.y1 : 99); this.dirty = true; }
  night(on: boolean) {
    this.hemi.intensity = on ? 0.5 : 1.15; this.hemi.color.set(on ? 0x9fc4d8 : 0xffffff); this.hemi.groundColor.set(on ? 0x0c1a20 : 0x8a9a9a);
    this.key.intensity = on ? 5.2 : 4.4; this.key.color.set(on ? 0xffeacb : 0xfff4e2); this.dirty = true;
  }

  resize() {
    const w = this.canvas.clientWidth, h = this.canvas.clientHeight; if (!w || !h) return;
    this.r.setPixelRatio(Math.min(devicePixelRatio, 2)); this.r.setSize(w, h, false);
    this.cam.aspect = w / h; this.cam.position.z = w < 760 ? 19 : 15.5; this.cam.setViewOffset(w, h, -this.shift, 0, w, h); this.cam.updateProjectionMatrix(); this.dirty = true;
  }

  /** 某一深度的岩芯边缘在画布上的像素位置 */
  project(y: number, side: -1 | 1) {
    const v = new THREE.Vector3(side * R, -y, 0); v.applyAxisAngle(new THREE.Vector3(0, 0, 1), TILT).add(this.group.position).project(this.cam);
    return { x: (v.x * 0.5 + 0.5) * this.canvas.clientWidth, y: (-v.y * 0.5 + 0.5) * this.canvas.clientHeight };
  }
  hit(px: number, py: number) {
    const w = this.canvas.clientWidth, h = this.canvas.clientHeight, rc = new THREE.Raycaster();
    rc.setFromCamera(new THREE.Vector2((px / w) * 2 - 1, -(py / h) * 2 + 1), this.cam);
    const p = rc.intersectObject(this.pick)[0]; if (!p) return;
    const l = this.group.children[0].worldToLocal(p.point.clone()), a = Math.atan2(l.z, l.x), y = -l.y;
    return this.slotAt(y + 0.07 * Math.cos(a - y * 0.11));
  }

  /** 返回当前深度；只在画面有变化时重绘 */
  frame(jump = false) {
    const dy = this.yTo - this.y, ds = this.spinTo + this.yTo * 0.16 - this.spin;
    if (Math.abs(dy) > 0.0005 || Math.abs(ds) > 0.0005) this.dirty = true;
    if (!this.dirty) return null;
    this.y += jump ? dy : dy * 0.16; this.spin += jump ? ds : ds * 0.14;
    this.group.children[0].rotation.y = this.spin; this.group.position.x = -this.y * Math.sin(TILT);
    const lift = Math.max(0, 1 - this.y / 3);
    this.cam.position.y = -this.y + 1.1 + lift * 1.7; this.cam.lookAt(0, -this.y - lift * 0.5, 0); this.cam.updateMatrixWorld();
    this.key.position.set(-7, -this.y + 5, 5.5); this.key.target.position.set(0, -this.y, 0); this.rim.position.set(6, -this.y - 1, -4); this.rim.target.position.set(0, -this.y, 0);
    this.r.render(this.scene, this.cam); this.dirty = Math.abs(dy) > 0.0005 || Math.abs(ds) > 0.0005;
    return this.y;
  }
}

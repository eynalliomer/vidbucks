// NoirStage pipeline: scene (MSAA, half float, depth) -> ambient occlusion + depth of field -> bloom -> grade (ACES,
// split tone, vignette, grain). Written for software WebGL (SwiftShader) as well as a GPU: two full-screen shaders and one bloom.
import * as THREE from "three";
import { FullScreenQuad } from "three/examples/jsm/postprocessing/Pass.js";
import { UnrealBloomPass } from "three/examples/jsm/postprocessing/UnrealBloomPass.js";

export type Look = {
  focus: number; aperture?: number;           // metres to the sharp plane; blur strength (0 = everything sharp)
  exposure?: number; bloom?: number; ao?: number; vignette?: number; grain?: number;
  shadow?: THREE.ColorRepresentation; light?: THREE.ColorRepresentation; sat?: number; fade?: number;   // fade 0..1 to black
};
const VS = "varying vec2 v; void main(){ v = uv; gl_Position = vec4(position.xy, 0., 1.); }";
const HEAD = `
precision highp float; varying vec2 v; uniform sampler2D tC, tD, tB; uniform float near, far, focus, ap, ao, asp, tanf; uniform vec2 px;
float z(vec2 u){ float d = texture2D(tD, u).x * 2. - 1.; return 2. * near * far / (far + near - d * (far - near)); }
float coc(float d){ return clamp(abs(1. / focus - 1. / d) * focus * ap, 0., 1.); }
float h(vec2 p){ return fract(52.9829189 * fract(dot(p, vec2(.06711056, .00583715)))); }
// one broken pixel (NaN/Inf) would be spread over the whole frame by the bloom: drop it here
float ok(float x){ return x >= 0. && x < 1e4 ? min(x, 60.) : 0.; }
vec3 px3(vec2 u){ vec3 c = texture2D(tC, u).rgb; return vec3(ok(c.r), ok(c.g), ok(c.b)); }`;
// half resolution: gather blur (rgb) and how much of it to show (a), so a soft foreground spills over a sharp background
const BLUR = HEAD + `
void main(){
  float d = z(v), cc = coc(d), a0 = h(gl_FragCoord.xy) * 6.2831, maxR = 14.; vec3 s = px3(v); float w = 1., fg = 0.;
  for (int i = 0; i < 24; i++) { float a = a0 + float(i) * 2.39996, r = maxR * sqrt((float(i) + .5) / 24.); vec2 u = v + vec2(cos(a), sin(a)) * r * px;
    float ds = z(u), cs = coc(ds), k = ds < d ? cs : min(cs, cc), m = smoothstep(r - 2., r + 2., k * maxR); s += min(px3(u), vec3(12.)) * m; w += m; if (ds < d - .15) fg += m; }
  gl_FragColor = vec4(s / w, max(smoothstep(.06, .22, cc), smoothstep(2., 10., fg)));
}`;
const LENS = HEAD + `
void main(){
  float d = z(v); vec3 c = px3(v); vec4 b = texture2D(tB, v); c = mix(c, b.rgb, ap > 0. ? b.a : 0.);
  if (ao > 0. && d < 60.) {                                        // depth-only occlusion, radius .45 m
    float occ = 0., a0 = h(gl_FragCoord.xy) * 6.2831, R = clamp(.45 / (d * tanf * 2.), .003, .12);
    for (int i = 0; i < 7; i++) { float a = a0 + float(i) * 2.39996, r = R * sqrt((float(i) + .5) / 7.); vec2 o = vec2(cos(a), sin(a) * asp) * r; if (any(lessThan(v - abs(o), vec2(0.))) || any(greaterThan(v + abs(o), vec2(1.)))) continue;
      float s = (d - z(v + o) + d - z(v - o)) * .5;                  // plane-corrected: a flat slope cancels out
      occ += smoothstep(.01, .12, s) * (1. - smoothstep(.5, 1.6, s)); }
    c *= 1. - ao * occ / 7.;
  }
  gl_FragColor = vec4(c, 1.);
}`;
const GRADE = `
precision highp float; varying vec2 v; uniform sampler2D tC; uniform float ex, vig, grain, sat, fade, t; uniform vec3 sh, li; uniform vec2 res;
vec3 aces(vec3 x){ x *= .6; return clamp((x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14), 0., 1.); }
float n(vec2 p){ vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
void main(){
  vec2 q = v - .5; vec3 c; c.r = texture2D(tC, v + q * dot(q, q) * .004).r; c.g = texture2D(tC, v).g; c.b = texture2D(tC, v - q * dot(q, q) * .004).b;
  c = aces(c * ex); float l = dot(c, vec3(.2126, .7152, .0722)); c = mix(vec3(l), c, sat);
  c += sh * (1. - smoothstep(0., .45, l)); c *= mix(vec3(1.), li, smoothstep(.25, .9, l));
  c *= 1. - vig * smoothstep(.25, .95, length(q * vec2(1.15, 1.))*1.35);
  c = pow(max(c, 0.), vec3(1. / 2.2));
  vec2 g = floor(v * res / 1.6) + t * 97.; c += (n(g) + n(g + 41.) - 1.) * grain * (1. - .5 * l);
  gl_FragColor = vec4(c * fade, 1.);
}`;

export class Pipeline {
  scene: THREE.WebGLRenderTarget; a: THREE.WebGLRenderTarget; b: THREE.WebGLRenderTarget; half: THREE.WebGLRenderTarget; blur: THREE.ShaderMaterial; lens: THREE.ShaderMaterial; grade: THREE.ShaderMaterial; bloom: UnrealBloomPass; quad = new FullScreenQuad(); depthOnly = new THREE.MeshBasicMaterial({ colorWrite: false }); keep = new THREE.Color();
  constructor(private gl: THREE.WebGLRenderer, W: number, H: number, scale = 1) {
    const w = Math.round(W * scale), h = Math.round(H * scale);                 // the 3D layer may render smaller; the grade (grain) is always full size
    const o = { type: THREE.HalfFloatType, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter };
    this.scene = new THREE.WebGLRenderTarget(w, h, { ...o, samples: 4, depthTexture: new THREE.DepthTexture(w, h, THREE.UnsignedIntType) });
    this.a = new THREE.WebGLRenderTarget(w, h, o); this.b = new THREE.WebGLRenderTarget(w, h, o); this.half = new THREE.WebGLRenderTarget(w >> 1, h >> 1, o);
    const S = (fragmentShader: string, u: Record<string, unknown>) => new THREE.ShaderMaterial({ vertexShader: VS, fragmentShader, depthTest: false, depthWrite: false, toneMapped: false, uniforms: Object.fromEntries(Object.entries(u).map(([k, value]) => [k, { value }])) });
    const U = { tC: this.scene.texture, tD: this.scene.depthTexture, tB: this.half.texture, near: 0.1, far: 100, focus: 5, ap: 0.5, ao: 0.8, asp: w / h, tanf: 0.4, px: new THREE.Vector2(1 / w, 1 / h) };
    this.lens = S(LENS, U); this.blur = S(BLUR, { ...U, tB: null }); this.blur.uniforms = { ...this.lens.uniforms, tB: { value: null } };
    this.grade = S(GRADE, { tC: this.a.texture, ex: 1, vig: 0.5, grain: 0.05, sat: 0.9, fade: 1, t: 0, sh: new THREE.Color(), li: new THREE.Color(), res: new THREE.Vector2(W, H) });
    this.bloom = new UnrealBloomPass(new THREE.Vector2(w / 2, h / 2), 0.5, 0.45, 1.15); this.bloom.setSize(w / 2, h / 2);
    gl.shadowMap.enabled = true; gl.shadowMap.type = THREE.PCFShadowMap; gl.toneMapping = THREE.NoToneMapping; gl.outputColorSpace = THREE.LinearSRGBColorSpace;
  }
  render(scene: THREE.Scene, cam: THREE.PerspectiveCamera, L: Look, t: number) {
    const { gl } = this, u = this.lens.uniforms, g = this.grade.uniforms;
    gl.outputColorSpace = THREE.LinearSRGBColorSpace; gl.toneMapping = THREE.NoToneMapping;
    gl.setRenderTarget(this.scene); gl.clear();
    // depth first, colour second: every pixel is then shaded once (software WebGL pays dearly for overdraw)
    const hidden: THREE.Object3D[] = []; scene.traverseVisible((o) => { const m = (o as THREE.Mesh).material as THREE.Material | undefined; if (m && (m.transparent || m.side === THREE.DoubleSide)) hidden.push(o); }); hidden.forEach((o) => (o.visible = false));
    const bg = scene.background, auto = gl.autoClear; scene.background = null; scene.overrideMaterial = this.depthOnly; gl.shadowMap.autoUpdate = false; gl.autoClear = false; gl.render(scene, cam);
    scene.background = bg; scene.overrideMaterial = null; hidden.forEach((o) => (o.visible = true)); gl.shadowMap.autoUpdate = true; if (bg) { gl.getClearColor(this.keep); gl.setClearColor(bg as THREE.Color, 1); gl.clear(true, false, false); gl.setClearColor(this.keep); scene.background = null; } gl.render(scene, cam); scene.background = bg; gl.autoClear = auto;
    u.near.value = cam.near; u.far.value = cam.far; u.focus.value = L.focus; u.ap.value = L.aperture ?? 0.6; u.ao.value = L.ao ?? 0.75; u.tanf.value = Math.tan((cam.fov * Math.PI) / 360);
    if (u.ap.value > 0) { this.quad.material = this.blur; gl.setRenderTarget(this.half); this.quad.render(gl); }
    this.quad.material = this.lens; gl.setRenderTarget(this.a); this.quad.render(gl);
    if ((L.bloom ?? 0.5) > 0) { this.bloom.strength = L.bloom ?? 0.5; this.bloom.render(gl, this.b, this.a, 0, false); }
    g.ex.value = L.exposure ?? 1; g.vig.value = L.vignette ?? 0.55; g.grain.value = L.grain ?? 0.045; g.sat.value = L.sat ?? 0.9; g.fade.value = L.fade ?? 1; g.t.value = Math.round(t * 24) % 1000;
    g.sh.value.set(L.shadow ?? "#050a10"); g.li.value.set(L.light ?? "#fff1dc");
    this.quad.material = this.grade; gl.setRenderTarget(null); this.quad.render(gl);
  }
}

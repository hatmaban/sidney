// The parlor. The model carries its own light, worked out ahead of time in three groups: gaslight, firelight and
// dusk from the window. Large surfaces read it from light.jpg and furniture from its corners, so nothing is lit live.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';

import { poise, SETTLE } from './poise.js?v=16';
export const room = new THREE.Group();
export const glow = { gas: { value: new THREE.Color() }, fire: { value: new THREE.Color() }, dusk: { value: new THREE.Color() } };
const time = { value: 0 }, lightMap = { value: null }, low = { value: 0 };
const TINT = { gas: [1, .64, .32], fire: [1, .38, .11], dusk: [.42, .55, 1] };
const BAKE = '?v=7';                                    // change when the room is rebuilt, so headsets fetch model and light together
let strength = { gas: 1, fire: 1, dusk: 1 }, gasNow = 1, gasWanted = 1;
export const gaslight = { get bright() { return gasWanted === 1; }, toggle() { gasWanted = gasWanted === 1 ? .22 : 1; } };

// Cloth, paper and plaster have no sheen, so they use a cheaper material. That is most of what the headset draws.
const MATTE = /wallpaper|frieze|plaster|rug|drape|lace|fringe|paper|page|sketch|books|canvas|suit|hair|soot|potted|sofa|greenchair|bust|bark|coldcoal|dark/i;
// The baked light replaces the usual light sums; reflections still come from the environment picture.
function litByRoom(m, baked) {
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, { uGas: glow.gas, uFire: glow.fire, uDusk: glow.dusk, uLight: lightMap });
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>
      ${baked ? 'attribute vec2 uv1; varying vec2 vLuv;' : 'attribute vec3 _light; varying vec3 vLight;'}`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>\n${baked ? 'vLuv = uv1;' : 'vLight = _light;'}`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
      uniform vec3 uGas, uFire, uDusk; ${baked ? 'uniform sampler2D uLight; varying vec2 vLuv;' : 'varying vec3 vLight;'}`)
      .replace('#include <lights_fragment_maps>', `
        vec3 g = ${baked ? 'texture2D(uLight, vLuv).rgb' : 'vLight'}; g *= g;
        vec3 roomLight = g.r * uGas + g.g * uFire + g.b * uDusk;
        irradiance += PI * roomLight;
        #ifdef STANDARD
        radiance += getIBLRadiance(geometryViewDir, geometryNormal, material.roughness) * min(1., .25 + 3. * dot(roomLight, vec3(.33)));
        #endif`);
  };
  m.customProgramCacheKey = () => baked ? 'lightmap' : 'vertexlight';
}

const NOISE = `float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5);}
  float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+1.),f.x),f.y);}`;
const END = '\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n';
const PLAIN = 'varying vec2 vUv; varying vec3 vW, vN; void main(){vUv=uv; vec4 w=modelMatrix*vec4(position,1.); vW=w.xyz; vN=normalize(mat3(modelMatrix)*normal); gl_Position=projectionMatrix*viewMatrix*w;}';
const shader = (fragmentShader, more = {}, uniforms = {}) => new THREE.ShaderMaterial({ vertexShader: PLAIN, fragmentShader: `varying vec2 vUv; varying vec3 vW, vN; uniform float time; ${NOISE}\n` + fragmentShader, uniforms: { time, ...uniforms }, ...more });
const ADD = { transparent: true, depthWrite: false, blending: THREE.AdditiveBlending };

const coals = shader(`void main(){ float a=n(vW.xz*26.+vec2(0.,time*.12)), b=n(vW.xy*60.); float up=clamp((vN.y+.35),0.,1.);
  float heat=smoothstep(.25,.85,a*.75+b*.35)*(1.-.55*up)*(.85+.25*n(vec2(time*1.3,vW.x*9.)));
  gl_FragColor=vec4(vec3(.018,.012,.01)+vec3(3.2,.62,.07)*heat*heat*1.6,1.);${END}}`);
const flames = shader(`uniform float seed; void main(){ vec2 p=vec2(vUv.x*2.-1.,vUv.y); float t=time*1.25+seed;
  p.x+=(n(vec2(p.y*3.-t*2.2,seed))-.5)*.7*p.y; float w=n(vec2(p.x*3.5+seed,p.y*2.2-t*2.4))*.65+n(vec2(p.x*8.,p.y*5.-t*4.))*.35;
  float tall=.35+.5*n(vec2(p.x*2.2+seed,t*.7)); float f=smoothstep(0.,.5,w+.42-p.y/tall*.75-abs(p.x)*.62)*smoothstep(0.,.08,p.y)*smoothstep(1.,.75,abs(p.x));
  gl_FragColor=vec4(mix(vec3(1.5,.24,.02),vec3(2.4,1.15,.3),f*f)*f*.55,1.);${END}}`, { ...ADD, side: 2 }, { seed: { value: 0 } });
const shades = shader(`uniform vec3 cam; uniform float low; void main(){ float up=clamp((vW.y-2.24)/.175,0.,1.); vec3 v=normalize(cameraPosition-vW);
  float rim=pow(1.-abs(dot(v,vN)),2.); float hot=exp(-pow((up-.42)*2.6,2.)); float etch=.9+.1*step(.5,n(vec2(atan(vN.z,vN.x)*5.,up*7.)));
  gl_FragColor=vec4(vec3(1.35,.86,.44)*(.32+1.25*hot)*etch*mix(.35,1.,low)+vec3(.5,.42,.3)*rim*.35,.93);${END}}`, { transparent: true, side: 2 }, { low });
const chimney = new THREE.MeshBasicMaterial({ color: 0xffc98a, transparent: true, opacity: .13, depthWrite: false, side: 2 });

function dot(size, inner, outer) {                      // a soft round glow, drawn once
  const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d'), r = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  r.addColorStop(0, inner); r.addColorStop(.25, outer); r.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = r; g.fillRect(0, 0, 128, 128);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: t, ...ADD })); s.scale.setScalar(size); return s;
}
const lamps = [];                                        // everything that dims with the gas
const FIRE = new THREE.Vector3(-.45, .28, -2.2);
export const firePlace = FIRE;

// What moves with Sidney. chair is the frame that poise.js measures from.
function alive(mesh, chair) {
  const m = mesh.material = mesh.material.clone(); litByRoom(m, false); const lit = m.onBeforeCompile;
  chair.updateMatrixWorld(true); mesh.updateMatrixWorld(true); const into = { value: chair.matrixWorld.clone().invert().multiply(mesh.matrixWorld) }, back = { value: into.value.clone().invert() };
  m.onBeforeCompile = s => {
    lit(s); Object.assign(s.uniforms, poise, { into, back });
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\nuniform mat4 into, back; ${SETTLE}`)
      .replace('#include <begin_vertex>', '#include <begin_vertex>\ntransformed = (back * vec4(settle((into * vec4(position, 1.)).xyz), 1.)).xyz;');
  };
  m.customProgramCacheKey = () => 'alive'; mesh.frustumCulled = false;
}
// His body: a photograph laid over the shape of the modelled one, made by build/photo.py
async function dress(chair) {
  const [data, map] = await Promise.all([fetch('assets/body.bin?v=15').then(r => r.arrayBuffer()), new THREE.TextureLoader().loadAsync('assets/body.webp?v=15')]);
  const [n, corners] = new Uint32Array(data, 0, 2), form = new THREE.BufferGeometry(), part = (from, size) => new THREE.BufferAttribute(new Float32Array(data, 8 + from * n * 4, n * size), size);
  form.setAttribute('position', part(0, 3)); form.setAttribute('uv', part(3, 2)); form.setAttribute('_light', part(5, 3)); form.setIndex(new THREE.BufferAttribute(new Uint32Array(data, 8 + n * 32, corners), 1)); form.computeVertexNormals();
  map.colorSpace = THREE.SRGBColorSpace; map.flipY = false; map.anisotropy = 8;
  const body = new THREE.Mesh(form, new THREE.MeshLambertMaterial({ map, color: new THREE.Color().setScalar(1.7), side: THREE.DoubleSide, alphaTest: .5, alphaToCoverage: true })); body.name = 'body'; chair.add(body); alive(body, chair);
}

// Two family pictures, aged by build/weather.py: his father John with his horn, in a small frame on the table, and
// Sidney on horseback beside Charlton on the donkey, on the wall. Sizes are in metres; glow is the baked light there.
const GILT = 0x9c7436, MAT = 0xcdbf9f;
async function picture(file, w, h, { glow, margin = 0, rail = .02, deep = .016, wood }) {
  const map = await new THREE.TextureLoader().loadAsync(`assets/${file}?v=16`), it = new THREE.Group(); map.colorSpace = THREE.SRGBColorSpace; map.anisotropy = 8;
  const add = (form, look, x, y, z, shade = 1) => {
    const n = form.attributes.position.count, l = new Float32Array(n * 3), up = form.attributes.normal; for (let i = 0; i < n; i++) for (let k = 0; k < 3; k++) l[i * 3 + k] = Math.sqrt(glow[k] * shade * (.62 + .38 * up.getY(i) + .12 * Math.max(0, up.getZ(i))));
    form.setAttribute('_light', new THREE.BufferAttribute(l, 3)); const m = new THREE.MeshLambertMaterial(look); litByRoom(m, false); const part = new THREE.Mesh(form, m); part.position.set(x, y, z); it.add(part); return part;
  };
  add(new THREE.PlaneGeometry(w, h), { map }, 0, 0, .003, 1.5); const W = w + margin * 2, H = h + margin * 2;
  if (margin) add(new THREE.PlaneGeometry(W, H), { color: MAT }, 0, 0, .001, 1.1);
  const grain = (form, w, h) => { const u = form.attributes.uv, long = Math.max(w, h); for (let i = 0; i < u.count; i++) { const a = u.getX(i), b = u.getY(i); u.setXY(i, .31 + (w > h ? b : a) * .06, (w > h ? a : b) * long * 1.4); } return form; };
  const edges = (t, d, look, W, H) => { for (const s of [-1, 1]) { add(grain(new THREE.BoxGeometry(W + t * 2, t, d), W, t), look, 0, s * (H + t) / 2, d / 2 - .002); add(grain(new THREE.BoxGeometry(t, H, d), t, H), look, s * (W + t) / 2, 0, d / 2 - .002); } };
  edges(rail, deep, { map: wood }, W, H); edges(rail * .22, deep * .7, { color: GILT }, W - rail * .44, H - rail * .44); add(new THREE.PlaneGeometry(W + rail, H + rail).rotateY(Math.PI), { color: 0x1c100a }, 0, 0, -.002);
  it.size = [W + rail * 2, H + rail * 2]; return it;
}
function shadow(w, h, dark) {                            // a soft shadow where a picture meets the wall or table
  return new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, vertexShader: 'varying vec2 at; void main(){ at=uv*2.-1.; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: `varying vec2 at; void main(){ vec2 e=smoothstep(1.,.62,abs(at)); gl_FragColor=vec4(0.,0.,0.,e.x*e.y*${dark}); }` }));
}
async function pictures(wood) {
  const [john, camp] = await Promise.all([picture('john.jpg', .12, .18, { glow: [.055, .012, .003], rail: .014, deep: .012, wood }), picture('horseback.jpg', .54, .36, { glow: [.036, .009, .005], margin: .045, rail: .034, deep: .026, wood })]);
  camp.position.set(2.092, 1.55, -.72); camp.rotation.y = -Math.PI / 2; room.add(camp); const dim = shadow(camp.size[0] + .10, camp.size[1] + .12, .45); dim.position.set(0, -.022, -.004); camp.add(dim);
  for (const s of [-1, 1]) {                             // hung from the rail like the others
    const from = new THREE.Vector3(s * .2, camp.size[1] / 2, .006), to = new THREE.Vector3(s * .02, 2.435 - 1.55, .012), cord = new THREE.Mesh(new THREE.CylinderGeometry(.0022, .0022, from.distanceTo(to), 5), new THREE.MeshBasicMaterial({ color: 0x140c06 }));
    cord.position.lerpVectors(from, to, .5); cord.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), to.sub(from).normalize()); camp.add(cord);
  }
  const TABLE = .628, stand = new THREE.Group(), lean = .16; stand.position.set(1.635, TABLE, -1.13); stand.rotation.y = Math.atan2(-1.67, 1.65); room.add(stand);      // turned toward the visitor
  john.rotation.x = -lean; john.position.set(0, john.size[1] / 2 * Math.cos(lean) + .002, -john.size[1] / 2 * Math.sin(lean)); stand.add(john);
  const under = shadow(.17, .085, .5); under.rotation.x = -Math.PI / 2; under.position.set(0, .0015, -.012); stand.add(under);
}

export async function build(renderer, scene, chair, tick = () => {}) {
  const load = new THREE.TextureLoader();
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  const [gltf, light, scale] = await Promise.all([
    loader.loadAsync('assets/parlor.glb' + BAKE, e => e.total && tick(e.loaded / e.total)), load.loadAsync('assets/light.jpg' + BAKE), fetch('assets/light.json' + BAKE).then(r => r.json())]);
  light.flipY = false; light.colorSpace = THREE.NoColorSpace; light.generateMipmaps = false; light.minFilter = THREE.LinearFilter; lightMap.value = light;
  strength = scale;
  const seen = new Map(); let mirror = null;
  gltf.scene.updateMatrixWorld(true);
  gltf.scene.traverse(o => {
    if (!o.isMesh) return;
    const name = o.material.name; o.matrixAutoUpdate = false;
    if (name === 'coal') { o.material = coals; return; }
    if (name === 'shade') { o.material = shades; o.renderOrder = 3; return; }
    if (name === 'chimney') { o.material = chimney; o.renderOrder = 4; return; }
    if (name === 'street') { o.material = new THREE.MeshBasicMaterial({ map: o.material.map }); return; }
    if (name === 'mirror') { mirror = o; return; }
    const baked = !!o.geometry.attributes.uv1, key = name + baked;
    if (!seen.has(key)) {
      let m = o.material.clone();
      if (MATTE.test(name)) m = Object.assign(new THREE.MeshLambertMaterial({ map: m.map, color: m.color, alphaTest: m.alphaTest, transparent: m.transparent, side: m.side }), { name });
      litByRoom(m, baked);
      if (m.map) m.map.anisotropy = 8;
      if (m.metalness === 1 && !m.metalnessMap) m.envMapIntensity = 1.6;
      if (name === 'lace') { m.side = 2; m.transparent = true; m.alphaTest = 0; m.depthWrite = false; }
      if (/drape|fringe|paper/.test(name)) m.side = 2;
      seen.set(key, m);
    }
    o.material = seen.get(key); if (name === 'lace') o.renderOrder = 1;
  });
  gltf.scene.traverse(o => { if (!o.isMesh) return; if (o.material.name === 'hair') alive(o, chair); if (o.material.name === 'suit') o.visible = false; }); let wood = null; gltf.scene.traverse(o => { if (o.material?.name === 'walnut') wood = o.material.map; }); await Promise.all([dress(chair), pictures(wood)]);
  room.add(gltf.scene);

  for (const [x, z, w, k] of [[0, .03, .5, 0], [-.05, -.03, .42, 3.7], [.06, -.08, .4, 8.1]]) {   // three sheets of flame
    const m = flames.clone(); m.uniforms.time = time; m.uniforms.seed.value = k;
    const f = new THREE.Mesh(new THREE.PlaneGeometry(w, .42), m); f.position.set(FIRE.x + x, .45, FIRE.z + z); f.renderOrder = 2; room.add(f);
  }
  const spark = (x, y, z, size) => { const s = dot(size, 'rgba(255,214,150,.6)', 'rgba(255,150,60,.16)'); s.position.set(x, y, z); s.renderOrder = 5; room.add(s); lamps.push(s); };
  for (let k = 0; k < 4; k++) { const a = Math.PI / 4 + k * Math.PI / 2; spark(.42 * Math.cos(a), 2.33, -.42 * Math.sin(a), .5); }
  spark(1.52, 1.14, -1.52, .45);
  const wick = new THREE.Mesh(new THREE.SphereGeometry(1, 10, 10), new THREE.MeshBasicMaterial({ color: new THREE.Color(2.6, 1.7, .7) })); wick.scale.set(.009, .024, .009); wick.position.set(1.52, 1.135, -1.52); room.add(wick); lamps.push(wick);
  scene.add(room); update(0);

  // Photograph the lit room once: a blurred copy gives the sheen on wood and brass, a sharp one fills the mirror.
  const pmrem = new THREE.PMREMGenerator(renderer), blank = new THREE.Scene(); blank.background = new THREE.Color(0x0a0705);
  scene.environment = pmrem.fromScene(blank).texture;
  if (mirror) mirror.visible = false;
  const snap = (size, x, y, z) => { const t = new THREE.WebGLCubeRenderTarget(size, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter }); const c = new THREE.CubeCamera(.03, 30, t); c.position.set(x, y, z); c.update(renderer, scene); return t.texture; };
  scene.environment = pmrem.fromCubemap(snap(256, .1, 1.5, 0)).texture;
  if (mirror) {
    const at = new THREE.Vector3(-.45, 1.7, -2.0);
    mirror.material = shader(`uniform samplerCube view; uniform vec3 at; void main(){ vec3 r=reflect(normalize(vW-cameraPosition),normalize(vN));
      vec3 far=max((vec3(2.1,3.1,2.5)-vW)/r,(vec3(-2.1,0.,-2.5)-vW)/r); float d=min(min(far.x,far.y),far.z); vec3 c=textureCube(view,vW+r*d-at).rgb;
      vec2 e=min(vUv,1.-vUv)*vec2(1.4,1.); float bevel=smoothstep(.022,.026,min(e.x,e.y)); float age=.72+.28*smoothstep(0.,.16,min(e.x,e.y)+.09*n(vUv*22.));
      gl_FragColor=vec4(c*vec3(.86,.87,.8)*age*mix(1.15,1.,bevel),1.);${END}}`, {}, { view: { value: snap(1024, at.x, at.y, at.z) }, at: { value: at } });
    mirror.visible = true;
  }
}

let t0 = 0;
export let flicker = 1;
export function update(dt) {
  time.value += dt; t0 += dt; gasNow += (gasWanted - gasNow) * Math.min(1, dt * 1.6);
  const f = 1 + .13 * Math.sin(t0 * 7.3) * Math.sin(t0 * 3.1) + .09 * Math.sin(t0 * 17.7 + Math.sin(t0 * 5));
  flicker = f; glow.gas.value.setRGB(...TINT.gas).multiplyScalar(strength.gas * gasNow * 1.0);
  glow.fire.value.setRGB(...TINT.fire).multiplyScalar(strength.fire * f * 1.7);
  glow.dusk.value.setRGB(...TINT.dusk).multiplyScalar(strength.dusk * .3);
  low.value = gasNow; for (const s of lamps) if (s.isSprite) s.material.opacity = .25 + .75 * gasNow;
}

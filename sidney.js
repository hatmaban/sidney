// Sidney's head and shirt front: his picture laid over a sculpted relief, so his nose, beard and collar have real
// depth. The picture is his portrait or a live video of him, which is lined up with the portrait first. His body, hands and chair are part of the room model.
import * as THREE from 'three';
import { fit } from './fit.js?v=14';
import { poise, SETTLE } from './poise.js?v=14';
export const sidney = new THREE.Group();
const CHAIR = [.62, .012, -1.0], TURN = -Math.atan2(.62, 1.55), NX = 108, NY = 144;      // same numbers as build/room.py and build/figure.py
sidney.position.set(...CHAIR); sidney.rotation.y = TURN;

const GREEN = .66;                                     // how strongly green the portrait's own background is
const material = new THREE.ShaderMaterial({ transparent: true, uniforms: { map: { value: null }, still: { value: null }, place: { value: new THREE.Vector4(0, 0, 1, 1) }, keyed: { value: GREEN }, gas: { value: 1 }, fire: { value: 1 }, time: { value: 0 }, sway: { value: 1 }, ...poise },
  vertexShader: `uniform float time, sway; varying vec2 vUv; varying vec3 vN, vW; ${SETTLE}
    void main(){ vUv=uv; vec3 p=position, n=normal;                      // a living man is never quite still
      float w=smoothstep(.30,.58,uv.y)*sway, a=(sin(time*.61)+.6*sin(time*1.07+1.))*.009*w, b=(sin(time*.43+2.)+.5*sin(time*.9))*.007*w; vec3 neck=vec3(0.,1.12,.02); p-=neck;
      p=vec3(p.x*cos(a)+p.z*sin(a),p.y,-p.x*sin(a)+p.z*cos(a)); p=vec3(p.x,p.y*cos(b)-p.z*sin(b),p.y*sin(b)+p.z*cos(b)); p+=neck; p+=settle(position)-position;
      vec4 q=modelMatrix*vec4(p,1.); vW=q.xyz; vN=normalize(mat3(modelMatrix)*n); gl_Position=projectionMatrix*viewMatrix*q; }`,
  fragmentShader: `uniform sampler2D map, still; uniform vec4 place; uniform float keyed, gas, fire; varying vec2 vUv; varying vec3 vN, vW;
    vec3 linear(vec3 c){return mix(c/12.92,pow((c+.055)/1.055,vec3(2.4)),step(.04045,c));}
    vec4 cut(vec3 c,float green){ float a=1.-smoothstep(.09,.64,(c.g-max(c.r,c.b))/green); return vec4(c.r,min(c.g,max(c.r,c.b)*1.02),c.b,a); }      // take away the green
    void main(){ float h=vUv.x, v=1.-vUv.y; vec2 at=place.xy+vec2(h,v)*place.zw;
      vec2 edge=smoothstep(0.,.04,at)*smoothstep(0.,.04,1.-at);
      float beard=length(vec2((h-.452)/.215,(v-.585)/.128)), head=v<.585?1.:1.-smoothstep(1.03,1.15,beard);
      float live=edge.x*edge.y*(1.-smoothstep(.96,1.12,beard)*smoothstep(.60,.66,v));     // his head is live; his tie and shirt stay as in the portrait, meeting under the beard
      vec4 p=cut(texture2D(still,vUv).rgb,.66), q=texture2D(map,vec2(at.x,1.-at.y)); q=keyed>0.?cut(q.rgb,keyed):vec4(q.rgb,p.a);   // without a green background, use the portrait's outline
      vec3 c=mix(p.rgb*p.a,q.rgb*q.a,live); float a=mix(p.a,q.a,live); c/=max(a,.001);
      float half_=min(.20-.13*clamp((v-.70)/.28,0.,1.),.62*(.98-v)), chest=smoothstep(.70,.745,v)*(1.-smoothstep(half_,half_+mix(.07,.012,smoothstep(.84,.94,v)),abs(h-.425)))*step(v,.99);   // the shirt narrows to a point where the waistcoat closes
      a*=max(head,chest)*smoothstep(0.,.02,h)*smoothstep(0.,.02,1.-h); if(a<.02) discard;
      vec3 n=normalize(vN);                                               // light him from the gasolier, the lamp and the fire
      float g=max(0.,dot(n,normalize(vec3(-.1,2.35,.0)-vW))), l=max(0.,dot(n,normalize(vec3(1.52,1.15,-1.52)-vW))), f=max(0.,dot(n,normalize(vec3(-.45,.45,-2.1)-vW)));
      vec3 light=vec3(1.,.71,.46)*gas*(.27+.70*g+.35*l)+vec3(1.,.42,.15)*fire*(.05+.7*f)+vec3(.10,.09,.09);
      gl_FragColor=vec4(linear(c)*light,a);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }` });

let still = null, moving = null;
export async function seat() {
  const [spots, picture] = await Promise.all([fetch('assets/relief.bin?v=7').then(r => r.arrayBuffer()), new THREE.TextureLoader().loadAsync('assets/sidney-green.jpg')]);
  const form = new THREE.PlaneGeometry(1, 1, NX, NY); form.setAttribute('position', new THREE.BufferAttribute(new Float32Array(spots), 3)); form.computeVertexNormals();
  const bust = new THREE.Mesh(form, material); bust.renderOrder = 2; bust.frustumCulled = false; sidney.add(bust);
  still = picture; still.colorSpace = THREE.NoColorSpace; still.anisotropy = 4; material.uniforms.map.value = material.uniforms.still.value = still;
}
// Reads one small picture from the live video. It goes through the graphics chip, the same way the video is drawn on
// him, because in VR a headset may hand an ordinary canvas nothing but blank green.
const small = new THREE.WebGLRenderTarget(360, 240, { depthBuffer: false }), lens = new THREE.Camera(), sheet = document.createElement('canvas');
const copy = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ uniforms: { map: { value: null } }, depthTest: false, toneMapped: false,
  vertexShader: 'varying vec2 at; void main(){ at=vec2(uv.x,1.-uv.y); gl_Position=vec4(position.xy,0.,1.); }', fragmentShader: 'uniform sampler2D map; varying vec2 at; void main(){ gl_FragColor=vec4(texture2D(map,at).rgb,1.); }' }));
copy.frustumCulled = false; const booth = new THREE.Scene(); booth.add(copy);
function glimpse(renderer, video) {
  const w = 360, h = Math.round(360 * video.videoHeight / video.videoWidth), data = new Uint8Array(w * h * 4), before = renderer.getRenderTarget(), vr = renderer.xr.enabled;
  small.setSize(w, h); copy.material.uniforms.map.value = moving; moving.needsUpdate = true;
  renderer.xr.enabled = false; renderer.setRenderTarget(small); renderer.render(booth, lens); renderer.readRenderTargetPixels(small, 0, 0, w, h, data); renderer.setRenderTarget(before); renderer.xr.enabled = vr;
  let low = 255, high = 0; for (let i = 0; i < data.length; i += 404) { low = Math.min(low, data[i]); high = Math.max(high, data[i]); } if (high - low < 40) return null;     // blank so far
  sheet.width = w; sheet.height = h; sheet.getContext('2d', { willReadFrequently: true }).putImageData(new ImageData(new Uint8ClampedArray(data.buffer), w, h), 0, 0); return sheet;
}

// Puts the live video on him as soon as it has a picture, and returns false until then, or a few words on how
// it went. Where his face sits in his Anam
// video is known; matching it again here keeps him lined up if his avatar is ever remade.
const KNOWN = { x: .213, y: -.149, w: .643, h: 1.286, green: 0 };
export function showVideo(renderer, video, force = false) {
  if (!moving) { moving = new THREE.VideoTexture(video); moving.colorSpace = THREE.NoColorSpace; }
  const u = material.uniforms; let view = null, f = KNOWN; try { view = glimpse(renderer, video); } catch (e) { console.warn('Could not read the video', e); }
  if (!view && !force) return false;
  if (view) { const found = fit(still.image, view); if (found.alike >= .6) f = found; }
  u.place.value.set(f.x, f.y, f.w, f.h); u.keyed.value = f.green; u.map.value = moving; u.sway.value = .4; return f !== KNOWN ? 'Face found' : view ? 'Face not matched' : 'Video not readable';
}
export function showStill() { const u = material.uniforms; moving?.dispose(); moving = null; u.map.value = still; u.place.value.set(0, 0, 1, 1); u.keyed.value = GREEN; u.sway.value = 1; }
let drawn = 0, version = 0;
export function update(dt, gas, fire) {
  const u = material.uniforms; u.time.value += dt; u.gas.value += (gas - u.gas.value) * Math.min(1, dt * 1.6); u.fire.value = fire;
  if (!moving) return; const now = performance.now();                      // some headsets do not announce new video pictures in VR, so look for them
  if (moving.version !== version) { version = moving.version; drawn = now; } else if (now - drawn > 45) moving.needsUpdate = true;
}

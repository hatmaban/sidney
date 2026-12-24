// Sidney himself: a flat picture of his head and shoulders that sits on the modeled coat and knee rug.
// The picture can be a still or a live video. Either way it should have a plain green background, which is removed here.
import * as THREE from 'three';
export const sidney = new THREE.Group();
const CHAIR = [.62, 1.0], TURN = -Math.atan2(.62, 1.95);      // same numbers as build/room.py
const WIDE = .404, TALL = WIDE * 4 / 3, TOP = 1.398;           // life size, crown of the head at 1.31 m
const look = new THREE.Group(); sidney.position.set(CHAIR[0], 0, -CHAIR[1]); sidney.rotation.y = TURN; sidney.add(look);

const material = new THREE.ShaderMaterial({ transparent: true, side: 2, uniforms: { map: { value: null }, tint: { value: new THREE.Color(1, 1, 1) } },
  vertexShader: 'varying vec2 vUv; void main(){vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
  fragmentShader: `uniform sampler2D map; uniform vec3 tint; varying vec2 vUv;
    vec3 linear(vec3 c){return mix(c/12.92,pow((c+.055)/1.055,vec3(2.4)),step(.04045,c));}
    void main(){ vec3 c=texture2D(map,vUv).rgb; float over=c.g-max(c.r,c.b);
      float a=1.-smoothstep(.06,.42,over); c.g=min(c.g,max(c.r,c.b)*1.02);
      a*=smoothstep(0.,.07,vUv.y)*smoothstep(0.,.05,vUv.x)*smoothstep(0.,.03,1.-vUv.x); if(a<.01) discard;
      vec3 l=linear(c)*tint; if(!gl_FrontFacing) l=vec3(.02,.018,.017);
      gl_FragColor=vec4(l,a);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }` });
const picture = new THREE.Mesh(new THREE.PlaneGeometry(WIDE, TALL), material);
picture.position.set(0, TOP - TALL / 2, .155); picture.renderOrder = 2; look.add(picture);

let still = null, moving = null;
export async function seat() { still = await new THREE.TextureLoader().loadAsync('assets/sidney-green.jpg'); still.anisotropy = 4; material.uniforms.map.value = still; }
export function showVideo(video) { moving = new THREE.VideoTexture(video); material.uniforms.map.value = moving; }
export function showStill() { moving?.dispose(); moving = null; material.uniforms.map.value = still; }

const eye = new THREE.Vector3();
export function update(camera, gas) {                          // he turns a little toward you, never far enough to look flat
  camera.getWorldPosition(eye); sidney.worldToLocal(eye);
  const want = THREE.MathUtils.clamp(Math.atan2(eye.x, Math.max(.3, eye.z)), -.35, .35); look.rotation.y += (want - look.rotation.y) * .06;
  material.uniforms.tint.value.setRGB(1.0, .74, .50).multiplyScalar(.35 + .55 * gas);
}

// How Sidney sits: breathing always, and now and then a small shift, chosen for the pauses in a conversation.
// His coat (part of the room model) and his picture (sidney.js) bend by the same rule, so they never come apart.
import * as THREE from 'three';
export const poise = { lean: { value: new THREE.Vector4() }, knees: { value: new THREE.Vector2() }, taps: { value: new THREE.Vector2(9, 9) } };
// Distances are metres from the foot of his chair: x to his left, y up, z toward the visitor. Forearms and feet stay put.
export const SETTLE = `uniform vec4 lean; uniform vec2 knees, taps;             // lean: sideways, forward, breath, shoulders; taps: seconds since each hand began
  vec3 settle(vec3 p){
    float torso=smoothstep(.70,1.10,p.y), side=abs(p.x); vec3 d=vec3(lean.x,0.,lean.y)*torso;
    d.y+=(lean.z*.0035+lean.w)*smoothstep(.86,1.08,p.y); float rib=(p.y-.98)/.14; d.z+=lean.z*.0055*exp(-rib*rib)*smoothstep(-.02,.08,p.z)*(1.-smoothstep(.16,.24,side));
    d.x+=(p.x>0.?knees.x:knees.y)*smoothstep(.08,.38,p.z)*(1.-smoothstep(.56,.64,p.y))*smoothstep(.06,.46,p.y);
    float finger=clamp(floor((side-.325)/.024),0.,3.), t=(p.x>0.?taps.x:taps.y)-(3.-finger)*.13, up=smoothstep(0.,.16,t)*(1.-smoothstep(.2,.36,t));
    d.yz+=vec2(.013,.005)*up*smoothstep(.27,.33,p.z)*smoothstep(.27,.31,side)*smoothstep(.56,.62,p.y);
    return p+d; }`;

const now = { side: 0, forward: 0, shoulders: 0, left: 0, right: 0 }, speed = { ...now }, goal = { ...now };
const some = (a, b) => a + Math.random() * (b - a), sign = () => Math.random() < .5 ? -1 : 1;
let breath = 0, deep = 0, quiet = 0, since = 0, wait = 4, last = '';
export const GESTURES = {
  settle() { goal.side = -Math.sign(goal.side || sign()) * some(.008, .022); goal.forward = some(-.002, .012); goal[sign() > 0 ? 'left' : 'right'] = some(-.012, .018); },
  forward() { goal.forward = some(.018, .032); goal.side *= .4; },                       // interested
  back() { goal.forward = -.003; goal.side = some(-.006, .006); },
  sigh() { deep = 1; },
  fingers() { poise.taps.value[sign() > 0 ? 'x' : 'y'] = 0; },
  knees() { goal.left = some(-.015, .02); goal.right = some(-.02, .015); }
};
export function gesture(name = null) {
  const names = Object.keys(GESTURES).filter(n => n !== last && !(n === 'back' && goal.forward < .01) && !(n === 'forward' && goal.forward > .015));
  last = name ?? names[Math.floor(Math.random() * names.length)]; GESTURES[last](); since = 0; wait = some(5, 11); return last;
}
// speaking: whether he or the visitor is talking at this moment
export function update(dt, speaking = false) {
  since += dt; quiet = speaking ? 0 : quiet + dt; if (quiet > 1 && since > wait) gesture(); else if (since > 35) gesture(Math.random() < .5 ? 'fingers' : 'knees');     // small ones only, in a long story or a noisy room
  for (const k in now) { speed[k] += ((goal[k] - now[k]) * 5 - speed[k] * 4.4) * dt; now[k] += speed[k] * dt; }     // ease there, without a bounce
  deep = Math.max(0, deep - dt / 5); breath += dt * 1.45; const swell = Math.sin(Math.PI * deep) ** 2;
  poise.lean.value.set(now.side, now.forward, .5 - .5 * Math.cos(breath) + swell * 1.6, swell * .006); poise.knees.value.set(now.left, now.right);
  poise.taps.value.x += dt; poise.taps.value.y += dt;
}

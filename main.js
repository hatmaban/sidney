// The visit: entering, moving, pointing at the card, and the two tests.
import * as THREE from 'three';
import { build, room, update as roomUpdate, gaslight, firePlace } from './room.js';
import { sidney, seat, showVideo, showStill, update as sidneyUpdate } from './sidney.js';
import { openMic, hasMic, loudness, recordAndPlay, connect } from './live.js';
const $ = id => document.getElementById(id), say = t => { $('state').textContent = t; };

const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(devicePixelRatio, 1.5)); renderer.setSize(innerWidth, innerHeight);
renderer.toneMapping = THREE.AgXToneMapping; renderer.toneMappingExposure = 1.7;
renderer.xr.enabled = true; renderer.xr.setReferenceSpaceType('local-floor'); renderer.xr.setFramebufferScaleFactor(1.1);
document.body.prepend(renderer.domElement);
const scene = new THREE.Scene(); scene.background = new THREE.Color(0x05060a);
const camera = new THREE.PerspectiveCamera(68, innerWidth / innerHeight, .05, 60);
const visitor = new THREE.Group(); visitor.position.set(0, 0, .95); visitor.add(camera); camera.position.y = 1.5; scene.add(visitor, sidney);
addEventListener('resize', () => { camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix(); renderer.setSize(innerWidth, innerHeight); });

// ---- The card: four buttons and a place for results ----
const card = new THREE.Group(); card.position.set(-.92, 1.1, .28); card.rotation.y = .95; scene.add(card);
const CW = 900, CH = 760, sheet = document.createElement('canvas'); sheet.width = CW; sheet.height = CH;
const g = sheet.getContext('2d'), face = new THREE.CanvasTexture(sheet); face.colorSpace = THREE.SRGBColorSpace; face.anisotropy = 4;
const plate = new THREE.Mesh(new THREE.PlaneGeometry(.54, .54 * CH / CW), new THREE.MeshBasicMaterial({ map: face, toneMapped: false, color: 0xe8e0d4 })); plate.renderOrder = 6; card.add(plate);
const BUTTONS = [['mic', 40, 40], ['video', 460, 40], ['gas', 40, 175], ['height', 460, 175]].map(([id, x, y]) => ({ id, x, y, w: 400, h: 115 }));
let hover = null, busy = {}, call = null, tall = 0, lines = ['Point at a button and pull the trigger.', 'Left stick walks, right stick turns.', 'A or X hides this card.'];
const label = { mic: () => busy.mic ? 'Listening…' : 'Test microphone', video: () => busy.video ? 'Connecting…' : call ? 'Stop live video' : 'Test live video', gas: () => gaslight.bright ? 'Turn the gas low' : 'Turn the gas up', height: () => tall ? 'Stand up' : 'Sit down' };
function drawCard(level = 0) {
  g.fillStyle = '#f3e9d2'; g.fillRect(0, 0, CW, CH); g.strokeStyle = '#a58a55'; g.lineWidth = 6; g.strokeRect(14, 14, CW - 28, CH - 28);
  g.textBaseline = 'middle'; g.textAlign = 'center'; g.font = '42px Georgia, serif';
  for (const b of BUTTONS) { g.fillStyle = hover === b.id ? '#7a2c28' : '#4b1a1a'; g.beginPath(); g.roundRect(b.x, b.y, b.w, b.h, 12); g.fill(); g.fillStyle = '#fff'; g.fillText(label[b.id](), b.x + b.w / 2, b.y + b.h / 2 + 2); }
  g.textAlign = 'left'; g.fillStyle = '#2a2118'; g.font = '36px Georgia, serif'; let y = 350;
  for (const line of lines) { let row = ''; for (const word of line.split(' ')) { if (row && g.measureText(row + ' ' + word).width > CW - 100) { g.fillText(row, 50, y); y += 46; row = word; } else row = row ? row + ' ' + word : word; } g.fillText(row, 50, y); y += 56; }
  if (level) { g.fillStyle = '#d9c8a0'; g.fillRect(50, CH - 80, CW - 100, 30); g.fillStyle = '#5f6a45'; g.fillRect(50, CH - 80, (CW - 100) * Math.min(1, level * 9), 30); }
  face.needsUpdate = true;
}
drawCard();

let audio = null; const context = () => { audio ??= new AudioContext(); if (audio.state !== 'running') audio.resume(); return audio; };
let speed = 0;                                            // pictures per second, averaged
const press = {
  async mic() {
    if (busy.mic) return; busy.mic = true; lines = ['Say something. I will play it back in four seconds.']; drawCard();
    const show = setInterval(() => drawCard(loudness() + .001), 80);
    try {
      await openMic(context());
      const peak = await recordAndPlay(4, () => { clearInterval(show); lines = ['Playing back what I heard…']; drawCard(); });
      lines = peak > .01 ? ['The microphone works.', 'If the playback was clear, Sidney will be able to hear you.'] : ['The microphone is on, but I heard almost nothing.', 'Check that it is not muted in the headset settings.'];
    } catch (e) { lines = e.name === 'NotAllowedError' ? ['The microphone is blocked.', 'Leave VR, press "Allow microphone" on the page, then come back.'] : ['The microphone test failed: ' + e.message]; }
    clearInterval(show); busy.mic = false; drawCard();
  },
  async video() {
    if (busy.video) return;
    if (call) { call.stop(); call = null; showStill(); lines = ['Live video stopped.']; return drawCard(); }
    busy.video = true; lines = ['Starting a practice video call…']; drawCard();
    try { call = await connect(); showVideo(call.video); lines = ['Video is arriving. Measuring…']; } catch (e) { lines = ['Live video failed: ' + e.message]; }
    busy.video = false; drawCard();
  },
  gas() { gaslight.toggle(); drawCard(); },
  height() { tall = tall ? 0 : -.38; visitor.position.y = tall; drawCard(); }
};
setInterval(async () => {
  if (!call) return; const s = await call.stats(); if (!call || busy.mic) return;
  lines = [`Live video: ${s.width} × ${s.height}, ${Math.round(s.fps)} pictures a second.`, `The room: ${Math.round(speed)} pictures a second.`, 'Sidney should sway gently while the seconds count up above him.']; drawCard();
}, 1500);

// ---- Pointing, with controllers, hands or a mouse ----
const ray = new THREE.Raycaster(), turn = new THREE.Matrix4();
function aim() { if (!card.visible) return null; const hit = ray.intersectObject(plate)[0]; if (!hit) return null; const x = hit.uv.x * CW, y = (1 - hit.uv.y) * CH; return { far: hit.distance, id: BUTTONS.find(b => x > b.x && x < b.x + b.w && y > b.y && y < b.y + b.h)?.id ?? null }; }
const pointers = [0, 1].map(i => {
  const c = renderer.xr.getController(i), beam = new THREE.Line(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(), new THREE.Vector3(0, 0, -1)]), new THREE.LineBasicMaterial({ color: 0xffe2b0, transparent: true, opacity: .55 }));
  beam.visible = false; c.add(beam); visitor.add(c); c.addEventListener('connected', e => { c.userData.source = e.data; }); c.addEventListener('disconnected', () => { c.userData.source = null; });
  const from = () => { turn.extractRotation(c.matrixWorld); ray.ray.origin.setFromMatrixPosition(c.matrixWorld); ray.ray.direction.set(0, 0, -1).applyMatrix4(turn); return aim(); };
  c.addEventListener('selectstart', () => { context(); const id = from()?.id; if (id) press[id](); }); return { c, beam, from };
});
let yaw = 0, pitch = -.06, drag = null; const keys = {}, mouse = new THREE.Vector2();
const under = e => { mouse.set(e.clientX / innerWidth * 2 - 1, 1 - e.clientY / innerHeight * 2); ray.setFromCamera(mouse, camera); return aim()?.id ?? null; };
renderer.domElement.addEventListener('pointerdown', e => { drag = { x: e.clientX, y: e.clientY, far: 0 }; });
addEventListener('pointermove', e => {
  if (drag) { const dx = e.clientX - drag.x, dy = e.clientY - drag.y; yaw += dx * .004; pitch = THREE.MathUtils.clamp(pitch + dy * .004, -1.3, 1.3); drag.far += Math.abs(dx) + Math.abs(dy); drag.x = e.clientX; drag.y = e.clientY; }
  else if (!renderer.xr.isPresenting) { const h = under(e); if (h !== hover) { hover = h; drawCard(); } renderer.domElement.style.cursor = h ? 'pointer' : 'grab'; }
});
addEventListener('pointerup', e => { if (drag && drag.far < 6) { const id = under(e); if (id) { context(); press[id](); } } drag = null; });
addEventListener('keydown', e => { keys[e.key.toLowerCase()] = true; if (e.key.toLowerCase() === 'h') card.visible = !card.visible; }); addEventListener('keyup', e => { keys[e.key.toLowerCase()] = false; });

// ---- Walking, kept clear of the walls, Sidney and the furniture ----
const head = new THREE.Vector3(), step = new THREE.Vector3(), UP = new THREE.Vector3(0, 1, 0); let snapped = false; const held = {};
const clear = (x, z) => x > -1.55 && x < 1.0 && z < 1.35 && z > -1.6 && Math.hypot(x - .62, z + 1) > .85 && !(x > .75 && z > -.1);
function walk(dt) {
  let mx = 0, mz = 0;
  if (renderer.xr.isPresenting) {
    for (const { c } of pointers) {
      const pad = c.userData.source?.gamepad, side = c.userData.source?.handedness; if (!pad) continue; const x = pad.axes[2] ?? 0, y = pad.axes[3] ?? 0;
      if (side === 'left') { if (Math.hypot(x, y) > .2) { mx = x; mz = y; } }
      else if (Math.abs(x) > .7) { if (!snapped) { snapped = true; camera.getWorldPosition(head); const a = -Math.sign(x) * Math.PI / 6; step.copy(visitor.position).sub(head).applyAxisAngle(UP, a); visitor.position.set(head.x + step.x, visitor.position.y, head.z + step.z); visitor.rotation.y += a; } }
      else if (Math.abs(x) < .3) snapped = false;
      const down = !!pad.buttons[4]?.pressed; if (down && !held[side]) card.visible = !card.visible; held[side] = down;
    }
  } else { mx = (keys.d || keys.arrowright ? 1 : 0) - (keys.a || keys.arrowleft ? 1 : 0); mz = (keys.s || keys.arrowdown ? 1 : 0) - (keys.w || keys.arrowup ? 1 : 0); camera.rotation.set(pitch, yaw, 0, 'YXZ'); }
  if (!mx && !mz) return;
  camera.getWorldDirection(step); const a = Math.atan2(-step.x, -step.z); step.set(mx, 0, mz).applyAxisAngle(UP, a).multiplyScalar(1.1 * dt); camera.getWorldPosition(head);
  if (clear(head.x + step.x, head.z) || !clear(head.x, head.z)) visitor.position.x += step.x;
  if (clear(head.x, head.z + step.z) || !clear(head.x, head.z)) visitor.position.z += step.z;
}

// ---- Quiet room sounds: the fire and the clock, made here rather than recorded ----
let sounding = false;
function sounds() {
  if (sounding) return; sounding = true; const ctx = context(), ears = ctx.listener;
  const place = (x, y, z, vol) => { const p = new PannerNode(ctx, { panningModel: 'HRTF', refDistance: 1, positionX: x, positionY: y, positionZ: z }), v = new GainNode(ctx, { gain: vol }); v.connect(p).connect(ctx.destination); return v; };
  const fire = place(firePlace.x, .4, firePlace.z, .5), clock = place(1.72, 1.6, -2.2, .35), noise = ctx.createBuffer(1, ctx.sampleRate * 3, ctx.sampleRate), d = noise.getChannelData(0); let low = 0;
  for (let i = 0; i < d.length; i++) { low = low * .985 + (Math.random() * 2 - 1) * .015; d[i] = low; }
  const hum = new AudioBufferSourceNode(ctx, { buffer: noise, loop: true }), soft = new GainNode(ctx, { gain: .7 }); hum.connect(soft).connect(fire); hum.start();
  const burst = (out, freq, q, vol, len) => { const s = new AudioBufferSourceNode(ctx, { buffer: click }), f = new BiquadFilterNode(ctx, { type: 'bandpass', frequency: freq, Q: q }), v = new GainNode(ctx), t = ctx.currentTime; v.gain.setValueAtTime(vol, t); v.gain.exponentialRampToValueAtTime(.0001, t + len); s.connect(f).connect(v).connect(out); s.start(t, Math.random() * .5, len); };
  const click = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate); click.getChannelData(0).forEach((_, i, a) => { a[i] = Math.random() * 2 - 1; });
  let beat = 0; setInterval(() => burst(clock, beat++ % 2 ? 1500 : 1900, 9, .8, .05), 1000);
  (function crackle() { burst(fire, 900 + Math.random() * 3500, 2, .15 + Math.random() * .5, .012 + Math.random() * .03); setTimeout(crackle, 60 + Math.random() ** 3 * 1600); })();
  setInterval(() => { camera.getWorldPosition(head); camera.getWorldDirection(step); if (ears.positionX) { ears.positionX.value = head.x; ears.positionY.value = head.y; ears.positionZ.value = head.z; ears.forwardX.value = step.x; ears.forwardY.value = step.y; ears.forwardZ.value = step.z; } }, 100);
}

// ---- Coming in ----
$('mic').onclick = async () => { try { await openMic(context()); $('mic').textContent = 'Microphone ready'; $('mic').disabled = true; } catch (e) { say('The microphone was not allowed. You can still look around.'); } };
$('flat').onclick = () => { $('door').remove(); sounds(); lines = ['Drag to look around. W, A, S and D walk.', 'Press H to hide this card.']; drawCard(); };
$('vr').onclick = async () => {
  try {
    context(); const session = await navigator.xr.requestSession('immersive-vr', { requiredFeatures: ['local-floor'], optionalFeatures: ['hand-tracking'] });
    await renderer.xr.setSession(session); renderer.xr.setFoveation(.6); sounds();
  } catch (e) { say('VR could not start: ' + e.message); }
};
const clockwork = new THREE.Clock();
function frame() {
  const dt = Math.min(clockwork.getDelta(), .1); if (dt) speed += (1 / dt - speed) * .03;
  walk(dt); roomUpdate(dt); sidneyUpdate(camera, gaslight.bright ? 1 : .35);
  if (renderer.xr.isPresenting) { let h = null; for (const p of pointers) { p.beam.visible = !!p.c.userData.source && card.visible; const hit = p.from(); p.beam.scale.z = hit ? hit.far : 1.2; h = hit?.id ?? h; } if (h !== hover) { hover = h; drawCard(); } }
  renderer.render(scene, camera);
}
try {
  await seat(); card.visible = false; await build(renderer, scene, p => say(`Lighting the lamps… ${Math.round(p * 100)}%`)); card.visible = true;
  renderer.setAnimationLoop(frame);
  const vr = await navigator.xr?.isSessionSupported('immersive-vr').catch(() => false);
  $('vr').disabled = !vr; say(vr ? 'Allow the microphone first, so the test inside can use it.' : 'Open this page in the browser on your Quest to step inside.');
} catch (e) { console.error(e); say('The room did not load: ' + e.message); }
globalThis.parlor = { renderer, scene, camera, visitor, card, frame, press, get lines() { return lines; }, look: (y, p) => { yaw = y; pitch = p; } };

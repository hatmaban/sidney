// The visit: you sit across from Sidney. This file handles entering, looking, the card and the conversation.
// The ?v= numbers make browsers fetch every changed file together. Raise them all when any script changes.
import * as THREE from 'three';
import { build, update as roomUpdate, flicker, gaslight, firePlace } from './room.js?v=14';
import { sidney, seat, showVideo, showStill, update as sidneyUpdate } from './sidney.js?v=14';
import { update as poiseUpdate, gesture } from './poise.js?v=14';
import { openMic, hasMic, loudness, recordAndPlay, talk } from './live.js?v=14';
const $ = id => document.getElementById(id), say = t => { $('state').textContent = t; };

// Which parlor this is, and a check for a newer one. Headset browsers hold on to old pages, so ask the site directly.
const VERSION = Number(new URL(import.meta.url).searchParams.get('v')); $('version').textContent = `Version ${VERSION}`;
async function newest() {
  const page = await fetch('index.html?' + Date.now(), { cache: 'no-store', signal: AbortSignal.timeout(5000) }).then(r => r.text()).catch(() => ''), n = Number(page.match(/main\.js\?v=(\d+)/)?.[1]);
  if (!(n > VERSION) || location.search === '?' + n) return false; location.replace('?' + n); return true;
}

const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(devicePixelRatio, 1.5)); renderer.setSize(innerWidth, innerHeight);
renderer.toneMapping = THREE.AgXToneMapping; renderer.toneMappingExposure = 1.85;
renderer.xr.enabled = true; renderer.xr.setReferenceSpaceType('local');
document.body.prepend(renderer.domElement);
const scene = new THREE.Scene(); scene.background = new THREE.Color(0x05060a);
const camera = new THREE.PerspectiveCamera(68, innerWidth / innerHeight, .05, 60);
// Your eyes start here, level with his, whether you are really sitting or standing. Hold the Meta button to recenter.
const visitor = new THREE.Group(); visitor.position.set(0, 1.24, .55); visitor.rotation.y = -Math.atan2(.62, 1.55); visitor.add(camera); scene.add(visitor, sidney);
addEventListener('resize', () => { camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix(); renderer.setSize(innerWidth, innerHeight); });

// ---- The card: the buttons and a place for messages ----
const card = new THREE.Group(); card.position.set(-.92, -.14, -.52); card.rotation.y = 1.05; visitor.add(card);
const CW = 900, CH = 880, sheet = document.createElement('canvas'); sheet.width = CW; sheet.height = CH;
const g = sheet.getContext('2d'), face = new THREE.CanvasTexture(sheet); face.colorSpace = THREE.SRGBColorSpace; face.anisotropy = 4;
const plate = new THREE.Mesh(new THREE.PlaneGeometry(.54, .54 * CH / CW), new THREE.MeshBasicMaterial({ map: face, toneMapped: false, color: 0xe8e0d4 })); plate.renderOrder = 6; card.add(plate);
const MENU = [['talk', 40, 40], ['ask', 460, 40], ['mic', 40, 175], ['gas', 460, 175], ['hide', 40, 310], ['leave', 460, 310]].map(([id, x, y]) => ({ id, x, y, w: 400, h: 115 }));
// "Things to ask", from questions.json: first the sections, then the questions in one of them, six at a time.
const ROWS = 6, asked = new Set(); let sections = [], section = null, leaf = 0, asking = false;
const leaves = () => Math.ceil(section.questions.length / ROWS), shown = () => section.questions.slice(leaf * ROWS, (leaf + 1) * ROWS);
const buttons = () => !asking ? MENU : [
  ...(!section ? sections.map((s, n) => ({ id: 'section' + n, text: s.title, x: n % 2 ? 460 : 40, y: 150 + (n >> 1) * 94, w: 400, h: 84 }))
    : [...(leaves() > 1 ? [{ id: 'previous', x: 40, y: 40, w: 110, h: 90 }, { id: 'next', x: 750, y: 40, w: 110, h: 90 }] : []), ...shown().map((text, n) => ({ id: 'question' + n, text, x: 40, y: 150 + n * 94, w: 820, h: 84 }))]),
  { id: 'talk', x: 40, y: 722, w: 400, h: 86 }, { id: 'back', x: 460, y: 722, w: 400, h: 86 }];
let hover = null, busy = {}, call = null, note = '', placed = '', lines = ['Point at a button and pull the trigger. A or X hides this card. Hold B or Y to leave.', 'Sidney is an AI character. His picture, voice and answers are made by a computer.'];
const label = { mic: () => busy.mic ? 'Listening…' : 'Test microphone', talk: () => busy.talk ? 'Connecting…' : call ? 'End the visit' : 'Talk with Sidney', gas: () => gaslight.bright ? 'Turn the gas low' : 'Turn the gas up', hide: () => 'Hide this card', leave: () => 'Leave the parlor', ask: () => 'Things to ask', back: () => 'Back', previous: () => '‹', next: () => '›' };
function drawCard(level = 0) {
  g.fillStyle = '#f3e9d2'; g.fillRect(0, 0, CW, CH); g.strokeStyle = '#a58a55'; g.lineWidth = 6; g.strokeRect(14, 14, CW - 28, CH - 28);
  g.textBaseline = 'middle'; g.textAlign = 'center'; g.font = '42px Georgia, serif';
  for (const b of buttons()) {
    const paper = b.text !== undefined, on = hover === b.id; g.fillStyle = paper ? on ? '#cdb888' : '#e6d6b1' : on ? '#7a2c28' : '#4b1a1a'; g.beginPath(); g.roundRect(b.x, b.y, b.w, b.h, 12); g.fill();
    if (!paper) { g.fillStyle = '#fff'; g.fillText(label[b.id](), b.x + b.w / 2, b.y + b.h / 2 + 2); continue; }
    let size = 38; do g.font = `${--size}px Georgia, serif`; while (size > 22 && g.measureText(b.text).width > b.w - 90);
    g.textAlign = 'left'; g.fillStyle = asked.has(b.text) ? '#8a7a60' : '#2a2118'; g.fillText(b.text, b.x + 24, b.y + b.h / 2 + 2); if (asked.has(b.text)) g.fillText('✓', b.x + b.w - 44, b.y + b.h / 2 + 2); g.textAlign = 'center'; g.font = '42px Georgia, serif';
  }
  if (asking) { g.fillStyle = '#4b1a1a'; g.fillText(!section ? 'Things to ask Sidney' : leaves() > 1 ? `${section.title}, ${leaf + 1} of ${leaves()}` : section.title, CW / 2, 88); g.textAlign = 'left'; g.fillStyle = '#2a2118'; g.font = '26px Georgia, serif'; g.fillText(!section ? 'Choose a subject.' : call ? 'Say one aloud, or point at it and pull the trigger.' : 'Press Talk with Sidney first, then ask away.', 50, CH - 40); }
  else {
  g.textAlign = 'left'; g.fillStyle = '#2a2118'; g.font = '36px Georgia, serif'; let y = 485;
  for (const line of call && note ? [...lines, note] : lines) { let row = ''; for (const word of line.split(' ')) { if (row && g.measureText(row + ' ' + word).width > CW - 100) { g.fillText(row, 50, y); y += 46; row = word; } else row = row ? row + ' ' + word : word; } g.fillText(row, 50, y); y += 56; } }
  g.textAlign = 'right'; g.font = '26px Georgia, serif'; g.fillStyle = '#665741'; g.fillText(`Version ${VERSION}`, CW - 40, CH - 40);
  if (level) { g.fillStyle = '#d9c8a0'; g.fillRect(50, CH - 100, CW - 100, 30); g.fillStyle = '#5f6a45'; g.fillRect(50, CH - 100, (CW - 100) * Math.min(1, level * 9), 30); }
  face.needsUpdate = true;
}
drawCard();

let audio = null; const context = () => { audio ??= new AudioContext(); if (audio.state !== 'running') audio.resume(); return audio; };
let speed = 0;                                            // pictures per second, averaged
const press = {
  async mic() {
    if (busy.mic || busy.talk || call) return; busy.mic = true; lines = ['Say something. I will play it back in four seconds.']; drawCard();
    const show = setInterval(() => drawCard(loudness() + .001), 80);
    try {
      await openMic(context());
      const peak = await recordAndPlay(4, () => { clearInterval(show); lines = ['Playing back what I heard…']; drawCard(); });
      lines = peak > .01 ? ['The microphone works.', 'If the playback was clear, Sidney will be able to hear you.'] : ['The microphone is on, but I heard almost nothing.', 'Check that it is not muted in the headset settings.'];
    } catch (e) { lines = e.name === 'NotAllowedError' ? ['The microphone is blocked.', 'Leave VR, press "Allow microphone" on the page, then come back.'] : ['The microphone test failed: ' + e.message]; }
    clearInterval(show); busy.mic = false; drawCard();
  },
  async talk() {
    if (busy.talk || busy.mic) return; if (call) return call.stop('you');
    busy.talk = true; lines = ['Asking Sidney to join you…']; drawCard();
    try {
      const inVR = renderer.xr.isPresenting; await openMic(context());
      call = await talk(why => { call = null; showStill(); if (!busy.talk) { lines = why === 'you' || why === 'left' ? ['The visit is over.'] : ['The visit has ended. On the free Anam plan, each one stops after three minutes.', `Reason given: ${why}`]; drawCard(); } });
      if (inVR && !renderer.xr.isPresenting) throw new Error('You left before he arrived.');
      const pause = ms => new Promise(done => setTimeout(done, ms)), since = performance.now();
      while (call && !(placed = showVideo(renderer, call.video, performance.now() - since > 4000))) await pause(120);
      if (!call) throw new Error('The visit ended before his picture arrived.');
      lines = ['Sidney can hear you. Just speak.'];
    } catch (e) { call?.stop('failed'); lines = e.name === 'NotAllowedError' ? ['The microphone is blocked.', 'Leave VR, press "Allow microphone" on the page, then come back.'] : ['Sidney could not join you. ' + e.message]; asking = false; }
    busy.talk = false; drawCard();
  },
  gas() { gaslight.toggle(); drawCard(); },
  hide() { card.visible = false; },
  ask() { asking = true; drawCard(); }, back() { if (section) section = null; else asking = false; drawCard(); },
  previous() { leaf = (leaf + leaves() - 1) % leaves(); drawCard(); }, next() { leaf = (leaf + 1) % leaves(); drawCard(); },
  leave() { call?.stop('left'); const session = renderer.xr.getSession(); if (session) session.end(); else outside(); }
};
function choose(id) {
  if (!id) return; if (id.startsWith('section')) { section = sections[Number(id.slice(7))]; leaf = 0; return drawCard(); } if (!id.startsWith('question')) return press[id]();
  const text = shown()[Number(id.slice(8))]; if (!call || busy.talk) return;
  try { call.ask(text); asked.add(text); } catch (e) { console.warn(e); } drawCard();
}
fetch('questions.json', { cache: 'no-cache' }).then(r => r.json()).then(list => { sections = list; drawCard(); }).catch(e => console.warn('No questions', e));
setInterval(async () => {
  if (!call || busy.talk) return; const v = call.video, s = await call.stats().catch(() => null); if (!call) return;
  note = `Video ${v.videoWidth} × ${v.videoHeight}` + (s ? `, ${s.fps} a second, ${s.lost} lost.` : '.') + ` Room ${Math.round(speed)} a second. ${placed}.`; drawCard();
}, 2000);
// Leaving ends the visit, so no minutes are used on an empty chair
// Back at the door, ready to come in again. If the parlor has been improved meanwhile, the page fetches the new one.
async function outside() {
  $('door').style.display = ''; card.visible = true; for (const p of pointers) p.beam.visible = false;
  say('You have left the parlor. Press Enter VR to go back in.');
  await newest();
}
addEventListener('pagehide', () => call?.stop('left')); renderer.xr.addEventListener('sessionend', () => { call?.stop('left'); outside(); });

// ---- Pointing, with controllers, hands or a mouse ----
const ray = new THREE.Raycaster(), turn = new THREE.Matrix4();
function aim() { if (!card.visible) return null; const hit = ray.intersectObject(plate)[0]; if (!hit) return null; const x = hit.uv.x * CW, y = (1 - hit.uv.y) * CH; return { far: hit.distance, id: buttons().find(b => x > b.x && x < b.x + b.w && y > b.y && y < b.y + b.h)?.id ?? null }; }
const pointers = [0, 1].map(i => {
  const c = renderer.xr.getController(i), beam = new THREE.Line(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(), new THREE.Vector3(0, 0, -1)]), new THREE.LineBasicMaterial({ color: 0xffe2b0, transparent: true, opacity: .55 }));
  beam.visible = false; c.add(beam); visitor.add(c); c.addEventListener('connected', e => { c.userData.source = e.data; }); c.addEventListener('disconnected', () => { c.userData.source = null; });
  const from = () => { turn.extractRotation(c.matrixWorld); ray.ray.origin.setFromMatrixPosition(c.matrixWorld); ray.ray.direction.set(0, 0, -1).applyMatrix4(turn); return aim(); };
  c.addEventListener('selectstart', () => { context(); const id = from()?.id; choose(id); }); return { c, beam, from };
});
let yaw = 0, pitch = -.04, drag = null; const mouse = new THREE.Vector2();
const under = e => { mouse.set(e.clientX / innerWidth * 2 - 1, 1 - e.clientY / innerHeight * 2); ray.setFromCamera(mouse, camera); return aim()?.id ?? null; };
renderer.domElement.addEventListener('pointerdown', e => { drag = { x: e.clientX, y: e.clientY, far: 0 }; });
addEventListener('pointermove', e => {
  if (drag) { const dx = e.clientX - drag.x, dy = e.clientY - drag.y; yaw += dx * .004; pitch = THREE.MathUtils.clamp(pitch + dy * .004, -1.3, 1.3); drag.far += Math.abs(dx) + Math.abs(dy); drag.x = e.clientX; drag.y = e.clientY; }
  else if (!renderer.xr.isPresenting) { const h = under(e); if (h !== hover) { hover = h; drawCard(); } renderer.domElement.style.cursor = h ? 'pointer' : 'grab'; }
});
addEventListener('pointerup', e => { if (drag && drag.far < 6) { const id = under(e); context(); choose(id); } drag = null; });
addEventListener('keydown', e => { if (e.key.toLowerCase() === 'h') card.visible = !card.visible; });

// ---- Looking, and the button that hides the card ----
const head = new THREE.Vector3(), ahead = new THREE.Vector3(), held = {};
function look() {
  if (!renderer.xr.isPresenting) return void camera.rotation.set(pitch, yaw, 0, 'YXZ');
  for (const { c } of pointers) { const s = c.userData.source, down = !!s?.gamepad?.buttons[4]?.pressed; if (down && !held[s.handedness]) card.visible = !card.visible; if (s) held[s.handedness] = down;
    const out = !!s?.gamepad?.buttons[5]?.pressed, side = 'out ' + s?.handedness; if (!out) held[side] = 0; else if (held[side] !== -1 && performance.now() - (held[side] ||= performance.now()) > 700) { held[side] = -1; press.leave(); }
  }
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
  setInterval(() => { camera.getWorldPosition(head); camera.getWorldDirection(ahead); if (ears.positionX) { ears.positionX.value = head.x; ears.positionY.value = head.y; ears.positionZ.value = head.z; ears.forwardX.value = ahead.x; ears.forwardY.value = ahead.y; ears.forwardZ.value = ahead.z; } }, 100);
}

// ---- Coming in ----
$('mic').onclick = async () => { try { await openMic(context()); $('mic').textContent = 'Microphone ready'; $('mic').disabled = true; } catch (e) { say('The microphone was not allowed. You can still look around.'); } };
$('flat').onclick = () => { $('door').style.display = 'none'; sounds(); lines = ['Drag to look around. Press H to hide this card and bring it back.', 'Sidney is an AI character. His picture, voice and answers are made by a computer.']; drawCard(); };
$('vr').onclick = async () => {
  try {
    context(); const session = await navigator.xr.requestSession('immersive-vr', { optionalFeatures: ['hand-tracking'] });
    await renderer.xr.setSession(session); renderer.xr.setFoveation(1); sounds();
  } catch (e) { say('VR could not start: ' + e.message); }
};
const clockwork = new THREE.Clock();
function frame() {
  const dt = Math.min(clockwork.getDelta(), .1); if (dt) speed += (1 / dt - speed) * .03;
  look(); roomUpdate(dt); poiseUpdate(dt, !!call?.speaking()); sidneyUpdate(dt, gaslight.bright ? 1 : .22, flicker);
  if (renderer.xr.isPresenting) { let h = null; for (const p of pointers) { p.beam.visible = !!p.c.userData.source && card.visible; const hit = p.from(); p.beam.scale.z = hit ? hit.far : 1.2; h = hit?.id ?? h; } if (h !== hover) { hover = h; drawCard(); } }
  renderer.render(scene, camera);
}
try {
  if (await newest()) await new Promise(() => {});          // the newer page is on its way
  await seat(); card.visible = false; await build(renderer, scene, sidney, p => say(`Lighting the lamps… ${Math.round(p * 100)}%`)); card.visible = true;
  renderer.setAnimationLoop(frame);
  const vr = await navigator.xr?.isSessionSupported('immersive-vr').catch(() => false);
  $('vr').disabled = !vr; say(vr ? 'Allow the microphone first, so Sidney can hear you.' : 'Open this page in the browser on your Quest to step inside.');
} catch (e) { console.error(e); say('The room did not load: ' + e.message); }
globalThis.parlor = { gesture, renderer, scene, camera, visitor, card, frame, press, get lines() { return lines; }, look: (y, p) => { yaw = y; pitch = p; } };

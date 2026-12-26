// Everything about hearing the visitor and talking with Sidney. The live video service is used only in this file.
let mic = null, meter = null, sound = null;
export const hasMic = () => !!mic?.active;
export async function openMic(context) {
  if (hasMic()) return;
  mic = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true } });
  sound = context; meter = sound.createAnalyser(); meter.fftSize = 1024; sound.createMediaStreamSource(mic).connect(meter);
}
const wave = new Float32Array(1024);
export function loudness(from = meter) { if (!from) return 0; from.getFloatTimeDomainData(wave); let s = 0; for (const v of wave) s += v * v; return Math.sqrt(s / wave.length); }

// Records for a few seconds, then plays it back. Returns how loud the loudest moment was.
export async function recordAndPlay(seconds, onPlay = () => {}) {
  const r = new MediaRecorder(mic), parts = []; r.ondataavailable = e => parts.push(e.data);
  const stopped = new Promise(done => { r.onstop = done; }); let peak = 0;
  const watch = setInterval(() => { peak = Math.max(peak, loudness()); }, 50);
  r.start(); await new Promise(done => setTimeout(done, seconds * 1000)); r.stop(); clearInterval(watch); await stopped;
  const clip = await sound.decodeAudioData(await new Blob(parts, { type: r.mimeType }).arrayBuffer()), play = sound.createBufferSource();
  play.buffer = clip; play.connect(sound.destination); play.start(); onPlay(); await new Promise(done => { play.onended = done; }); return peak;
}

// A real conversation. Anam runs Sidney's voice, his face and what he says. The persona's id is public by design:
// Anam only accepts calls from the web addresses listed under Deploy > Website widget > Allowed domains.
const PERSONA = '2da0f965-d052-4c20-b3d2-61500eaaf9f2', ANAM = 'https://cdn.jsdelivr.net/npm/@anam-ai/js-sdk@4.31.0/+esm';
const within = (promise, seconds, what) => { let t; return Promise.race([promise, new Promise((_, no) => { t = setTimeout(() => no(new Error(what)), seconds * 1000); })]).finally(() => clearTimeout(t)); };
export async function talk(onEnd) {
  const reply = await within(fetch('https://api.anam.ai/v1/auth/widget', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ agentId: PERSONA }) }), 15, 'Anam did not answer.');
  if (!reply.ok) {
    const why = (await reply.json().catch(() => ({}))).error;
    throw new Error(reply.status === 403 ? `Anam does not allow ${location.origin} yet. Add it under Allowed domains and publish the persona.` : reply.status === 429 ? 'Too many calls in a row. Wait a few minutes.' : `Anam said: ${why || reply.status}`);
  }
  const { sessionToken } = await reply.json(), { createClient } = await import(ANAM);
  const client = createClient(sessionToken, { metrics: { disableClientMetrics: true } }), ears = mic.clone(), video = document.createElement('video'); video.playsInline = true;
  let over = false;
  const stop = why => { if (over) return; over = true; client.stopStreaming().catch(() => {}); ears.getTracks().forEach(t => t.stop()); video.srcObject = null; onEnd(why); };
  client.addListener('CONNECTION_CLOSED', (code, detail) => stop(detail || code || 'closed'));
  try {
    const streams = await within(client.stream(ears), 45, 'Sidney took too long to arrive.');
    video.srcObject = new MediaStream(streams.flatMap(s => s.getTracks())); await video.play();
    await within(new Promise(done => { const look = () => over || video.videoWidth ? done() : setTimeout(look, 50); look(); }), 15, 'No picture arrived.');
    if (over) throw new Error('The call ended before it began.');
  } catch (e) { stop('failed'); throw e; }
  // Whether anybody is talking: his voice or the visitor's, now or in the last moment
  const voice = sound.createAnalyser(); voice.fftSize = 1024; let spoke = 0; const hears = video.srcObject.getAudioTracks(); if (hears.length) sound.createMediaStreamSource(new MediaStream(hears)).connect(voice);
  const speaking = () => { const t = performance.now(); if (loudness(voice) > .008 || loudness() > .02) spoke = t; return t - spoke < 700; };
  // How the video is really arriving, from the connection itself
  const stats = async () => { let out = null; (await client.streamingClient?.peerConnection?.getStats?.())?.forEach(s => { if (s.type === 'inbound-rtp' && s.kind === 'video') out = { fps: Math.round(s.framesPerSecond ?? 0), lost: s.framesDropped ?? 0 }; }); return out; };
  return { video, stop, stats, speaking, ask: text => client.sendUserMessage(text) };
}

// Everything about hearing the visitor and receiving Sidney's live video. This is the file to change when a video
// service is chosen: connect() should then return the service's stream instead of the practice one made here.
let mic = null, meter = null, sound = null;
export const hasMic = () => !!mic?.active;
export async function openMic(context) {
  if (hasMic()) return;
  mic = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true } });
  sound = context; meter = sound.createAnalyser(); meter.fftSize = 1024; sound.createMediaStreamSource(mic).connect(meter);
}
const wave = new Float32Array(1024);
export function loudness() { if (!meter) return 0; meter.getFloatTimeDomainData(wave); let s = 0; for (const v of wave) s += v * v; return Math.sqrt(s / wave.length); }

// Records for a few seconds, then plays it back. Returns how loud the loudest moment was.
export async function recordAndPlay(seconds, onPlay = () => {}) {
  const r = new MediaRecorder(mic), parts = []; r.ondataavailable = e => parts.push(e.data);
  const stopped = new Promise(done => { r.onstop = done; }); let peak = 0;
  const watch = setInterval(() => { peak = Math.max(peak, loudness()); }, 50);
  r.start(); await new Promise(done => setTimeout(done, seconds * 1000)); r.stop(); clearInterval(watch); await stopped;
  const clip = await sound.decodeAudioData(await new Blob(parts, { type: r.mimeType }).arrayBuffer()), play = sound.createBufferSource();
  play.buffer = clip; play.connect(sound.destination); play.start(); onPlay(); await new Promise(done => { play.onended = done; }); return peak;
}

// A practice live call. The page films Sidney's portrait, sends it through WebRTC (the way live video services
// deliver theirs) and receives it again, so the headset does the same decoding work as in a real conversation.
export async function connect() {
  const portrait = new Image(); portrait.src = 'assets/sidney-green.jpg'; await portrait.decode();
  const film = document.createElement('canvas'); film.width = 480; film.height = 640; const g = film.getContext('2d', { alpha: false }), began = performance.now();
  const draw = () => {
    const t = (performance.now() - began) / 1000; g.setTransform(2 / 3, 0, 0, 2 / 3, 0, 0); g.fillStyle = '#00d129'; g.fillRect(0, 0, 720, 960);
    g.save(); g.translate(360, 960); g.rotate(Math.sin(t * .9) * .008); const k = 1.02 + Math.sin(t * 1.6) * .004; g.scale(k, k); g.drawImage(portrait, -360, -960, 720, 960); g.restore();
    g.fillStyle = '#2a1613'; g.fillRect(130, 20, 460, 80); g.fillStyle = '#fff'; g.font = '46px Georgia'; g.textAlign = 'center'; g.fillText(`Live video  ${t.toFixed(1)} s`, 360, 76);
  };
  draw(); const timer = setInterval(draw, 1000 / 25), stream = film.captureStream(25);
  const a = new RTCPeerConnection(), b = new RTCPeerConnection();
  a.onicecandidate = e => e.candidate && b.addIceCandidate(e.candidate); b.onicecandidate = e => e.candidate && a.addIceCandidate(e.candidate);
  const video = document.createElement('video'); video.playsInline = video.muted = video.autoplay = true;
  const arrived = new Promise((done, fail) => { b.ontrack = e => { video.srcObject = new MediaStream([e.track]); video.onloadeddata = done; video.play().catch(fail); }; setTimeout(() => fail(new Error('no picture arrived within 15 seconds')), 15000); });
  stream.getTracks().forEach(t => a.addTrack(t, stream));
  // Prefer the video format that headsets handle in hardware
  const kinds = RTCRtpReceiver.getCapabilities('video')?.codecs ?? [], best = kinds.filter(k => k.mimeType === 'video/H264');
  if (best.length) try { a.getTransceivers()[0].setCodecPreferences([...best, ...kinds.filter(k => k.mimeType !== 'video/H264')]); } catch { /* the usual order is fine */ }
  await a.setLocalDescription(); await b.setRemoteDescription(a.localDescription); await b.setLocalDescription(); await a.setRemoteDescription(b.localDescription);
  const stop = () => { clearInterval(timer); a.close(); b.close(); video.srcObject = null; };
  try { await arrived; } catch (e) { stop(); throw e; }
  return { video, stop, async stats() { let out = {}; (await b.getStats()).forEach(s => { if (s.type === 'inbound-rtp' && s.kind === 'video') out = { fps: s.framesPerSecond ?? 0, width: s.frameWidth, height: s.frameHeight, dropped: s.framesDropped ?? 0 }; }); return out; } };
}

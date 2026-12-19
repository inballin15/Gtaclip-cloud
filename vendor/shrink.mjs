// Shrink a big phone video ON THE PHONE before it's uploaded (Nov 30) - like TikTok / Instagram do.
// An iPhone screen recording is often 1-2 GB; TikTok and YouTube Shorts only keep 1080p-class quality anyway,
// so the picture is re-made by the phone's own video chip at a sensible bitrate (same size and frame rate,
// at most 1440 px across), the sound is copied untouched. Typically 3-6x smaller.
// Works in pieces straight from the file (never the whole video in memory). Returns null when shrinking
// wouldn't help or this phone can't do it - then the original is uploaded as before.
import { Muxer, StreamTarget } from './mp4-muxer.min.mjs';

function loadScript(src) {
  return new Promise((res, rej) => {
    if (window.MP4Box) return res();
    const s = document.createElement('script'); s.src = src; s.onload = res; s.onerror = () => rej(new Error('could not load ' + src));
    document.head.append(s);
  });
}
function findTag(d, tag) {
  if (!d) return null;
  if (d.tag === tag) return d;
  for (const c of d.descs || []) { const f = findTag(c, tag); if (f) return f; }
  return null;
}
async function readAt(file, a, b) { return new Uint8Array(await file.slice(a, b).arrayBuffer()); }
const even = (x) => Math.max(2, Math.round(x / 2) * 2);
const waitQ = (codec) => new Promise((r) => {
  let done = false; const go = () => { if (!done) { done = true; r(); } };
  try { codec.addEventListener('dequeue', go, { once: true }); } catch (e) { /* older phones */ }
  setTimeout(go, 3);
});

export let why = '';   // why the last video wasn't shrunk (shown on the upload card)
const no = (w) => { why = w; return null; };

export function supported() {
  return typeof window.VideoEncoder === 'function' && typeof window.VideoDecoder === 'function' && typeof window.VideoFrame === 'function';
}

// Dec 1 (Nicholas: "stuck at 55%"): the phone's video chip can stop answering (screen locked, app in the background,
// iOS takes the encoder back) and the old loop then waited forever. A watchdog now ends the shrink with an error when
// nothing comes out for 20 s while the site is on screen (time in the background doesn't count), so the upload
// tries again / sends the original instead of hanging.
const STALL_MS = 20000;
function watchdog() {
  let last = performance.now(), hid = document.hidden ? performance.now() : null;
  const vis = () => { if (document.hidden) { if (hid == null) hid = performance.now(); } else if (hid != null) { last += performance.now() - hid; hid = null; } };
  document.addEventListener('visibilitychange', vis);
  return { tick: () => { last = performance.now(); }, stalled: () => !document.hidden && hid == null && performance.now() - last > STALL_MS,
    stop: () => document.removeEventListener('visibilitychange', vis) };
}
const STALL = () => new Error('the phone\'s video chip stopped answering');
async function waitOrStall(p, wd) {   // a flush that never finishes = stalled
  let t; const guard = new Promise((_, rej) => { t = setInterval(() => { if (wd.stalled()) rej(STALL()); }, 1000); });
  try { return await Promise.race([p, guard]); } finally { clearInterval(t); }
}

export async function shrinkVideo(file, opts = {}) {
  const wd = watchdog();
  try { return await shrinkInner(file, opts, wd); } finally { wd.stop(); }
}
async function shrinkInner(file, { onPct = () => {}, minSize = 60e6 } = {}, wd) {
  why = '';
  if (!supported()) return no('this browser can\'t re-make videos');
  if (file.size < minSize) return no('already small');
  await loadScript(new URL('./mp4box.all.js', import.meta.url).href);
  // ---- 1. read just the file's table of contents (mp4box says which bytes it needs; the picture data is skipped)
  const mp = window.MP4Box.createFile();
  let info = null;
  mp.onReady = (i) => { info = i; };
  mp.onError = () => {};
  let pos = 0, guard = 0;
  while (!info && pos < file.size && guard++ < 400) {
    const end = Math.min(file.size, pos + 4 * 1024 * 1024);
    const buf = (await file.slice(pos, end).arrayBuffer()); buf.fileStart = pos;
    const next = mp.appendBuffer(buf);
    pos = next > pos ? next : end;
  }
  mp.flush();
  if (!info) return no('couldn\'t read the video file');
  const vt = info.videoTracks[0], at = info.audioTracks[0];
  if (!vt) return no('no picture track');
  const m = vt.matrix || [];
  if (m.length >= 4 && (m[1] !== 0 || m[3] !== 0)) return no('rotated video');   // a rotated (camera) video: upload as is
  const trakV = mp.getTrackById(vt.id);
  const entry = trakV.mdia.minf.stbl.stsd.entries[0];
  const box = entry.avcC || entry.hvcC;
  if (!box) return no('video type ' + vt.codec + ' not supported');
  const ds = new window.DataStream(undefined, 0, window.DataStream.BIG_ENDIAN); box.write(ds);
  const description = new Uint8Array(ds.buffer, 8);
  const vs = trakV.samples || [];
  if (vs.length < 10) return no('too short');
  const ts = vs[0].timescale || trakV.mdia.mdhd.timescale;
  const dur = vt.duration / vt.timescale || (vs[vs.length - 1].cts + vs[vs.length - 1].duration) / ts;
  const srcFps = Math.min(60, Math.round(vs.length / Math.max(0.1, dur)));
  const srcBps = file.size * 8 / Math.max(1, dur);

  // ---- 2. the phone's encoder: same picture size (max 1440 across / 2560 long side), same fps (max 60)
  const sw = vt.video.width, sh = vt.video.height;
  const k = Math.min(1, 1080 / Math.min(sw, sh), 2560 / Math.max(sw, sh));   // 1080p-class: what TikTok / Shorts keep
  let W = even(sw * k), H = even(sh * k);
  const FPS = srcFps >= 45 ? 60 : 30;
  const pick = async (w, h) => {
    const br = Math.round(Math.min(16e6, Math.max(3e6, w * h * FPS * 0.06)));
    for (const codec of ['avc1.640034', 'avc1.640033', 'avc1.640032', 'avc1.64002a', 'avc1.4d0033', 'avc1.42e033']) {
      for (const hw of ['prefer-hardware', undefined]) {
        const c = { codec, width: w, height: h, bitrate: br, framerate: FPS, avc: { format: 'avc' } };
        if (hw) c.hardwareAcceleration = hw;
        try { if ((await window.VideoEncoder.isConfigSupported(c)).supported) return c; } catch (e) { /* next */ }
      }
    }
    return null;
  };
  let cfg = await pick(W, H);
  if (!cfg) { const k2 = 1920 / Math.max(W, H); W = even(W * k2); H = even(H * k2); cfg = await pick(W, H); }
  if (!cfg) return no('no video encoder for ' + W + 'x' + H);
  if (cfg.bitrate > srcBps * 0.8) return no(`already compact (${Math.round(srcBps / 1e6)} Mbps, ${Math.round(dur / 60)} min long)`);   // already small: shrinking wouldn't save much

  let dcfg = { codec: vt.codec, codedWidth: sw, codedHeight: sh, description, hardwareAcceleration: 'prefer-hardware' };
  const decOk = async (c) => { try { return (await window.VideoDecoder.isConfigSupported(c)).supported; } catch (e) { return false; } };
  if (!(await decOk(dcfg))) { delete dcfg.hardwareAcceleration; if (!(await decOk(dcfg))) return no('this phone can\'t read ' + vt.codec + ' here'); }

  // ---- 3. sound: copied as is
  let aCfg = null, as = [], aTs = 1;
  if (at) {
    const trakA = mp.getTrackById(at.id);
    const esds = trakA.mdia.minf.stbl.stsd.entries[0].esds;
    const dsi = esds && findTag(esds.esd, 5);
    if (/^mp4a/.test(at.codec || '') && dsi) {
      aCfg = { codec: at.codec, sampleRate: at.audio.sample_rate, numberOfChannels: at.audio.channel_count, description: new Uint8Array(dsi.data) };
      as = trakA.samples || []; aTs = (as[0] && as[0].timescale) || trakA.mdia.mdhd.timescale;
    }
  }

  // ---- 4. the new file, written in pieces as it's made (never all in memory as one buffer)
  const parts = []; let written = 0, pend = [], pendN = 0, bad = null;
  const target = new StreamTarget({ onData: (data, position) => {
    if (position !== written) { bad = new Error('out-of-order write'); return; }
    pend.push(data.slice()); pendN += data.byteLength; written += data.byteLength;
    if (pendN > 16e6) { parts.push(new Blob(pend)); pend = []; pendN = 0; }
  } });
  const muxer = new Muxer({ target, fastStart: 'fragmented', firstTimestampBehavior: 'offset',
    video: { codec: 'avc', width: W, height: H, frameRate: FPS },
    audio: aCfg ? { codec: 'aac', sampleRate: aCfg.sampleRate, numberOfChannels: aCfg.numberOfChannels } : undefined });

  let failed = null, n = 0, ai = 0, firstA = true, lastT = -1;
  const t0 = vs[0].cts / ts;
  const audioUpTo = async (tSec) => {   // sound pieces up to this time go in next to the picture (read from the file in groups)
    while (ai < as.length && (as[ai].cts / aTs) - t0 <= tSec) {
      let j = ai; while (j < as.length && j - ai < 400 && (as[j].cts / aTs) - t0 <= tSec + 2) j++;
      const a0 = as[ai].offset, a1 = as[j - 1].offset + as[j - 1].size;
      const contiguous = a1 - a0 < 8e6;
      const blob = contiguous ? await readAt(file, a0, a1) : null;
      for (let q = ai; q < j; q++) {
        const s = as[q];
        const data = blob ? blob.subarray(s.offset - a0, s.offset - a0 + s.size) : await readAt(file, s.offset, s.offset + s.size);
        const t = Math.max(0, s.cts / aTs - t0);
        muxer.addAudioChunkRaw(new Uint8Array(data), 'key', Math.round(t * 1e6), Math.round(s.duration / aTs * 1e6),
          firstA ? { decoderConfig: { codec: aCfg.codec, sampleRate: aCfg.sampleRate, numberOfChannels: aCfg.numberOfChannels, description: aCfg.description } } : undefined);
        firstA = false;
      }
      ai = j;
    }
  };
  const vOut = [];
  const enc = new window.VideoEncoder({ output: (chunk, meta) => { wd.tick(); vOut.push([chunk, meta]); }, error: (e) => { failed = e; } });
  enc.configure(cfg);
  const scale = W !== sw || H !== sh;
  const cv = scale ? (typeof OffscreenCanvas === 'function' ? new OffscreenCanvas(W, H) : Object.assign(document.createElement('canvas'), { width: W, height: H })) : null;
  const g = cv && cv.getContext('2d');
  const dec = new window.VideoDecoder({
    output: (frame) => {
      wd.tick();
      if (failed) { frame.close(); return; }
      const t = frame.timestamp / 1e6;
      if (lastT >= 0 && t < lastT + 1 / FPS - 0.004) { frame.close(); return; }   // over 60 fps: drop extras
      lastT = t;
      try {
        let f = frame;
        if (scale) { g.drawImage(frame, 0, 0, W, H); frame.close(); f = new window.VideoFrame(cv, { timestamp: Math.round(t * 1e6), duration: Math.round(1e6 / FPS) }); }
        enc.encode(f, { keyFrame: n % (FPS * 2) === 0 });
        f.close(); n++;
      } catch (e) { failed = e; }
      onPct(Math.min(0.99, t / Math.max(0.1, dur)));
    },
    error: (e) => { failed = e; },
  });
  dec.configure(dcfg);
  const flushOut = async () => {   // finished picture pieces -> file, with the sound up to the same moment
    while (vOut.length) {
      const [c, meta] = vOut.shift();
      await audioUpTo(c.timestamp / 1e6);
      muxer.addVideoChunk(c, meta);
    }
  };
  // ---- 5. picture: read the samples in file order, in ~8 MB groups
  for (let i = 0; i < vs.length && !failed && !bad;) {
    let j = i, a0 = vs[i].offset, a1 = vs[i].offset + vs[i].size;
    while (j + 1 < vs.length && vs[j + 1].offset >= a1 && vs[j + 1].offset + vs[j + 1].size - a0 < 8e6 && vs[j + 1].offset - a1 < 2e6) { j++; a1 = vs[j].offset + vs[j].size; }
    const blob = await readAt(file, a0, a1);
    for (let q = i; q <= j; q++) {
      const s = vs[q];
      while ((dec.decodeQueueSize > 8 || enc.encodeQueueSize > 8) && !failed) {
        if (wd.stalled()) { failed = STALL(); break; }
        await waitQ(enc.encodeQueueSize > 8 ? enc : dec); await flushOut();
      }
      if (failed) break;
      dec.decode(new window.EncodedVideoChunk({ type: s.is_sync ? 'key' : 'delta', timestamp: Math.round((s.cts / ts - t0) * 1e6),
        duration: Math.round(s.duration / ts * 1e6), data: blob.subarray(s.offset - a0, s.offset - a0 + s.size) }));
    }
    await flushOut();
    i = j + 1;
  }
  if (failed || bad) throw failed || bad;
  wd.tick(); await waitOrStall(dec.flush(), wd); wd.tick(); await waitOrStall(enc.flush(), wd); dec.close(); enc.close();
  if (failed) throw failed;
  await flushOut();
  if (aCfg) await audioUpTo(1e9);
  if (!n) throw new Error('no frames came out');
  muxer.finalize();
  if (bad) throw bad;
  if (pend.length) parts.push(new Blob(pend));
  onPct(1);
  const out = new File(parts, (file.name || 'video').replace(/\.[^.]+$/, '') + '_small.mp4', { type: 'video/mp4' });
  return out.size < file.size * 0.85 ? out : no(`shrinking only saved ${Math.round((1 - out.size / file.size) * 100)}%`);
}

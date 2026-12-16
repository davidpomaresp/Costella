// Constela front end - plain JavaScript, no frameworks.
//
// Flow: click -> ask for the microphone -> collect raw samples for N seconds
// -> pack them as a WAV file -> POST /api/recognize -> show the answer.
// We build the WAV ourselves (16-bit PCM, mono) so the server never needs a
// decoder for browser formats like WebM/Opus.

const recordBtn = document.getElementById("record");
const recordLabel = document.getElementById("record-label");
const progress = document.getElementById("progress");
const secondsSelect = document.getElementById("seconds");
const fileInput = document.getElementById("file");
const statusEl = document.getElementById("status");
const resultEl = document.getElementById("result");
const RING = 339.3;

let busy = false;

function setStatus(text) {
  statusEl.textContent = text;
}

function setProgress(fraction) {
  progress.style.strokeDashoffset = String(RING * (1 - fraction));
}

// ---------------------------------------------------------------- recording

async function recordSeconds(seconds) {
  const stream = await navigator.mediaDevices.getUserMedia({
    // Turn off the "phone call" processing: it removes music as if it were noise.
    audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false },
  });
  const ctx = new AudioContext();
  await ctx.audioWorklet.addModule("/static/recorder-worklet.js");
  const source = ctx.createMediaStreamSource(stream);
  const node = new AudioWorkletNode(ctx, "recorder");
  const chunks = [];
  node.port.onmessage = (e) => chunks.push(e.data);
  source.connect(node);

  const start = performance.now();
  await new Promise((resolve) => {
    function tick() {
      const done = (performance.now() - start) / 1000 / seconds;
      setProgress(Math.min(done, 1));
      if (done >= 1) resolve();
      else requestAnimationFrame(tick);
    }
    tick();
  });

  source.disconnect();
  stream.getTracks().forEach((t) => t.stop());
  const sampleRate = ctx.sampleRate;
  await ctx.close();

  const length = chunks.reduce((n, c) => n + c.length, 0);
  const samples = new Float32Array(length);
  let offset = 0;
  for (const c of chunks) {
    samples.set(c, offset);
    offset += c.length;
  }
  return { samples, sampleRate };
}

// Float samples in [-1, 1] -> a WAV file (44-byte header + 16-bit integers).
function encodeWav(samples, sampleRate) {
  const buffer = new ArrayBuffer(44 + samples.length * 2);
  const view = new DataView(buffer);
  const writeText = (pos, text) => [...text].forEach((ch, i) => view.setUint8(pos + i, ch.charCodeAt(0)));

  writeText(0, "RIFF");
  view.setUint32(4, 36 + samples.length * 2, true);
  writeText(8, "WAVE");
  writeText(12, "fmt ");
  view.setUint32(16, 16, true);            // size of the fmt chunk
  view.setUint16(20, 1, true);             // format 1 = PCM
  view.setUint16(22, 1, true);             // 1 channel
  view.setUint32(24, sampleRate, true);
  view.setUint32(28, sampleRate * 2, true); // bytes per second
  view.setUint16(32, 2, true);             // bytes per sample
  view.setUint16(34, 16, true);            // bits per sample
  writeText(36, "data");
  view.setUint32(40, samples.length * 2, true);

  for (let i = 0; i < samples.length; i++) {
    const s = Math.max(-1, Math.min(1, samples[i]));
    view.setInt16(44 + i * 2, s < 0 ? s * 0x8000 : s * 0x7fff, true);
  }
  return new Blob([buffer], { type: "audio/wav" });
}

// ---------------------------------------------------------------- server

async function sendAudio(blob, name) {
  setStatus("Searching...");
  const form = new FormData();
  form.append("file", blob, name);
  const response = await fetch("/api/recognize", { method: "POST", body: form });
  const body = await response.json();
  if (!response.ok) throw new Error(body.detail || `server error ${response.status}`);
  return body;
}

function showResult(r) {
  resultEl.hidden = false;
  resultEl.classList.toggle("unknown", !r.known);
  const meta = `${r.score} matching fingerprints · searched in ${r.search_ms} ms`;
  if (r.known) {
    document.getElementById("result-kicker").textContent = "Found it";
    document.getElementById("result-title").textContent = r.song.title;
    document.getElementById("result-artist").textContent = r.song.artist;
    document.getElementById("result-meta").textContent = `Your clip starts at ${r.offset_s} s · ${meta}`;
    const license = document.getElementById("result-license");
    license.textContent = `${r.song.license} · `;
    const link = document.createElement("a");
    link.href = r.song.source_url;
    link.target = "_blank";
    link.rel = "noopener";
    link.textContent = "source";
    license.append(link);
  } else {
    document.getElementById("result-kicker").textContent = "No match";
    document.getElementById("result-title").textContent = "I don't know this one";
    document.getElementById("result-artist").textContent = "It may not be in my catalog, or there was too much noise.";
    document.getElementById("result-meta").textContent = meta;
    document.getElementById("result-license").textContent = "";
  }
  setStatus("");
}

async function run(task) {
  if (busy) return;
  busy = true;
  recordBtn.disabled = true;
  resultEl.hidden = true;
  try {
    showResult(await task());
  } catch (err) {
    setStatus(err.name === "NotAllowedError" ? "I need microphone permission to listen." : `Error: ${err.message}`);
  } finally {
    busy = false;
    recordBtn.disabled = false;
    recordBtn.classList.remove("listening");
    recordLabel.textContent = "Listen";
    setProgress(0);
  }
}

recordBtn.addEventListener("click", () =>
  run(async () => {
    const seconds = Number(secondsSelect.value);
    recordBtn.classList.add("listening");
    recordLabel.textContent = "Listening...";
    setStatus("Hold your device near the music");
    const { samples, sampleRate } = await recordSeconds(seconds);
    recordLabel.textContent = "Thinking...";
    return sendAudio(encodeWav(samples, sampleRate), "recording.wav");
  })
);

fileInput.addEventListener("change", () => {
  const file = fileInput.files[0];
  if (file) run(() => sendAudio(file, file.name));
  fileInput.value = "";
});

fetch("/api/stats")
  .then((r) => r.json())
  .then((s) => {
    document.getElementById("stats").textContent =
      `${s.songs} songs · ${s.fingerprints.toLocaleString("en")} fingerprints in the database`;
  })
  .catch(() => {});

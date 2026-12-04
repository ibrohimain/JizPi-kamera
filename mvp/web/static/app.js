const btnStart = document.getElementById("btnStart");
const btnStop = document.getElementById("btnStop");
const statusLine = document.getElementById("statusLine");
const peopleList = document.getElementById("peopleList");
const audioLine = document.getElementById("audioLine");
const audioBar = document.getElementById("audioBar");
const logEl = document.getElementById("log");
const footMeta = document.getElementById("footMeta");
const stageBadge = document.getElementById("stageBadge");
const preview = document.getElementById("preview");

let running = false;
let knownUtterances = new Set();

function appendLog(text) {
  if (!text) return;
  logEl.textContent += text.endsWith("\n") ? text : `${text}\n`;
  logEl.scrollTop = logEl.scrollHeight;
}

function setRunning(on) {
  running = on;
  btnStart.disabled = on;
  btnStop.disabled = !on;
}

function renderPeople(people) {
  if (!people || !people.length) {
    peopleList.className = "people empty";
    peopleList.textContent = "Markazda yo‘q";
    return;
  }
  peopleList.className = "people";
  peopleList.innerHTML = people
    .map((p) => {
      const name = p.display_name || p.person_id || "Noma'lum";
      const mood = p.mood_uz || p.mood || "—";
      const conf = typeof p.mood_confidence === "number" ? p.mood_confidence.toFixed(2) : "—";
      const inner = p.inner_state || "";
      const cues = (p.body_cues || []).slice(0, 3).join(", ");
      return `<article class="person"><strong>${escapeHtml(name)}</strong><span>${escapeHtml(mood)} (${conf}) · ${escapeHtml(inner)}${cues ? `<br>${escapeHtml(cues)}` : ""}</span></article>`;
    })
    .join("");
}

function escapeHtml(s) {
  return String(s)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function badgeClass(status) {
  if (status === "running") return "stage-badge running";
  if (status === "camera_error") return "stage-badge error";
  if (status === "finished") return "stage-badge finished";
  return "stage-badge";
}

async function refreshLive() {
  try {
    const res = await fetch("/api/live", { cache: "no-store" });
    if (!res.ok) return;
    const data = await res.json();
    const status = data.status || "idle";
    stageBadge.className = badgeClass(status);
    stageBadge.textContent = status;
    statusLine.textContent = `Holat: ${status}\nMarkazda: ${data.center_count ?? 0}\nSessiya: ${data.session_id || "—"}`;
    renderPeople(data.people || []);

    const rms = Number(data.audio_rms || 0);
    const pct = Math.max(0, Math.min(100, Math.round(rms * 4000)));
    audioBar.style.width = `${pct}%`;
    audioLine.textContent = `${data.audio_status || "—"}\n${data.mic_name || ""}`.trim();

    for (const u of data.utterances || []) {
      const key = `${u.text}|${u.topic || ""}`;
      if (knownUtterances.has(key)) continue;
      knownUtterances.add(key);
      appendLog(`🗣 ${u.text}\n   mavzu: ${u.topic || "—"}\n`);
    }

    if (status === "running" || status === "camera_error") {
      setRunning(true);
    } else if (status === "idle" || status === "finished") {
      if (running && status === "idle") setRunning(false);
    }
  } catch (_) {
    /* ignore transient errors */
  }
}

btnStart.addEventListener("click", async () => {
  btnStart.disabled = true;
  try {
    const res = await fetch("/api/session/start", { method: "POST" });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || "Start xatosi");
    knownUtterances = new Set();
    logEl.textContent = "";
    appendLog(`Sessiya: ${data.session_id}\n`);
    appendLog(`Identifikatsiya: ${(data.identities || []).join(", ") || "yoʻq"}\n`);
    const cam = data.camera || {};
    appendLog(`Kamera: ${cam.demo ? "demo" : cam.source || cam.device_index}\n\n`);
    setRunning(true);
    footMeta.textContent = `Sessiya ${data.session_id}`;
    // bump stream cache
    preview.src = `/api/stream.mjpg?t=${Date.now()}`;
  } catch (err) {
    setRunning(false);
    appendLog(`Xato: ${err.message || err}\n`);
    footMeta.textContent = "Start muvaffaqiyatsiz";
    alert(err.message || String(err));
  }
});

btnStop.addEventListener("click", async () => {
  btnStop.disabled = true;
  try {
    const res = await fetch("/api/session/stop", { method: "POST" });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || "Stop xatosi");
    appendLog("\n=== HISOBOT ===\n");
    appendLog(`${data.summary || ""}\n`);
    for (const person of data.people || []) {
      const name = person.display_name || person.person_id;
      appendLog(
        `\n— ${name}: ${person.dominant_mood_uz || person.dominant_mood || "—"} | ${person.inner_state || ""}\n  ${person.summary || ""}\n`
      );
    }
    if (data.advice) appendLog(`\n${data.advice}\n`);
    const md = data.paths?.markdown || "";
    footMeta.textContent = md ? `Saqlandi: ${md}` : "Sessiya yakunlandi";
    setRunning(false);
  } catch (err) {
    setRunning(true);
    appendLog(`Xato: ${err.message || err}\n`);
    alert(err.message || String(err));
  }
});

refreshLive();
setInterval(refreshLive, 700);

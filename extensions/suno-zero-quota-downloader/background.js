/* background.js — MV3 Service Worker for Suno 0-Quota Downloader (Team 17) */

const USESUNO_URL = "https://usesuno.com/tools/downloader/";
const STORAGE_KEY = "suno0q_state";
const WATCHDOG_ALARM = "suno0q_song_timeout";
const AUDIO_EXT_RE = /\.(wav|mp3|m4a|opus|ogg|aac)$/i;

const DEFAULT_STATE = {
  running: false,
  paused: false,
  pauseReason: null, // null | "manual" | "captcha"
  format: "wav", // "wav" | "original" | "mp3"
  subfolder: "Suno_0_Quota",
  closeTabWhenDone: true,
  workerTabId: null,
  currentIndex: -1,
  waitingForDownload: false,
  activeDownloadId: null,
  downloadWaitStartedAt: 0,
  rawInputText: "",
  items: [], // [{ url, songId, title, status, filename, sizeBytes, error }]
  logs: [],
};

let state = structuredClone(DEFAULT_STATE);
let hydrated = false;
let processingLock = false;

function nowTime() {
  const d = new Date();
  return d.toTimeString().slice(0, 8);
}

function addLog(msg) {
  state.logs.unshift(`[${nowTime()}] ${msg}`);
  if (state.logs.length > 40) state.logs.length = 40;
}

async function hydrateState() {
  if (hydrated) return state;
  const data = await chrome.storage.local.get(STORAGE_KEY);
  if (data && data[STORAGE_KEY]) {
    state = { ...structuredClone(DEFAULT_STATE), ...data[STORAGE_KEY] };
  }
  hydrated = true;
  return state;
}

async function saveState() {
  await chrome.storage.local.set({ [STORAGE_KEY]: state });
  chrome.runtime.sendMessage({ type: "STATE_UPDATED", state }).catch(() => {});
}

function sanitizeSubfolder(raw) {
  const cleaned = String(raw || "")
    .replace(/\\/g, "/")
    .replace(/\.\./g, "")
    .replace(/[<>:"|?*]/g, "")
    .replace(/^\/+|\/+$/g, "")
    .trim();
  return cleaned;
}

function cleanBaseFilename(filename) {
  const base = String(filename || "").split(/[\\/]/).pop() || "suno_track.audio";
  return base.replace(/\s*-\s*usesuno\.com(?=\.[a-z0-9]+$)/i, "").trim();
}

function extractUrls(text) {
  const rx = /https?:\/\/suno\.com\/(?:song|s)\/[A-Za-z0-9_-]+/gi;
  const matches = String(text || "").match(rx) || [];
  const seen = new Set();
  const list = [];
  for (const raw of matches) {
    const clean = raw.replace(/\/+$/, "");
    if (!seen.has(clean)) {
      seen.add(clean);
      const songId = clean.split("/").pop();
      list.push({
        url: clean,
        songId,
        title: "",
        status: "pending",
        filename: "",
        sizeBytes: 0,
        error: "",
      });
    }
  }
  return list;
}

// Keep filename clean synchronously when downloads start
chrome.downloads.onDeterminingFilename.addListener((item, suggest) => {
  const looksLikeUsesuno =
    state.running ||
    /usesuno\.com/i.test(item.filename || "") ||
    /usesuno|suno/i.test(item.url || "") ||
    /usesuno/i.test(item.referrer || "");

  if (!looksLikeUsesuno || !AUDIO_EXT_RE.test(item.filename || "")) {
    return;
  }

  const cleanBase = cleanBaseFilename(item.filename);
  const sub = sanitizeSubfolder(state.subfolder);
  const finalName = sub ? `${sub}/${cleanBase}` : cleanBase;

  if (state.running && state.waitingForDownload) {
    state.activeDownloadId = item.id;
    addLog(`Đang lưu file: ${finalName}`);
    saveState();
  }

  suggest({ filename: finalName, conflictAction: "uniquify" });
});

chrome.downloads.onCreated.addListener(async (item) => {
  await hydrateState();
  if (!state.running || !state.waitingForDownload) return;
  if (state.activeDownloadId == null) {
    const createdMs = item.startTime ? Date.parse(item.startTime) : Date.now();
    if (createdMs >= state.downloadWaitStartedAt - 4000) {
      state.activeDownloadId = item.id;
      await saveState();
    }
  }
});

chrome.downloads.onChanged.addListener(async (delta) => {
  await hydrateState();
  if (!state.running || !state.waitingForDownload) return;
  if (!delta.state || !delta.state.current) return;

  const isTracked = state.activeDownloadId === delta.id;
  let dlItem = null;
  try {
    const found = await chrome.downloads.search({ id: delta.id });
    dlItem = found && found[0] ? found[0] : null;
  } catch (_) {}

  if (!isTracked) {
    if (!dlItem) return;
    const startedMs = dlItem.startTime ? Date.parse(dlItem.startTime) : 0;
    const isAudio = AUDIO_EXT_RE.test(dlItem.filename || "");
    if (!isAudio || startedMs < state.downloadWaitStartedAt - 4000) return;
    state.activeDownloadId = delta.id;
  }

  const idx = state.currentIndex;
  const cur = state.items[idx];
  if (!cur) return;

  if (delta.state.current === "complete") {
    await chrome.alarms.clear(WATCHDOG_ALARM);
    state.waitingForDownload = false;
    state.activeDownloadId = null;
    cur.status = "done";
    cur.filename = dlItem ? dlItem.filename : cur.filename;
    cur.sizeBytes = dlItem ? dlItem.fileSize || dlItem.totalBytes || 0 : 0;
    cur.error = "";
    const mb = cur.sizeBytes ? ` (${(cur.sizeBytes / 1048576).toFixed(2)} MB)` : "";
    addLog(`Hoàn tất [${idx + 1}/${state.items.length}]: ${cleanBaseFilename(cur.filename)}${mb}`);
    await saveState();
    setTimeout(() => processNext(), 1200);
  } else if (delta.state.current === "interrupted") {
    await chrome.alarms.clear(WATCHDOG_ALARM);
    state.waitingForDownload = false;
    state.activeDownloadId = null;
    cur.status = "error";
    cur.error = `Tải bị ngắt (${delta.error?.current || "INTERRUPTED"})`;
    addLog(`Lỗi bài #${idx + 1}: ${cur.error}`);
    await saveState();
    setTimeout(() => processNext(), 1200);
  }
});

chrome.alarms.onAlarm.addListener(async (alarm) => {
  if (alarm.name !== WATCHDOG_ALARM) return;
  await hydrateState();
  if (!state.running || !state.waitingForDownload) return;
  const idx = state.currentIndex;
  const cur = state.items[idx];
  if (cur && cur.status === "working") {
    state.waitingForDownload = false;
    state.activeDownloadId = null;
    cur.status = "error";
    cur.error = "Hết thời gian chờ tải file (60s). Kiểm tra mạng hoặc thử lại bài này.";
    addLog(`Timeout bài #${idx + 1}: ${cur.songId}`);
    await saveState();
    setTimeout(() => processNext(), 1000);
  }
});

function waitForTabComplete(tabId, timeoutMs = 25000) {
  return new Promise((resolve) => {
    let settled = false;
    const done = (ok) => {
      if (settled) return;
      settled = true;
      chrome.tabs.onUpdated.removeListener(onUpd);
      clearTimeout(timer);
      resolve(ok);
    };
    const onUpd = (id, info) => {
      if (id === tabId && info.status === "complete") done(true);
    };
    const timer = setTimeout(() => done(false), timeoutMs);
    chrome.tabs.onUpdated.addListener(onUpd);
    chrome.tabs.get(tabId, (tab) => {
      if (chrome.runtime.lastError) return done(false);
      if (tab && tab.status === "complete") done(true);
    });
  });
}

async function ensureWorkerTab() {
  if (state.workerTabId != null) {
    try {
      const existing = await chrome.tabs.get(state.workerTabId);
      if (existing && existing.id != null) {
        await chrome.tabs.update(existing.id, { url: USESUNO_URL, active: false });
        await waitForTabComplete(existing.id);
        return existing.id;
      }
    } catch (_) {
      state.workerTabId = null;
    }
  }
  const tab = await chrome.tabs.create({ url: USESUNO_URL, active: false });
  state.workerTabId = tab.id;
  await saveState();
  await waitForTabComplete(tab.id);
  return tab.id;
}

async function ensureContentScript(tabId) {
  for (let attempt = 0; attempt < 5; attempt++) {
    try {
      const pong = await chrome.tabs.sendMessage(tabId, { type: "USESUNO_PING" });
      if (pong && pong.ok) return true;
    } catch (_) {
      try {
        await chrome.scripting.executeScript({
          target: { tabId },
          files: ["content_usesuno.js"],
        });
      } catch (_) {}
      await new Promise((r) => setTimeout(r, 500));
    }
  }
  return false;
}

async function finishBatch() {
  state.running = false;
  state.paused = false;
  state.pauseReason = null;
  state.waitingForDownload = false;
  state.activeDownloadId = null;
  await chrome.alarms.clear(WATCHDOG_ALARM);

  const okCount = state.items.filter((x) => x.status === "done").length;
  const errCount = state.items.filter((x) => x.status === "error").length;
  addLog(`Hoàn tất hàng đợi: ${okCount} thành công, ${errCount} lỗi (0/60 lượt Suno).`);

  if (state.closeTabWhenDone && state.workerTabId != null) {
    const tid = state.workerTabId;
    state.workerTabId = null;
    chrome.tabs.remove(tid).catch(() => {});
  }
  await saveState();
}

async function processNext() {
  await hydrateState();
  if (processingLock || !state.running || state.paused || state.waitingForDownload) return;
  processingLock = true;
  try {
    const nextIdx = state.items.findIndex((it) => it.status === "pending");
    if (nextIdx === -1) {
      await finishBatch();
      return;
    }

    state.currentIndex = nextIdx;
    const item = state.items[nextIdx];
    item.status = "working";
    item.error = "";
    addLog(`Đang tải [${nextIdx + 1}/${state.items.length}] (${state.format.toUpperCase()}): ${item.songId}`);
    await saveState();

    const tabId = await ensureWorkerTab();
    await new Promise((r) => setTimeout(r, 800));
    const ready = await ensureContentScript(tabId);
    if (!ready) {
      item.status = "error";
      item.error = "Không kết nối được script trên tab usesuno.com.";
      await saveState();
      processingLock = false;
      setTimeout(() => processNext(), 1000);
      return;
    }

    // Arm download listener BEFORE triggering click so fast downloads are never missed
    state.waitingForDownload = true;
    state.activeDownloadId = null;
    state.downloadWaitStartedAt = Date.now();
    await saveState();

    let res = null;
    try {
      res = await chrome.tabs.sendMessage(tabId, {
        type: "USESUNO_RUN_SONG",
        songUrl: item.url,
        format: state.format,
      });
    } catch (err) {
      res = { ok: false, status: "error", error: `Lỗi giao tiếp tab: ${err.message || err}` };
    }

    if (!state.running) return;

    if (res && res.status === "blocked_captcha") {
      state.waitingForDownload = false;
      state.paused = true;
      state.pauseReason = "captcha";
      item.status = "paused_captcha";
      item.error = res.error;
      addLog("TẠM DỪNG: Phát hiện CAPTCHA — mở tab để người dùng tự xác minh.");
      await saveState();
      chrome.tabs.update(tabId, { active: true }).catch(() => {});
      return;
    }

    if (!res || !res.ok) {
      state.waitingForDownload = false;
      item.status = "error";
      item.error = (res && res.error) || "Không thể bấm nút tải trên usesuno.com.";
      addLog(`Lỗi bài #${nextIdx + 1}: ${item.error}`);
      await saveState();
      processingLock = false;
      setTimeout(() => processNext(), 1200);
      return;
    }

    // Click succeeded! If download hasn't already completed, set a 60s watchdog alarm
    if (state.waitingForDownload) {
      addLog(`Đã bấm '${res.clickedText}' — chờ Chrome tải xong...`);
      await saveState();
      await chrome.alarms.create(WATCHDOG_ALARM, { delayInMinutes: 1.0 });
    }
  } finally {
    processingLock = false;
  }
}

async function scanActiveSunoTab() {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (!tab || !tab.id || !/^https?:\/\/suno\.com\//i.test(tab.url || "")) {
    return { ok: false, error: "Hãy mở tab https://suno.com (Workspace hoặc Library) rồi bấm Quét lại." };
  }
  try {
    const results = await chrome.scripting.executeScript({
      target: { tabId: tab.id },
      func: () => {
        const anchors = Array.from(document.querySelectorAll('a[href*="/song/"]'));
        const seen = new Set();
        const found = [];
        for (const a of anchors) {
          const m = String(a.href || "").match(/https?:\/\/suno\.com\/song\/[A-Za-z0-9_-]+/i);
          if (!m) continue;
          const url = m[0];
          if (seen.has(url)) continue;
          seen.add(url);
          const title = (a.innerText || a.getAttribute("title") || "").replace(/\s+/g, " ").trim().slice(0, 80);
          found.push({ url, title });
        }
        return found;
      },
    });
    const list = (results && results[0] && results[0].result) || [];
    return { ok: true, songs: list };
  } catch (err) {
    return { ok: false, error: `Không quét được tab Suno: ${err.message || err}` };
  }
}

chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
  (async () => {
    await hydrateState();
    if (!msg || typeof msg !== "object") return sendResponse({ ok: false });

    if (msg.type === "GET_STATE") {
      return sendResponse({ ok: true, state });
    }

    if (msg.type === "SAVE_PREFS") {
      if (msg.format) state.format = msg.format;
      if (typeof msg.subfolder === "string") state.subfolder = msg.subfolder;
      if (typeof msg.rawInputText === "string") state.rawInputText = msg.rawInputText;
      if (typeof msg.closeTabWhenDone === "boolean") state.closeTabWhenDone = msg.closeTabWhenDone;
      await saveState();
      return sendResponse({ ok: true, state });
    }

    if (msg.type === "START_QUEUE") {
      const items = extractUrls(msg.rawInputText || state.rawInputText);
      if (items.length === 0) {
        return sendResponse({ ok: false, error: "Chưa tìm thấy link hợp lệ dạng https://suno.com/song/<id>." });
      }
      state.rawInputText = msg.rawInputText || state.rawInputText;
      state.format = msg.format || state.format || "wav";
      state.subfolder = typeof msg.subfolder === "string" ? msg.subfolder : state.subfolder;
      state.closeTabWhenDone = typeof msg.closeTabWhenDone === "boolean" ? msg.closeTabWhenDone : true;
      state.items = items;
      state.running = true;
      state.paused = false;
      state.pauseReason = null;
      state.waitingForDownload = false;
      state.activeDownloadId = null;
      state.currentIndex = -1;
      addLog(`Bắt đầu hàng đợi ${items.length} bài [${state.format.toUpperCase()}] (0/60 lượt Suno).`);
      await saveState();
      processNext();
      return sendResponse({ ok: true, state });
    }

    if (msg.type === "RESUME_QUEUE") {
      if (!state.running) return sendResponse({ ok: false, error: "Không có hàng đợi đang chạy." });
      state.paused = false;
      state.pauseReason = null;
      for (const it of state.items) {
        if (it.status === "paused_captcha" || it.status === "working") it.status = "pending";
      }
      addLog("Tiếp tục tải hàng đợi...");
      await saveState();
      processNext();
      return sendResponse({ ok: true, state });
    }

    if (msg.type === "STOP_QUEUE") {
      state.running = false;
      state.paused = false;
      state.pauseReason = null;
      state.waitingForDownload = false;
      state.activeDownloadId = null;
      await chrome.alarms.clear(WATCHDOG_ALARM);
      for (const it of state.items) {
        if (it.status === "working") it.status = "pending";
      }
      if (state.workerTabId != null) {
        const tid = state.workerTabId;
        state.workerTabId = null;
        chrome.tabs.remove(tid).catch(() => {});
      }
      addLog("Đã dừng hàng đợi theo yêu cầu.");
      await saveState();
      return sendResponse({ ok: true, state });
    }

    if (msg.type === "SCAN_SUNO_TAB") {
      const res = await scanActiveSunoTab();
      return sendResponse(res);
    }

    if (msg.type === "OPEN_DOWNLOADS_FOLDER") {
      chrome.downloads.showDefaultFolder();
      return sendResponse({ ok: true });
    }

    return sendResponse({ ok: false, error: "Unknown message type" });
  })();
  return true;
});

hydrateState();

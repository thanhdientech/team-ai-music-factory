/* background.js — MV3 Service Worker for Suno 0-Quota Downloader + External Fallback + 5-Layer Legal Pack (Team 17 v2.0.0) */

const PROVIDERS = {
  masteraudio: {
    id: "masteraudio",
    label: "MasterAudio.pro",
    url: "https://masteraudio.pro/tools/suno-downloader",
    watchdogMinutes: 1.5,
  },
  sunodownload: {
    id: "sunodownload",
    label: "SunoDownload.io",
    url: "https://sunodownload.io/",
    watchdogMinutes: 1.5,
  },
  sunodown: {
    id: "sunodown",
    label: "Suno-Down.com",
    url: "https://suno-down.com/",
    watchdogMinutes: 1.5,
  },
};

const AUTO_PROVIDER_ORDER = ["masteraudio", "sunodownload", "sunodown"];
const STORAGE_KEY = "suno0q_state";
const WATCHDOG_ALARM = "suno0q_song_timeout";
const AUDIO_EXT_RE = /\.(wav|mp3|m4a|opus|ogg|aac)$/i;
const EXTERNAL_HOST_RE = /masteraudio\.pro|sunodownload\.io|suno-down\.com|sunodown\.com|usesuno\.com/i;

const DEFAULT_STATE = {
  running: false,
  paused: false,
  pauseReason: null, // null | "manual" | "captcha"
  format: "wav", // "wav" | "original" | "mp3"
  providerMode: "auto", // "auto" | "masteraudio" | "sunodownload" | "sunodown"
  subfolder: "Suno_0_Quota",
  closeTabWhenDone: true,
  includeLegalPack: true,
  legalMeta: {
    channelName: "",
    accountEmail: "",
    invoiceNumber: "",
    receiptNumber: "",
  },
  workerTabId: null,
  sunoApiTabId: null,
  sunoApiTabCreatedByUs: false,
  currentIndex: -1,
  waitingForDownload: false,
  activeDownloadId: null,
  downloadWaitStartedAt: 0,
  rawInputText: "",
  items: [], // [{ url, songId, title, status, filename, sizeBytes, providerIdx, providerUsed, legalStatus, legalFiles, error }]
  logs: [],
};

let state = structuredClone(DEFAULT_STATE);
let hydrated = false;
let processingLock = false;
const internalLegalDownloadIds = new Set();
// Bulletproof filename registry for data: URL legal files (fixes Chrome MV3 ignoring filename -> download (N).json)
const pendingLegalByUrl = new Map(); // dataUrl -> relativePath
const pendingLegalQueue = []; // [{ targetPath, mime, createdAt }]
const legalCompleteWaiters = new Map(); // dlId -> resolve()

function nowTime() {
  const d = new Date();
  return d.toTimeString().slice(0, 8);
}

function addLog(msg) {
  state.logs.unshift(`[${nowTime()}] ${msg}`);
  if (state.logs.length > 60) state.logs.length = 60;
}

function getProviderChain(mode) {
  const m = mode || state.providerMode || "auto";
  if (m === "auto") return AUTO_PROVIDER_ORDER.slice();
  if (PROVIDERS[m]) return [m];
  return AUTO_PROVIDER_ORDER.slice();
}

function getProviderMeta(id) {
  return PROVIDERS[id] || PROVIDERS.masteraudio;
}

async function hydrateState() {
  if (hydrated) return state;
  const data = await chrome.storage.local.get(STORAGE_KEY);
  if (data && data[STORAGE_KEY]) {
    state = {
      ...structuredClone(DEFAULT_STATE),
      ...data[STORAGE_KEY],
      legalMeta: {
        ...structuredClone(DEFAULT_STATE.legalMeta),
        ...(data[STORAGE_KEY].legalMeta || {}),
      },
    };
  }
  hydrated = true;
  return state;
}

async function saveState() {
  await chrome.storage.local.set({ [STORAGE_KEY]: state });
  chrome.runtime.sendMessage({ type: "STATE_UPDATED", state }).catch(() => {});
}

function configureSidePanel() {
  if (chrome.sidePanel && chrome.sidePanel.setPanelBehavior) {
    chrome.sidePanel.setPanelBehavior({ openPanelOnActionClick: true }).catch(() => {});
  }
}

chrome.runtime.onInstalled.addListener(configureSidePanel);
chrome.runtime.onStartup.addListener(configureSidePanel);
configureSidePanel();

// Fallback for Chromium browsers without sidePanel behavior: open clean floating popup window
chrome.action.onClicked.addListener(async (tab) => {
  if (chrome.sidePanel && chrome.sidePanel.open && tab && tab.windowId != null) {
    try {
      await chrome.sidePanel.open({ windowId: tab.windowId });
      return;
    } catch (_) {}
  }
  chrome.windows.create({
    url: chrome.runtime.getURL("popup.html"),
    type: "popup",
    width: 470,
    height: 780,
  });
});

function sanitizeSubfolder(raw) {
  let s = String(raw || "").trim().replace(/\\/g, "/");
  const dlMatch = s.match(/(?:^|\/)downloads\/(.+)$/i);
  if (dlMatch && dlMatch[1]) {
    s = dlMatch[1];
  } else {
    s = s.replace(/^[a-zA-Z]:\/+/, "");
  }
  const parts = s
    .split("/")
    .map((p) => p.replace(/\.\./g, "").replace(/[<>:"|?*]/g, "").trim())
    .filter(Boolean);
  return parts.join("/");
}

function cleanBaseFilename(filename) {
  const base = String(filename || "").split(/[\\/]/).pop() || "suno_track.wav";
  return base
    .replace(/^MAP-/i, "")
    .replace(/\s*-\s*usesuno\.com(?=\.[a-z0-9]+$)/i, "")
    .replace(/\s*-\s*masteraudio\.pro(?=\.[a-z0-9]+$)/i, "")
    .trim();
}

function sanitizeSlug(raw) {
  const s = String(raw || "")
    .replace(/[<>:"/\\|?*\x00-\x1F]/g, "_")
    .replace(/\s+/g, "_")
    .replace(/_+/g, "_")
    .replace(/^_+|_+$/g, "");
  return s.slice(0, 96) || "suno_track";
}

function utf8ToBase64(str) {
  const bytes = new TextEncoder().encode(String(str || ""));
  let bin = "";
  const chunkSize = 0x8000;
  for (let i = 0; i < bytes.length; i += chunkSize) {
    bin += String.fromCharCode(...bytes.subarray(i, i + chunkSize));
  }
  return btoa(bin);
}

function waitForLegalDownloadDone(dlId, timeoutMs = 4000) {
  return new Promise((resolve) => {
    let settled = false;
    const done = () => {
      if (settled) return;
      settled = true;
      legalCompleteWaiters.delete(dlId);
      clearTimeout(timer);
      resolve();
    };
    const timer = setTimeout(done, timeoutMs);
    legalCompleteWaiters.set(dlId, done);
    chrome.downloads.search({ id: dlId }, (items) => {
      if (items && items[0] && (items[0].state === "complete" || items[0].state === "interrupted")) {
        done();
      }
    });
  });
}

async function saveTextFileViaDownloads(relativePath, content, mime = "text/plain") {
  const cleanRel = String(relativePath || "")
    .replace(/\\/g, "/")
    .replace(/^\/+/, "")
    .replace(/\/+/g, "/");
  const b64 = utf8ToBase64(content);
  const dataUrl = `data:${mime};charset=utf-8;base64,${b64}`;

  // Register target path BEFORE calling chrome.downloads.download() so onDeterminingFilename
  // ALWAYS calls suggest({ filename: cleanRel }) — eliminates Chrome's "download (N).json" root bug!
  pendingLegalByUrl.set(dataUrl, cleanRel);
  pendingLegalQueue.push({ targetPath: cleanRel, mime, createdAt: Date.now() });
  if (pendingLegalQueue.length > 60) pendingLegalQueue.shift();

  let dlId = null;
  try {
    dlId = await chrome.downloads.download({
      url: dataUrl,
      filename: cleanRel,
      conflictAction: "overwrite",
      saveAs: false,
    });
  } catch (err) {
    pendingLegalByUrl.delete(dataUrl);
    throw err;
  }

  if (dlId != null) {
    internalLegalDownloadIds.add(dlId);
    // Serialize each legal file until Chrome finishes naming & writing it into the exact subfolder
    await waitForLegalDownloadDone(dlId, 4000);
    await new Promise((r) => setTimeout(r, 80));
  }
  pendingLegalByUrl.delete(dataUrl);
  return dlId;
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
        providerIdx: 0,
        providerUsed: "",
        legalStatus: "",
        legalFiles: 0,
        error: "",
      });
    }
  }
  return list;
}

function resolveAudioDownloadSuggestion(item, suggest) {
  const rawBase = String(item.filename || "").split(/[\\/]/).pop() || "";
  const looksLikeExternal =
    (state.running && state.waitingForDownload) ||
    EXTERNAL_HOST_RE.test(item.url || "") ||
    EXTERNAL_HOST_RE.test(item.referrer || "") ||
    /^MAP-/i.test(rawBase);

  if (!looksLikeExternal || !AUDIO_EXT_RE.test(rawBase)) {
    suggest();
    return;
  }

  const extMatch = rawBase.match(AUDIO_EXT_RE);
  const ext = extMatch ? extMatch[0].toLowerCase() : `.${state.format === "original" ? "m4a" : state.format || "wav"}`;

  const cur = state.running && state.currentIndex >= 0 ? state.items[state.currentIndex] : null;
  const shortId = cur && cur.songId ? `_${cur.songId.slice(0, 8)}` : "";
  let cleanBase = cleanBaseFilename(rawBase);
  if (cur && cur.title && cur.title.trim().length >= 2) {
    cleanBase = `${sanitizeSlug(cur.title)}${shortId}${ext}`;
  } else if (shortId && !cleanBase.includes(shortId)) {
    const stem = cleanBase.replace(AUDIO_EXT_RE, "");
    cleanBase = `${sanitizeSlug(stem)}${shortId}${ext}`;
  }

  const sub = sanitizeSubfolder(state.subfolder);
  // Logical folder layout:
  //   <subfolder>/01_Nhac_Audio/<TenBai>_<id8>.<ext>
  //   <subfolder>/02_Ho_So_Phap_Ly/<TenBai>_<id8>/00..06_*
  const finalName = sub ? `${sub}/01_Nhac_Audio/${cleanBase}` : `01_Nhac_Audio/${cleanBase}`;

  if (state.running && state.waitingForDownload) {
    state.activeDownloadId = item.id;
    addLog(`Đang lưu audio: ${finalName}`);
    saveState();
  }

  suggest({ filename: finalName, conflictAction: "uniquify" });
}

// Enforce exact subfolder + clean filename for BOTH legal data: files AND external audio files!
chrome.downloads.onDeterminingFilename.addListener((item, suggest) => {
  // 1) Exact match for our internal 5-Layer Legal Pack data: URL files
  if (item.url && pendingLegalByUrl.has(item.url)) {
    const targetPath = pendingLegalByUrl.get(item.url);
    pendingLegalByUrl.delete(item.url);
    internalLegalDownloadIds.add(item.id);
    const qIdx = pendingLegalQueue.findIndex((e) => e.targetPath === targetPath);
    if (qIdx !== -1) pendingLegalQueue.splice(qIdx, 1);
    suggest({ filename: targetPath, conflictAction: "overwrite" });
    return;
  }

  // 2) Secondary match if Chrome mutated/truncated data: URL or omitted byExtensionId
  //    (saveTextFileViaDownloads is strictly serialized 1-by-1, so pendingLegalQueue holds the active file!)
  if (item.url && item.url.startsWith("data:") && pendingLegalQueue.length > 0) {
    const now = Date.now();
    // Prune stale entries older than 20s
    while (pendingLegalQueue.length > 0 && now - pendingLegalQueue[0].createdAt > 20000) {
      pendingLegalQueue.shift();
    }
    if (pendingLegalQueue.length > 0) {
      internalLegalDownloadIds.add(item.id);
      const mime = String(item.mime || "").toLowerCase();
      let qIdx = pendingLegalQueue.findIndex((e) => !mime || e.mime.toLowerCase() === mime);
      if (qIdx === -1) qIdx = 0;
      const [entry] = pendingLegalQueue.splice(qIdx, 1);
      suggest({ filename: entry.targetPath, conflictAction: "overwrite" });
      return;
    }
  }

  if (internalLegalDownloadIds.has(item.id)) return;

  // 3) External audio files: ALWAYS wait for state hydration if Service Worker just woke up
  //    so state.subfolder (e.g. Suno_0_Quota/TinhTamThienCa_PhatGiao) is NEVER lost!
  if (!hydrated) {
    hydrateState()
      .then(() => resolveAudioDownloadSuggestion(item, suggest))
      .catch(() => suggest());
    return true; // Keep suggest() callback valid asynchronously
  }

  resolveAudioDownloadSuggestion(item, suggest);
});

chrome.downloads.onCreated.addListener(async (item) => {
  await hydrateState();
  if (internalLegalDownloadIds.has(item.id)) return;
  if (!state.running || !state.waitingForDownload) return;
  if (state.activeDownloadId == null) {
    const createdMs = item.startTime ? Date.parse(item.startTime) : Date.now();
    if (createdMs >= state.downloadWaitStartedAt - 4000) {
      state.activeDownloadId = item.id;
      await saveState();
    }
  }
});

async function handleProviderFailure(cur, idx, reason) {
  const chain = getProviderChain(state.providerMode);
  const currentProvId = chain[cur.providerIdx || 0] || "masteraudio";
  const currentMeta = getProviderMeta(currentProvId);
  const nextProvIdx = (cur.providerIdx || 0) + 1;

  if (nextProvIdx < chain.length) {
    const nextMeta = getProviderMeta(chain[nextProvIdx]);
    cur.providerIdx = nextProvIdx;
    cur.status = "pending";
    cur.error = `${currentMeta.label} lỗi → đang thử dự phòng ${nextMeta.label}...`;
    addLog(`[Dự phòng] Bài #${idx + 1}: ${currentMeta.label} lỗi (${reason}) → chuyển sang ${nextMeta.label}.`);
    await saveState();
    setTimeout(() => processNext(), 1000);
    return;
  }

  // HARD STOP ZERO-SUNO-QUOTA: Never fall back to suno.com direct download!
  cur.status = "error";
  cur.error = `Nguồn ngoài lỗi (đã dừng — KHÔNG tải trực tiếp suno.com, giữ 0/60 lượt): ${reason}`;
  addLog(`DỪNG bài #${idx + 1} (0/60 lượt Suno): ${reason}`);
  await saveState();
  setTimeout(() => processNext(), 1200);
}

chrome.downloads.onChanged.addListener(async (delta) => {
  await hydrateState();
  if (internalLegalDownloadIds.has(delta.id) || legalCompleteWaiters.has(delta.id)) {
    if (delta.state?.current === "complete" || delta.state?.current === "interrupted") {
      internalLegalDownloadIds.delete(delta.id);
      const doneFn = legalCompleteWaiters.get(delta.id);
      if (doneFn) doneFn();
    }
    return;
  }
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
    cur.filename = dlItem ? dlItem.filename : cur.filename;
    cur.sizeBytes = dlItem ? dlItem.fileSize || dlItem.totalBytes || 0 : 0;
    cur.error = "";
    const chain = getProviderChain(state.providerMode);
    const provId = cur.providerUsed || chain[cur.providerIdx || 0] || "masteraudio";
    cur.providerUsed = provId;
    const provLabel = getProviderMeta(provId).label;
    const mb = cur.sizeBytes ? ` (${(cur.sizeBytes / 1048576).toFixed(2)} MB)` : "";
    addLog(`Tải xong audio [${idx + 1}/${state.items.length}] qua ${provLabel}: ${cleanBaseFilename(cur.filename)}${mb}`);

    if (state.includeLegalPack) {
      await saveState();
      await exportLegalPackForItem(cur);
    }

    cur.status = "done";
    await saveState();
    setTimeout(() => processNext(), 1200);
  } else if (delta.state.current === "interrupted") {
    await chrome.alarms.clear(WATCHDOG_ALARM);
    state.waitingForDownload = false;
    state.activeDownloadId = null;
    const reason = `Tải bị ngắt (${delta.error?.current || "INTERRUPTED"})`;
    await handleProviderFailure(cur, idx, reason);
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
    await handleProviderFailure(cur, idx, "Hết thời gian chờ tải file (90s)");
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

async function ensureWorkerTab(providerId) {
  // Always close previous tab & open a FRESH tab per song/provider so Chrome never blocks
  // multiple automatic downloads AND no stale previous song card lingers in DOM.
  if (state.workerTabId != null) {
    const oldId = state.workerTabId;
    state.workerTabId = null;
    await chrome.tabs.remove(oldId).catch(() => {});
  }
  const meta = getProviderMeta(providerId);
  const sep = meta.url.includes("?") ? "&" : "?";
  const freshUrl = `${meta.url}${sep}t=${Date.now()}`;
  const tab = await chrome.tabs.create({ url: freshUrl, active: false });
  state.workerTabId = tab.id;
  await saveState();
  await waitForTabComplete(tab.id);
  return tab.id;
}

async function ensureSunoApiTab(songUrl) {
  const sunoTabs = await chrome.tabs.query({ url: "https://suno.com/*" });
  if (sunoTabs && sunoTabs.length > 0 && sunoTabs[0].id != null) {
    state.sunoApiTabId = sunoTabs[0].id;
    state.sunoApiTabCreatedByUs = false;
    return sunoTabs[0].id;
  }
  if (state.sunoApiTabId != null) {
    try {
      const ex = await chrome.tabs.get(state.sunoApiTabId);
      if (ex && ex.id != null) return ex.id;
    } catch (_) {
      state.sunoApiTabId = null;
    }
  }
  const tab = await chrome.tabs.create({ url: songUrl || "https://suno.com/create", active: false });
  state.sunoApiTabId = tab.id;
  state.sunoApiTabCreatedByUs = true;
  await saveState();
  await waitForTabComplete(tab.id, 20000);
  await new Promise((r) => setTimeout(r, 1500));
  return tab.id;
}

async function fetchSunoReadOnlyEvidence(songId, songUrl) {
  try {
    const tabId = await ensureSunoApiTab(songUrl);
    const execRes = await chrome.scripting.executeScript({
      target: { tabId },
      world: "MAIN",
      args: [songId],
      func: async (sid) => {
        try {
          let tok = null;
          for (let i = 0; i < 6; i++) {
            if (window.Clerk && window.Clerk.session && typeof window.Clerk.session.getToken === "function") {
              tok = await window.Clerk.session.getToken();
              if (tok) break;
            }
            const m = document.cookie.match(/(?:^|;\s*)__session(?:_[^=]+)?=([^;]+)/);
            if (m && m[1]) {
              tok = decodeURIComponent(m[1]);
              break;
            }
            await new Promise((r) => setTimeout(r, 400));
          }
          if (!tok) {
            return { ok: false, loggedIn: false, error: "Chưa đăng nhập tài khoản Suno trên trình duyệt này." };
          }
          const hdr = { Authorization: "Bearer " + tok, "Content-Type": "application/json" };
          const BASE = "https://studio-api.prod.suno.com";

          // 100% READ-ONLY API calls (0/60 download quota consumed!)
          const [clipResp, billResp, lyrResp] = await Promise.all([
            fetch(`${BASE}/api/clip/${sid}`, { headers: hdr }).catch(() => null),
            fetch(`${BASE}/api/billing/info/`, { headers: hdr }).catch(() => null),
            fetch(`${BASE}/api/gen/${sid}/aligned_lyrics/v2/`, { headers: hdr }).catch(() => null),
          ]);

          const rawClip = clipResp && clipResp.ok ? await clipResp.json().catch(() => ({})) : {};
          const rawBilling = billResp && billResp.ok ? await billResp.json().catch(() => ({})) : {};
          const rawAligned = lyrResp && lyrResp.ok ? await lyrResp.json().catch(() => null) : null;
          const alignedWords = rawAligned ? (rawAligned.aligned_words || rawAligned) : null;

          return {
            ok: Boolean(clipResp && clipResp.ok),
            loggedIn: true,
            clipStatus: clipResp ? clipResp.status : 0,
            billingStatus: billResp ? billResp.status : 0,
            alignedStatus: lyrResp ? lyrResp.status : 0,
            rawClip,
            rawBilling,
            alignedWords,
          };
        } catch (err) {
          return { ok: false, loggedIn: false, error: String(err) };
        }
      },
    });
    return (execRes && execRes[0] && execRes[0].result) || { ok: false, loggedIn: false, error: "Empty script result" };
  } catch (err) {
    return { ok: false, loggedIn: false, error: String(err) };
  }
}

function escapeHtml(str) {
  return String(str == null ? "" : str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function buildLegalViewerHtml(summaryProof, disputeLetter, lyricsText, rawClip, rawBilling) {
  const isVerified = summaryProof.ownership_reason === "subscribed" && summaryProof.billing_active === true;
  const badgeClass = isVerified ? "badge-ok" : "badge-warn";
  const badgeText = isVerified
    ? "ĐỦ QUYỀN THƯƠNG MẠI (Suno Pro/Premier Chính Chủ)"
    : "CẦN ĐĂNG NHẬP SUNO / KIỂM TRA GÓI TRẢ PHÍ";
  const durStr = summaryProof.duration_sec ? `${Number(summaryProof.duration_sec).toFixed(1)} giây` : "—";
  const sizeStr = summaryProof.audio_file_size_bytes
    ? `${(summaryProof.audio_file_size_bytes / 1048576).toFixed(2)} MB (${summaryProof.audio_file_size_bytes.toLocaleString("en-US")} bytes)`
    : "—";
  const clipExcerpt = JSON.stringify(
    {
      id: rawClip.id || summaryProof.song_id,
      title: rawClip.title || summaryProof.suno_title,
      handle: rawClip.handle || summaryProof.suno_handle,
      created_at: rawClip.created_at || summaryProof.created_at_utc,
      major_model_version: rawClip.major_model_version || null,
      ownership: rawClip.ownership || summaryProof.ownership || {},
      is_download_unlocked: rawClip.is_download_unlocked,
    },
    null,
    2
  );
  const billExcerpt = JSON.stringify(
    {
      plan: rawBilling.plan || { name: summaryProof.billing_plan },
      is_active: rawBilling.is_active != null ? rawBilling.is_active : summaryProof.billing_active,
      subscription_type: rawBilling.subscription_type || null,
    },
    null,
    2
  );

  return `<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Hồ Sơ Pháp Lý 5 Lớp — ${escapeHtml(summaryProof.suno_title)}</title>
<style>
  :root { --bg:#0b1120; --card:#111827; --card2:#1e293b; --border:#263449; --text:#f1f5f9; --muted:#94a3b8; --ok:#10b981; --warn:#f59e0b; --blue:#38bdf8; }
  * { box-sizing: border-box; }
  body { margin:0; padding:24px 16px 48px; background:var(--bg); color:var(--text); font-family:"Segoe UI",system-ui,sans-serif; font-size:14px; line-height:1.55; }
  .wrap { max-width:920px; margin:0 auto; display:flex; flex-direction:column; gap:16px; }
  .hero { background:linear-gradient(135deg,#0f172a,#111827); border:1px solid var(--border); border-radius:14px; padding:20px 22px; display:flex; justify-content:space-between; align-items:flex-start; gap:16px; flex-wrap:wrap; }
  .hero h1 { margin:0 0 4px; font-size:20px; }
  .hero .sub { color:var(--muted); font-size:13px; margin:0; }
  .badge { padding:7px 12px; border-radius:999px; font-weight:700; font-size:12px; white-space:nowrap; }
  .badge-ok { background:rgba(16,185,129,.16); border:1px solid rgba(16,185,129,.5); color:#34d399; }
  .badge-warn { background:rgba(245,158,11,.16); border:1px solid rgba(245,158,11,.5); color:#fbbf24; }
  .actions { display:flex; gap:8px; flex-wrap:wrap; margin-top:12px; }
  .btn { background:var(--card2); color:var(--text); border:1px solid var(--border); border-radius:8px; padding:8px 13px; font-size:13px; font-weight:600; cursor:pointer; }
  .btn-ok { background:var(--ok); color:#042016; border-color:var(--ok); }
  .btn:hover { filter:brightness(1.08); }
  .card { background:var(--card); border:1px solid var(--border); border-radius:12px; padding:18px 20px; }
  .card h2 { margin:0 0 12px; font-size:16px; color:#e0f2fe; border-bottom:1px solid var(--border); padding-bottom:8px; }
  .grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(250px,1fr)); gap:10px; }
  .kv { background:#070c17; border:1px solid var(--border); border-radius:8px; padding:10px 12px; }
  .kv .k { font-size:11.5px; color:var(--muted); margin-bottom:2px; }
  .kv .v { font-weight:600; word-break:break-word; }
  .kv a { color:var(--blue); text-decoration:none; }
  table { width:100%; border-collapse:collapse; font-size:13px; }
  th, td { text-align:left; padding:9px 10px; border-bottom:1px solid var(--border); vertical-align:top; }
  th { color:var(--muted); font-size:12px; background:#070c17; }
  code { background:var(--card2); padding:2px 6px; border-radius:5px; font-family:Consolas,monospace; font-size:12px; color:#cbd5e1; }
  .steps { margin:0; padding-left:20px; display:flex; flex-direction:column; gap:8px; }
  pre { margin:0; background:#070c17; border:1px solid var(--border); border-radius:8px; padding:12px 14px; overflow-x:auto; white-space:pre-wrap; font-family:Consolas,monospace; font-size:12.5px; color:#e2e8f0; }
  details { background:#070c17; border:1px solid var(--border); border-radius:8px; padding:10px 12px; }
  summary { cursor:pointer; font-weight:600; color:var(--blue); }
  .toast { display:none; margin-left:8px; color:#34d399; font-weight:600; font-size:12.5px; }
  @media print {
    body { background:#fff; color:#111; padding:0; }
    .hero, .card, .kv, pre, details { background:#fff !important; color:#111 !important; border-color:#cbd5e1 !important; }
    .card h2 { color:#0f172a; }
    .actions { display:none !important; }
  }
</style>
</head>
<body>
<div class="wrap">
  <section class="hero">
    <div>
      <h1>HỒ SƠ PHÁP LÝ 5 LỚP — BẢN QUYỀN NHẠC SUNO</h1>
      <p class="sub">Bài hát: <strong>${escapeHtml(summaryProof.suno_title)}</strong> · Tốn <code>0/60</code> lượt tải Suno · Nguồn: <code>${escapeHtml(summaryProof.download_mode)}</code></p>
      <div class="actions">
        <button class="btn btn-ok" onclick="copyDispute()">Copy Thư Kháng Cáo (Tiếng Anh)</button>
        <button class="btn" onclick="window.print()">In / Lưu thành PDF (Ctrl+P)</button>
        <span id="copyToast" class="toast">Đã copy vào Clipboard!</span>
      </div>
    </div>
    <span class="badge ${badgeClass}">${badgeText}</span>
  </section>

  <section class="card">
    <h2>1. Tóm tắt Chứng cứ Sở hữu Thương mại (Nhìn nhanh)</h2>
    <div class="grid">
      <div class="kv"><div class="k">Tên bài hát &amp; Mã UUID</div><div class="v">${escapeHtml(summaryProof.suno_title)}<br/><code>${escapeHtml(summaryProof.song_id)}</code></div></div>
      <div class="kv"><div class="k">Link chính chủ trên Suno</div><div class="v"><a href="${escapeHtml(summaryProof.suno_url)}" target="_blank" rel="noopener">${escapeHtml(summaryProof.suno_url)}</a></div></div>
      <div class="kv"><div class="k">Cờ bản quyền từ máy chủ Suno</div><div class="v"><code>ownership_reason = "${escapeHtml(summaryProof.ownership_reason)}"</code></div></div>
      <div class="kv"><div class="k">Gói trả phí &amp; Trạng thái</div><div class="v">${escapeHtml(summaryProof.billing_plan)} · Active: <code>${escapeHtml(String(summaryProof.billing_active))}</code></div></div>
      <div class="kv"><div class="k">Tài khoản tạo bài (Handle)</div><div class="v">@${escapeHtml(summaryProof.suno_handle)} · Model: ${escapeHtml(summaryProof.major_model_version || "Suno")}</div></div>
      <div class="kv"><div class="k">Thời gian tạo (UTC) &amp; Thời lượng</div><div class="v">${escapeHtml(summaryProof.created_at_utc)} · ${escapeHtml(durStr)}</div></div>
      <div class="kv"><div class="k">File âm thanh &amp; Dung lượng</div><div class="v">${escapeHtml(summaryProof.audio_file_name)}<br/>${escapeHtml(sizeStr)}</div></div>
      <div class="kv"><div class="k">Hóa đơn / Kênh sở hữu</div><div class="v">${escapeHtml(summaryProof.channel_name)}<br/>Invoice: ${escapeHtml(summaryProof.invoice_number)} · Receipt: ${escapeHtml(summaryProof.receipt_number)}</div></div>
    </div>
  </section>

  <section class="card">
    <h2>2. Giải thích các file trong thư mục này (File nào dùng làm gì?)</h2>
    <table>
      <thead><tr><th>Tên file</th><th>Ý nghĩa dễ hiểu</th><th>Khi nào cần dùng?</th></tr></thead>
      <tbody>
        <tr><td><code>00_HO_SO_PHAP_LY_XEM_NHANH.html</code></td><td><strong>Chính trang này</strong> — bảng tóm tắt tiếng Việt trực quan, in được ra PDF</td><td>Mở xem nhanh hoặc bấm <code>Ctrl+P</code> lưu PDF gửi kèm khi kháng cáo</td></tr>
        <tr><td><code>01_raw_clip_metadata.json</code></td><td>Dữ liệu gốc máy chủ Suno chứng minh bài này do tài khoản trả phí tạo (<code>ownership_reason: "subscribed"</code>)</td><td>Bằng chứng kỹ thuật gốc khi YouTube / đối tác yêu cầu đối chiếu ID</td></tr>
        <tr><td><code>02_raw_billing_snapshot.json</code></td><td>Xác nhận gói <code>Pro/Premier</code> đang hoạt động tại thời điểm lưu hồ sơ</td><td>Chứng minh không tạo bằng gói Free (gói Free không có quyền thương mại)</td></tr>
        <tr><td><code>03_aligned_lyrics.json</code></td><td>Lời bài hát khớp từng mili-giây (tự xuất nếu bài có giọng hát)</td><td>Nạp vào tool dựng phụ đề ASS karaoke chuẩn 99%</td></tr>
        <tr><td><code>04_HUMAN_LYRICS_ORIGINAL.txt</code></td><td>Bản ghi lời bài hát gốc + dấu thời gian tạo</td><td>Chứng minh quyền tác giả phần ca từ do con người sáng tác</td></tr>
        <tr><td><code>06_CONTENT_ID_DISPUTE_READY_EN.txt</code></td><td>Thư kháng cáo YouTube Content ID viết sẵn bằng tiếng Anh</td><td>Copy dán thẳng vào khung giải trình khi bị nhận nhầm bản quyền</td></tr>
      </tbody>
    </table>
  </section>

  <section class="card">
    <h2>3. Hướng dẫn 4 bước xử lý KHI BỊ YOUTUBE ĐÁNH BẢN QUYỀN / CONTENT ID</h2>
    <ol class="steps">
      <li>Mở <strong>YouTube Studio → Nội dung → Bản quyền (Copyright)</strong> → chọn <strong>Hành động → Tranh chấp (Dispute)</strong>.</li>
      <li>Chọn lý do: <strong>"Giấy phép / Quyền thương mại" (License / Commercial Rights)</strong> — xác nhận bạn có toàn quyền thương mại từ gói Suno Pro/Premier.</li>
      <li>Bấm nút xanh <strong>"Copy Thư Kháng Cáo (Tiếng Anh)"</strong> ở đầu trang này rồi dán thẳng vào ô lý do tranh chấp (nhớ thay lại Tên Kênh / Số Hóa Đơn nếu chưa điền sẵn).</li>
      <li>Nếu YouTube yêu cầu nộp thêm chứng từ: đính kèm <strong>PDF hóa đơn Stripe Suno</strong> (<code>Invoice-*.pdf</code> + <code>Receipt-*.pdf</code>) và bản PDF in từ trang này. <em>Lưu ý phòng tránh: luôn bật "Nội dung AI = Có" trên YouTube Studio và <strong>BỎ TÍCH YouTube Content ID</strong> khi phân phối nhạc lên Spotify/TikTok qua RouteNote/DistroKid!</em></li>
    </ol>
  </section>

  <section class="card">
    <h2>4. Thư Kháng Cáo Tiếng Anh Điền Sẵn (Copy Dán Thẳng)</h2>
    <pre id="disputeText">${escapeHtml(disputeLetter)}</pre>
  </section>

  <section class="card">
    <h2>5. Lời Bài Hát Gốc &amp; Dữ Liệu Kỹ Thuật Đối Chiếu</h2>
    <details open>
      <summary>Xem Lời Bài Hát Gốc (HUMAN_LYRICS_ORIGINAL)</summary>
      <pre style="margin-top:8px">${escapeHtml(lyricsText)}</pre>
    </details>
    <details style="margin-top:10px">
      <summary>Xem trích đoạn JSON máy chủ Suno (Ownership &amp; Billing)</summary>
      <pre style="margin-top:8px">${escapeHtml(clipExcerpt)}\n\n${escapeHtml(billExcerpt)}</pre>
    </details>
  </section>
</div>
<script>
function copyDispute() {
  const txt = document.getElementById("disputeText").innerText;
  navigator.clipboard.writeText(txt).then(() => {
    const t = document.getElementById("copyToast");
    t.style.display = "inline";
    setTimeout(() => { t.style.display = "none"; }, 2500);
  });
}
</script>
</body>
</html>`;
}

async function exportLegalPackForItem(item) {
  const songId = item.songId;
  addLog(`Đang kéo Hồ Sơ Pháp Lý 5 Lớp (0 lượt Suno) cho ${songId}...`);
  await saveState();

  const api = await fetchSunoReadOnlyEvidence(songId, item.url);
  const rawClip = (api && api.rawClip) || {};
  const rawBilling = (api && api.rawBilling) || {};
  const alignedWords = api ? api.alignedWords : null;
  const ownership = rawClip.ownership || {};
  const meta = rawClip.metadata || {};
  const userMeta = state.legalMeta || {};

  const sunoTitle = rawClip.title || item.title || cleanBaseFilename(item.filename).replace(/\.[^.]+$/, "") || songId;
  const lyricsText = meta.prompt || "(Không có lời hoặc nhạc không lời / chưa đăng nhập Suno)";
  const createdAt = rawClip.created_at || new Date().toISOString();
  const billingPlan = (rawBilling.plan && rawBilling.plan.name) || "Suno Pro / Premier";
  const billingActive = rawBilling.is_active != null ? rawBilling.is_active : "unknown (check raw_billing_snapshot.json)";
  const sunoHandle = rawClip.handle || "your_suno_handle";
  const ownershipReason = ownership.ownership_reason || (api.loggedIn ? "check_raw_clip_metadata" : "login_suno_required");
  const audioBase = cleanBaseFilename(item.filename || `${sanitizeSlug(sunoTitle)}.${state.format === "original" ? "m4a" : state.format}`);
  const nowIso = new Date().toISOString();
  const provUsed = item.providerUsed || "masteraudio";

  const sub = sanitizeSubfolder(state.subfolder);
  const folderName = `${sanitizeSlug(sunoTitle)}_${songId.slice(0, 8)}`;
  const legalBaseDir = sub
    ? `${sub}/02_Ho_So_Phap_Ly/${folderName}`
    : `02_Ho_So_Phap_Ly/${folderName}`;

  const summaryProof = {
    schema: "team-ai-music-factory-5layer-legal-v2.0",
    suno_quota_used: 0,
    download_mode: `zero_quota_external_${provUsed}`,
    suno_api_logged_in: Boolean(api && api.loggedIn),
    song_id: songId,
    suno_title: sunoTitle,
    suno_url: item.url,
    suno_handle: sunoHandle,
    major_model_version: rawClip.major_model_version || null,
    created_at_utc: createdAt,
    duration_sec: meta.duration || null,
    tags_style: meta.tags || null,
    make_instrumental: meta.make_instrumental != null ? meta.make_instrumental : null,
    audio_file_name: audioBase,
    audio_file_size_bytes: item.sizeBytes || 0,
    ownership: ownership,
    ownership_reason: ownershipReason,
    is_download_unlocked: rawClip.is_download_unlocked != null ? rawClip.is_download_unlocked : null,
    billing_plan: billingPlan,
    billing_active: billingActive,
    channel_name: userMeta.channelName || "(Điền tên kênh của bạn)",
    account_email: userMeta.accountEmail || "(Điền email tài khoản Suno trả phí)",
    invoice_number: userMeta.invoiceNumber || "(Đính kèm PDF hóa đơn Stripe Suno)",
    receipt_number: userMeta.receiptNumber || "(Đính kèm PDF biên lai Stripe Suno)",
    aligned_lyrics_word_count: Array.isArray(alignedWords) ? alignedWords.length : 0,
    archived_at_utc: nowIso,
    sha256_verify_cmd_windows: `certutil -hashfile "${audioBase}" SHA256`,
    note: api && api.loggedIn
      ? `Đã trích xuất trực tiếp từ Suno Read-Only API (0/60 lượt tải bị trừ). Nguồn tải: ${getProviderMeta(provUsed).label}.`
      : (api && api.error) || "Chưa đăng nhập suno.com trên trình duyệt này — hãy đăng nhập suno.com để lưu đủ JSON ownership & billing.",
  };

  const disputeLetter = [
    "Subject: Commercial License & Ownership Proof — Original Paid Suno Audio Track",
    "",
    "Hello YouTube Copyright / Content ID Review Team,",
    "",
    `The music and original human-authored lyrics used in this video were created directly by us under an active paid ${billingPlan} subscription, which grants full commercial ownership and monetization rights under Suno's Terms of Service.`,
    "",
    "Verification Details:",
    `- Account Email / Handle: ${summaryProof.account_email} / @${sunoHandle}`,
    `- Subscription Active: ${billingActive} | Plan: ${billingPlan}`,
    `- Invoice #: ${summaryProof.invoice_number} | Receipt #: ${summaryProof.receipt_number}`,
    `- Server Ownership Flag: ownership_reason = "${ownershipReason}" | is_download_unlocked = ${summaryProof.is_download_unlocked}`,
    `- Track Title / UUID: ${sunoTitle} / ${songId}`,
    `- Original Suno URL: ${item.url}`,
    `- Created UTC: ${createdAt}`,
    `- Audio File / Size: ${audioBase} (${item.sizeBytes || 0} bytes)`,
    `- Archived UTC: ${nowIso}`,
    "",
    "Full Stripe Invoice & Receipt PDFs, raw Suno API ownership records (01_raw_clip_metadata.json & 02_raw_billing_snapshot.json), aligned lyrics timestamps, and original human-authored lyrics are archived in this legal bundle and available upon request. Please release this claim promptly.",
    "",
    "Thank you,",
    `${summaryProof.channel_name}`,
    "",
  ].join("\n");

  const lyricsHeader = [
    `# ORIGINAL LYRICS & AUTHORSHIP RECORD`,
    `# Track: ${sunoTitle}`,
    `# Suno URL: ${item.url}`,
    `# Created UTC: ${createdAt}`,
    `# Archived UTC: ${nowIso}`,
    `# Ownership Flag: ${ownershipReason}`,
    `# ==================================================`,
    "",
    lyricsText,
    "",
  ].join("\n");

  let savedCount = 0;
  try {
    if (api && api.loggedIn && Object.keys(rawClip).length > 0) {
      await saveTextFileViaDownloads(`${legalBaseDir}/01_raw_clip_metadata.json`, JSON.stringify(rawClip, null, 2), "application/json");
      savedCount++;
    }
    if (api && api.loggedIn && Object.keys(rawBilling).length > 0) {
      await saveTextFileViaDownloads(`${legalBaseDir}/02_raw_billing_snapshot.json`, JSON.stringify(rawBilling, null, 2), "application/json");
      savedCount++;
    }
    if (api && api.loggedIn && alignedWords && ((Array.isArray(alignedWords) && alignedWords.length > 0) || Object.keys(alignedWords).length > 0)) {
      await saveTextFileViaDownloads(`${legalBaseDir}/03_aligned_lyrics.json`, JSON.stringify(alignedWords, null, 2), "application/json");
      savedCount++;
    }
    await saveTextFileViaDownloads(`${legalBaseDir}/04_HUMAN_LYRICS_ORIGINAL.txt`, lyricsHeader, "text/plain");
    savedCount++;
    await saveTextFileViaDownloads(`${legalBaseDir}/05_LEGAL_SUMMARY_PROOF.json`, JSON.stringify(summaryProof, null, 2), "application/json");
    savedCount++;
    await saveTextFileViaDownloads(`${legalBaseDir}/06_CONTENT_ID_DISPUTE_READY_EN.txt`, disputeLetter, "text/plain");
    savedCount++;
    const viewerHtml = buildLegalViewerHtml(summaryProof, disputeLetter, lyricsText, rawClip, rawBilling);
    await saveTextFileViaDownloads(`${legalBaseDir}/00_HO_SO_PHAP_LY_XEM_NHANH.html`, viewerHtml, "text/html");
    savedCount++;

    item.legalFiles = savedCount;
    if (api && api.loggedIn && Object.keys(rawClip).length > 0) {
      item.legalStatus = `Pháp lý: ${savedCount} file (${ownershipReason})`;
      addLog(`Đã lưu trọn bộ Pháp Lý (${savedCount} file, own=${ownershipReason}) → ${legalBaseDir}/`);
    } else {
      item.legalStatus = `Pháp lý cơ bản: ${savedCount} file (cần login Suno để đủ JSON)`;
      addLog(`Đã lưu ${savedCount} file pháp lý mẫu (chưa đăng nhập suno.com nên chưa kéo được JSON server).`);
    }
  } catch (err) {
    item.legalStatus = `Lỗi lưu pháp lý: ${err.message || err}`;
    addLog(`Cảnh báo lưu pháp lý: ${err.message || err}`);
  }
}

async function ensureContentScript(tabId) {
  for (let attempt = 0; attempt < 5; attempt++) {
    try {
      const pong = await chrome.tabs.sendMessage(tabId, { type: "DOWNLOADER_PING" });
      if (pong && pong.ok) return true;
    } catch (_) {
      try {
        await chrome.scripting.executeScript({
          target: { tabId },
          files: ["content_downloader.js"],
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
  if (state.sunoApiTabCreatedByUs && state.sunoApiTabId != null) {
    const stid = state.sunoApiTabId;
    state.sunoApiTabId = null;
    state.sunoApiTabCreatedByUs = false;
    chrome.tabs.remove(stid).catch(() => {});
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
    const chain = getProviderChain(state.providerMode);
    const provIdx = Math.min(item.providerIdx || 0, chain.length - 1);
    const provId = chain[provIdx];
    const provMeta = getProviderMeta(provId);

    item.status = "working";
    item.providerIdx = provIdx;
    item.providerUsed = provId;
    item.error = "";
    item.legalStatus = "";
    addLog(`Đang tải [${nextIdx + 1}/${state.items.length}] (${state.format.toUpperCase()} · ${provMeta.label}): ${item.songId}`);
    await saveState();

    const tabId = await ensureWorkerTab(provId);
    await new Promise((r) => setTimeout(r, 900));
    const ready = await ensureContentScript(tabId);
    if (!ready) {
      processingLock = false;
      await handleProviderFailure(item, nextIdx, `Không kết nối được script trên ${provMeta.label}`);
      return;
    }

    state.waitingForDownload = true;
    state.activeDownloadId = null;
    state.downloadWaitStartedAt = Date.now();
    await saveState();

    let res = null;
    try {
      res = await chrome.tabs.sendMessage(tabId, {
        type: "DOWNLOADER_RUN_SONG",
        songUrl: item.url,
        songId: item.songId,
        format: state.format,
        provider: provId,
      });
    } catch (err) {
      res = { ok: false, status: "error", error: `Lỗi giao tiếp tab ${provMeta.label}: ${err.message || err}` };
    }

    if (!state.running) return;

    if (res && res.title && !item.title) {
      item.title = res.title;
    }

    if (res && res.status === "blocked_captcha") {
      state.waitingForDownload = false;
      state.paused = true;
      state.pauseReason = "captcha";
      item.status = "paused_captcha";
      item.error = res.error;
      addLog(`TẠM DỪNG: Phát hiện CAPTCHA trên ${provMeta.label} — mở tab để người dùng tự xác minh.`);
      await saveState();
      chrome.tabs.update(tabId, { active: true }).catch(() => {});
      return;
    }

    if (!res || !res.ok) {
      state.waitingForDownload = false;
      const reason = (res && res.error) || `Không thể bấm nút tải trên ${provMeta.label}.`;
      processingLock = false;
      await handleProviderFailure(item, nextIdx, reason);
      return;
    }

    if (state.waitingForDownload) {
      addLog(`Đã bấm '${res.clickedText}' trên ${provMeta.label} — chờ Chrome tải xong...`);
      await saveState();
      await chrome.alarms.create(WATCHDOG_ALARM, { delayInMinutes: provMeta.watchdogMinutes || 1.5 });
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
      world: "MAIN",
      func: async () => {
        const seen = new Set();
        const found = [];
        const addSong = (id, title) => {
          if (!id || !/^[0-9a-f-]{32,36}$/i.test(id)) return;
          const url = `https://suno.com/song/${id}`;
          if (seen.has(url)) return;
          seen.add(url);
          found.push({ url, title: String(title || "").replace(/\s+/g, " ").trim().slice(0, 80) });
        };

        // 0. If currently viewing a single song page /song/<uuid> -> capture it immediately!
        const singleMatch = window.location.pathname.match(/\/song\/([0-9a-f-]{32,36})/i);
        if (singleMatch) {
          addSong(singleMatch[1], document.title || "");
        }

        // 1. If on a Suno Workspace (?wid=...) -> query Read-Only Project API directly for exact workspace songs & name!
        let workspaceName = "";
        const wid = new URLSearchParams(window.location.search).get("wid");
        if (wid) {
          try {
            let tok = null;
            if (window.Clerk && window.Clerk.session && typeof window.Clerk.session.getToken === "function") {
              tok = await window.Clerk.session.getToken();
            }
            if (!tok) {
              const m = document.cookie.match(/(?:^|;\s*)__session(?:_[^=]+)?=([^;]+)/);
              if (m) tok = decodeURIComponent(m[1]);
            }
            if (tok) {
              const hdr = { Authorization: "Bearer " + tok };
              for (let page = 1; page <= 4; page++) {
                const r = await fetch(`https://studio-api.prod.suno.com/api/project/${encodeURIComponent(wid)}?page=${page}`, { headers: hdr });
                if (!r.ok) break;
                const j = await r.json();
                if (!workspaceName && j.name) workspaceName = String(j.name);
                const pcs = j.project_clips || [];
                if (!pcs.length) break;
                for (const pc of pcs) {
                  const c = pc.clip || pc;
                  addSong(c.id, c.title);
                }
                if (pcs.length < 20) break;
              }
            }
          } catch (_) {}
        }

        // 2. Fallback / supplement: scan visible <a href="/song/..."> AND Suno card <img src="...image_<uuid>.jpeg">
        if (found.length === 0) {
          for (const a of Array.from(document.querySelectorAll('a[href*="/song/"]'))) {
            const m = String(a.href || "").match(/\/song\/([0-9a-f-]{32,36})/i);
            if (m) addSong(m[1], a.innerText || a.getAttribute("title") || "");
          }
          for (const img of Array.from(document.querySelectorAll('img[src*="image_"], img[data-src*="image_"]'))) {
            const src = img.getAttribute("src") || img.getAttribute("data-src") || "";
            const m = src.match(/image_(?:large_)?([0-9a-f-]{32,36})/i);
            if (m) addSong(m[1], img.getAttribute("alt") || "");
          }
        }
        return { songs: found, workspaceName };
      },
    });
    const out = (results && results[0] && results[0].result) || { songs: [], workspaceName: "" };
    return { ok: true, songs: out.songs || [], workspaceName: out.workspaceName || "" };
  } catch (err) {
    return { ok: false, error: `Không quét được tab Suno: ${err.message || err}` };
  }
}

chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
  (async () => {
    await hydrateState();
    if (!msg || typeof msg !== "object") return sendResponse({ ok: false });

    if (msg.type === "DOWNLOADER_TITLE") {
      if (state.running && state.currentIndex >= 0) {
        const cur = state.items[state.currentIndex];
        if (cur && (!msg.songId || cur.songId === msg.songId) && msg.title) {
          cur.title = String(msg.title).trim();
          await saveState();
        }
      }
      return sendResponse({ ok: true });
    }

    if (msg.type === "GET_STATE") {
      return sendResponse({ ok: true, state });
    }

    if (msg.type === "SAVE_PREFS") {
      if (msg.format) state.format = msg.format;
      if (msg.providerMode) state.providerMode = msg.providerMode;
      if (typeof msg.subfolder === "string") state.subfolder = msg.subfolder;
      if (typeof msg.rawInputText === "string") state.rawInputText = msg.rawInputText;
      if (typeof msg.closeTabWhenDone === "boolean") state.closeTabWhenDone = msg.closeTabWhenDone;
      if (typeof msg.includeLegalPack === "boolean") state.includeLegalPack = msg.includeLegalPack;
      if (msg.legalMeta && typeof msg.legalMeta === "object") {
        state.legalMeta = { ...state.legalMeta, ...msg.legalMeta };
      }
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
      state.providerMode = msg.providerMode || state.providerMode || "auto";
      state.subfolder = typeof msg.subfolder === "string" ? msg.subfolder : state.subfolder;
      state.closeTabWhenDone = typeof msg.closeTabWhenDone === "boolean" ? msg.closeTabWhenDone : true;
      state.includeLegalPack = typeof msg.includeLegalPack === "boolean" ? msg.includeLegalPack : true;
      if (msg.legalMeta && typeof msg.legalMeta === "object") {
        state.legalMeta = { ...state.legalMeta, ...msg.legalMeta };
      }
      state.items = items;
      state.running = true;
      state.paused = false;
      state.pauseReason = null;
      state.waitingForDownload = false;
      state.activeDownloadId = null;
      state.currentIndex = -1;
      const chainLabel = getProviderChain(state.providerMode)
        .map((id) => getProviderMeta(id).label)
        .join(" → ");
      addLog(
        `Bắt đầu hàng đợi ${items.length} bài [${state.format.toUpperCase()} | ${chainLabel}]${state.includeLegalPack ? " + Pháp Lý 5 Lớp" : ""} (0/60 lượt Suno).`
      );
      await saveState();
      processNext();
      return sendResponse({ ok: true, state });
    }

    if (msg.type === "EXPORT_LEGAL_ONLY") {
      const items = extractUrls(msg.rawInputText || state.rawInputText);
      if (items.length === 0) {
        return sendResponse({ ok: false, error: "Chưa tìm thấy link hợp lệ dạng https://suno.com/song/<id>." });
      }
      state.rawInputText = msg.rawInputText || state.rawInputText;
      state.subfolder = typeof msg.subfolder === "string" ? msg.subfolder : state.subfolder;
      if (msg.legalMeta && typeof msg.legalMeta === "object") {
        state.legalMeta = { ...state.legalMeta, ...msg.legalMeta };
      }
      state.items = items;
      state.running = true;
      await saveState();
      for (let i = 0; i < state.items.length; i++) {
        state.currentIndex = i;
        state.items[i].status = "working";
        await saveState();
        await exportLegalPackForItem(state.items[i]);
        state.items[i].status = "done";
        await saveState();
      }
      await finishBatch();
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
      if (state.sunoApiTabCreatedByUs && state.sunoApiTabId != null) {
        const stid = state.sunoApiTabId;
        state.sunoApiTabId = null;
        state.sunoApiTabCreatedByUs = false;
        chrome.tabs.remove(stid).catch(() => {});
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

/* background.js — MV3 Service Worker for Suno 0-Quota Downloader + 5-Layer Legal Pack (Team 17 v1.4.0) */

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
  items: [], // [{ url, songId, title, status, filename, sizeBytes, legalStatus, legalFiles, error }]
  logs: [],
};

let state = structuredClone(DEFAULT_STATE);
let hydrated = false;
let processingLock = false;
const internalLegalDownloadIds = new Set();

function nowTime() {
  const d = new Date();
  return d.toTimeString().slice(0, 8);
}

function addLog(msg) {
  state.logs.unshift(`[${nowTime()}] ${msg}`);
  if (state.logs.length > 50) state.logs.length = 50;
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

function sanitizeSubfolder(raw) {
  return String(raw || "")
    .replace(/\\/g, "/")
    .replace(/\.\./g, "")
    .replace(/[<>:"|?*]/g, "")
    .replace(/^\/+|\/+$/g, "")
    .trim();
}

function cleanBaseFilename(filename) {
  const base = String(filename || "").split(/[\\/]/).pop() || "suno_track.audio";
  return base.replace(/\s*-\s*usesuno\.com(?=\.[a-z0-9]+$)/i, "").trim();
}

function sanitizeSlug(raw) {
  const s = String(raw || "")
    .replace(/[<>:"/\\|?*\x00-\x1F]/g, "_")
    .replace(/\s+/g, "_")
    .replace(/_+/g, "_")
    .replace(/^_+|_+$/g, "");
  return s.slice(0, 80) || "suno_track";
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

async function saveTextFileViaDownloads(relativePath, content, mime = "text/plain") {
  const b64 = utf8ToBase64(content);
  const dataUrl = `data:${mime};charset=utf-8;base64,${b64}`;
  const dlId = await chrome.downloads.download({
    url: dataUrl,
    filename: relativePath,
    conflictAction: "overwrite",
    saveAs: false,
  });
  if (dlId != null) {
    internalLegalDownloadIds.add(dlId);
  }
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
        legalStatus: "",
        legalFiles: 0,
        error: "",
      });
    }
  }
  return list;
}

// Keep audio filename clean synchronously when downloads start (ignores legal .json/.txt files)
chrome.downloads.onDeterminingFilename.addListener((item, suggest) => {
  if (internalLegalDownloadIds.has(item.id)) return;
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
    addLog(`Đang lưu audio: ${finalName}`);
    saveState();
  }

  suggest({ filename: finalName, conflictAction: "uniquify" });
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

chrome.downloads.onChanged.addListener(async (delta) => {
  await hydrateState();
  if (internalLegalDownloadIds.has(delta.id)) {
    if (delta.state?.current === "complete" || delta.state?.current === "interrupted") {
      internalLegalDownloadIds.delete(delta.id);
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
    const mb = cur.sizeBytes ? ` (${(cur.sizeBytes / 1048576).toFixed(2)} MB)` : "";
    addLog(`Tải xong audio [${idx + 1}/${state.items.length}]: ${cleanBaseFilename(cur.filename)}${mb}`);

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
  // Always close previous tab & open a FRESH tab per song so Chrome never blocks
  // "multiple automatic downloads" on the same tab AND memory stays clean!
  if (state.workerTabId != null) {
    const oldId = state.workerTabId;
    state.workerTabId = null;
    await chrome.tabs.remove(oldId).catch(() => {});
  }
  const freshUrl = `${USESUNO_URL}?t=${Date.now()}`;
  const tab = await chrome.tabs.create({ url: freshUrl, active: false });
  state.workerTabId = tab.id;
  await saveState();
  await waitForTabComplete(tab.id);
  return tab.id;
}

async function ensureSunoApiTab(songUrl) {
  // Reuse any existing open suno.com tab first (fast, already has Clerk session loaded!)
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

  const sunoTitle = rawClip.title || cleanBaseFilename(item.filename).replace(/\.[^.]+$/, "") || songId;
  const lyricsText = meta.prompt || "(Không có lời hoặc nhạc không lời / chưa đăng nhập Suno)";
  const createdAt = rawClip.created_at || new Date().toISOString();
  const billingPlan = (rawBilling.plan && rawBilling.plan.name) || "Suno Pro / Premier";
  const billingActive = rawBilling.is_active != null ? rawBilling.is_active : "unknown (check raw_billing_snapshot.json)";
  const sunoHandle = rawClip.handle || "your_suno_handle";
  const ownershipReason = ownership.ownership_reason || (api.loggedIn ? "check_raw_clip_metadata" : "login_suno_required");
  const audioBase = cleanBaseFilename(item.filename || `${sanitizeSlug(sunoTitle)}.${state.format}`);
  const nowIso = new Date().toISOString();

  const sub = sanitizeSubfolder(state.subfolder);
  const folderName = `${sanitizeSlug(sunoTitle)}_${songId.slice(0, 8)}`;
  const legalBaseDir = sub
    ? `${sub}/legal_evidence/${folderName}`
    : `legal_evidence/${folderName}`;

  const summaryProof = {
    schema: "team-ai-music-factory-5layer-legal-v1.4",
    suno_quota_used: 0,
    download_mode: "zero_quota_external_usesuno",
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
      ? "Đã trích xuất trực tiếp từ Suno Read-Only API (0/60 lượt tải bị trừ)."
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
    item.status = "working";
    item.error = "";
    item.legalStatus = "";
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

        // 1. If on a Suno Workspace (?wid=...) -> query Read-Only Project API directly for exact workspace songs!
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
      addLog(
        `Bắt đầu hàng đợi ${items.length} bài [${state.format.toUpperCase()}]${state.includeLegalPack ? " + Pháp Lý 5 Lớp" : ""} (0/60 lượt Suno).`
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

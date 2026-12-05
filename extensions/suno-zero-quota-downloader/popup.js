/* popup.js — UI controller for Suno 0-Quota Downloader + External Fallback + 5-Layer Legal Pack (v2.0.0) */

const $ = (id) => document.getElementById(id);

const linksInput = $("linksInput");
const urlCountEl = $("urlCount");
const providerSelect = $("providerSelect");
const subfolderInput = $("subfolderInput");
const folderPreview = $("folderPreview");
const chkCloseTab = $("chkCloseTab");
const chkLegalPack = $("chkLegalPack");
const metaChannel = $("metaChannel");
const metaEmail = $("metaEmail");
const metaInvoice = $("metaInvoice");
const metaReceipt = $("metaReceipt");
const fmtBtns = Array.from(document.querySelectorAll(".fmt-btn"));
const btnScanSuno = $("btnScanSuno");
const btnLoadTxt = $("btnLoadTxt");
const fileInputTxt = $("fileInputTxt");
const btnClear = $("btnClear");
const btnStart = $("btnStart");
const btnStartLabel = $("btnStartLabel");
const btnLegalOnly = $("btnLegalOnly");
const btnResume = $("btnResume");
const btnStop = $("btnStop");
const btnOpenFolder = $("btnOpenFolder");
const captchaBanner = $("captchaBanner");
const toastMsg = $("toastMsg");
const progressSection = $("progressSection");
const progressSummary = $("progressSummary");
const progressPercent = $("progressPercent");
const progressFill = $("progressFill");
const queueList = $("queueList");

const PROVIDER_LABELS = {
  masteraudio: "MasterAudio.pro",
  sunodownload: "SunoDownload.io",
  sunodown: "Suno-Down.com",
};

let selectedFormat = "wav";
let toastTimer = null;

function showToast(text) {
  toastMsg.textContent = text;
  toastMsg.classList.remove("hidden");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toastMsg.classList.add("hidden"), 4500);
}

function countValidUrls(text) {
  const rx = /https?:\/\/suno\.com\/(?:song|s)\/[A-Za-z0-9_-]+/gi;
  const set = new Set((String(text || "").match(rx) || []).map((u) => u.replace(/\/+$/, "")));
  return set.size;
}

function updateUrlCount() {
  urlCountEl.textContent = String(countValidUrls(linksInput.value));
}

function getLegalMeta() {
  return {
    channelName: metaChannel.value.trim(),
    accountEmail: metaEmail.value.trim(),
    invoiceNumber: metaInvoice.value.trim(),
    receiptNumber: metaReceipt.value.trim(),
  };
}

function normalizeFolderPreview(raw) {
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
  return parts.join("\\");
}

function updateFolderPreview() {
  if (!folderPreview) return;
  const rel = normalizeFolderPreview(subfolderInput.value);
  folderPreview.textContent = rel
    ? `Downloads\\${rel}\\ (01_Nhac_Audio\\ + 02_Ho_So_Phap_Ly\\)`
    : "Downloads\\ (01_Nhac_Audio\\ + 02_Ho_So_Phap_Ly\\)";
}

function updateStartButtonLabel() {
  btnStartLabel.textContent = chkLegalPack.checked ? "Tải Nhạc + Pháp Lý" : "Bắt đầu tải (0 lượt)";
}

function setFormatUI(fmt) {
  selectedFormat = fmt || "wav";
  for (const b of fmtBtns) {
    b.classList.toggle("active", b.dataset.fmt === selectedFormat);
  }
}

function formatStatusLabel(st) {
  switch (st) {
    case "pending": return "Chờ";
    case "working": return "Đang tải...";
    case "done": return "Xong";
    case "paused_captcha": return "CAPTCHA";
    case "error": return "Dừng/Lỗi";
    default: return st;
  }
}

function renderState(st) {
  if (!st) return;
  if (document.activeElement !== linksInput && st.rawInputText && !linksInput.value) {
    linksInput.value = st.rawInputText;
  }
  if (document.activeElement !== subfolderInput && typeof st.subfolder === "string") {
    subfolderInput.value = st.subfolder;
  }
  if (providerSelect && document.activeElement !== providerSelect && st.providerMode) {
    providerSelect.value = st.providerMode;
  }
  chkCloseTab.checked = st.closeTabWhenDone !== false;
  chkLegalPack.checked = st.includeLegalPack !== false;
  const lm = st.legalMeta || {};
  if (document.activeElement !== metaChannel && lm.channelName) metaChannel.value = lm.channelName;
  if (document.activeElement !== metaEmail && lm.accountEmail) metaEmail.value = lm.accountEmail;
  if (document.activeElement !== metaInvoice && lm.invoiceNumber) metaInvoice.value = lm.invoiceNumber;
  if (document.activeElement !== metaReceipt && lm.receiptNumber) metaReceipt.value = lm.receiptNumber;

  setFormatUI(st.format || "wav");
  updateUrlCount();
  updateFolderPreview();

  const isCaptcha = st.running && st.paused && st.pauseReason === "captcha";
  captchaBanner.classList.toggle("hidden", !isCaptcha);

  if (st.running) {
    btnStart.classList.toggle("hidden", isCaptcha);
    btnStart.disabled = true;
    btnStartLabel.textContent = "Đang xử lý...";
    btnLegalOnly.disabled = true;
    btnResume.classList.toggle("hidden", !isCaptcha);
    btnStop.classList.remove("hidden");
  } else {
    btnStart.classList.remove("hidden");
    btnStart.disabled = false;
    btnLegalOnly.disabled = false;
    updateStartButtonLabel();
    btnResume.classList.add("hidden");
    btnStop.classList.add("hidden");
  }

  const items = st.items || [];
  if (items.length === 0) {
    progressSection.classList.add("hidden");
    return;
  }
  progressSection.classList.remove("hidden");
  const doneCount = items.filter((x) => x.status === "done").length;
  const pct = Math.round((doneCount / items.length) * 100);
  progressSummary.textContent = `Tiến độ: ${doneCount} / ${items.length} bài xong`;
  progressPercent.textContent = `${pct}%`;
  progressFill.style.width = `${pct}%`;

  queueList.innerHTML = "";
  for (let i = 0; i < items.length; i++) {
    const it = items[i];
    const li = document.createElement("li");
    li.className = "queue-item";

    const main = document.createElement("div");
    main.className = "queue-main";

    const title = document.createElement("div");
    title.className = "queue-title";
    const baseName = it.filename
      ? it.filename.split(/[\\/]/).pop()
      : (it.title || it.songId);
    title.textContent = `${i + 1}. ${baseName}`;

    const sub = document.createElement("div");
    sub.className = "queue-sub";
    const provTag = it.providerUsed ? ` · ${PROVIDER_LABELS[it.providerUsed] || it.providerUsed}` : "";
    if (it.error) {
      sub.textContent = it.error;
    } else if (it.sizeBytes > 0) {
      sub.textContent = `${(it.sizeBytes / 1048576).toFixed(2)} MB${provTag} · 0 lượt Suno`;
    } else {
      sub.textContent = `${it.url}${provTag}`;
    }

    main.appendChild(title);
    main.appendChild(sub);

    if (it.legalStatus) {
      const legalLine = document.createElement("div");
      legalLine.className = "queue-legal";
      legalLine.textContent = it.legalStatus;
      main.appendChild(legalLine);
    }

    const pill = document.createElement("span");
    pill.className = `status-pill st-${it.status}`;
    pill.textContent = formatStatusLabel(it.status);

    li.appendChild(main);
    li.appendChild(pill);
    queueList.appendChild(li);
  }
}

function savePrefs() {
  updateStartButtonLabel();
  updateFolderPreview();
  chrome.runtime.sendMessage(
    {
      type: "SAVE_PREFS",
      format: selectedFormat,
      providerMode: providerSelect ? providerSelect.value : "auto",
      subfolder: subfolderInput.value,
      rawInputText: linksInput.value,
      closeTabWhenDone: chkCloseTab.checked,
      includeLegalPack: chkLegalPack.checked,
      legalMeta: getLegalMeta(),
    },
    () => { void chrome.runtime.lastError; }
  );
}

for (const b of fmtBtns) {
  b.addEventListener("click", () => {
    setFormatUI(b.dataset.fmt);
    savePrefs();
  });
}

if (providerSelect) {
  providerSelect.addEventListener("change", savePrefs);
}

linksInput.addEventListener("input", () => {
  updateUrlCount();
  savePrefs();
});

for (const el of [subfolderInput, metaChannel, metaEmail, metaInvoice, metaReceipt]) {
  el.addEventListener("input", savePrefs);
}
chkCloseTab.addEventListener("change", savePrefs);
chkLegalPack.addEventListener("change", savePrefs);

btnClear.addEventListener("click", () => {
  linksInput.value = "";
  updateUrlCount();
  savePrefs();
});

btnLoadTxt.addEventListener("click", () => fileInputTxt.click());
fileInputTxt.addEventListener("change", (ev) => {
  const file = ev.target.files && ev.target.files[0];
  if (!file) return;
  const reader = new FileReader();
  reader.onload = () => {
    const content = String(reader.result || "");
    const rx = /https?:\/\/suno\.com\/(?:song|s)\/[A-Za-z0-9_-]+/gi;
    const urls = Array.from(new Set((content.match(rx) || []).map((u) => u.replace(/\/+$/, ""))));
    if (urls.length === 0) {
      showToast("Không tìm thấy link https://suno.com/song/... trong file vừa chọn.");
      return;
    }
    linksInput.value = urls.join("\n");
    updateUrlCount();
    savePrefs();
    showToast(`Đã nạp ${urls.length} link từ ${file.name}.`);
  };
  reader.readAsText(file, "utf-8");
  fileInputTxt.value = "";
});

btnScanSuno.addEventListener("click", () => {
  chrome.runtime.sendMessage({ type: "SCAN_SUNO_TAB" }, (res) => {
    if (!res || !res.ok) {
      showToast((res && res.error) || "Hãy mở trang suno.com trước khi quét.");
      return;
    }
    if (!res.songs || res.songs.length === 0) {
      showToast("Không thấy bài hát nào đang hiển thị trên tab suno.com.");
      return;
    }
    const existing = linksInput.value.trim();
    const newLines = res.songs.map((s) => s.url);
    const merged = Array.from(new Set([...(existing ? existing.split(/\s+/) : []), ...newLines]))
      .filter((u) => /^https?:\/\/suno\.com\/(?:song|s)\//i.test(u));
    linksInput.value = merged.join("\n");
    if (res.workspaceName && (!subfolderInput.value.trim() || subfolderInput.value.trim() === "Suno_0_Quota")) {
      const cleanWs = res.workspaceName.replace(/[<>:"/\\|?*]+/g, "_").trim();
      if (cleanWs) subfolderInput.value = `Suno_0_Quota/${cleanWs}`;
    }
    updateUrlCount();
    savePrefs();
    const wsNote = res.workspaceName ? ` (gom vào Suno_0_Quota/${res.workspaceName})` : "";
    showToast(`Đã quét được ${res.songs.length} bài hát từ tab Suno${wsNote}.`);
  });
});

btnStart.addEventListener("click", () => {
  const raw = linksInput.value.trim();
  if (countValidUrls(raw) === 0) {
    showToast("Vui lòng dán ít nhất 1 link https://suno.com/song/<id>.");
    return;
  }
  chrome.runtime.sendMessage(
    {
      type: "START_QUEUE",
      rawInputText: raw,
      format: selectedFormat,
      providerMode: providerSelect ? providerSelect.value : "auto",
      subfolder: subfolderInput.value,
      closeTabWhenDone: chkCloseTab.checked,
      includeLegalPack: chkLegalPack.checked,
      legalMeta: getLegalMeta(),
    },
    (res) => {
      if (!res || !res.ok) {
        showToast((res && res.error) || "Không thể bắt đầu hàng đợi.");
        return;
      }
      renderState(res.state);
    }
  );
});

btnLegalOnly.addEventListener("click", () => {
  const raw = linksInput.value.trim();
  if (countValidUrls(raw) === 0) {
    showToast("Vui lòng dán ít nhất 1 link https://suno.com/song/<id> để xuất Hồ Sơ Pháp Lý.");
    return;
  }
  chrome.runtime.sendMessage(
    {
      type: "EXPORT_LEGAL_ONLY",
      rawInputText: raw,
      subfolder: subfolderInput.value,
      legalMeta: getLegalMeta(),
    },
    (res) => {
      if (!res || !res.ok) {
        showToast((res && res.error) || "Không thể xuất Hồ Sơ Pháp Lý.");
        return;
      }
      renderState(res.state);
    }
  );
});

btnResume.addEventListener("click", () => {
  chrome.runtime.sendMessage({ type: "RESUME_QUEUE" }, (res) => {
    if (res && res.state) renderState(res.state);
  });
});

btnStop.addEventListener("click", () => {
  chrome.runtime.sendMessage({ type: "STOP_QUEUE" }, (res) => {
    if (res && res.state) renderState(res.state);
  });
});

btnOpenFolder.addEventListener("click", () => {
  chrome.runtime.sendMessage({ type: "OPEN_DOWNLOADS_FOLDER" });
});

chrome.runtime.onMessage.addListener((msg) => {
  if (msg && msg.type === "STATE_UPDATED" && msg.state) {
    renderState(msg.state);
  }
});

chrome.storage.local.get("suno0q_state", (data) => {
  if (data && data.suno0q_state) renderState(data.suno0q_state);
  else updateFolderPreview();
});

chrome.runtime.sendMessage({ type: "GET_STATE" }, (res) => {
  if (chrome.runtime.lastError) return;
  if (res && res.ok) renderState(res.state);
});

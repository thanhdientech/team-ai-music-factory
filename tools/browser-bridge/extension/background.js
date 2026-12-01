// Antigravity Omni-Browser Controller - Background Service Worker
// WebSocket Connection to local Antigravity Bridge Server (ws://127.0.0.1:8765)

const WS_URL = "ws://127.0.0.1:8765";
let socket = null;
let isConnected = false;
let attachedDebuggerTabs = new Set();
let consoleLogs = [];
let currentProfileName = "default";
let currentProfileEmail = "";

try {
  chrome.debugger.onDetach.addListener((source, reason) => {
    if (source && source.tabId) {
      console.log(`[Antigravity] Debugger detached from tab ${source.tabId}: ${reason}`);
      attachedDebuggerTabs.delete(source.tabId);
    }
  });
} catch (e) {}

try {
  chrome.tabs.onRemoved.addListener((closedTabId) => {
    attachedDebuggerTabs.delete(closedTabId);
    sendToBridge({ type: "TAB_CLOSED", tabId: closedTabId, profile: currentProfileName });
  });
} catch (e) {}

async function detectAndSyncProfileIdentity() {
  try {
    if (chrome.identity && chrome.identity.getProfileUserInfo) {
      const info = await new Promise((resolve) => {
        try {
          chrome.identity.getProfileUserInfo({ accountStatus: "ANY" }, (u) => resolve(u || {}));
        } catch (e) {
          resolve({});
        }
      });
      if (info && info.email) {
        currentProfileEmail = info.email.toLowerCase().trim();
        if (currentProfileEmail.includes("USERvietnam")) {
          currentProfileName = "USER";
          await chrome.storage.local.set({ profile_name: "USER" });
          return;
        } else if (currentProfileEmail.includes("scmsap2022")) {
          currentProfileName = "54";
          await chrome.storage.local.set({ profile_name: "54" });
          return;
        } else if (currentProfileEmail.includes("thanhdientraining")) {
          currentProfileName = "7";
          await chrome.storage.local.set({ profile_name: "7" });
          return;
        } else if (currentProfileEmail.includes("regsunoai2026")) {
          currentProfileName = "67";
          await chrome.storage.local.set({ profile_name: "67" });
          return;
        } else if (currentProfileEmail.includes("nerhor.densankhau")) {
          currentProfileName = "nerhordensankhau";
          await chrome.storage.local.set({ profile_name: "nerhordensankhau" });
          return;
        }
      }
    }
  } catch (e) {}

  try {
    const stored = await chrome.storage.local.get(["profile_name"]);
    if (stored && stored.profile_name) {
      currentProfileName = stored.profile_name;
    }
  } catch (e) {}

  // Also inspect open tabs if still "default"
  if (currentProfileName === "default" || !currentProfileName) {
    try {
      const allTabs = await chrome.tabs.query({});
      for (const t of allTabs) {
        const u = (t.url || "").toLowerCase();
        if (u.includes("aacb95cd-e131-42cd-acd4-5bfc4d3bec73") || u.includes("874baf0e-51d7-4b4a-a654-1dd8f6582763") || u.includes("15c8774e-317b-4f96-9c2d-bc71fa78fe22")) {
          currentProfileName = "54";
          await chrome.storage.local.set({ profile_name: "54" });
          break;
        } else if (u.includes("76f30d31-a8f7-4ef0-80f4-bfbc1bf12a6c")) {
          currentProfileName = "7";
          await chrome.storage.local.set({ profile_name: "7" });
          break;
        } else if (u.includes("suno.com")) {
          currentProfileName = "67";
          await chrome.storage.local.set({ profile_name: "67" });
          break;
        } else if (u.includes("USER.vn") || u.includes("sc-domain:USER.vn")) {
          currentProfileName = "USER";
          await chrome.storage.local.set({ profile_name: "USER" });
          break;
        }
      }
    } catch (e) {}
  }
}

detectAndSyncProfileIdentity();

console.log("[Antigravity] Background service worker started.");

let heartbeatInterval = null;

function startHeartbeat() {
  if (heartbeatInterval) clearInterval(heartbeatInterval);
  heartbeatInterval = setInterval(async () => {
    try {
      if (chrome.runtime && chrome.runtime.getPlatformInfo) {
        await chrome.runtime.getPlatformInfo();
      }
    } catch (e) {}

    if (socket && socket.readyState === WebSocket.OPEN) {
      sendToBridge({
        type: "HEARTBEAT",
        profile: currentProfileName,
        email: currentProfileEmail
      });
    } else {
      connectWebSocket();
    }
  }, 10000);
}

function stopHeartbeat() {
  if (heartbeatInterval) {
    clearInterval(heartbeatInterval);
    heartbeatInterval = null;
  }
}

function connectWebSocket() {
  if (socket && (socket.readyState === WebSocket.OPEN || socket.readyState === WebSocket.CONNECTING)) {
    return;
  }

  try {
    socket = new WebSocket(WS_URL);

    socket.onopen = async () => {
      console.log("[Antigravity] ✅ WebSocket Connected to Bridge Server at " + WS_URL);
      isConnected = true;
      await detectAndSyncProfileIdentity();
      notifyPopup({ type: "STATUS_CHANGE", connected: true, profile: currentProfileName });

      let tabCount = 0;
      let sampleUrls = [];
      try {
        const allT = await chrome.tabs.query({});
        tabCount = allT.length;
        sampleUrls = allT.slice(0, 8).map(t => t.url || "");
      } catch (e) {}

      sendToBridge({
        type: "HELLO",
        profile: currentProfileName,
        email: currentProfileEmail,
        tabCount: tabCount,
        sampleUrls: sampleUrls,
        client: "Antigravity Chrome Extension",
        version: "3.0.0"
      });

      startHeartbeat();
    };

    socket.onmessage = async (event) => {
      try {
        const message = JSON.parse(event.data);
        if (message.type === "HEARTBEAT_ACK") return;
        console.log("[Antigravity] 📩 Command received:", message);
        notifyPopup({ type: "COMMAND_RECEIVED", command: message.action || message.type });
        const response = await handleCommand(message);
        sendToBridge({ id: message.id, ...response });
      } catch (err) {
        console.error("[Antigravity] Error parsing message:", err);
      }
    };

    socket.onclose = () => {
      stopHeartbeat();
      if (isConnected) {
        console.warn("[Antigravity] ⚠️ WebSocket closed. Reconnecting in 3s...");
      }
      isConnected = false;
      notifyPopup({ type: "STATUS_CHANGE", connected: false });
      setTimeout(connectWebSocket, 3000);
    };

    socket.onerror = (err) => {
      console.error("[Antigravity] ❌ WebSocket error:", err);
      socket.close();
    };
  } catch (e) {
    console.error("[Antigravity] Connection exception:", e);
    setTimeout(connectWebSocket, 3000);
  }
}

function sendToBridge(data) {
  if (socket && socket.readyState === WebSocket.OPEN) {
    socket.send(JSON.stringify(data));
  }
}

function notifyPopup(data) {
  chrome.runtime.sendMessage(data).catch(() => {});
}

async function getActiveTab() {
  try {
    const allTabs = await chrome.tabs.query({});
    // 1. Prioritize Google Flow / Labs / Suno / FlowMusic / Muse.ai tabs
    const flowTab = allTabs.find(t => t.url && (t.url.includes("muse.ai") || t.url.includes("flow.google.com") || t.url.includes("labs.google") || t.url.includes("suno.com") || t.url.includes("flowmusic.app")));
    if (flowTab) return flowTab;

    // 2. Active web tab
    const activeTabs = await chrome.tabs.query({ active: true });
    const activeWeb = activeTabs.find(t => t.url && (t.url.startsWith("http://") || t.url.startsWith("https://")));
    if (activeWeb) return activeWeb;

    // 3. Facebook or other web tab
    const fbTab = allTabs.find(t => t.url && t.url.includes("facebook.com"));
    if (fbTab) return fbTab;

    const anyWeb = allTabs.find(t => t.url && (t.url.startsWith("http://") || t.url.startsWith("https://")));
    if (anyWeb) return anyWeb;

    if (activeTabs.length > 0) return activeTabs[0];
    return allTabs.length > 0 ? allTabs[0] : null;
  } catch (e) {
    return null;
  }
}

function sendTabMessageWithTimeout(tabId, message, ms = 8000) {
  return Promise.race([
    chrome.tabs.sendMessage(tabId, message),
    new Promise((_, reject) => setTimeout(() => reject(new Error(`Timeout waiting for content script in tab ${tabId} after ${ms}ms`)), ms))
  ]);
}

async function handleCommand(cmd) {
  const action = cmd.action || cmd.type;
  const tabId = cmd.tabId || (await getActiveTab())?.id;

  try {
    switch (action) {
      case "ping":
        return { status: "ok", message: "pong", profile: currentProfileName, email: currentProfileEmail, timestamp: Date.now() };

      case "set_profile_name": {
        const newProf = String(cmd.new_profile || cmd.profile_name || "default").trim();
        currentProfileName = newProf;
        await chrome.storage.local.set({ profile_name: newProf });
        sendToBridge({ type: "SET_PROFILE", profile: currentProfileName, email: currentProfileEmail });
        return { status: "ok", profile: currentProfileName };
      }

      case "reload_extension": {
        setTimeout(() => {
          try { chrome.runtime.reload(); } catch (e) {}
        }, 300);
        return { status: "ok", reloading: true };
      }

      case "get_tabs": {
        const tabs = await chrome.tabs.query({});
        return {
          status: "ok",
          profile: currentProfileName,
          email: currentProfileEmail,
          tabs: tabs.map(t => ({ id: t.id, title: t.title, url: t.url, active: t.active, windowId: t.windowId }))
        };
      }

      case "new_tab":
      case "open_tab": {
        const targetUrl = cmd.url || "about:blank";
        const wantActive = (cmd.active !== undefined)
          ? Boolean(cmd.active)
          : (cmd.mode !== "silent" && action !== "open_tab");
        const shouldWait = cmd.wait !== false && (targetUrl.startsWith("http://") || targetUrl.startsWith("https://"));
        try {
          const tab = await chrome.tabs.create({ url: targetUrl, active: wantActive });
          if (shouldWait && tab && tab.id) {
            await waitForTabComplete(tab.id, cmd.timeout || 30000);
          }
          let finalTab = tab;
          try { if (tab && tab.id) finalTab = await chrome.tabs.get(tab.id); } catch (e) {}
          return {
            status: "ok",
            tabId: finalTab ? finalTab.id : null,
            url: (finalTab && (finalTab.url || finalTab.pendingUrl)) || targetUrl,
            title: (finalTab && finalTab.title) || "",
            active: wantActive
          };
        } catch (e) {
          const win = await chrome.windows.create({ url: targetUrl || "about:blank", focused: wantActive });
          const t = win.tabs && win.tabs[0];
          if (shouldWait && t && t.id) {
            await waitForTabComplete(t.id, cmd.timeout || 30000);
          }
          return { status: "ok", tabId: t ? t.id : null, windowId: win.id, url: targetUrl, active: wantActive };
        }
      }

      case "navigate":
      case "goto": {
        const wantActive = (cmd.active !== undefined)
          ? Boolean(cmd.active)
          : (cmd.mode !== "silent" && cmd.focus !== false);
        let targetTabId = tabId;
        if (!targetTabId) {
          const allT = await chrome.tabs.query({});
          if (allT.length > 0) targetTabId = allT[0].id;
        }
        if (!targetTabId) {
          const win = await chrome.windows.create({ url: cmd.url || "about:blank", focused: wantActive });
          const createdTab = win.tabs && win.tabs[0];
          if (createdTab) {
            await waitForTabComplete(createdTab.id, cmd.timeout || 30000);
            return { status: "ok", tabId: createdTab.id, url: cmd.url, active: wantActive };
          }
          return { status: "ok", url: cmd.url, active: wantActive };
        }
        const updateOpts = { url: cmd.url };
        if (wantActive) updateOpts.active = true;
        await chrome.tabs.update(targetTabId, updateOpts);
        await waitForTabComplete(targetTabId, cmd.timeout || 30000);
        const finalTab = await chrome.tabs.get(targetTabId);
        return { status: "ok", tabId: targetTabId, url: finalTab.url, title: finalTab.title, active: wantActive };
      }

      case "switch_tab": {
        if (!cmd.tabId) return { status: "error", error: "Missing tabId" };
        await chrome.tabs.update(cmd.tabId, { active: true });
        return { status: "ok", activeTabId: cmd.tabId };
      }

      case "close_tab": {
        const idToClose = cmd.tabId || tabId;
        if (!idToClose) return { status: "error", error: "Missing tabId to close" };
        try {
          await chrome.debugger.detach({ tabId: idToClose });
        } catch (e) {}
        attachedDebuggerTabs.delete(idToClose);
        try {
          await chrome.tabs.remove(idToClose);
        } catch (e) {
          // Tab might already be closed
        }
        return { status: "ok", closedTabId: idToClose, detached: true };
      }

      case "reload": {
        await chrome.tabs.reload(tabId);
        await waitForTabComplete(tabId, 15000);
        return { status: "ok", tabId };
      }

      case "screenshot": {
        let targetTabObj = null;
        if (cmd.tabId) {
          try { targetTabObj = await chrome.tabs.get(cmd.tabId); } catch (e) {}
        }
        if (!targetTabObj) {
          targetTabObj = await getActiveTab();
        }
        const captureTabId = targetTabObj ? targetTabObj.id : tabId;
        const imgFormat = (cmd.format === "jpeg" || cmd.format === "jpg") ? "jpeg" : "png";
        const imgQuality = typeof cmd.quality === "number" ? cmd.quality : 80;
        const wantFocus = cmd.focus === true;

        // If window is minimized, restore GPU surface WITHOUT stealing user focus (focused: false)
        if (targetTabObj && targetTabObj.windowId) {
          try {
            const winInfo = await chrome.windows.get(targetTabObj.windowId);
            if (winInfo && winInfo.state === "minimized") {
              await chrome.windows.update(targetTabObj.windowId, { state: "normal", focused: false });
              await new Promise(r => setTimeout(r, 250));
            } else if (wantFocus) {
              await chrome.windows.update(targetTabObj.windowId, { focused: true });
              await new Promise(r => setTimeout(r, 150));
            }
          } catch (e) {}
        }

        // Priority 1: SILENT CDP Page.captureScreenshot (works even when covered by other apps, zero focus steal!)
        try {
          if (!attachedDebuggerTabs.has(captureTabId)) {
            await chrome.debugger.attach({ tabId: captureTabId }, "1.3");
            attachedDebuggerTabs.add(captureTabId);
          }
          const cdpParams = { format: imgFormat, fromSurface: true };
          if (imgFormat === "jpeg") cdpParams.quality = imgQuality;
          const cdpRes = await Promise.race([
            chrome.debugger.sendCommand({ tabId: captureTabId }, "Page.captureScreenshot", cdpParams),
            new Promise((_, rej) => setTimeout(() => rej(new Error("CDP screenshot timeout")), 5000))
          ]);
          if (cdpRes && cdpRes.data) {
            if (cmd.detach_after === true) {
              try { await chrome.debugger.detach({ tabId: captureTabId }); } catch (e) {}
              attachedDebuggerTabs.delete(captureTabId);
            }
            return {
              status: "ok",
              method: "cdp_silent",
              format: imgFormat,
              screenshot: `data:image/${imgFormat};base64,${cdpRes.data}`
            };
          }
        } catch (cdpErr) {
          // Detach broken debugger handle so next attempt can re-attach cleanly
          attachedDebuggerTabs.delete(captureTabId);
          try { await chrome.debugger.detach({ tabId: captureTabId }); } catch (e) {}
        }

        // Priority 2: Fallback captureVisibleTab WITHOUT stealing focus (unless wantFocus=true)
        if (targetTabObj && targetTabObj.windowId) {
          try {
            const capOpts = imgFormat === "jpeg" ? { format: "jpeg", quality: imgQuality } : { format: "png" };
            const dataUrl = await chrome.tabs.captureVisibleTab(targetTabObj.windowId, capOpts);
            if (dataUrl) return { status: "ok", method: "visible_tab", format: imgFormat, screenshot: dataUrl };
          } catch (e) {}
        }

        try {
          const dataUrl = await chrome.tabs.captureVisibleTab(null, { format: "png" });
          return { status: "ok", method: "visible_tab_fallback", format: "png", screenshot: dataUrl };
        } catch (err) {
          return { status: "error", error: err.message || String(err) };
        }
      }

      case "download": {
        if (!cmd.url) return { status: "error", error: "Missing download URL" };
        const downloadId = await chrome.downloads.download({
          url: cmd.url,
          filename: cmd.filename || undefined,
          saveAs: false
        });
        return { status: "ok", downloadId };
      }

      case "cdp_attach": {
        try {
          if (!attachedDebuggerTabs.has(tabId)) {
            await chrome.debugger.attach({ tabId }, "1.3");
            attachedDebuggerTabs.add(tabId);
          }
          return { status: "ok", attached: tabId };
        } catch (e) {
          attachedDebuggerTabs.delete(tabId);
          return { status: "error", error: e.message || String(e) };
        }
      }

      case "cdp_send": {
        try {
          if (!attachedDebuggerTabs.has(tabId)) {
            await chrome.debugger.attach({ tabId }, "1.3");
            attachedDebuggerTabs.add(tabId);
          }
          const result = await chrome.debugger.sendCommand({ tabId }, cmd.method, cmd.params || {});
          return { status: "ok", result };
        } catch (cdpErr) {
          console.warn("[Antigravity] CDP send failed, attempting re-attach:", cdpErr);
          attachedDebuggerTabs.delete(tabId);
          try { await chrome.debugger.detach({ tabId }); } catch (e) {}
          try {
            await chrome.debugger.attach({ tabId }, "1.3");
            attachedDebuggerTabs.add(tabId);
            const retryRes = await chrome.debugger.sendCommand({ tabId }, cmd.method, cmd.params || {});
            return { status: "ok", result: retryRes };
          } catch (retryErr) {
            return { status: "error", error: retryErr.message || String(retryErr) };
          }
        }
      }

      case "cdp_detach":
      case "detach_debugger": {
        if (cmd.all === true) {
          const detachedIds = [];
          for (const tid of Array.from(attachedDebuggerTabs)) {
            try { await chrome.debugger.detach({ tabId: tid }); } catch (e) {}
            attachedDebuggerTabs.delete(tid);
            detachedIds.push(tid);
          }
          return { status: "ok", detachedAll: detachedIds };
        }
        const detachId = cmd.tabId || tabId;
        if (detachId) {
          try {
            await chrome.debugger.detach({ tabId: detachId });
          } catch (e) {}
          attachedDebuggerTabs.delete(detachId);
        }
        return { status: "ok", detached: detachId };
      }

      // Content Script Proxy Actions (click, type, scroll, read DOM, upload, eval, query_audio_urls)
      case "suno_premier_api":
      case "suno_ui_song_action":
      case "eval":
      case "execute_js": {
        if (!tabId) return { status: "error", error: "No active tab found" };
        if (cmd.op === "suno_inspect_main") {
          const execRes = await chrome.scripting.executeScript({
            target: { tabId },
            world: "MAIN",
            args: [cmd.songId || ""],
            func: async (songId) => {
              if (!window.__sunoHooked) {
                window.__sunoHooked = true;
                window.__sunoBlobs = {};
                window.__sunoChunks = [];
                const origCreate = URL.createObjectURL.bind(URL);
                URL.revokeObjectURL = function() {};
                URL.createObjectURL = function(obj) {
                  const u = origCreate(obj);
                  window.__sunoBlobs[u] = {
                    isBlob: obj instanceof Blob,
                    isMediaSource: typeof MediaSource !== "undefined" && obj instanceof MediaSource,
                    ctor: obj && obj.constructor ? obj.constructor.name : typeof obj,
                    obj: obj
                  };
                  window.__sunoChunks = [];
                  return u;
                };
                if (typeof SourceBuffer !== "undefined" && SourceBuffer.prototype.appendBuffer) {
                  const origAppend = SourceBuffer.prototype.appendBuffer;
                  SourceBuffer.prototype.appendBuffer = function(data) {
                    try {
                      const u8 = data instanceof ArrayBuffer ? new Uint8Array(data.slice(0)) : new Uint8Array(data.buffer.slice(data.byteOffset, data.byteOffset + data.byteLength));
                      window.__sunoChunks.push(u8);
                    } catch (e) {}
                    return origAppend.apply(this, arguments);
                  };
                }
              }
              if (songId) {
                const imgEl = document.querySelector(`img[src*="${songId}"], img[data-src*="${songId}"]`);
                const playBtn = imgEl ? (imgEl.closest('.clip-image-container, [role="button"]') || imgEl) : null;
                if (playBtn) playBtn.click();
                await new Promise(r => setTimeout(r, 3500));
              }
              const a = document.getElementById("active-audio-play") || document.querySelector("audio");
              const src = a ? (a.src || "") : "";
              const bEntry = window.__sunoBlobs[src];
              const totalChunkBytes = (window.__sunoChunks || []).reduce((acc, c) => acc + c.byteLength, 0);
              const firstChunkHex = (window.__sunoChunks && window.__sunoChunks[0]) ? Array.from(window.__sunoChunks[0].slice(0, 32)).map(x => x.toString(16).padStart(2, '0')).join(' ') : "";
              return {
                audioSrc: src,
                duration: a ? a.duration : null,
                blobEntry: bEntry ? { isBlob: bEntry.isBlob, isMediaSource: bEntry.isMediaSource, ctor: bEntry.ctor, size: bEntry.obj?.size } : null,
                chunkCount: (window.__sunoChunks || []).length,
                totalChunkBytes,
                firstChunkHex
              };
            }
          });
          return { status: "ok", result: execRes && execRes[0] ? execRes[0].result : null };
        }
        if (cmd.op === "suno_premier_api" || cmd.action === "suno_premier_api") {
          const execRes = await chrome.scripting.executeScript({
            target: { tabId },
            world: "MAIN",
            args: [cmd.subop || "list_feed", cmd.songId || "", cmd.workspaceId || "", cmd.name || "", cmd.clipIds || []],
            func: async (subop, songId, workspaceId, name, clipIds) => {
              try {
                let tok = null;
                if (window.Clerk && window.Clerk.session && typeof window.Clerk.session.getToken === "function") {
                  tok = await window.Clerk.session.getToken();
                }
                if (!tok) {
                  const m = document.cookie.match(/(?:^|;\s*)__session(?:_[^=]+)?=([^;]+)/);
                  if (m) tok = decodeURIComponent(m[1]);
                }
                if (!tok) return { ok: false, error: "No Suno Clerk session token found (ensure logged into suno.com)" };
                const hdr = { "Authorization": "Bearer " + tok, "Content-Type": "application/json" };
                const BASE = "https://studio-api.prod.suno.com";
                if (subop === "get_clip") {
                  const r = await fetch(`${BASE}/api/clip/${songId}`, { headers: hdr });
                  const j = await r.json();
                  return { ok: r.ok, status: r.status, clip: { id: j.id, title: j.title, status: j.status, audio_url: j.audio_url, duration: j.metadata?.duration, model: j.major_model_version, created_at: j.created_at, tags: j.metadata?.tags, handle: j.handle, user_id: j.user_id, display_name: j.display_name, is_public: j.is_public } };
                }
                if (subop === "get_clip_full") {
                  const r = await fetch(`${BASE}/api/clip/${songId}`, { headers: hdr });
                  const j = await r.json();
                  return { ok: r.ok, status: r.status, raw: j };
                }
                if (subop === "get_billing_info") {
                  const r = await fetch(`${BASE}/api/billing/info/`, { headers: hdr });
                  const j = await r.json();
                  return { ok: r.ok, status: r.status, billing: j };
                }
                if (subop === "list_feed") {
                  const qs = workspaceId ? `?project_id=${encodeURIComponent(workspaceId)}&page=0` : "?page=0";
                  const r = await fetch(`${BASE}/api/feed/v2${qs}`, { headers: hdr });
                  const j = await r.json();
                  const clips = (j.clips || (Array.isArray(j) ? j : [])).slice(0, 12).map(c => ({
                    id: c.id, title: c.title, status: c.status, audio_url: c.audio_url,
                    duration: c.metadata?.duration, model: c.major_model_version, created_at: c.created_at
                  }));
                  return { ok: r.ok, status: r.status, clips };
                }
                if (subop === "list_workspaces") {
                  const r = await fetch(`${BASE}/api/project/me?page=1`, { headers: hdr });
                  const j = await r.json();
                  const projects = (j.projects || []).map(p => ({ id: p.id, name: p.name, clip_count: p.clip_count }));
                  return { ok: r.ok, status: r.status, projects };
                }
                if (subop === "create_workspace") {
                  const r = await fetch(`${BASE}/api/project/`, { method: "POST", headers: hdr, body: JSON.stringify({ name }) });
                  const j = await r.json();
                  return { ok: r.ok, status: r.status, project: j };
                }
                if (subop === "assign_workspace") {
                  const ids = (clipIds && clipIds.length) ? clipIds : (songId ? [songId] : []);
                  const r = await fetch(`${BASE}/api/project/${workspaceId}/assign_clips`, { method: "POST", headers: hdr, body: JSON.stringify({ clip_ids: ids }) });
                  const txt = await r.text();
                  return { ok: r.ok, status: r.status, body: txt.slice(0, 300) };
                }
                if (subop === "download_clip_b64") {
                  const r = await fetch(`${BASE}/api/clip/${songId}`, { headers: hdr });
                  const j = await r.json();
                  const aurl = j.audio_url;
                  if (!aurl) return { ok: false, error: "No audio_url on clip", status: j.status };
                  const ar = await fetch(aurl);
                  if (!ar.ok) return { ok: false, error: "Audio fetch HTTP " + ar.status, audio_url: aurl };
                  const blob = await ar.blob();
                  const dataUrl = await new Promise((resolve, reject) => {
                    const fr = new FileReader();
                    fr.onloadend = () => resolve(fr.result);
                    fr.onerror = reject;
                    fr.readAsDataURL(blob);
                  });
                  return { ok: true, id: j.id, title: j.title, duration: j.metadata?.duration, size: blob.size, mime: blob.type, audio_url: aurl, dataUrl };
                }
                if (subop === "get_download_url") {
                  const fmt = (name || "wav").toLowerCase();
                  const r = await fetch(`https://suno.com/a/api/download/clip/${songId}?format=${encodeURIComponent(fmt)}`, { headers: { "Authorization": "Bearer " + tok } });
                  const txt = await r.text();
                  let body = null;
                  try { body = JSON.parse(txt); } catch (e) { body = { raw: txt.slice(0, 400) }; }
                  return { ok: r.ok && !!(body && body.download_url), status: r.status, format: fmt, download_url: body && body.download_url ? body.download_url : null, body };
                }
                if (subop === "get_aligned_lyrics") {
                  const r = await fetch(`${BASE}/api/gen/${songId}/aligned_lyrics/v2/`, { headers: hdr });
                  const j = await r.json();
                  return { ok: r.ok, status: r.status, aligned_words: j.aligned_words || j };
                }
                return { ok: false, error: "Unknown subop: " + subop };
              } catch (e) {
                return { ok: false, error: e.message || String(e) };
              }
            }
          });
          return { status: "ok", result: execRes && execRes[0] ? execRes[0].result : null };
        }
        if (cmd.op === "suno_ui_song_action" || cmd.action === "suno_ui_song_action") {
          const execRes = await chrome.scripting.executeScript({
            target: { tabId },
            world: "MAIN",
            args: [cmd.songId || "", cmd.uiAction || "inspect_menu", cmd.targetText || ""],
            func: async (songId, action, targetText) => {
              const sleep = (ms) => new Promise(r => setTimeout(r, ms));
              const clickEl = (el) => {
                if (!el) return false;
                el.scrollIntoView({ block: "center", inline: "nearest" });
                const rect = el.getBoundingClientRect();
                const cx = rect.left + rect.width / 2;
                const cy = rect.top + rect.height / 2;
                for (const evType of ["pointerdown", "mousedown", "pointerup", "mouseup", "click"]) {
                  el.dispatchEvent(new MouseEvent(evType, { bubbles: true, cancelable: true, view: window, clientX: cx, clientY: cy }));
                }
                return true;
              };
              const hoverEl = (el) => {
                if (!el) return false;
                const rect = el.getBoundingClientRect();
                const cx = rect.left + rect.width / 2;
                const cy = rect.top + rect.height / 2;
                for (const evType of ["pointerover", "pointerenter", "mouseover", "mouseenter", "pointermove", "mousemove"]) {
                  el.dispatchEvent(new MouseEvent(evType, { bubbles: true, cancelable: true, view: window, clientX: cx, clientY: cy }));
                }
                return true;
              };
              const getMenus = () => Array.from(document.querySelectorAll('[role="menuitem"], [role="option"], [data-radix-collection-item]'))
                .filter(el => {
                  const r = el.getBoundingClientRect();
                  return r.width > 0 && r.height > 0;
                });

              // Find exact song row containing /song/<songId>
              const link = document.querySelector(`a[href*="/song/${songId}"]`);
              let row = null;
              let moreBtn = null;
              if (link) {
                let cur = link.parentElement;
                for (let depth = 0; depth < 10 && cur; depth++) {
                  const btns = Array.from(cur.querySelectorAll("button"));
                  const candidate = btns.find(b => {
                    const al = (b.getAttribute("aria-label") || "").toLowerCase();
                    const ti = (b.getAttribute("title") || "").toLowerCase();
                    return al.includes("more") || al.includes("tùy chọn") || ti.includes("more") || ti.includes("tùy chọn") || b.getAttribute("aria-haspopup") === "menu";
                  });
                  // Make sure this container only has 1 unique song link so we don't grab a whole list container
                  const uniqueSongs = new Set(Array.from(cur.querySelectorAll('a[href*="/song/"]')).map(a => a.getAttribute("href")));
                  if (uniqueSongs.size > 1) break;
                  if (candidate) {
                    row = cur;
                    moreBtn = candidate;
                    break;
                  }
                  cur = cur.parentElement;
                }
                // Fallback: rightmost button inside the single-song row
                if (!moreBtn) {
                  let cur2 = link.parentElement;
                  for (let depth = 0; depth < 8 && cur2; depth++) {
                    const uniqueSongs = new Set(Array.from(cur2.querySelectorAll('a[href*="/song/"]')).map(a => a.getAttribute("href")));
                    if (uniqueSongs.size > 1) break;
                    const btns = Array.from(cur2.querySelectorAll("button")).filter(b => {
                      const r = b.getBoundingClientRect();
                      return r.width > 10 && r.height > 10 && r.width < 60;
                    });
                    if (btns.length >= 2) {
                      row = cur2;
                      btns.sort((a, b) => b.getBoundingClientRect().right - a.getBoundingClientRect().right);
                      moreBtn = btns[0];
                    }
                    cur2 = cur2.parentElement;
                  }
                }
              }
              if (!moreBtn && window.location.pathname.includes(`/song/${songId}`)) {
                // On individual song page /song/<id>
                const btns = Array.from(document.querySelectorAll("button")).filter(b => {
                  const al = (b.getAttribute("aria-label") || "").toLowerCase();
                  const r = b.getBoundingClientRect();
                  return (al.includes("more") || al.includes("tùy chọn") || b.getAttribute("aria-haspopup") === "menu") && r.left > 200 && r.width > 10 && r.height > 10;
                });
                btns.sort((a, b) => a.getBoundingClientRect().top - b.getBoundingClientRect().top);
                moreBtn = btns[0] || null;
              }

              if (!moreBtn) {
                return { ok: false, error: "More button not found for songId " + songId, url: window.location.href, hasLink: !!link };
              }

              // Close any existing open menu first
              document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
              await sleep(150);
              if (row) hoverEl(row);
              await sleep(150);
              clickEl(moreBtn);
              await sleep(500);

              let items = getMenus();
              const menuTexts = items.map(el => (el.innerText || el.textContent || "").trim().replace(/\s+/g, " "));

              if (action === "inspect_menu") {
                return { ok: true, moreAria: moreBtn.getAttribute("aria-label"), menuCount: items.length, menuTexts };
              }

              if (action === "inspect_submenu") {
                const subParent = items.find(el => (el.innerText || "").toLowerCase().includes(targetText.toLowerCase()));
                if (!subParent) return { ok: false, error: `Submenu '${targetText}' not found`, menuTexts };
                hoverEl(subParent);
                subParent.focus();
                clickEl(subParent);
                subParent.dispatchEvent(new KeyboardEvent("keydown", { key: "ArrowRight", bubbles: true }));
                await sleep(900);
                const subItems = getMenus();
                const subTexts = subItems.map(el => (el.innerText || el.textContent || "").trim().replace(/\s+/g, " "));
                const dialogs = Array.from(document.querySelectorAll('[role="dialog"], [role="alertdialog"], [data-radix-popper-content-wrapper]')).map(d => ({
                  role: d.getAttribute("role") || "popper",
                  text: (d.innerText || "").trim().replace(/\s+/g, " ").slice(0, 500),
                  buttons: Array.from(d.querySelectorAll("button, a, [role='menuitem']")).map(b => (b.innerText || b.getAttribute("aria-label") || "").trim()).filter(Boolean)
                }));
                return { ok: true, parent: targetText, subTexts, dialogs };
              }

              if (action === "download_mp3" || action === "download_wav") {
                const dlItem = items.find(el => {
                  const t = (el.innerText || "").toLowerCase();
                  return t.includes("download") || t.includes("tải xuống");
                });
                if (!dlItem) return { ok: false, error: "Download menu item not found", menuTexts };
                hoverEl(dlItem);
                dlItem.focus();
                clickEl(dlItem);
                dlItem.click();
                dlItem.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true }));
                await sleep(1100);

                const want = action === "download_wav" ? "wav" : "mp3";
                // Case 1: Suno v6 opens a [role="dialog"] with buttons [M4A, MP3, WAV, ..., Tải xuống / Download]
                const dialog = document.querySelector('[role="dialog"], [role="alertdialog"]');
                if (dialog) {
                  const dlgBtns = Array.from(dialog.querySelectorAll("button"));
                  const fmtBtn = dlgBtns.find(b => {
                    const t = (b.innerText || "").trim().toLowerCase();
                    return t === want || t.includes(want);
                  });
                  if (fmtBtn) {
                    fmtBtn.focus();
                    clickEl(fmtBtn);
                    fmtBtn.click();
                    await sleep(500);
                  }
                  // Click the primary Download / Unlock & Download submit button inside dialog
                  const submitBtn = dlgBtns.find(b => {
                    const t = (b.innerText || "").trim().toLowerCase();
                    return t === "tải xuống" || t === "download" || t.includes("mở khóa") || t.includes("unlock") || t.includes("download anyway") || t.includes("tải về");
                  });
                  if (!submitBtn) {
                    return { ok: false, error: "Download submit button not found in dialog", dialogBtns: dlgBtns.map(b => (b.innerText || "").trim()) };
                  }
                  submitBtn.focus();
                  clickEl(submitBtn);
                  submitBtn.click();
                  await sleep(1200);
                  // Handle optional second confirm ("Download Anyway" / "Mở khóa & Tải xuống" / "Tiếp tục")
                  const dialog2 = document.querySelector('[role="dialog"], [role="alertdialog"]');
                  let confirmClicked = null;
                  if (dialog2) {
                    const cBtn = Array.from(dialog2.querySelectorAll("button")).find(b => {
                      const t = (b.innerText || "").trim().toLowerCase();
                      return t.includes("download anyway") || t.includes("unlock") || t.includes("mở khóa") || t.includes("xác nhận") || t.includes("confirm") || t.includes("tiếp tục");
                    });
                    if (cBtn) {
                      cBtn.focus();
                      clickEl(cBtn);
                      cBtn.click();
                      confirmClicked = (cBtn.innerText || "").trim();
                      await sleep(600);
                    }
                  }
                  return { ok: true, mode: "dialog", format: want, fmtClicked: fmtBtn ? fmtBtn.innerText.trim() : null, submitClicked: submitBtn.innerText.trim(), confirmClicked };
                }

                // Case 2: Fallback legacy submenu
                const subItems = getMenus();
                const subTexts = subItems.map(el => (el.innerText || el.textContent || "").trim().replace(/\s+/g, " "));
                const formatItem = subItems.find(el => (el.innerText || "").toLowerCase().includes(want));
                if (!formatItem) return { ok: false, error: `Format '${want}' not found in Download submenu or dialog`, subTexts };
                clickEl(formatItem);
                await sleep(1000);
                return { ok: true, mode: "submenu", clicked: (formatItem.innerText || "").trim(), subTexts };
              }

              if (action === "move_workspace") {
                let mvItem = items.find(el => {
                  const t = (el.innerText || "").toLowerCase();
                  return t.includes("move to workspace") || t.includes("chuyển sang không gian làm việc") || t.includes("không gian làm việc") || t.includes("workspace");
                });
                // In Vietnamese UI, "Chuyển sang không gian làm việc" lives under "Quản lý" (Manage)
                if (!mvItem) {
                  const mgmt = items.find(el => {
                    const t = (el.innerText || "").toLowerCase();
                    return t.includes("quản lý") || t.includes("manage");
                  });
                  if (mgmt) {
                    hoverEl(mgmt);
                    mgmt.focus();
                    clickEl(mgmt);
                    mgmt.dispatchEvent(new KeyboardEvent("keydown", { key: "ArrowRight", bubbles: true }));
                    await sleep(700);
                    const mgmtItems = getMenus();
                    mvItem = mgmtItems.find(el => {
                      const t = (el.innerText || "").toLowerCase();
                      return t.includes("move to workspace") || t.includes("chuyển sang không gian làm việc") || t.includes("không gian làm việc") || t.includes("workspace");
                    });
                  }
                }
                if (!mvItem) return { ok: false, error: "Move to Workspace menu item not found", menuTexts };
                hoverEl(mvItem);
                mvItem.focus();
                clickEl(mvItem);
                mvItem.click();
                mvItem.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true }));
                await sleep(1000);
                // Check inside dialog first (Suno v6 opens a dialog listing workspaces!)
                const dialog = document.querySelector('[role="dialog"], [role="alertdialog"]');
                if (dialog) {
                  const candidates = Array.from(dialog.querySelectorAll('button, [role="button"], [role="option"], [role="menuitem"], li, div'));
                  const wsEl = candidates.find(el => {
                    const t = (el.innerText || "").trim();
                    const r = el.getBoundingClientRect();
                    return t.toLowerCase().includes(targetText.toLowerCase()) && t.length < targetText.length + 35 && r.width > 40 && r.height > 15 && r.height < 120;
                  });
                  if (wsEl) {
                    clickEl(wsEl);
                    await sleep(600);
                    // Click Move/Confirm button if dialog requires explicit confirm
                    const confirmBtn = Array.from(dialog.querySelectorAll("button")).find(b => {
                      const t = (b.innerText || "").trim().toLowerCase();
                      return t === "move" || t === "di chuyển" || t === "chuyển" || t === "lưu" || t === "save" || t === "xác nhận";
                    });
                    if (confirmBtn) {
                      clickEl(confirmBtn);
                      await sleep(600);
                    }
                    return { ok: true, movedTo: targetText, via: "dialog", confirmed: !!confirmBtn };
                  }
                  return { ok: false, error: `Workspace '${targetText}' not found in dialog`, dialogText: (dialog.innerText || "").slice(0, 400) };
                }
                const subItems = getMenus();
                const subTexts = subItems.map(el => (el.innerText || el.textContent || "").trim().replace(/\s+/g, " "));
                const wsItem = subItems.find(el => (el.innerText || "").toLowerCase().includes(targetText.toLowerCase()));
                if (!wsItem) return { ok: false, error: `Workspace '${targetText}' not found`, subTexts };
                clickEl(wsItem);
                await sleep(600);
                return { ok: true, movedTo: (wsItem.innerText || "").trim(), via: "submenu", subTexts };
              }

              return { ok: false, error: "Unknown action: " + action, menuTexts };
            }
          });
          return { status: "ok", result: execRes && execRes[0] ? execRes[0].result : null };
        }
      }
      // Fallthrough to Content Script Proxy Actions
      case "click":
      case "type":
      case "scroll":
      case "read_dom":
      case "get_elements":
      case "upload_file":
      case "query_audio_urls":
      case "get_console_logs": {
        if (!tabId) return { status: "error", error: "No active tab found" };
        const msgTimeout = Math.max(12000, (Number(cmd.timeout) || 15) * 1000);
        if (cmd.reinject) {
          try {
            await chrome.scripting.executeScript({
              target: { tabId },
              files: ["content.js"]
            });
          } catch (reinjectErr) {
            console.warn("[Antigravity] Explicit reinject warning:", reinjectErr);
          }
        }
        try {
          const res = await sendTabMessageWithTimeout(tabId, cmd, msgTimeout);
          if (action === "type" && cmd.use_cdp && res && res.status === "ok") {
            try {
              if (!attachedDebuggerTabs.has(tabId)) {
                await chrome.debugger.attach({ tabId }, "1.3");
                attachedDebuggerTabs.add(tabId);
              }
              const txt = String(cmd.value !== undefined ? cmd.value : (cmd.text || ""));
              await chrome.debugger.sendCommand({ tabId }, "Input.dispatchKeyEvent", { type: "keyDown", key: "Backspace", code: "Backspace", windowsVirtualKeyCode: 8 });
              await chrome.debugger.sendCommand({ tabId }, "Input.dispatchKeyEvent", { type: "keyUp", key: "Backspace", code: "Backspace", windowsVirtualKeyCode: 8 });
              await chrome.debugger.sendCommand({ tabId }, "Input.insertText", { text: txt });
              await chrome.debugger.sendCommand({ tabId }, "Input.dispatchKeyEvent", { type: "keyDown", key: "Tab", code: "Tab", windowsVirtualKeyCode: 9 });
              await chrome.debugger.sendCommand({ tabId }, "Input.dispatchKeyEvent", { type: "keyUp", key: "Tab", code: "Tab", windowsVirtualKeyCode: 9 });
              res.value = txt;
            } catch (cdpErr) {
              res.cdpError = String(cdpErr);
            }
          }
          return { status: "ok", ...res };
        } catch (err) {
          console.warn("[Antigravity] Content script message error, injecting content script into tab " + tabId, err);
          try {
            await chrome.scripting.executeScript({
              target: { tabId },
              files: ["content.js"]
            });
            const retryRes = await sendTabMessageWithTimeout(tabId, cmd, msgTimeout);
            return { status: "ok", ...retryRes };
          } catch (retryErr) {
            return { status: "error", error: retryErr.message || String(retryErr) };
          }
        }
      }

      default:
        return { status: "error", error: `Unknown action: ${action}` };
    }
  } catch (error) {
    console.error(`[Antigravity] Error executing ${action}:`, error);
    return { status: "error", error: error.message || String(error) };
  }
}

function waitForTabComplete(tabId, timeout = 30000) {
  return new Promise((resolve) => {
    let resolved = false;
    const timer = setTimeout(() => {
      if (!resolved) {
        resolved = true;
        chrome.tabs.onUpdated.removeListener(listener);
        resolve();
      }
    }, timeout);

    const listener = (updatedTabId, changeInfo) => {
      if (updatedTabId === tabId && changeInfo.status === "complete") {
        if (!resolved) {
          resolved = true;
          clearTimeout(timer);
          chrome.tabs.onUpdated.removeListener(listener);
          resolve();
        }
      }
    };
    chrome.tabs.onUpdated.addListener(listener);
  });
}

// Listen for messages from popup or content script
chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message.type === "GET_STATUS") {
    sendResponse({ connected: isConnected, wsUrl: WS_URL, profile: currentProfileName, email: currentProfileEmail });
  } else if (message.type === "RECONNECT") {
    connectWebSocket();
    sendResponse({ status: "reconnecting" });
  } else if (message.type === "PING_KEEPALIVE") {
    if (!socket || socket.readyState !== WebSocket.OPEN) {
      connectWebSocket();
    }
    sendResponse({ status: "alive", connected: isConnected, profile: currentProfileName });
  } else if (message.type === "SET_PROFILE") {
    currentProfileName = message.profile;
    console.log("[Antigravity] Profile name set to:", currentProfileName);
    sendToBridge({ type: "SET_PROFILE", profile: currentProfileName, email: currentProfileEmail });
    sendResponse({ status: "ok", profile: currentProfileName });
  } else if (message.type === "CONSOLE_LOG") {
    consoleLogs.push(message.log);
    if (consoleLogs.length > 500) consoleLogs.shift();
    sendToBridge({ type: "CONSOLE_LOG", ...message.log });
  }
  return true;
});

// Alarms keepalive (wakes up service worker every 30 seconds if suspended)
try {
  chrome.alarms.create("bridge_keepalive", { periodInMinutes: 0.5 });
  chrome.alarms.onAlarm.addListener((alarm) => {
    if (alarm.name === "bridge_keepalive") {
      if (!socket || socket.readyState !== WebSocket.OPEN) {
        connectWebSocket();
      }
    }
  });
} catch (e) {}

// Start connection on launch
connectWebSocket();

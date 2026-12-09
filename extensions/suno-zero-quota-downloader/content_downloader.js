/* content_downloader.js — Multi-provider external DOM controller (v2.0.0)
 * Primary:   https://masteraudio.pro/tools/suno-downloader (WAV 24-bit, MP3 320, M4A)
 * Fallback1: https://sunodownload.io/
 * Fallback2: https://suno-down.com/
 * Strict policy: External downloaders ONLY — NEVER touches suno.com direct download (0/60 quota).
 */
(() => {
  if (window.__SUNO_0Q_DOWNLOADER_V2__) return;
  window.__SUNO_0Q_DOWNLOADER_V2__ = true;

  const CAPTCHA_KEYWORDS = [
    "verify you are human",
    "cf-turnstile",
    "challenges.cloudflare.com",
    "hcaptcha",
    "recaptcha",
    "are you a robot",
    "checking your browser",
  ];

  const UI_HEADING_BLACKLIST = [
    "suno song url",
    "suno downloader",
    "recent downloads",
    "bulk download",
    "how to",
    "faq",
    "frequently asked",
    "features",
    "master audio pro",
    "free unlimited",
    "suno ai",
    "download suno",
    "download file",
    "what do you need",
    "we use cookies",
  ];

  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

  function norm(str) {
    return String(str || "")
      .replace(/\s+/g, " ")
      .trim()
      .toLowerCase();
  }

  function isVisible(el) {
    if (!el || !el.isConnected) return false;
    const style = window.getComputedStyle(el);
    if (
      style.display === "none" ||
      style.visibility === "hidden" ||
      parseFloat(style.opacity || "1") === 0
    ) {
      return false;
    }
    const rect = el.getBoundingClientRect();
    return rect.width > 0 && rect.height > 0;
  }

  function isEnabled(el) {
    if (!el) return false;
    if (el.disabled) return false;
    if (el.getAttribute("aria-disabled") === "true") return false;
    return true;
  }

  function detectProviderFromHost() {
    const h = (window.location.hostname || "").toLowerCase();
    if (h.includes("masteraudio.pro")) return "masteraudio";
    if (h.includes("sunodownload.io")) return "sunodownload";
    if (h.includes("suno-down.com")) return "sunodown";
    return "unknown";
  }

  function detectCaptcha() {
    const bodyText = norm(document.body ? document.body.innerText : "");
    for (const kw of CAPTCHA_KEYWORDS) {
      if (bodyText.includes(kw)) return true;
    }
    const iframes = Array.from(document.querySelectorAll("iframe"));
    for (const f of iframes) {
      const src = norm(f.getAttribute("src") || "");
      const title = norm(f.getAttribute("title") || "");
      if (
        src.includes("turnstile") ||
        src.includes("captcha") ||
        title.includes("captcha") ||
        title.includes("cloudflare")
      ) {
        if (isVisible(f)) return true;
      }
    }
    return false;
  }

  function getClickables() {
    return Array.from(
      document.querySelectorAll('button, [role="button"], a[download], a[href], a[role="button"]')
    ).filter((el) => isVisible(el) && isEnabled(el));
  }

  function findClickable(pred) {
    for (const el of getClickables()) {
      const txt = norm(el.innerText || el.textContent || el.getAttribute("aria-label") || "");
      if (pred(txt, el)) return { el, text: txt };
    }
    return null;
  }

  function setInputValueNative(el, value) {
    const isTextarea = el.tagName === "TEXTAREA";
    const proto = isTextarea
      ? window.HTMLTextAreaElement.prototype
      : window.HTMLInputElement.prototype;
    const desc = Object.getOwnPropertyDescriptor(proto, "value");
    el.focus();
    if (desc && desc.set) {
      desc.set.call(el, value);
    } else {
      el.value = value;
    }
    el.dispatchEvent(new Event("input", { bubbles: true }));
    el.dispatchEvent(new Event("change", { bubbles: true }));
  }

  async function waitFor(fn, timeoutMs, intervalMs = 350) {
    const deadline = Date.now() + timeoutMs;
    while (Date.now() < deadline) {
      const res = fn();
      if (res) return res;
      await sleep(intervalMs);
    }
    return null;
  }

  function isLikelySearchInput(el) {
    const ph = norm(el.getAttribute("placeholder") || "");
    const aria = norm(el.getAttribute("aria-label") || "");
    const name = norm(el.getAttribute("name") || "");
    const type = norm(el.getAttribute("type") || "");
    if (type === "search") return true;
    return (
      ph.includes("search") ||
      aria.includes("search") ||
      name.includes("search")
    );
  }

  function findUrlInput(preferUrlType = false) {
    const all = Array.from(
      document.querySelectorAll('input[type="url"], input[type="text"], input:not([type]), textarea')
    ).filter((el) => isVisible(el) && !el.readOnly && !el.disabled && !isLikelySearchInput(el));

    if (!all.length) return null;

    if (preferUrlType) {
      const urlTyped = all.find((el) => norm(el.getAttribute("type")) === "url");
      if (urlTyped) return urlTyped;
    }

    const sunoHint = all.find((el) => {
      const ph = norm(el.getAttribute("placeholder") || "");
      const id = norm(el.id || "");
      return ph.includes("suno") || ph.includes("url") || ph.includes("link") || id.includes("suno") || id.includes("url");
    });
    return sunoHint || all[0];
  }

  function extractSongTitle() {
    const candidates = Array.from(document.querySelectorAll("h2, h3, h4, [class*='title']"))
      .filter(isVisible)
      .map((el) => String(el.innerText || "").replace(/\s+/g, " ").trim())
      .filter((t) => t.length >= 2 && t.length <= 140);

    for (const t of candidates) {
      const nt = norm(t);
      if (UI_HEADING_BLACKLIST.some((bad) => nt.includes(bad))) continue;
      if (nt === "unknown artist") continue;
      return t;
    }
    return "";
  }

  function notifyTitleDetected(songId, title, provider) {
    if (!title) return;
    try {
      chrome.runtime.sendMessage({
        type: "DOWNLOADER_TITLE",
        songId,
        title,
        provider,
      });
    } catch (_) {}
  }

  /* =========================================================================
   * PROVIDER 1: https://masteraudio.pro/tools/suno-downloader (Primary)
   * Verified live UI:
   *   Input:   input[type="text"] ("Suno Song URL")
   *   Fetch:   button "Fetch Song"
   *   Formats: button "M4A", button "WAV", button "MP3 320", button "Cover", button "Download ZIP"
   * ========================================================================= */
  async function runMasterAudioFlow(songUrl, songId, format) {
    const input = await waitFor(() => findUrlInput(false), 12000, 300);
    if (!input) {
      return {
        ok: false,
        status: "error",
        provider: "masteraudio",
        error: "Không tìm thấy ô nhập link Suno trên masteraudio.pro.",
      };
    }

    setInputValueNative(input, songUrl);
    await sleep(400);

    const fetchBtn = await waitFor(
      () => findClickable((t, el) => el.tagName === "BUTTON" && t.includes("fetch song")),
      6000,
      300
    );
    if (!fetchBtn) {
      return {
        ok: false,
        status: "error",
        provider: "masteraudio",
        error: "Không tìm thấy nút 'Fetch Song' trên masteraudio.pro.",
      };
    }

    fetchBtn.el.click();

    // Poll up to 28s for format buttons to render
    const matchMasterFormat = (fmt) => {
      if (fmt === "wav") {
        return findClickable(
          (t, el) =>
            el.tagName === "BUTTON" &&
            (t === "wav" || t.startsWith("wav ")) &&
            !t.includes("bulk") &&
            !t.includes("zip") &&
            !t.includes("pro")
        );
      }
      if (fmt === "original") {
        return findClickable(
          (t, el) =>
            el.tagName === "BUTTON" &&
            (t === "m4a" || t.includes("m4a")) &&
            !t.includes("bulk") &&
            !t.includes("zip")
        );
      }
      // mp3
      return findClickable(
        (t, el) =>
          el.tagName === "BUTTON" &&
          t.includes("mp3") &&
          !t.includes("bulk") &&
          !t.includes("zip")
      );
    };

    let fmtBtn = null;
    const deadline = Date.now() + 28000;
    while (Date.now() < deadline) {
      await sleep(600);
      if (detectCaptcha()) {
        return {
          ok: false,
          status: "blocked_captcha",
          provider: "masteraudio",
          error: "Phát hiện CAPTCHA trên masteraudio.pro — hãy tick xác minh trên tab rồi bấm Tiếp tục.",
        };
      }
      fmtBtn = matchMasterFormat(format);
      if (fmtBtn) break;

      // Detect visible error toast/alert on masteraudio.pro
      const errText = norm(document.body ? document.body.innerText : "");
      if (
        errText.includes("song not found") ||
        errText.includes("failed to fetch") ||
        errText.includes("invalid suno url")
      ) {
        return {
          ok: false,
          status: "error",
          provider: "masteraudio",
          error: "masteraudio.pro báo không tìm thấy bài hát hoặc link không hợp lệ.",
        };
      }
    }

    if (!fmtBtn) {
      return {
        ok: false,
        status: "error",
        provider: "masteraudio",
        error: `Không thấy nút tải '${format.toUpperCase()}' trên masteraudio.pro sau 28s.`,
      };
    }

    const title = extractSongTitle();
    notifyTitleDetected(songId, title, "masteraudio");
    await sleep(250);

    fmtBtn.el.click();

    return {
      ok: true,
      status: "download_triggered",
      provider: "masteraudio",
      format,
      title,
      clickedText: fmtBtn.text.slice(0, 80),
    };
  }

  function setSelectValueNative(sel, value) {
    const desc = Object.getOwnPropertyDescriptor(window.HTMLSelectElement.prototype, "value");
    sel.focus();
    if (desc && desc.set) {
      desc.set.call(sel, value);
    } else {
      sel.value = value;
    }
    sel.dispatchEvent(new Event("input", { bubbles: true }));
    sel.dispatchEvent(new Event("change", { bubbles: true }));
  }

  /* =========================================================================
   * PROVIDER 2: https://sunodownload.io/ (Dedicated Download File Modal v2026)
   * Verified live UI:
   *   1) Hero input[type="url"] + hero button "Download"
   *   2) Opens [role="dialog"] ("Download File") containing:
   *      - select#format (values: "mp3", "wav", "mp4")
   *      - input#filename (populated with exact clean song title!)
   *      - button "Download" (gradient purple confirm button inside dialog)
   * ========================================================================= */
  async function runSunoDownloadIoFlow(songUrl, songId, format) {
    const input = await waitFor(() => findUrlInput(true), 12000, 300);
    if (!input) {
      return {
        ok: false,
        status: "error",
        provider: "sunodownload",
        error: "Không tìm thấy ô nhập link (input[type='url']) trên sunodownload.io.",
      };
    }

    setInputValueNative(input, songUrl);
    await sleep(450);

    // Click hero "Download" button (strictly outside any [role="dialog"])
    const heroBtn = await waitFor(
      () =>
        findClickable((t, el) => {
          if (el.tagName !== "BUTTON" && el.getAttribute("role") !== "button") return false;
          if (el.closest('[role="dialog"]')) return false;
          if (t.includes("downloader") || t.includes("paste") || t.includes("more")) return false;
          return t === "download" || t === "下载" || t.startsWith("download ");
        }),
      8000,
      300
    );

    if (heroBtn) {
      heroBtn.el.click();
    } else {
      input.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", code: "Enter", bubbles: true }));
      input.dispatchEvent(new KeyboardEvent("keyup", { key: "Enter", code: "Enter", bubbles: true }));
    }

    // Wait up to 26s for [role="dialog"] ("Download File") with #format or modal Download button
    const findDownloadDialog = () => {
      const dialogs = Array.from(document.querySelectorAll('[role="dialog"]')).filter(isVisible);
      for (const dlg of dialogs) {
        const txt = norm(dlg.innerText || "");
        if (txt.includes("download file") || dlg.querySelector("select#format") || dlg.querySelector("input#filename")) {
          return dlg;
        }
      }
      return null;
    };

    const findDialogDownloadBtn = (dlg) => {
      const btns = Array.from(dlg.querySelectorAll('button, [role="button"]')).filter((el) => isVisible(el) && isEnabled(el));
      for (const b of btns) {
        const t = norm(b.innerText || b.textContent || "");
        if (t.includes("cancel") || t.includes("close") || t.includes("create music") || t.includes("downloader")) {
          continue;
        }
        if (t === "download" || t === "下载" || t.endsWith("download")) {
          return { el: b, text: t };
        }
      }
      return null;
    };

    let dialog = null;
    let modalDlBtn = null;
    const deadline = Date.now() + 26000;
    while (Date.now() < deadline) {
      await sleep(500);
      if (detectCaptcha()) {
        return {
          ok: false,
          status: "blocked_captcha",
          provider: "sunodownload",
          error: "Phát hiện CAPTCHA trên sunodownload.io — hãy tự xác minh trên tab rồi bấm Tiếp tục.",
        };
      }
      dialog = findDownloadDialog();
      if (dialog) {
        modalDlBtn = findDialogDownloadBtn(dialog);
        if (modalDlBtn) break;
      }
      // Detect early hero error alert
      const errAlert = document.querySelector('[class*="border-red"]');
      if (errAlert && isVisible(errAlert)) {
        const msg = String(errAlert.innerText || "").trim();
        if (msg) {
          return {
            ok: false,
            status: "error",
            provider: "sunodownload",
            error: `sunodownload.io báo lỗi: ${msg.slice(0, 140)}`,
          };
        }
      }
    }

    if (!dialog || !modalDlBtn) {
      return {
        ok: false,
        status: "error",
        provider: "sunodownload",
        error: "Không thấy hộp thoại 'Download File' hoặc nút Download trong modal trên sunodownload.io sau 26s.",
      };
    }

    // Step 4: Choose exact format in native <select id="format"> ("wav" or "mp3")
    const desiredVal = format === "wav" ? "wav" : "mp3";
    const fmtSelect = dialog.querySelector("select#format") || dialog.querySelector("select");
    if (fmtSelect) {
      const hasDesired = Array.from(fmtSelect.options || []).some((o) => norm(o.value) === desiredVal);
      if (hasDesired && norm(fmtSelect.value) !== desiredVal) {
        setSelectValueNative(fmtSelect, desiredVal);
        await sleep(450);
      }
    }

    // Step 5: Read exact clean song title from <input id="filename"> inside the modal
    let cleanTitle = "";
    const fnInput = dialog.querySelector("input#filename") || dialog.querySelector('input[type="text"]');
    if (fnInput && fnInput.value) {
      const rawName = String(fnInput.value).trim().replace(/\.(mp3|wav|m4a|mp4)$/i, "").trim();
      if (rawName && !/^suno-(?:song|hook)-[0-9a-f]{8}$/i.test(rawName)) {
        cleanTitle = rawName;
      }
    }
    if (!cleanTitle) {
      cleanTitle = extractSongTitle();
    }
    notifyTitleDetected(songId, cleanTitle, "sunodownload");
    await sleep(250);

    // Re-locate modal Download button in case React re-rendered after format switch
    modalDlBtn = findDialogDownloadBtn(dialog) || modalDlBtn;
    modalDlBtn.el.click();

    // Wait briefly to catch immediate error/rate-limit inside dialog (e.g. network error)
    await sleep(1400);
    const dlgErr = dialog.isConnected ? dialog.querySelector('[class*="border-red"]') : null;
    if (dlgErr && isVisible(dlgErr)) {
      const msg = String(dlgErr.innerText || "").trim();
      if (msg) {
        return {
          ok: false,
          status: "error",
          provider: "sunodownload",
          error: `sunodownload.io lỗi khi tải: ${msg.slice(0, 140)}`,
        };
      }
    }

    return {
      ok: true,
      status: "download_triggered",
      provider: "sunodownload",
      format: desiredVal,
      title: cleanTitle,
      clickedText: `Download (${desiredVal.toUpperCase()} modal)`,
    };
  }

  /* =========================================================================
   * PROVIDER 3: https://suno-down.com/ (Fallback)
   * ========================================================================= */
  async function runGenericExternalFlow(provider, songUrl, songId, format) {
    const preferUrl = provider === "sunodownload";
    const input = await waitFor(() => findUrlInput(preferUrl), 12000, 300);
    if (!input) {
      return {
        ok: false,
        status: "error",
        provider,
        error: `Không tìm thấy ô nhập link trên ${provider}.`,
      };
    }

    setInputValueNative(input, songUrl);
    await sleep(450);

    const submitBtn = await waitFor(
      () =>
        findClickable((t, el) => {
          if (el.tagName !== "BUTTON" && el.getAttribute("role") !== "button") return false;
          if (t.includes("downloader") || t.includes("ranking") || t.includes("paste") || t.includes("pro")) {
            return false;
          }
          return (
            t === "download" ||
            t === "fetch" ||
            t === "get song" ||
            t.includes("fetch song") ||
            t.includes("download song") ||
            t.includes("start") ||
            t.includes("parse") ||
            t.includes("extract")
          );
        }),
      8000,
      300
    );

    if (!submitBtn) {
      // Try pressing Enter in input as fallback submit
      input.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", code: "Enter", bubbles: true }));
      input.dispatchEvent(new KeyboardEvent("keyup", { key: "Enter", code: "Enter", bubbles: true }));
    } else {
      submitBtn.el.click();
    }

    const matchFormatBtn = (fmt) => {
      const clickables = getClickables();
      const scoreEl = (el) => {
        const t = norm(el.innerText || el.textContent || el.getAttribute("aria-label") || "");
        const href = norm(el.getAttribute("href") || "");
        if (t.includes("downloader") || t.includes("pro") || t.includes("upgrade") || t.includes("pricing")) {
          return -1;
        }
        if (fmt === "wav") {
          if (href.includes(".wav") || t === "wav" || t.includes("download wav") || t.includes("wav")) return 10;
        } else if (fmt === "original") {
          if (href.includes(".m4a") || t.includes("m4a") || t.includes("original")) return 10;
        } else {
          if (href.includes(".mp3") || t === "mp3" || t.includes("download mp3") || t.includes("mp3")) return 10;
        }
        // Generic download link with download attribute or audio href
        if (el.hasAttribute("download") && /\.(wav|mp3|m4a)/i.test(href || t)) return 6;
        if (t.includes("download audio") || t.includes("save audio")) return 5;
        return 0;
      };

      let best = null;
      let bestScore = 0;
      for (const el of clickables) {
        const sc = scoreEl(el);
        if (sc > bestScore) {
          bestScore = sc;
          best = {
            el,
            text: norm(el.innerText || el.textContent || el.getAttribute("aria-label") || "download"),
          };
        }
      }
      return best;
    };

    let dlBtn = null;
    const deadline = Date.now() + 26000;
    while (Date.now() < deadline) {
      await sleep(700);
      if (detectCaptcha()) {
        return {
          ok: false,
          status: "blocked_captcha",
          provider,
          error: `Phát hiện CAPTCHA trên ${provider} — hãy tự xác minh trên tab rồi bấm Tiếp tục.`,
        };
      }
      dlBtn = matchFormatBtn(format);
      if (dlBtn) break;
    }

    if (!dlBtn) {
      return {
        ok: false,
        status: "error",
        provider,
        error: `Không thấy nút tải '${format.toUpperCase()}' trên ${provider} sau 26s.`,
      };
    }

    const title = extractSongTitle();
    notifyTitleDetected(songId, title, provider);
    await sleep(200);

    dlBtn.el.click();

    return {
      ok: true,
      status: "download_triggered",
      provider,
      format,
      title,
      clickedText: dlBtn.text.slice(0, 80),
    };
  }

  async function runDownloadFlow(songUrl, songId, format, requestedProvider) {
    if (detectCaptcha()) {
      return {
        ok: false,
        status: "blocked_captcha",
        provider: requestedProvider || detectProviderFromHost(),
        error: "Phát hiện CAPTCHA xác minh người thật — hãy tự tick trên tab vừa mở rồi bấm Tiếp tục.",
      };
    }

    const provider = detectProviderFromHost();
    if (provider === "masteraudio") {
      return runMasterAudioFlow(songUrl, songId, format);
    }
    if (provider === "sunodownload") {
      return runSunoDownloadIoFlow(songUrl, songId, format);
    }
    if (provider === "sunodown") {
      return runGenericExternalFlow(provider, songUrl, songId, format);
    }
    return {
      ok: false,
      status: "error",
      provider,
      error: `Trang hiện tại (${window.location.hostname}) không phải nguồn tải ngoài được hỗ trợ.`,
    };
  }

  chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
    if (!msg || typeof msg !== "object") return false;
    if (msg.type === "DOWNLOADER_PING" || msg.type === "USESUNO_PING") {
      sendResponse({
        ok: true,
        provider: detectProviderFromHost(),
        captcha: detectCaptcha(),
      });
      return false;
    }
    if (msg.type === "DOWNLOADER_RUN_SONG" || msg.type === "USESUNO_RUN_SONG") {
      runDownloadFlow(msg.songUrl, msg.songId || "", msg.format || "wav", msg.provider)
        .then((res) => sendResponse(res))
        .catch((err) =>
          sendResponse({
            ok: false,
            status: "error",
            provider: detectProviderFromHost(),
            error: String(err),
          })
        );
      return true;
    }
    return false;
  });
})();

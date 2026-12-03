/* content_usesuno.js — Verified 7-step DOM controller for usesuno.com/tools/downloader/ */
(() => {
  if (window.__SUNO_0Q_CONTENT_LOADED__) return;
  window.__SUNO_0Q_CONTENT_LOADED__ = true;

  // Unique description snippets in usesuno.com format modal (avoids 'Faster than MP3' trap on WAV button!)
  const FORMAT_BUTTON_MATCH = {
    wav: "uncompressed for editing",
    mp3: "most compatible",
    original: "original audio",
  };

  const CAPTCHA_KEYWORDS = [
    "verify you are human",
    "cf-turnstile",
    "challenges.cloudflare.com",
    "hcaptcha",
    "recaptcha",
    "are you a robot",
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
    if (style.display === "none" || style.visibility === "hidden" || style.opacity === "0") {
      return false;
    }
    const rect = el.getBoundingClientRect();
    return rect.width > 0 && rect.height > 0;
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

  function getClickableButtons() {
    return Array.from(
      document.querySelectorAll('button, [role="button"], a[download], a[role="button"]')
    ).filter(isVisible);
  }

  function findButtonByPred(pred) {
    const btns = getClickableButtons();
    for (const b of btns) {
      const txt = norm(b.innerText || b.textContent || b.getAttribute("aria-label") || "");
      if (pred(txt, b)) return { el: b, text: txt };
    }
    return null;
  }

  function setReactTextareaValue(textarea, value) {
    const proto = window.HTMLTextAreaElement.prototype;
    const desc = Object.getOwnPropertyDescriptor(proto, "value");
    textarea.focus();
    if (desc && desc.set) {
      desc.set.call(textarea, value);
    } else {
      textarea.value = value;
    }
    textarea.dispatchEvent(new Event("input", { bubbles: true }));
    textarea.dispatchEvent(new Event("change", { bubbles: true }));
  }

  async function waitFor(fn, timeoutMs, intervalMs = 400) {
    const deadline = Date.now() + timeoutMs;
    while (Date.now() < deadline) {
      const res = fn();
      if (res) return res;
      await sleep(intervalMs);
    }
    return null;
  }

  async function runDownloadFlow(songUrl, format) {
    const fmt = FORMAT_BUTTON_MATCH[format] ? format : "wav";

    if (detectCaptcha()) {
      return {
        ok: false,
        status: "blocked_captcha",
        error: "Phát hiện CAPTCHA xác minh người thật trên usesuno.com — vui lòng tự tick xác minh trên tab rồi bấm Tiếp tục.",
      };
    }

    // Step 2: Find the single textarea and type the Suno URL (React-safe, CSP-safe)
    const textarea = await waitFor(
      () => {
        const list = Array.from(document.querySelectorAll("textarea")).filter(isVisible);
        return list[0] || null;
      },
      12000,
      300
    );
    if (!textarea) {
      return { ok: false, status: "error", error: "Không tìm thấy ô nhập link (textarea) trên usesuno.com." };
    }

    setReactTextareaValue(textarea, songUrl);
    await sleep(450);

    // Step 3: Click 'Download options'
    const dlOptBtn = await waitFor(
      () => findButtonByPred((t) => t.includes("download options")),
      6000,
      300
    );
    if (!dlOptBtn) {
      return { ok: false, status: "error", error: "Không tìm thấy nút 'Download options'." };
    }
    dlOptBtn.el.click();

    // Step 4: Poll up to 25s for 'Audio' + 'CHOOSE FORMAT' button (watch for CAPTCHA!)
    let audioBtn = null;
    const pollDeadline = Date.now() + 25000;
    while (Date.now() < pollDeadline) {
      await sleep(750);
      if (detectCaptcha()) {
        return {
          ok: false,
          status: "blocked_captcha",
          error: "Phát hiện CAPTCHA xác minh người thật — vui lòng tự tick xác minh trên tab rồi bấm Tiếp tục.",
        };
      }
      audioBtn = findButtonByPred((t) => t.includes("audio") && t.includes("choose format"));
      if (audioBtn) break;
    }

    if (!audioBtn) {
      return {
        ok: false,
        status: "error",
        error: "Không thấy nút Audio / CHOOSE FORMAT sau 25s (bài có thể ở chế độ riêng tư hoặc mạng chậm).",
      };
    }

    // Step 5: Click 'CHOOSE FORMAT' / 'Audio' to open format modal
    audioBtn.el.click();
    await sleep(600);

    // Step 6: Click exact unique format button (avoids 'Faster than MP3' ambiguity!)
    const targetPhrase = FORMAT_BUTTON_MATCH[fmt];
    const fmtBtn = await waitFor(
      () => findButtonByPred((t) => t.includes(targetPhrase)),
      8000,
      350
    );
    if (!fmtBtn) {
      if (detectCaptcha()) {
        return {
          ok: false,
          status: "blocked_captcha",
          error: "Phát hiện CAPTCHA khi mở hộp thoại chọn định dạng — vui lòng tự xác minh trên tab.",
        };
      }
      return {
        ok: false,
        status: "error",
        error: `Không thấy nút định dạng '${fmt.toUpperCase()}' (${targetPhrase}) trong hộp thoại.`,
      };
    }

    fmtBtn.el.click();

    // Step 6b: On first run on a new browser/device, usesuno.com shows a "Before You Download" notice modal.
    // Tick "Skip this notice next time" (if present) and click "Continue download".
    let dismissedNotice = false;
    const noticeBtn = await waitFor(
      () => findButtonByPred((t) => t.includes("continue download")),
      3500,
      300
    );
    if (noticeBtn) {
      const skipInput = Array.from(document.querySelectorAll('input[type="checkbox"]')).find((cb) => {
        const label = cb.closest("label") || cb.parentElement;
        return label && norm(label.innerText).includes("skip this notice");
      });
      if (skipInput && !skipInput.checked) {
        skipInput.click();
        await sleep(200);
      }
      noticeBtn.el.click();
      dismissedNotice = true;
    }

    return {
      ok: true,
      status: "download_triggered",
      format: fmt,
      clickedText: fmtBtn.text.slice(0, 100),
      dismissedNotice,
    };
  }

  chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
    if (!msg || typeof msg !== "object") return false;
    if (msg.type === "USESUNO_PING") {
      sendResponse({ ok: true, captcha: detectCaptcha() });
      return false;
    }
    if (msg.type === "USESUNO_RUN_SONG") {
      runDownloadFlow(msg.songUrl, msg.format)
        .then((res) => sendResponse(res))
        .catch((err) => sendResponse({ ok: false, status: "error", error: String(err) }));
      return true;
    }
    return false;
  });
})();

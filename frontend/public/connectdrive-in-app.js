(function (window, document) {
  "use strict";

  const styleId = "connectdrive-in-app-styles";
  const seenPrefix = "connectdrive-in-app-seen:";

  function ensureStyles() {
    if (document.getElementById(styleId)) return;
    const style = document.createElement("style");
    style.id = styleId;
    style.textContent = `
      .cd-inapp-root{position:fixed;inset:0;z-index:2147483000;pointer-events:none;font-family:system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;color:#0f172a}
      .cd-inapp-overlay{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;padding:16px;background:rgba(2,6,23,.58);pointer-events:auto}
      .cd-inapp-dock{position:absolute;right:16px;bottom:16px;width:min(440px,calc(100vw - 32px));pointer-events:auto}
      .cd-inapp-card{position:relative;box-sizing:border-box;width:100%;padding:24px;border:1px solid #e2e8f0;border-radius:18px;background:#fff;box-shadow:0 24px 70px rgba(15,23,42,.25)}
      .cd-inapp-close{position:absolute;top:10px;right:12px;width:34px;height:34px;border:0;border-radius:999px;background:transparent;color:#475569;font-size:23px;line-height:1;cursor:pointer}
      .cd-inapp-close:hover{background:#f1f5f9}.cd-inapp-title{margin:0 32px 8px 0;font-size:20px;line-height:1.3}
      .cd-inapp-body{margin:0;color:#475569;font-size:15px;line-height:1.6;white-space:pre-wrap}
      .cd-inapp-action,.cd-inapp-nav{display:inline-flex;align-items:center;justify-content:center;margin-top:18px;padding:10px 15px;border:0;border-radius:9px;background:#2563eb;color:#fff;font-size:14px;font-weight:650;text-decoration:none;cursor:pointer}
      .cd-inapp-secondary{background:#fff;color:#334155;border:1px solid #cbd5e1}.cd-inapp-controls{display:flex;align-items:center;justify-content:space-between;gap:10px;margin-top:14px}
      .cd-inapp-count{color:#64748b;font-size:12px}.cd-inapp-question{display:block;margin-top:14px;font-size:14px;font-weight:600}
      .cd-inapp-answer{display:block;box-sizing:border-box;width:100%;margin-top:6px;padding:9px;border:1px solid #cbd5e1;border-radius:8px;font:inherit;font-weight:400;resize:vertical}
      .cd-inapp-thanks{margin-top:14px;color:#047857;font-size:14px}
      @media(max-width:480px){.cd-inapp-dock{right:10px;bottom:10px;width:calc(100vw - 20px)}.cd-inapp-card{padding:20px}}
    `;
    document.head.appendChild(style);
  }

  function anonymousId() {
    const key = "connectdrive-in-app-external-id";
    const generated = "visitor-" + (window.crypto.randomUUID ? window.crypto.randomUUID() : Date.now() + "-" + Math.random().toString(36).slice(2));
    try {
      let value = window.localStorage.getItem(key);
      if (!value) {
        value = generated;
        window.localStorage.setItem(key, value);
      }
      return value;
    } catch {
      return generated;
    }
  }

  function node(tag, className, text) {
    const element = document.createElement(tag);
    if (className) element.className = className;
    if (text !== undefined) element.textContent = text;
    return element;
  }

  function safeUrl(value) {
    try {
      const url = new URL(value || "#", window.location.href);
      return url.protocol === "http:" || url.protocol === "https:" ? url.href : "#";
    } catch {
      return "#";
    }
  }

  function init(options) {
    const config = options || {};
    const apiBase = String(config.apiBaseUrl || "").replace(/\/$/, "");
    const apiKey = String(config.publicApiKey || "");
    const externalId = String(config.externalId || anonymousId());
    if (!apiBase || !apiKey) return Promise.reject(new Error("ConnectDrive In-app requires apiBaseUrl and publicApiKey."));
    if (externalId.length < 8) return Promise.reject(new Error("externalId must be at least 8 characters."));

    ensureStyles();
    const root = node("div", "cd-inapp-root");
    root.setAttribute("aria-live", "polite");
    document.body.appendChild(root);
    const queue = [];
    let destroyed = false;

    function track(kind, campaignId, properties) {
      const randomKey = window.crypto.randomUUID ? window.crypto.randomUUID() : Date.now() + "-" + Math.random().toString(36).slice(2);
      return fetch(apiBase + "/sdk/in-app/" + kind, {
        method: "POST",
        keepalive: true,
        headers: { "Content-Type": "application/json", "X-API-Key": apiKey },
        body: JSON.stringify({ external_id: externalId, campaign_id: campaignId, idempotency_key: randomKey, properties: properties || {} }),
      }).catch(function () {});
    }

    function next() {
      root.replaceChildren();
      if (destroyed || queue.length === 0) return;
      const message = queue.shift();
      const content = message.content || {};
      let slideIndex = 0;
      const slides = Array.isArray(content.slides) ? content.slides : [];
      const isModal = content.type === "modal" || content.type === "survey";
      const frame = node("div", isModal ? "cd-inapp-overlay" : "cd-inapp-dock");
      const card = node("section", "cd-inapp-card");
      card.setAttribute("role", isModal ? "dialog" : "region");
      card.setAttribute("aria-modal", isModal ? "true" : "false");
      card.setAttribute("aria-label", message.name || "In-app message");

      function close() { next(); }
      const closeButton = node("button", "cd-inapp-close", "×");
      closeButton.type = "button";
      closeButton.setAttribute("aria-label", "Dismiss message");
      closeButton.addEventListener("click", close);
      card.appendChild(closeButton);

      const title = node("h2", "cd-inapp-title");
      const body = node("p", "cd-inapp-body");
      card.append(title, body);

      function renderText() {
        const slide = content.type === "carousel" ? slides[slideIndex] || {} : content;
        title.textContent = slide.title || content.title || "";
        title.hidden = !title.textContent;
        body.textContent = slide.body || content.body || "";
        body.hidden = !body.textContent;
      }
      renderText();

      if (content.type === "carousel" && slides.length) {
        const controls = node("div", "cd-inapp-controls");
        const previous = node("button", "cd-inapp-nav cd-inapp-secondary", "Previous");
        const count = node("span", "cd-inapp-count");
        const following = node("button", "cd-inapp-nav", "Next");
        previous.type = following.type = "button";
        previous.addEventListener("click", function () { slideIndex = Math.max(0, slideIndex - 1); renderText(); updateControls(); void track("clicks", message.campaign_id, { interaction: "carousel_previous" }); });
        following.addEventListener("click", function () {
          void track("clicks", message.campaign_id, { interaction: "carousel_next" });
          if (slideIndex + 1 < slides.length) { slideIndex += 1; renderText(); updateControls(); } else close();
        });
        function updateControls() { count.textContent = (slideIndex + 1) + " / " + slides.length; previous.disabled = slideIndex === 0; following.textContent = slideIndex + 1 < slides.length ? "Next" : "Done"; }
        controls.append(previous, count, following);
        card.appendChild(controls);
        updateControls();
      }

      if (content.type === "survey") {
        const questions = Array.isArray(content.questions) ? content.questions : [];
        const form = node("form", "cd-inapp-survey");
        questions.forEach(function (question, index) {
          const labelText = typeof question === "string" ? question : question.label || question.question || "Question " + (index + 1);
          const label = node("label", "cd-inapp-question", labelText);
          const input = node("textarea", "cd-inapp-answer");
          input.name = "answer_" + (index + 1);
          input.required = true;
          input.rows = 2;
          label.appendChild(input);
          form.appendChild(label);
        });
        const submit = node("button", "cd-inapp-action", "Submit");
        submit.type = "submit";
        form.appendChild(submit);
        form.addEventListener("submit", function (event) {
          event.preventDefault();
          const answers = {};
          new FormData(form).forEach(function (value, key) { answers[key] = String(value); });
          void track("clicks", message.campaign_id, { interaction: "survey_submitted", answers: answers });
          form.replaceChildren(node("p", "cd-inapp-thanks", "Thanks for your feedback."));
        });
        card.appendChild(form);
      } else if (content.type !== "carousel" && content.button_label) {
        const link = node("a", "cd-inapp-action", content.button_label);
        link.href = safeUrl(content.button_url);
        link.addEventListener("click", function () { void track("clicks", message.campaign_id, { interaction: "button" }); });
        card.appendChild(link);
      }

      frame.appendChild(card);
      root.appendChild(frame);
      try { window.sessionStorage.setItem(seenPrefix + message.campaign_id, "1"); } catch {}
      void track("impressions", message.campaign_id);
    }

    const headers = { "Content-Type": "application/json", "X-API-Key": apiKey };
    const ready = fetch(apiBase + "/sdk/identify", {
      method: "POST",
      headers: headers,
      body: JSON.stringify({ external_id: externalId }),
    }).then(function (response) {
      if (!response.ok) throw new Error("ConnectDrive visitor identification failed (" + response.status + ").");
      return fetch(apiBase + "/sdk/in-app/messages?external_id=" + encodeURIComponent(externalId), { headers: { "X-API-Key": apiKey } });
    }).then(function (response) {
      if (!response.ok) throw new Error("ConnectDrive in-app messages could not be loaded (" + response.status + ").");
      return response.json();
    }).then(function (messages) {
      if (destroyed || !Array.isArray(messages)) return;
      messages.forEach(function (message) {
        let wasSeen = false;
        try { wasSeen = window.sessionStorage.getItem(seenPrefix + message.campaign_id) === "1"; } catch {}
        if (!wasSeen && message && message.campaign_id && message.content) queue.push(message);
      });
      next();
    }).catch(function (error) {
      root.remove();
      if (config.onError) config.onError(error);
      else if (window.console && console.error) console.error(error);
    });

    return ready.then(function () {
      return {
        externalId: externalId,
        destroy: function () { destroyed = true; root.remove(); queue.length = 0; },
        refresh: function () { destroyed = true; root.remove(); return init(config); },
      };
    });
  }

  window.ConnectDriveInApp = { init: init };
})(window, document);

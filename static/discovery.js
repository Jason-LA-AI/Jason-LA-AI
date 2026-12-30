(() => {
  if (/Googlebot|bingbot|OAI-SearchBot|ChatGPT-User|PerplexityBot|Claude-SearchBot|Perplexity-User|Claude-User|facebookexternalhit|Amazonbot|CCBot|GPTBot|ClaudeBot/i.test(navigator.userAgent)) return;
  const hosts = new Map(Object.entries({
    "chatgpt.com":"CHATGPT", "chat.openai.com":"CHATGPT", "perplexity.ai":"PERPLEXITY",
    "gemini.google.com":"GEMINI", "claude.ai":"CLAUDE", "copilot.microsoft.com":"COPILOT",
    "google.com":"GOOGLE", "bing.com":"BING", "facebook.com":"FACEBOOK", "m.facebook.com":"FACEBOOK",
    "l.facebook.com":"FACEBOOK", "xiaohongshu.com":"XIAOHONGSHU"
  }));
  const tags = new URLSearchParams(location.search).getAll("utm_source");
  const utm = tags.length === 1 ? (tags[0].toLowerCase() || "unknown") : tags.length ? "unknown" : "";
  const allowed = [...hosts.values(), "MUSE", "WECHAT", "LINE"];
  const ref = document.referrer && new URL(document.referrer);
  const host = ref && ref.hostname.replace(/^www\./, "");
  let source = "DIRECT";
  if (utm) source = hosts.get(utm) || (allowed.includes(utm.toUpperCase()) ? utm.toUpperCase() : "UNKNOWN");
  else if (ref && ref.origin !== location.origin) source = hosts.get(host) || "OTHER";
  try {
    if (!utm && ref && ref.origin === location.origin) source = sessionStorage.getItem("jlaSource") || "UNKNOWN";
    if (![...allowed, "DIRECT", "OTHER", "UNKNOWN"].includes(source)) source = "UNKNOWN";
    sessionStorage.setItem("jlaSource", source);
  } catch { /* Storage may be disabled. */ }
  const channel = document.querySelector('#reply input[name="channel"]');
  if (channel && (channel.value === "UNKNOWN" || utm)) channel.value = source;
  function record(event) {
    fetch("/api/v1/quote-funnel", {
      method:"POST", body:JSON.stringify({event, source}), keepalive:true,
      referrerPolicy:"no-referrer", credentials:"omit"
    }).catch(() => {});
  }
  const form = document.querySelector("#quoteForm");
  let started = false;
  function start() {
    if (!started) record("quote_started");
    started = true;
  }
  form?.addEventListener("input", start);
  form?.addEventListener("click", e => {
    if (e.target.closest(".choice-card")) start();
  });
  document.addEventListener("quote-request-accepted", () => record("quote_submitted"), {once:true});
  document.addEventListener("quote-range-ready", () => record("quote_completed"), {once:true});
  document.addEventListener("click", e => {
    const el = e.target.closest("a,button,img.contact-qr");
    if (!el) return;
    if (el.pathname === "/contact" || el.hash === "#reply") record("contact_clicked");
    else if (el.protocol === "sms:") record("sms_clicked");
    else if (el.protocol === "tel:") record("phone_clicked");
    else if (el.protocol === "mailto:") record("email_clicked");
    else if (el.dataset.copyLabel === "WeChat ID" || el.src?.includes("wechat-qr")) record("wechat_clicked");
    else if (el.dataset.copyLabel === "LINE ID" || el.src?.includes("line-qr") || el.textContent.trim() === "Open LINE") record("line_clicked");
  });
})();

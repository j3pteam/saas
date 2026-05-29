"""HTML templates for the J3P multi-tenant bot platform.

Kept in a separate file from app.py to keep the route logic readable.
All templates use the same CSS variable system so they can be re-themed per bot.
"""

# Shared CSS used by both bot and admin pages. The variables get overridden per bot.
BASE_CSS = """
:root {
  --navy: #27334A;
  --gold: #D2BC8D;
  --paper: #FAF6F0;
  --paper-2: #FFFFFF;
  --line: rgba(39, 51, 74, 0.12);
  --muted: #6B7280;
  --text: #27334A;
  --rust: #9D432C;
  --shadow: 0 1px 2px rgba(39, 51, 74, 0.05), 0 8px 28px rgba(39, 51, 74, 0.07);
}
* { box-sizing: border-box; }
html, body { height: 100%; }
body {
  margin: 0;
  font-family: 'Jost', -apple-system, BlinkMacSystemFont, sans-serif;
  background: var(--paper); color: var(--text);
  font-size: 15px; line-height: 1.6;
  -webkit-font-smoothing: antialiased;
}
"""

# Bot chat page — same look as your current advisor, but reads bot config at render time
BOT_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{{ bot.name }}</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Jost:wght@300;400;500;600&display=swap" rel="stylesheet">
  <style>
    :root {
      --navy: {{ bot.brand_navy or '#27334A' }};
      --gold: {{ bot.brand_gold or '#D2BC8D' }};
      --paper: {{ bot.brand_paper or '#FAF6F0' }};
      --rust: {{ bot.brand_rust or '#9D432C' }};
      --paper-2: #FFFFFF;
      --line: rgba(39, 51, 74, 0.12);
      --muted: #6B7280;
      --text: var(--navy);
      --shadow: 0 1px 2px rgba(39, 51, 74, 0.05), 0 8px 28px rgba(39, 51, 74, 0.07);
    }
    * { box-sizing: border-box; }
    html, body { height: 100%; }
    body {
      margin: 0;
      font-family: 'Jost', -apple-system, sans-serif;
      background: var(--paper); color: var(--text);
      display: flex; flex-direction: column;
      font-size: 15px; line-height: 1.6;
    }
    header {
      background: var(--navy); color: var(--paper-2);
      padding: 1rem 1.75rem;
      display: flex; justify-content: space-between; align-items: center;
      border-bottom: 2px solid var(--gold);
    }
    .brand { display: flex; align-items: center; gap: 1rem; }
    .brand-logo { height: 60px; width: auto; }
    .brand-divider { width: 1px; height: 38px; background: rgba(210, 188, 141, 0.35); }
    .brand-tag {
      font-size: 0.92rem; letter-spacing: 0.22em;
      text-transform: uppercase; color: var(--gold);
    }
    header button {
      background: transparent; color: var(--paper-2);
      border: 1px solid rgba(210, 188, 141, 0.35);
      padding: 0.5rem 1rem; border-radius: 2px;
      cursor: pointer; font-size: 0.75rem;
      font-family: inherit; letter-spacing: 0.14em;
      text-transform: uppercase;
    }
    header button:hover { background: rgba(210, 188, 141, 0.08); color: var(--gold); }
    #chat-wrap { flex: 1; overflow-y: auto; }
    #chat { max-width: 760px; margin: 0 auto; padding: 2.25rem 1.5rem 1rem; }
    .msg {
      margin-bottom: 1.25rem; padding: 1rem 1.2rem; border-radius: 4px;
      white-space: pre-wrap; word-wrap: break-word; font-size: 0.95rem;
    }
    .user { background: var(--navy); color: var(--paper); margin-left: 18%; box-shadow: var(--shadow); }
    .assistant {
      background: var(--paper-2); border: 1px solid var(--line);
      margin-right: 12%; box-shadow: var(--shadow); position: relative;
    }
    .assistant::before {
      content: ""; position: absolute; left: 0; top: 0; bottom: 0;
      width: 3px; background: var(--gold);
    }
    .typing { color: var(--muted); font-style: italic; }
    .feedback {
      display: flex; gap: 0.4rem; margin-top: 0.6rem;
      padding-top: 0.6rem; border-top: 1px solid var(--line); align-items: center;
    }
    .feedback-label {
      font-size: 0.7rem; letter-spacing: 0.12em; text-transform: uppercase;
      color: var(--muted); margin-right: 0.3rem;
    }
    .feedback-btn {
      background: transparent; border: 1px solid var(--line);
      color: var(--muted); width: 30px; height: 30px; border-radius: 50%;
      cursor: pointer; display: flex; align-items: center; justify-content: center;
      padding: 0;
    }
    .feedback-btn svg { width: 14px; height: 14px; }
    .feedback-btn:hover { border-color: var(--gold); color: var(--navy); background: var(--paper); }
    .feedback-btn.selected-up { background: var(--navy); border-color: var(--navy); color: var(--gold); }
    .feedback-btn.selected-down { background: var(--rust); border-color: var(--rust); color: #fff; }
    .feedback-btn:disabled { cursor: default; }
    .feedback-thanks { font-size: 0.7rem; color: var(--muted); margin-left: 0.4rem; font-style: italic; }
    .feedback-comment {
      margin-top: 0.7rem; padding-top: 0.7rem;
      border-top: 1px dashed var(--line);
      display: flex; flex-direction: column; gap: 0.5rem;
    }
    .feedback-comment label {
      font-size: 0.72rem; letter-spacing: 0.1em;
      text-transform: uppercase; color: var(--muted);
    }
    .feedback-comment textarea {
      width: 100%; padding: 0.6rem 0.75rem;
      border: 1px solid var(--line); border-radius: 4px;
      font-family: inherit; font-size: 0.9rem; outline: none;
      resize: vertical; min-height: 64px;
      background: var(--paper); color: var(--text);
    }
    .feedback-comment textarea:focus {
      border-color: var(--rust);
      box-shadow: 0 0 0 3px rgba(157, 67, 44, 0.12);
    }
    .feedback-comment-actions { display: flex; gap: 0.5rem; align-items: center; }
    .feedback-comment-btn {
      background: var(--rust); color: #fff;
      border: 1px solid var(--rust); border-radius: 2px;
      padding: 0.45rem 0.95rem; font-size: 0.7rem;
      font-family: inherit; letter-spacing: 0.14em;
      text-transform: uppercase; cursor: pointer;
    }
    .feedback-comment-btn:hover:not(:disabled) { opacity: 0.85; }
    .feedback-comment-btn.secondary {
      background: transparent; color: var(--muted); border-color: var(--line);
    }
    .composer-wrap { background: var(--paper-2); border-top: 1px solid var(--line); }
    form { display: flex; gap: 0.6rem; padding: 1rem 1.5rem; max-width: 760px; margin: 0 auto; }
    .input-wrap { flex: 1; position: relative; display: flex; align-items: center; }
    input[type="text"] {
      flex: 1; padding: 0.85rem 3.2rem 0.85rem 1.1rem;
      border: 1px solid var(--line); border-radius: 2px;
      font-size: 0.95rem; font-family: inherit; outline: none;
      background: var(--paper); color: var(--text); width: 100%;
    }
    input[type="text"]:focus { border-color: var(--gold); box-shadow: 0 0 0 3px rgba(210, 188, 141, 0.18); }
    .mic-btn {
      position: absolute; right: 6px; top: 50%; transform: translateY(-50%);
      width: 38px; height: 38px; display: flex; align-items: center;
      justify-content: center; background: var(--navy); color: var(--gold);
      border: none; border-radius: 50%; cursor: pointer;
    }
    .mic-btn:hover { background: var(--gold); color: var(--navy); }
    .mic-btn svg { width: 18px; height: 18px; }
    .mic-btn.recording { background: var(--rust); color: #fff; animation: pulse 1.2s ease-in-out infinite; }
    .mic-btn.unsupported { display: none; }
    @keyframes pulse {
      0%, 100% { box-shadow: 0 0 0 0 rgba(157, 67, 44, 0.6); }
      50% { box-shadow: 0 0 0 8px rgba(157, 67, 44, 0); }
    }
    button[type="submit"] {
      padding: 0.85rem 1.75rem; background: var(--navy); color: var(--gold);
      border: 1px solid var(--navy); border-radius: 2px;
      font-size: 0.78rem; font-family: inherit; letter-spacing: 0.18em;
      text-transform: uppercase; cursor: pointer;
    }
    button[type="submit"]:hover:not(:disabled) { background: var(--gold); color: var(--navy); }
    button[type="submit"]:disabled { opacity: 0.5; cursor: not-allowed; }
    .footer-note {
      text-align: center; font-size: 0.68rem; color: var(--muted);
      padding: 0 1rem 0.9rem; letter-spacing: 0.14em;
      text-transform: uppercase; line-height: 1.7;
    }
    .footer-note a { color: var(--navy); text-decoration: none; border-bottom: 1px solid var(--gold); }
    .footer-note a:hover { color: var(--rust); }
  </style>
</head>
<body>
  <header>
    <div class="brand">
      {% if bot.logo_url %}<img src="{{ bot.logo_url }}" alt="{{ bot.name }}" class="brand-logo" />{% endif %}
      {% if bot.logo_url %}<span class="brand-divider"></span>{% endif %}
      <span class="brand-tag">{{ bot.tagline or bot.name }}</span>
    </div>
    <button id="reset-btn">New conversation</button>
  </header>

  <div id="chat-wrap">
    <div id="chat">
      <div class="msg assistant">{{ bot.opening_message or 'Hello, how can I help you today?' }}</div>
    </div>
  </div>

  <div class="composer-wrap">
    <form id="chat-form">
      <div class="input-wrap">
        <input type="text" id="message" placeholder="{{ bot.placeholder or 'How can I help you?' }}" autocomplete="off" autofocus required />
        <button type="button" id="mic-btn" class="mic-btn" aria-label="Voice input" title="Click to speak">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"/>
            <path d="M19 10v2a7 7 0 0 1-14 0v-2"/>
            <line x1="12" y1="19" x2="12" y2="23"/><line x1="8" y1="23" x2="16" y2="23"/>
          </svg>
        </button>
      </div>
      <button type="submit" id="send-btn">Send</button>
    </form>
    {% if bot.footer_disclaimer or bot.scheduling_url %}
    <div class="footer-note">
      {% if bot.footer_disclaimer %}{{ bot.footer_disclaimer }}{% endif %}
      {% if bot.scheduling_url %}
        {% if bot.footer_disclaimer %}<br />{% endif %}
        To schedule, please <a href="{{ bot.scheduling_url }}" target="_blank" rel="noopener">click here</a>.
      {% endif %}
    </div>
    {% endif %}
  </div>

  <script>
    const BOT_SLUG = "{{ bot.slug }}";
    const OPENING = {{ (bot.opening_message or 'Hello, how can I help you today?')|tojson }};
    const chat = document.getElementById("chat");
    const form = document.getElementById("chat-form");
    const input = document.getElementById("message");
    const sendBtn = document.getElementById("send-btn");
    const resetBtn = document.getElementById("reset-btn");
    const chatWrap = document.getElementById("chat-wrap");

    function addMessage(text, role, withFeedback = false) {
      const div = document.createElement("div");
      div.className = "msg " + role;
      const t = document.createElement("div"); t.textContent = text; div.appendChild(t);
      if (withFeedback) attachFeedback(div, text);
      chat.appendChild(div);
      chatWrap.scrollTop = chatWrap.scrollHeight;
      return div;
    }

    function attachFeedback(msgDiv, replyText) {
      const wrap = document.createElement("div");
      wrap.className = "feedback";
      wrap.innerHTML = `
        <span class="feedback-label">Helpful?</span>
        <button class="feedback-btn" data-rating="up" aria-label="Thumbs up">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M7 10v12"/><path d="M15 5.88 14 10h5.83a2 2 0 0 1 1.92 2.56l-2.33 8A2 2 0 0 1 17.5 22H7v-12L11.69 2.5a2 2 0 0 1 3.31 3.38z"/>
          </svg></button>
        <button class="feedback-btn" data-rating="down" aria-label="Thumbs down">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M17 14V2"/><path d="M9 18.12 10 14H4.17a2 2 0 0 1-1.92-2.56l2.33-8A2 2 0 0 1 6.5 2H17v12l-4.69 7.5a2 2 0 0 1-3.31-3.38z"/>
          </svg></button>
      `;

      async function sendFeedback(rating, comment) {
        try {
          await fetch(`/bots/${BOT_SLUG}/feedback`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ rating, reply: replyText, comment: comment || "" }),
          });
        } catch (err) { console.error("Feedback error:", err); }
      }

      const buttons = wrap.querySelectorAll(".feedback-btn");
      buttons.forEach(btn => {
        btn.addEventListener("click", async () => {
          if (btn.disabled) return;
          const rating = btn.dataset.rating;
          if (rating === "up") {
            buttons.forEach(b => b.disabled = true);
            btn.classList.add("selected-up");
            await sendFeedback("up", "");
            const thanks = document.createElement("span");
            thanks.className = "feedback-thanks";
            thanks.textContent = "Thanks for the feedback";
            wrap.appendChild(thanks);
          } else {
            buttons.forEach(b => b.disabled = true);
            btn.classList.add("selected-down");
            const box = document.createElement("div");
            box.className = "feedback-comment";
            box.innerHTML = `
              <label>What was wrong? (optional)</label>
              <textarea placeholder="Tell us what would have been more helpful..." maxlength="2000"></textarea>
              <div class="feedback-comment-actions">
                <button type="button" class="feedback-comment-btn" data-action="submit">Submit feedback</button>
                <button type="button" class="feedback-comment-btn secondary" data-action="skip">Skip</button>
              </div>
            `;
            wrap.appendChild(box);
            const ta = box.querySelector("textarea"); ta.focus();
            const sb = box.querySelector('[data-action="submit"]');
            const kb = box.querySelector('[data-action="skip"]');
            async function finalize(comment) {
              sb.disabled = true; kb.disabled = true; ta.disabled = true;
              await sendFeedback("down", comment);
              box.innerHTML = '<span class="feedback-thanks">Thanks for the feedback</span>';
            }
            sb.addEventListener("click", () => finalize(ta.value.trim()));
            kb.addEventListener("click", () => finalize(""));
          }
        });
      });
      msgDiv.appendChild(wrap);
    }

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const text = input.value.trim();
      if (!text) return;
      addMessage(text, "user");
      input.value = ""; sendBtn.disabled = true;
      const thinking = addMessage("Thinking…", "assistant typing");
      try {
        const res = await fetch(`/bots/${BOT_SLUG}/chat`, {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ message: text }),
        });
        const data = await res.json();
        thinking.remove();
        if (data.reply) addMessage(data.reply, "assistant", true);
        else addMessage("Error: " + (data.error || "Unknown error"), "assistant");
      } catch (err) {
        thinking.remove();
        addMessage("Network error: " + err.message, "assistant");
      } finally { sendBtn.disabled = false; input.focus(); }
    });

    resetBtn.addEventListener("click", async () => {
      await fetch(`/bots/${BOT_SLUG}/reset`, { method: "POST" });
      chat.innerHTML = "";
      const d = document.createElement("div");
      d.className = "msg assistant"; d.textContent = OPENING;
      chat.appendChild(d); input.focus();
    });

    // Voice input
    const micBtn = document.getElementById("mic-btn");
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) micBtn.classList.add("unsupported");
    else {
      const rec = new SR();
      rec.continuous = false; rec.interimResults = true; rec.lang = "en-US";
      let isRecording = false, baseText = "";
      micBtn.addEventListener("click", () => {
        if (isRecording) rec.stop();
        else { baseText = input.value.trim(); if (baseText) baseText += " "; try { rec.start(); } catch(e){} }
      });
      rec.addEventListener("start", () => { isRecording = true; micBtn.classList.add("recording"); });
      rec.addEventListener("end", () => { isRecording = false; micBtn.classList.remove("recording"); input.focus(); });
      rec.addEventListener("result", (event) => {
        let t = "";
        for (let i = 0; i < event.results.length; i++) t += event.results[i][0].transcript;
        input.value = baseText + t;
      });
      rec.addEventListener("error", () => { isRecording = false; micBtn.classList.remove("recording"); });
    }
  </script>
</body>
</html>"""

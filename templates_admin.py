"""HTML templates for the admin dashboard.

Routes (defined in app.py):
  /admin/login        - sign in
  /admin              - root dashboard (super sees all orgs; admin sees own org)
  /admin/orgs/new     - create org (super only)
  /admin/bots/new     - create new bot (wizard)
  /admin/bots/<id>    - view + manage a bot (knowledge base, feedback)
  /admin/bots/<id>/edit - edit bot settings
"""

ADMIN_CSS = """
:root { --navy: #27334A; --gold: #D2BC8D; --rust: #9D432C;
        --paper: #FAF6F0; --line: rgba(39,51,74,0.12); --muted: #6B7280; }
* { box-sizing: border-box; }
body { font-family: -apple-system, sans-serif; background: var(--paper);
       color: var(--navy); margin: 0; font-size: 14px; line-height: 1.5; }
a { color: var(--navy); }
header {
  background: var(--navy); color: #fff; padding: 1rem 2rem;
  display: flex; justify-content: space-between; align-items: center;
  border-bottom: 2px solid var(--gold);
}
header h1 { margin: 0; font-size: 1rem; letter-spacing: 0.18em;
            text-transform: uppercase; color: var(--gold); font-weight: 400; }
header nav a {
  color: rgba(210,188,141,0.7); text-decoration: none;
  font-size: 0.75rem; letter-spacing: 0.12em;
  text-transform: uppercase; margin-left: 1.5rem;
}
header nav a:hover { color: var(--gold); }
.container { max-width: 1100px; margin: 0 auto; padding: 2rem; }
.section {
  background: #fff; border: 1px solid var(--line); border-radius: 4px;
  padding: 1.5rem 1.75rem; margin-bottom: 1.5rem;
}
.section h2 {
  margin: 0 0 1rem 0; font-size: 0.85rem; letter-spacing: 0.16em;
  text-transform: uppercase; color: var(--navy);
  border-bottom: 1px solid var(--line); padding-bottom: 0.6rem;
}
.section-head {
  display: flex; justify-content: space-between; align-items: center;
  margin-bottom: 1rem; padding-bottom: 0.6rem; border-bottom: 1px solid var(--line);
}
.section-head h2 { border: none; padding: 0; margin: 0; }
.stats { display: flex; gap: 2rem; }
.stat { flex: 1; }
.stat-value { font-size: 1.8rem; font-weight: 500; color: var(--navy); }
.stat-label { font-size: 0.7rem; letter-spacing: 0.14em;
              text-transform: uppercase; color: var(--muted); }
table { width: 100%; border-collapse: collapse; font-size: 0.88rem; }
th { text-align: left; padding: 0.6rem 0.5rem; border-bottom: 2px solid var(--navy);
     font-size: 0.7rem; letter-spacing: 0.12em; text-transform: uppercase; color: var(--navy); }
td { padding: 0.65rem 0.5rem; border-bottom: 1px solid var(--line); vertical-align: top; }
td.muted { color: var(--muted); }
.tag-up { background: #1B998B; color: #fff; padding: 2px 8px; border-radius: 2px; font-size: 0.7rem; }
.tag-down { background: var(--rust); color: #fff; padding: 2px 8px; border-radius: 2px; font-size: 0.7rem; }
.tag-role { background: var(--gold); color: var(--navy); padding: 2px 8px; border-radius: 2px;
            font-size: 0.7rem; letter-spacing: 0.08em; text-transform: uppercase; }
.btn {
  padding: 0.6rem 1.1rem; background: var(--navy); color: var(--gold);
  border: 1px solid var(--navy); border-radius: 2px;
  cursor: pointer; font-size: 0.75rem; letter-spacing: 0.14em;
  text-transform: uppercase; text-decoration: none; display: inline-block;
  font-family: inherit;
}
.btn:hover { background: var(--gold); color: var(--navy); }
.btn-danger { background: var(--rust); color: #fff; border-color: var(--rust);
              padding: 0.3rem 0.7rem; font-size: 0.7rem; }
.btn-danger:hover { background: #fff; color: var(--rust); }
.btn-secondary { background: transparent; color: var(--navy); }
.btn-secondary:hover { background: var(--paper); }
form.upload { display: flex; gap: 0.5rem; align-items: center; flex-wrap: wrap; }
input[type="file"], input[type="text"], input[type="url"], input[type="email"],
input[type="password"], input[type="number"], select, textarea {
  padding: 0.5rem 0.65rem; border: 1px solid var(--line); border-radius: 2px;
  font-family: inherit; font-size: 0.9rem; outline: none;
  background: #fff; color: var(--navy);
}
input:focus, textarea:focus, select:focus { border-color: var(--gold);
  box-shadow: 0 0 0 3px rgba(210, 188, 141, 0.2); }
input[type="text"], input[type="url"], input[type="email"], select { flex: 1; min-width: 200px; }
textarea { width: 100%; resize: vertical; min-height: 80px; font-family: inherit; }
.flash { padding: 0.7rem 1rem; background: var(--gold); color: var(--navy);
         border-radius: 2px; margin-bottom: 1rem; font-size: 0.85rem; }
.flash.error { background: #fee; color: var(--rust); border: 1px solid var(--rust); }
.muted { color: var(--muted); font-size: 0.8rem; }
.truncate { max-width: 320px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.form-row { display: flex; flex-direction: column; gap: 0.3rem; margin-bottom: 1rem; }
.form-row label { font-size: 0.72rem; letter-spacing: 0.1em;
                  text-transform: uppercase; color: var(--muted); }
.form-row .hint { font-size: 0.78rem; color: var(--muted); font-style: italic; }
.form-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }
@media (max-width: 700px) { .form-grid { grid-template-columns: 1fr; } }
.swatch { display: inline-block; width: 18px; height: 18px;
          border-radius: 3px; vertical-align: middle; margin-right: 6px;
          border: 1px solid var(--line); }
"""

LOGIN_HTML = r"""<!DOCTYPE html>
<html><head><title>Sign in — J3P Bot Platform</title>
<style>""" + ADMIN_CSS + r"""
body { min-height: 100vh; display: flex; align-items: center; justify-content: center; }
.login-card { width: 380px; background: #fff; padding: 2rem;
              border: 1px solid var(--line); border-radius: 4px; }
.login-card h1 { margin: 0 0 1.5rem 0; font-size: 1.1rem;
                 letter-spacing: 0.18em; text-transform: uppercase;
                 color: var(--navy); text-align: center; }
.login-card form { display: flex; flex-direction: column; gap: 0.85rem; }
.login-card input { width: 100%; padding: 0.7rem; }
.login-card button { width: 100%; }
</style></head><body>
<div class="login-card">
  <h1>J3P Bot Platform</h1>
  {% with messages = get_flashed_messages(with_categories=true) %}
    {% for category, msg in messages %}
      <div class="flash {{ category }}">{{ msg }}</div>
    {% endfor %}
  {% endwith %}
  <form method="POST">
    <input type="email" name="email" placeholder="Email" autocomplete="username" required autofocus />
    <input type="password" name="password" placeholder="Password" autocomplete="current-password" required />
    <button type="submit" class="btn">Sign in</button>
  </form>
</div>
</body></html>"""


ADMIN_DASHBOARD_HTML = r"""<!DOCTYPE html>
<html><head><title>Dashboard — J3P Bot Platform</title>
<style>""" + ADMIN_CSS + r"""</style></head><body>
<header>
  <h1>J3P Bot Platform</h1>
  <nav>
    <span style="color: rgba(210,188,141,0.7); font-size: 0.75rem; letter-spacing: 0.12em;
                 text-transform: uppercase;">{{ current_user.email }}
      <span class="tag-role" style="margin-left: 0.5rem;">{{ current_user.role }}</span>
    </span>
    <a href="/admin/logout">Sign out</a>
  </nav>
</header>
<div class="container">
  {% with messages = get_flashed_messages(with_categories=true) %}
    {% for category, msg in messages %}
      <div class="flash {{ category }}">{{ msg }}</div>
    {% endfor %}
  {% endwith %}

  {% if current_user.role == 'super' %}
  <div class="section">
    <div class="section-head">
      <h2>Organizations</h2>
      <a href="/admin/orgs/new" class="btn">+ New organization</a>
    </div>
    {% if orgs %}
    <table>
      <tr><th>Name</th><th>Slug</th><th>Bots</th><th>Created</th></tr>
      {% for o in orgs %}
      <tr>
        <td>{{ o.name }}</td>
        <td class="muted">{{ o.slug }}</td>
        <td>{{ o.bot_count }}</td>
        <td class="muted">{{ o.created_at.strftime('%Y-%m-%d') }}</td>
      </tr>
      {% endfor %}
    </table>
    {% else %}
    <p class="muted">No organizations yet. Create one to get started.</p>
    {% endif %}
  </div>
  {% endif %}

  <div class="section">
    <div class="section-head">
      <h2>Bots</h2>
      <a href="/admin/bots/new" class="btn">+ New bot</a>
    </div>
    {% if bots %}
    <table>
      <tr><th>Name</th><th>Slug</th>{% if current_user.role == 'super' %}<th>Organization</th>{% endif %}
          <th>Public URL</th><th>Created</th><th></th></tr>
      {% for b in bots %}
      <tr>
        <td><strong>{{ b.name }}</strong></td>
        <td class="muted">{{ b.slug }}</td>
        {% if current_user.role == 'super' %}<td>{{ b.org_name }}</td>{% endif %}
        <td><a href="/bots/{{ b.slug }}" target="_blank" rel="noopener">/bots/{{ b.slug }}</a></td>
        <td class="muted">{{ b.created_at.strftime('%Y-%m-%d') }}</td>
        <td><a href="/admin/bots/{{ b.id }}" class="btn">Manage</a></td>
      </tr>
      {% endfor %}
    </table>
    {% else %}
    <p class="muted">No bots yet. <a href="/admin/bots/new">Create your first bot</a>.</p>
    {% endif %}
  </div>
</div>
</body></html>"""


ORG_NEW_HTML = r"""<!DOCTYPE html>
<html><head><title>New organization</title>
<style>""" + ADMIN_CSS + r"""</style></head><body>
<header><h1>J3P Bot Platform</h1>
  <nav><a href="/admin">← Dashboard</a></nav>
</header>
<div class="container">
  <div class="section">
    <h2>Create organization</h2>
    {% with messages = get_flashed_messages(with_categories=true) %}
      {% for category, msg in messages %}<div class="flash {{ category }}">{{ msg }}</div>{% endfor %}
    {% endwith %}
    <form method="POST">
      <div class="form-row">
        <label>Organization name</label>
        <input type="text" name="name" required placeholder="e.g. Acme Health" />
      </div>
      <div class="form-row">
        <label>Slug (URL-safe identifier)</label>
        <input type="text" name="slug" required pattern="[a-z0-9-]+"
               placeholder="e.g. acme-health" />
        <span class="hint">Lowercase letters, numbers, and hyphens only.</span>
      </div>
      <div class="form-row">
        <label>Admin email (first user for this org)</label>
        <input type="email" name="admin_email" required placeholder="admin@example.com" />
      </div>
      <div class="form-row">
        <label>Admin password</label>
        <input type="password" name="admin_password" required minlength="8" />
      </div>
      <button type="submit" class="btn">Create organization</button>
      <a href="/admin" class="btn btn-secondary">Cancel</a>
    </form>
  </div>
</div>
</body></html>"""


BOT_NEW_HTML = r"""<!DOCTYPE html>
<html><head><title>New bot</title>
<style>""" + ADMIN_CSS + r"""</style></head><body>
<header><h1>J3P Bot Platform</h1>
  <nav><a href="/admin">← Dashboard</a></nav>
</header>
<div class="container">
  <div class="section">
    <h2>Create bot</h2>
    {% with messages = get_flashed_messages(with_categories=true) %}
      {% for category, msg in messages %}<div class="flash {{ category }}">{{ msg }}</div>{% endfor %}
    {% endwith %}
    <form method="POST">
      {% if current_user.role == 'super' and orgs %}
      <div class="form-row">
        <label>Organization</label>
        <select name="org_id" required>
          {% for o in orgs %}<option value="{{ o.id }}">{{ o.name }}</option>{% endfor %}
        </select>
      </div>
      {% endif %}

      <div class="form-grid">
        <div class="form-row">
          <label>Bot name</label>
          <input type="text" name="name" required placeholder="e.g. Leadership Advisor" />
        </div>
        <div class="form-row">
          <label>Slug (URL: /bots/SLUG)</label>
          <input type="text" name="slug" required pattern="[a-z0-9-]+"
                 placeholder="e.g. leadership-advisor" />
        </div>
      </div>

      <div class="form-row">
        <label>Tagline (shown in header)</label>
        <input type="text" name="tagline" placeholder="e.g. J3P ADVISOR" />
      </div>

      <div class="form-row">
        <label>Opening message</label>
        <textarea name="opening_message" placeholder="Hello, welcome to your session..."></textarea>
      </div>

      <div class="form-row">
        <label>Input placeholder</label>
        <input type="text" name="placeholder" placeholder="How can I help you?" />
      </div>

      <div class="form-row">
        <label>System prompt (the bot's personality and rules)</label>
        <textarea name="system_prompt" required style="min-height: 220px;"
                  placeholder="You are X. You help with Y. Your tone is Z..."></textarea>
        <span class="hint">This is the core instruction Claude follows. Be specific about role, tone, frameworks to use, and what NOT to do.</span>
      </div>

      <div class="form-row">
        <label>Scope description (used for off-topic refusals)</label>
        <textarea name="scope_description"
                  placeholder="leadership development, team dynamics, executive coaching..."></textarea>
        <span class="hint">A short description of what the bot is supposed to help with. The bot will politely decline anything outside this scope.</span>
      </div>

      <div class="form-grid">
        <div class="form-row">
          <label>Scheduling URL (optional)</label>
          <input type="url" name="scheduling_url" placeholder="https://calendar.com/..." />
        </div>
        <div class="form-row">
          <label>Logo URL (optional)</label>
          <input type="url" name="logo_url" placeholder="https://..." />
          <span class="hint">PNG or JPG, transparent header.</span>
        </div>
      </div>

      <div class="form-row">
        <label>Footer disclaimer</label>
        <input type="text" name="footer_disclaimer"
               placeholder="For informational purposes only. Not medical, legal, or financial advice." />
      </div>

      <div class="form-row">
        <label>Brand colors</label>
        <div class="form-grid">
          <div class="form-row">
            <label><span class="swatch" style="background: #27334A"></span>Navy (primary)</label>
            <input type="text" name="brand_navy" value="#27334A" pattern="#[0-9A-Fa-f]{6}" />
          </div>
          <div class="form-row">
            <label><span class="swatch" style="background: #D2BC8D"></span>Gold (accent)</label>
            <input type="text" name="brand_gold" value="#D2BC8D" pattern="#[0-9A-Fa-f]{6}" />
          </div>
          <div class="form-row">
            <label><span class="swatch" style="background: #FAF6F0"></span>Paper (background)</label>
            <input type="text" name="brand_paper" value="#FAF6F0" pattern="#[0-9A-Fa-f]{6}" />
          </div>
          <div class="form-row">
            <label><span class="swatch" style="background: #9D432C"></span>Rust (alerts)</label>
            <input type="text" name="brand_rust" value="#9D432C" pattern="#[0-9A-Fa-f]{6}" />
          </div>
        </div>
      </div>

      <button type="submit" class="btn">Create bot</button>
      <a href="/admin" class="btn btn-secondary">Cancel</a>
    </form>
  </div>
</div>
</body></html>"""


BOT_MANAGE_HTML = r"""<!DOCTYPE html>
<html><head><title>Manage: {{ bot.name }}</title>
<style>""" + ADMIN_CSS + r"""</style></head><body>
<header><h1>J3P Bot Platform</h1>
  <nav>
    <a href="/admin">← Dashboard</a>
    <a href="/admin/logout">Sign out</a>
  </nav>
</header>
<div class="container">
  {% with messages = get_flashed_messages(with_categories=true) %}
    {% for category, msg in messages %}<div class="flash {{ category }}">{{ msg }}</div>{% endfor %}
  {% endwith %}

  <div class="section">
    <div class="section-head">
      <h2>{{ bot.name }}</h2>
      <div>
        <a href="/bots/{{ bot.slug }}" target="_blank" rel="noopener" class="btn btn-secondary">View bot ↗</a>
        <a href="/admin/bots/{{ bot.id }}/edit" class="btn">Edit settings</a>
      </div>
    </div>
    <div class="stats">
      <div class="stat"><div class="stat-value">{{ stats.up }}</div><div class="stat-label">Thumbs up</div></div>
      <div class="stat"><div class="stat-value">{{ stats.down }}</div><div class="stat-label">Thumbs down</div></div>
      <div class="stat"><div class="stat-value">{{ stats.total }}</div><div class="stat-label">Total ratings</div></div>
      <div class="stat"><div class="stat-value">
        {% if stats.total > 0 %}{{ (100 * stats.up / stats.total)|round(0)|int }}%{% else %}—{% endif %}
      </div><div class="stat-label">Helpful rate</div></div>
    </div>
    {% if stats.total > 0 %}
    <div style="margin-top: 1rem;">
      <a href="/admin/bots/{{ bot.id }}/export.csv" class="btn">↓ Export feedback CSV</a>
    </div>
    {% endif %}
  </div>

  <div class="section">
    <h2>Upload document</h2>
    <p class="muted" style="margin: 0 0 1rem 0;">PDF, DOCX, TXT, or MD up to 25 MB. The document will be chunked and embedded for this bot only.</p>
    <form method="POST" action="/admin/bots/{{ bot.id }}/upload" enctype="multipart/form-data" class="upload">
      <input type="file" name="file" accept=".pdf,.docx,.txt,.md" required />
      <input type="text" name="title" placeholder="Title (optional)" />
      <button type="submit" class="btn">Upload & embed</button>
    </form>
  </div>

  <div class="section">
    <h2>Add knowledge from URL</h2>
    <form method="POST" action="/admin/bots/{{ bot.id }}/upload-url" class="upload">
      <input type="url" name="url" placeholder="https://example.com/article" required />
      <input type="text" name="url_title" placeholder="Title (optional)" />
      <button type="submit" class="btn">Fetch & embed</button>
    </form>
  </div>

  <div class="section">
    <h2>Knowledge base ({{ documents|length }} documents)</h2>
    {% if documents %}
    <table>
      <tr><th>Title</th><th>Source</th><th>Chunks</th><th>Uploaded</th><th></th></tr>
      {% for d in documents %}
      <tr>
        <td>{{ d.title }}</td>
        <td class="muted truncate" title="{{ d.source }}">{{ d.source }}</td>
        <td>{{ d.chunk_count }}</td>
        <td class="muted">{{ d.uploaded_at.strftime('%Y-%m-%d %H:%M') }}</td>
        <td>
          <form method="POST" action="/admin/bots/{{ bot.id }}/documents/{{ d.id }}/delete"
                style="display:inline;"
                onsubmit="return confirm('Delete {{ d.title|e }} and its chunks?');">
            <button type="submit" class="btn btn-danger">Delete</button>
          </form>
        </td>
      </tr>
      {% endfor %}
    </table>
    {% else %}
    <p class="muted">No documents yet. Upload some to give this bot context.</p>
    {% endif %}
  </div>

  <div class="section">
    <h2>Recent feedback (last 50)</h2>
    {% if feedback_rows %}
    <table>
      <tr><th>When</th><th>Rating</th><th>User question</th><th>Bot reply</th><th>Comment</th></tr>
      {% for f in feedback_rows %}
      <tr>
        <td class="muted">{{ f.created_at.strftime('%m/%d %H:%M') }}</td>
        <td>{% if f.rating == 'up' %}<span class="tag-up">UP</span>{% else %}<span class="tag-down">DOWN</span>{% endif %}</td>
        <td class="truncate" title="{{ f.user_message }}">{{ f.user_message }}</td>
        <td class="truncate" title="{{ f.bot_reply }}">{{ f.bot_reply }}</td>
        <td class="truncate" title="{{ f.comment or '' }}">
          {% if f.comment %}<strong>{{ f.comment }}</strong>{% else %}<span class="muted">—</span>{% endif %}
        </td>
      </tr>
      {% endfor %}
    </table>
    {% else %}
    <p class="muted">No feedback yet.</p>
    {% endif %}
  </div>
</div>
</body></html>"""


BOT_EDIT_HTML = r"""<!DOCTYPE html>
<html><head><title>Edit: {{ bot.name }}</title>
<style>""" + ADMIN_CSS + r"""</style></head><body>
<header><h1>J3P Bot Platform</h1>
  <nav><a href="/admin/bots/{{ bot.id }}">← Back to bot</a></nav>
</header>
<div class="container">
  <div class="section">
    <h2>Edit bot settings</h2>
    {% with messages = get_flashed_messages(with_categories=true) %}
      {% for category, msg in messages %}<div class="flash {{ category }}">{{ msg }}</div>{% endfor %}
    {% endwith %}
    <form method="POST">
      <div class="form-grid">
        <div class="form-row"><label>Name</label>
          <input type="text" name="name" value="{{ bot.name }}" required /></div>
        <div class="form-row"><label>Slug</label>
          <input type="text" name="slug" value="{{ bot.slug }}" required pattern="[a-z0-9-]+" /></div>
      </div>
      <div class="form-row"><label>Tagline</label>
        <input type="text" name="tagline" value="{{ bot.tagline or '' }}" /></div>
      <div class="form-row"><label>Opening message</label>
        <textarea name="opening_message">{{ bot.opening_message or '' }}</textarea></div>
      <div class="form-row"><label>Input placeholder</label>
        <input type="text" name="placeholder" value="{{ bot.placeholder or '' }}" /></div>
      <div class="form-row"><label>System prompt</label>
        <textarea name="system_prompt" required style="min-height: 240px;">{{ bot.system_prompt }}</textarea></div>
      <div class="form-row"><label>Scope description</label>
        <textarea name="scope_description">{{ bot.scope_description or '' }}</textarea></div>
      <div class="form-grid">
        <div class="form-row"><label>Scheduling URL</label>
          <input type="url" name="scheduling_url" value="{{ bot.scheduling_url or '' }}" /></div>
        <div class="form-row"><label>Logo URL</label>
          <input type="url" name="logo_url" value="{{ bot.logo_url or '' }}" /></div>
      </div>
      <div class="form-row"><label>Footer disclaimer</label>
        <input type="text" name="footer_disclaimer" value="{{ bot.footer_disclaimer or '' }}" /></div>
      <div class="form-grid">
        <div class="form-row"><label>Navy</label>
          <input type="text" name="brand_navy" value="{{ bot.brand_navy }}" /></div>
        <div class="form-row"><label>Gold</label>
          <input type="text" name="brand_gold" value="{{ bot.brand_gold }}" /></div>
        <div class="form-row"><label>Paper</label>
          <input type="text" name="brand_paper" value="{{ bot.brand_paper }}" /></div>
        <div class="form-row"><label>Rust</label>
          <input type="text" name="brand_rust" value="{{ bot.brand_rust }}" /></div>
      </div>
      <div class="form-grid">
        <div class="form-row"><label>Model</label>
          <input type="text" name="model" value="{{ bot.model }}" /></div>
        <div class="form-row"><label>Max tokens</label>
          <input type="number" name="max_tokens" value="{{ bot.max_tokens }}" min="100" max="8000" /></div>
        <div class="form-row"><label>RAG top K</label>
          <input type="number" name="rag_top_k" value="{{ bot.rag_top_k }}" min="1" max="20" /></div>
        <div class="form-row"><label>RAG min similarity</label>
          <input type="text" name="rag_min_similarity" value="{{ bot.rag_min_similarity }}" /></div>
      </div>
      <button type="submit" class="btn">Save changes</button>
      <a href="/admin/bots/{{ bot.id }}" class="btn btn-secondary">Cancel</a>
    </form>
  </div>

  <div class="section">
    <h2>Danger zone</h2>
    <p class="muted">Deleting a bot permanently removes its knowledge base, feedback, and chunks. This cannot be undone.</p>
    <form method="POST" action="/admin/bots/{{ bot.id }}/delete"
          onsubmit="return confirm('Permanently delete {{ bot.name|e }}? This cannot be undone.');">
      <button type="submit" class="btn btn-danger">Delete this bot</button>
    </form>
  </div>
</div>
</body></html>"""

# J3P Multi-Tenant Bot Platform

A single Railway deployment hosting many client bots, each with their own URL, knowledge base, branding, and feedback.

## What this is (vs. the original single-bot version)

This is a separate codebase from your live `advisorybot` repo. It does NOT touch the existing J3P Advisor at `web-production-901d85.up.railway.app` — that keeps running unchanged while you test this new platform on a separate Railway service.

**Per-bot isolation:**
- Public bot URL: `https://your-platform.com/bots/<slug>`
- Each bot has its own knowledge base (documents and chunks tagged by `bot_id`)
- Each bot has its own feedback log
- Bots cannot see each other's data — every query is scoped by `bot_id`

**Roles:**
- `super` user — sees everything across all organizations, can create new orgs and bots
- `admin` user — sees only their own organization's bots, can create new bots within that org

## First-time setup on Railway

### 1. Create a new Railway project

Don't reuse your existing project. Create a fresh one so the existing bot stays untouched.

1. Railway → New Project → Empty Project
2. Add **Postgres** plugin (left sidebar → New → Database → PostgreSQL)
3. Add a **GitHub** service:
   - Create a new GitHub repo (e.g. `j3pteam/bot-platform`)
   - Upload the files in this folder
   - In Railway, New Service → GitHub Repo → pick the repo

### 2. Set environment variables

On the GitHub service → Variables tab, add:

```
ANTHROPIC_API_KEY        sk-ant-...
VOYAGE_API_KEY           pa-...
DATABASE_URL             ${{Postgres.DATABASE_URL}}    (reference variable)
FLASK_SECRET_KEY         <run: openssl rand -hex 32>
SUPER_ADMIN_EMAIL        you@j3p.health
SUPER_ADMIN_PASSWORD     <strong password, change after first login>
```

The `SUPER_ADMIN_*` variables only matter on first boot. The app creates the super-admin user if one doesn't exist yet, then ignores those values forever after.

### 3. Deploy

Railway auto-deploys on push. The schema gets initialized automatically. Check the deploy logs for:

```
Bootstrapped super-admin (id=1)
```

That's confirmation everything wired up.

### 4. First login

Visit `https://your-railway-url/admin/login` and sign in with the super-admin email/password you set.

You'll land on an empty dashboard. The first thing to do is create an organization for J3P itself, then create your first bot inside it.

## Creating a bot — the wizard flow

1. From the dashboard, click **+ New bot**
2. Fill out the form:

   **Required fields:**
   - **Name** — display name (e.g. "J3P Advisor")
   - **Slug** — URL-safe identifier (e.g. "j3p-advisor"). Bot lives at `/bots/j3p-advisor`.
   - **System prompt** — the full personality + rules instruction for Claude

   **Strongly recommended:**
   - **Tagline** — shown in the header next to the logo
   - **Opening message** — the first message users see (e.g. "Hello, welcome to your session.")
   - **Scope description** — short phrase like "leadership, team dynamics, executive coaching" — used by the off-topic refusal logic
   - **Scheduling URL** — link in footer for users to book a real session
   - **Footer disclaimer** — small print

   **Optional:**
   - **Logo URL** — public URL to a PNG/JPG (host on Imgur, your website, or Cloudinary)
   - **Brand colors** — navy/gold/paper/rust (hex codes, click defaults to keep J3P palette)
   - **Model, max tokens, RAG settings** — leave defaults unless you have a reason

3. Click **Create bot**
4. You land on the bot management page

## Loading the knowledge base

On the bot management page:

- **Upload a file** — PDF, DOCX, TXT, or MD up to 25 MB
- **Add a URL** — paste an article link, the main text gets extracted and embedded

Each upload chunks the text, sends each chunk to Voyage to get an embedding, and stores everything in Postgres tagged with the bot's ID. The bot only retrieves chunks tagged with its own ID — no cross-bot bleed.

## Sharing a bot with users

Just send users the URL: `https://your-platform.com/bots/<slug>`

No login required for end users — the bot is public.

## Off-topic refusal

Every bot inherits a strict scope guard:

> *"You answer ONLY questions related to: [scope description]. If asked about anything else, decline politely and redirect."*

You don't need to write that into the system prompt yourself — the platform adds it automatically based on the `scope_description` field. Just describe what the bot is supposed to help with in plain language.

If the scope description is empty, the bot falls back to a generic "this is outside what I'm here to help with" refusal.

## Adding a second org / external client

When you sign up a new client:

1. Sign in as super-admin
2. Click **+ New organization**
3. Fill out:
   - Org name (e.g. "Mayo Clinic Leadership")
   - Slug (e.g. "mayo-leadership")
   - First admin user's email + password
4. Click Create
5. Share the admin login credentials with the client

The client signs in at `/admin/login` and sees only their own bots. They can create new bots under their org, upload their own knowledge bases, and see their own feedback. They cannot see anything from J3P or other orgs.

## Migrating your existing J3P Advisor

You have two options:

**Option A — Run both side by side**
Keep the existing `advisorybot` deployment live for your current users. Build out the platform separately, test with one or two bots, then point your Squarespace embed at the new platform when you're ready.

**Option B — Migrate in place**
Create a bot in the platform with slug "j3p-advisor", paste in the existing system prompt, re-upload the same documents, and update the Squarespace iframe to the new URL. Then shut down the old deployment.

I'd recommend Option A for the first few weeks until you trust the platform.

## File structure

```
app.py                — Flask routes (chat, admin, knowledge base, feedback)
database.py           — Postgres helpers, all queries scoped by bot_id
embeddings.py         — Voyage embeddings + chunking + URL fetch
templates_bot.py      — Public chat page HTML (re-themed per bot)
templates_admin.py    — Admin dashboard HTML
requirements.txt      — Python dependencies
Procfile              — Gunicorn startup
railway.json          — Health check config
runtime.txt           — Python 3.11
```

## What's NOT in Phase 1 (planned for Phase 2/3)

- Logo file uploads (currently you paste a URL — host the image elsewhere)
- Bot-level analytics dashboard (charts, time-series)
- Org rollup view (cross-bot stats for super-admin)
- User management within org (currently you only create 1 admin per org)
- Custom domains per bot (currently all share the platform's domain)
- Conversation history export (only feedback exports right now)
- A/B testing different system prompts
- Public API for chat (currently only the browser UI)

These are all doable in later phases. Tell me which matter most.

## Sanity checks after first deploy

After you create your first bot:

1. Visit `/health` — should return `{"status":"ok","db_enabled":true,"embeddings_enabled":true}`
2. Visit `/bots/<your-slug>` — should show the chat UI with your branding
3. Send a message → should get a reply
4. Click thumbs down → comment box should appear
5. Type a comment, submit → goes back to admin to verify it appears
6. Upload a document → should appear in knowledge base list
7. Ask a question relevant to the document → reply should use that context

If any of those fail, check Deploy Logs in Railway for the error and tell me what it says.

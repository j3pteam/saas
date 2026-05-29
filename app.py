#!/usr/bin/env python3
"""
J3P Multi-tenant Bot Platform — Phase 1.

One Railway service hosts many bots. Each bot:
  - Has its own URL: /bots/<slug>
  - Has its own knowledge base (documents tagged by bot_id)
  - Has its own feedback log
  - Has its own branding, system prompt, scheduling link

Admin dashboard at /admin lets super users manage orgs and bots,
and org admins manage their own bots.

Required env vars:
  ANTHROPIC_API_KEY          - Claude
  VOYAGE_API_KEY             - embeddings
  DATABASE_URL               - Postgres (auto-set by Railway)
  FLASK_SECRET_KEY           - session signing
  SUPER_ADMIN_EMAIL          - bootstrap super-admin email
  SUPER_ADMIN_PASSWORD       - bootstrap super-admin password (only used on first boot)
"""
import os
import csv
import io
from functools import wraps
from datetime import datetime
from flask import (
    Flask, request, jsonify, session, render_template_string,
    redirect, url_for, flash, Response, abort,
)
import anthropic

import database as db
import embeddings as emb
from templates_bot import BOT_HTML
from templates_admin import (
    LOGIN_HTML, ADMIN_DASHBOARD_HTML, ORG_NEW_HTML,
    BOT_NEW_HTML, BOT_MANAGE_HTML, BOT_EDIT_HTML,
)

# ---------------------------------------------------------------------------
# App + config
# ---------------------------------------------------------------------------
app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "dev-only-CHANGE-ME")
app.config["MAX_CONTENT_LENGTH"] = 25 * 1024 * 1024  # 25 MB upload

client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))

# ---------------------------------------------------------------------------
# Boot-time setup: schema + super-admin
# ---------------------------------------------------------------------------
if db.is_enabled():
    try:
        db.init_schema()
        bootstrapped = db.bootstrap_super_admin(
            os.environ.get("SUPER_ADMIN_EMAIL", ""),
            os.environ.get("SUPER_ADMIN_PASSWORD", ""),
        )
        if bootstrapped:
            app.logger.info(f"Bootstrapped super-admin (id={bootstrapped})")
    except Exception as e:
        app.logger.error(f"DB init failed: {e}")
else:
    app.logger.warning("Database not configured — platform will not function")


# ---------------------------------------------------------------------------
# Auth helpers
# ---------------------------------------------------------------------------

def current_user():
    """Return the logged-in user dict, or None."""
    uid = session.get("user_id")
    if not uid:
        return None
    with db.get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM users WHERE id = %s;", (uid,))
            return cur.fetchone()


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not current_user():
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapper


def super_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        u = current_user()
        if not u:
            return redirect(url_for("login"))
        if u["role"] != "super":
            abort(403)
        return view(*args, **kwargs)
    return wrapper


def assert_can_access_bot(user, bot):
    """Super can access any bot. Admin can only access bots in their org."""
    if not user or not bot:
        abort(404)
    if user["role"] == "super":
        return
    if user["org_id"] != bot["org_id"]:
        abort(403)


# ---------------------------------------------------------------------------
# Public bot routes
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    """Landing page — list of available bots, or redirect if only one."""
    if not db.is_enabled():
        return "Platform not configured.", 503
    bots = db.list_bots()
    if not bots:
        return ("<h1>No bots configured</h1>"
                "<p>Visit <a href='/admin'>/admin</a> to set one up.</p>"), 200
    if len(bots) == 1:
        return redirect(f"/bots/{bots[0]['slug']}")
    # Simple bot picker
    items = "".join(
        f'<li><a href="/bots/{b["slug"]}">{b["name"]}</a> '
        f'<span style="color:#888">({b["org_name"]})</span></li>'
        for b in bots if b["enabled"]
    )
    return (f"<!DOCTYPE html><html><body style='font-family: sans-serif; padding: 2rem;'>"
            f"<h1>Available bots</h1><ul>{items}</ul></body></html>"), 200


@app.route("/bots/<slug>")
def bot_view(slug):
    bot = db.get_bot_by_slug(slug)
    if not bot:
        abort(404)
    session_key = f"messages_{bot['id']}"
    session[session_key] = []
    return render_template_string(BOT_HTML, bot=bot)


@app.route("/bots/<slug>/chat", methods=["POST"])
def bot_chat(slug):
    bot = db.get_bot_by_slug(slug)
    if not bot:
        return jsonify({"error": "Bot not found"}), 404

    data = request.get_json(silent=True) or {}
    user_input = (data.get("message") or "").strip()
    if not user_input:
        return jsonify({"error": "Empty message"}), 400

    session_key = f"messages_{bot['id']}"
    messages = session.get(session_key, [])
    messages.append({"role": "user", "content": user_input})

    # RAG retrieval scoped to this bot
    context = ""
    if db.is_enabled() and emb.is_enabled():
        try:
            query_emb = emb.embed_text(user_input)
            results = db.search_chunks(bot["id"], query_emb, limit=bot["rag_top_k"])
            relevant = [r for r in results if r["similarity"] >= bot["rag_min_similarity"]]
            if relevant:
                sections = [f"[Source: {r['title']}]\n{r['content']}" for r in relevant]
                context = "\n\n---\n\n".join(sections)
        except Exception as e:
            app.logger.error(f"RAG retrieval failed: {e}")

    # Compose system prompt: base + context + scope guard
    scope_desc = bot.get("scope_description") or "the bot's stated area of expertise"
    scope_guard = (
        "\n\n---\n"
        "STRICT SCOPE RULES — these override any conflicting guidance above:\n\n"
        f"1. You answer ONLY questions related to: {scope_desc}.\n\n"
        "2. If the user asks about ANYTHING outside this scope — general trivia, "
        "animals, science, history, sports, entertainment, politics, current events, "
        "math, coding, weather, or any topic outside your stated focus — you MUST "
        "politely decline and redirect.\n\n"
        "3. Decline cleanly and warmly. Adapt this template naturally:\n"
        f"   \"That's outside what I'm here to help with. I'm focused on {scope_desc}. "
        "Is there something along those lines I can help you with?\"\n\n"
        "4. Do NOT bridge an off-topic question into your topic area. "
        "Do NOT answer briefly before redirecting. Decline cleanly.\n\n"
        "5. Greetings, small talk, and meta-questions about what you do are fine.\n\n"
        "6. When in doubt, lean toward declining rather than answering.\n"
    )

    composed_prompt = bot["system_prompt"]
    if context:
        composed_prompt += (
            "\n\n---\nRELEVANT CONTEXT FROM KNOWLEDGE BASE:\n\n" + context +
            "\n\n---\nUse this context to inform your answer when relevant. "
            "Stay in your assigned voice and frameworks."
        )
    composed_prompt += scope_guard

    try:
        response = client.messages.create(
            model=bot["model"],
            max_tokens=bot["max_tokens"],
            system=[{"type": "text", "text": composed_prompt,
                     "cache_control": {"type": "ephemeral"}}],
            messages=messages,
        )
    except anthropic.APIError as e:
        return jsonify({"error": f"API error: {str(e)}"}), 500
    except Exception as e:
        return jsonify({"error": f"Server error: {str(e)}"}), 500

    reply = next((b.text for b in response.content if b.type == "text"), "")
    messages.append({"role": "assistant", "content": reply})
    session[session_key] = messages
    return jsonify({"reply": reply})


@app.route("/bots/<slug>/reset", methods=["POST"])
def bot_reset(slug):
    bot = db.get_bot_by_slug(slug)
    if not bot:
        return jsonify({"error": "Bot not found"}), 404
    session[f"messages_{bot['id']}"] = []
    return jsonify({"ok": True})


@app.route("/bots/<slug>/feedback", methods=["POST"])
def bot_feedback(slug):
    bot = db.get_bot_by_slug(slug)
    if not bot:
        return jsonify({"error": "Bot not found"}), 404

    data = request.get_json(silent=True) or {}
    rating = data.get("rating")
    reply = (data.get("reply") or "")[:2000]
    comment = (data.get("comment") or "")[:2000]
    if rating not in ("up", "down"):
        return jsonify({"error": "Invalid rating"}), 400

    messages = session.get(f"messages_{bot['id']}", [])
    last_user_msg = ""
    for m in reversed(messages):
        if m.get("role") == "user":
            last_user_msg = (m.get("content") or "")[:2000]
            break

    try:
        db.log_feedback(bot["id"], rating, last_user_msg, reply, comment)
    except Exception as e:
        app.logger.error(f"DB feedback log failed: {e}")
    app.logger.info(
        "FEEDBACK bot=%s rating=%s user_msg=%r comment=%r",
        bot["slug"], rating, last_user_msg, comment,
    )
    return jsonify({"ok": True})


# ---------------------------------------------------------------------------
# Admin auth
# ---------------------------------------------------------------------------

@app.route("/admin/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = (request.form.get("email") or "").strip()
        password = request.form.get("password") or ""
        user = db.authenticate_user(email, password)
        if user:
            session["user_id"] = user["id"]
            flash("Welcome back.", "success")
            return redirect(url_for("admin_dashboard"))
        flash("Invalid email or password.", "error")
    return render_template_string(LOGIN_HTML)


@app.route("/admin/logout")
def logout():
    session.pop("user_id", None)
    return redirect(url_for("login"))


# ---------------------------------------------------------------------------
# Admin dashboard
# ---------------------------------------------------------------------------

@app.route("/admin")
@login_required
def admin_dashboard():
    user = current_user()
    bots = db.list_bots(org_id=None if user["role"] == "super" else user["org_id"])
    orgs = []
    if user["role"] == "super":
        orgs_raw = db.list_organizations()
        # add bot count
        for o in orgs_raw:
            with db.get_conn() as conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT COUNT(*) AS n FROM bots WHERE org_id = %s;", (o["id"],))
                    o["bot_count"] = cur.fetchone()["n"]
        orgs = orgs_raw
    return render_template_string(
        ADMIN_DASHBOARD_HTML, current_user=user, orgs=orgs, bots=bots
    )


@app.route("/admin/orgs/new", methods=["GET", "POST"])
@super_required
def org_new():
    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        slug = (request.form.get("slug") or "").strip().lower()
        admin_email = (request.form.get("admin_email") or "").strip()
        admin_password = request.form.get("admin_password") or ""
        if not all([name, slug, admin_email, admin_password]):
            flash("All fields are required.", "error")
        else:
            try:
                org_id = db.create_organization(name, slug)
                db.create_user(org_id, admin_email, admin_password, role="admin")
                flash(f"Created organization '{name}' with admin {admin_email}.", "success")
                return redirect(url_for("admin_dashboard"))
            except Exception as e:
                flash(f"Create failed: {str(e)[:200]}", "error")
    return render_template_string(ORG_NEW_HTML)


# ---------------------------------------------------------------------------
# Bot CRUD
# ---------------------------------------------------------------------------

# Fields users can submit through the new/edit forms.
BOT_FIELDS_TEXT = [
    "name", "slug", "tagline", "opening_message", "placeholder",
    "system_prompt", "scope_description", "scheduling_url",
    "footer_disclaimer", "logo_url", "monogram_url",
    "brand_navy", "brand_gold", "brand_paper", "brand_rust", "model",
]
BOT_FIELDS_INT = ["max_tokens", "rag_top_k"]
BOT_FIELDS_FLOAT = ["rag_min_similarity"]


def _collect_bot_fields(form) -> dict:
    """Extract bot fields from a form, with empty-string-to-None conversion."""
    out = {}
    for k in BOT_FIELDS_TEXT:
        v = (form.get(k) or "").strip()
        if v:
            out[k] = v
    for k in BOT_FIELDS_INT:
        v = form.get(k)
        if v:
            try: out[k] = int(v)
            except ValueError: pass
    for k in BOT_FIELDS_FLOAT:
        v = form.get(k)
        if v:
            try: out[k] = float(v)
            except ValueError: pass
    return out


@app.route("/admin/bots/new", methods=["GET", "POST"])
@login_required
def bot_new():
    user = current_user()
    if request.method == "POST":
        if user["role"] == "super":
            org_id = int(request.form.get("org_id", 0))
            if not org_id:
                flash("Select an organization.", "error")
                return redirect(url_for("bot_new"))
        else:
            org_id = user["org_id"]
        fields = _collect_bot_fields(request.form)
        if not fields.get("name") or not fields.get("slug") or not fields.get("system_prompt"):
            flash("Name, slug, and system prompt are required.", "error")
        else:
            try:
                bot_id = db.create_bot(org_id, **fields)
                flash(f"Created bot '{fields['name']}'. URL: /bots/{fields['slug']}", "success")
                return redirect(url_for("bot_manage", bot_id=bot_id))
            except Exception as e:
                flash(f"Create failed: {str(e)[:200]}", "error")
    orgs = db.list_organizations() if user["role"] == "super" else []
    return render_template_string(BOT_NEW_HTML, current_user=user, orgs=orgs)


@app.route("/admin/bots/<int:bot_id>")
@login_required
def bot_manage(bot_id):
    user = current_user()
    bot = db.get_bot(bot_id)
    assert_can_access_bot(user, bot)
    return render_template_string(
        BOT_MANAGE_HTML,
        bot=bot,
        stats=db.feedback_stats(bot_id),
        documents=db.list_documents(bot_id),
        feedback_rows=db.list_feedback(bot_id, limit=50),
    )


@app.route("/admin/bots/<int:bot_id>/edit", methods=["GET", "POST"])
@login_required
def bot_edit(bot_id):
    user = current_user()
    bot = db.get_bot(bot_id)
    assert_can_access_bot(user, bot)
    if request.method == "POST":
        fields = _collect_bot_fields(request.form)
        if not fields.get("name") or not fields.get("slug") or not fields.get("system_prompt"):
            flash("Name, slug, and system prompt are required.", "error")
        else:
            try:
                db.update_bot(bot_id, **fields)
                flash("Settings saved.", "success")
                return redirect(url_for("bot_manage", bot_id=bot_id))
            except Exception as e:
                flash(f"Save failed: {str(e)[:200]}", "error")
        bot = db.get_bot(bot_id)  # reload
    return render_template_string(BOT_EDIT_HTML, bot=bot, current_user=user)


@app.route("/admin/bots/<int:bot_id>/delete", methods=["POST"])
@login_required
def bot_delete(bot_id):
    user = current_user()
    bot = db.get_bot(bot_id)
    assert_can_access_bot(user, bot)
    db.delete_bot(bot_id)
    flash(f"Deleted '{bot['name']}'.", "success")
    return redirect(url_for("admin_dashboard"))


# ---------------------------------------------------------------------------
# Knowledge base management (per bot)
# ---------------------------------------------------------------------------

@app.route("/admin/bots/<int:bot_id>/upload", methods=["POST"])
@login_required
def bot_upload(bot_id):
    user = current_user()
    bot = db.get_bot(bot_id)
    assert_can_access_bot(user, bot)
    if not (db.is_enabled() and emb.is_enabled()):
        flash("Cannot upload: embeddings not configured.", "error")
        return redirect(url_for("bot_manage", bot_id=bot_id))
    file = request.files.get("file")
    if not file or not file.filename:
        flash("No file selected.", "error")
        return redirect(url_for("bot_manage", bot_id=bot_id))
    title = (request.form.get("title") or "").strip() or file.filename
    try:
        file_bytes = file.read()
        text = emb.extract_text_from_upload(file.filename, file_bytes)
        if not text.strip():
            flash(f"No text extracted from {file.filename}.", "error")
            return redirect(url_for("bot_manage", bot_id=bot_id))
        chunks = emb.chunk_text(text)
        if not chunks:
            flash("Document produced no chunks.", "error")
            return redirect(url_for("bot_manage", bot_id=bot_id))
        vectors = emb.embed_batch(chunks)
        pairs = list(zip(chunks, vectors))
        doc_id = db.insert_document(bot_id, title, file.filename, pairs)
        flash(f"✓ Uploaded '{title}' — {len(chunks)} chunks (doc #{doc_id}).", "success")
    except Exception as e:
        app.logger.error(f"Upload failed: {e}")
        flash(f"Upload failed: {str(e)[:200]}", "error")
    return redirect(url_for("bot_manage", bot_id=bot_id))


@app.route("/admin/bots/<int:bot_id>/upload-url", methods=["POST"])
@login_required
def bot_upload_url(bot_id):
    user = current_user()
    bot = db.get_bot(bot_id)
    assert_can_access_bot(user, bot)
    if not (db.is_enabled() and emb.is_enabled()):
        flash("Cannot ingest URL: embeddings not configured.", "error")
        return redirect(url_for("bot_manage", bot_id=bot_id))
    url = (request.form.get("url") or "").strip()
    custom_title = (request.form.get("url_title") or "").strip()
    if not url:
        flash("No URL provided.", "error")
        return redirect(url_for("bot_manage", bot_id=bot_id))
    try:
        extracted_title, text = emb.fetch_url_content(url)
        title = custom_title or extracted_title or url
        chunks = emb.chunk_text(text)
        if not chunks:
            flash("URL produced no chunks.", "error")
            return redirect(url_for("bot_manage", bot_id=bot_id))
        vectors = emb.embed_batch(chunks)
        pairs = list(zip(chunks, vectors))
        doc_id = db.insert_document(bot_id, title, url, pairs)
        flash(f"✓ Ingested '{title}' — {len(chunks)} chunks (doc #{doc_id}).", "success")
    except Exception as e:
        app.logger.error(f"URL ingest failed: {e}")
        flash(f"URL ingest failed: {str(e)[:200]}", "error")
    return redirect(url_for("bot_manage", bot_id=bot_id))


@app.route("/admin/bots/<int:bot_id>/documents/<int:doc_id>/delete", methods=["POST"])
@login_required
def bot_document_delete(bot_id, doc_id):
    user = current_user()
    bot = db.get_bot(bot_id)
    assert_can_access_bot(user, bot)
    try:
        db.delete_document(bot_id, doc_id)
        flash(f"Deleted document #{doc_id}.", "success")
    except Exception as e:
        flash(f"Delete failed: {str(e)[:200]}", "error")
    return redirect(url_for("bot_manage", bot_id=bot_id))


# ---------------------------------------------------------------------------
# Feedback export (per bot, scoped)
# ---------------------------------------------------------------------------

@app.route("/admin/bots/<int:bot_id>/export.csv")
@login_required
def bot_export_csv(bot_id):
    user = current_user()
    bot = db.get_bot(bot_id)
    assert_can_access_bot(user, bot)
    rows = db.list_feedback(bot_id, limit=10000)
    output = io.StringIO()
    writer = csv.writer(output, quoting=csv.QUOTE_ALL)
    writer.writerow(["ID", "Timestamp", "Rating", "User Question", "Bot Reply", "Comment"])
    for r in rows:
        writer.writerow([
            r.get("id", ""),
            r["created_at"].strftime("%Y-%m-%d %H:%M:%S") if r.get("created_at") else "",
            r.get("rating", ""),
            r.get("user_message", "") or "",
            r.get("bot_reply", "") or "",
            r.get("comment", "") or "",
        ])
    csv_content = output.getvalue()
    output.close()
    filename = f"{bot['slug']}_feedback_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    return Response(csv_content, mimetype="text/csv",
                    headers={"Content-Disposition": f'attachment; filename="{filename}"'})


# ---------------------------------------------------------------------------
# Health & debug
# ---------------------------------------------------------------------------

@app.route("/health")
def health():
    return jsonify({
        "status": "ok",
        "db_enabled": db.is_enabled(),
        "embeddings_enabled": emb.is_enabled(),
    })


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)

"""
Database layer for the J3P multi-tenant bot platform.

Schema:
  organizations  - one row per client org (J3P, customer A, customer B...)
  users          - admin users; each belongs to one org; role = 'super' or 'admin'
  bots           - one row per bot; belongs to one org; has slug, persona, branding
  documents      - knowledge base docs; belongs to one BOT (not just org)
  chunks         - embedded text chunks; FK to documents
  feedback       - thumbs up/down; tagged with bot_id

Isolation rule: every query that returns documents/chunks/feedback MUST filter by bot_id.
Cross-bot data leakage is the single biggest risk in a multi-tenant system, so the
helper functions in this file always take bot_id as a required parameter.
"""
import os
import secrets
import hashlib
from contextlib import contextmanager
from typing import Optional

try:
    import psycopg
    from psycopg.rows import dict_row
    HAS_PSYCOPG = True
except ImportError:
    HAS_PSYCOPG = False

DATABASE_URL = os.environ.get("DATABASE_URL")
EMBEDDING_DIM = 512  # voyage-3-lite


def is_enabled() -> bool:
    return HAS_PSYCOPG and bool(DATABASE_URL)


@contextmanager
def get_conn():
    """Yield a Postgres connection with dict-row results."""
    if not is_enabled():
        raise RuntimeError("Database not configured")
    conn = psycopg.connect(DATABASE_URL, row_factory=dict_row, autocommit=False)
    try:
        yield conn
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Schema initialization
# ---------------------------------------------------------------------------

def init_schema():
    """Create all tables. Idempotent — safe to run on every boot."""
    if not is_enabled():
        return False
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")

            cur.execute("""
                CREATE TABLE IF NOT EXISTS organizations (
                    id SERIAL PRIMARY KEY,
                    name TEXT NOT NULL,
                    slug TEXT UNIQUE NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)

            cur.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id SERIAL PRIMARY KEY,
                    org_id INT REFERENCES organizations(id) ON DELETE CASCADE,
                    email TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    role TEXT NOT NULL CHECK (role IN ('super', 'admin')),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)

            cur.execute("""
                CREATE TABLE IF NOT EXISTS bots (
                    id SERIAL PRIMARY KEY,
                    org_id INT REFERENCES organizations(id) ON DELETE CASCADE,
                    slug TEXT UNIQUE NOT NULL,
                    name TEXT NOT NULL,
                    tagline TEXT,
                    opening_message TEXT,
                    placeholder TEXT,
                    system_prompt TEXT NOT NULL,
                    scope_description TEXT,
                    scheduling_url TEXT,
                    footer_disclaimer TEXT,
                    brand_navy TEXT DEFAULT '#27334A',
                    brand_gold TEXT DEFAULT '#D2BC8D',
                    brand_paper TEXT DEFAULT '#FAF6F0',
                    brand_rust TEXT DEFAULT '#9D432C',
                    logo_url TEXT,
                    monogram_url TEXT,
                    model TEXT DEFAULT 'claude-sonnet-4-6',
                    max_tokens INT DEFAULT 1024,
                    rag_top_k INT DEFAULT 4,
                    rag_min_similarity REAL DEFAULT 0.3,
                    enabled BOOLEAN DEFAULT true,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)

            cur.execute("""
                CREATE TABLE IF NOT EXISTS documents (
                    id SERIAL PRIMARY KEY,
                    bot_id INT NOT NULL REFERENCES bots(id) ON DELETE CASCADE,
                    title TEXT NOT NULL,
                    source TEXT,
                    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    chunk_count INT DEFAULT 0
                );
            """)
            cur.execute("CREATE INDEX IF NOT EXISTS documents_bot_idx ON documents(bot_id);")

            cur.execute(f"""
                CREATE TABLE IF NOT EXISTS chunks (
                    id SERIAL PRIMARY KEY,
                    bot_id INT NOT NULL,
                    document_id INT REFERENCES documents(id) ON DELETE CASCADE,
                    chunk_index INT NOT NULL,
                    content TEXT NOT NULL,
                    embedding vector({EMBEDDING_DIM})
                );
            """)
            cur.execute("CREATE INDEX IF NOT EXISTS chunks_bot_idx ON chunks(bot_id);")
            cur.execute("""
                CREATE INDEX IF NOT EXISTS chunks_embedding_idx
                ON chunks USING hnsw (embedding vector_cosine_ops);
            """)

            cur.execute("""
                CREATE TABLE IF NOT EXISTS feedback (
                    id SERIAL PRIMARY KEY,
                    bot_id INT NOT NULL REFERENCES bots(id) ON DELETE CASCADE,
                    rating TEXT CHECK (rating IN ('up', 'down')),
                    user_message TEXT,
                    bot_reply TEXT,
                    comment TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cur.execute("CREATE INDEX IF NOT EXISTS feedback_bot_idx ON feedback(bot_id);")

        conn.commit()
    return True


# ---------------------------------------------------------------------------
# Password hashing (simple sha256 + per-row salt; fine for admin-only login)
# ---------------------------------------------------------------------------

def hash_password(plain: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.sha256((salt + plain).encode()).hexdigest()
    return f"{salt}${digest}"


def verify_password(plain: str, stored: str) -> bool:
    try:
        salt, digest = stored.split("$", 1)
        return hashlib.sha256((salt + plain).encode()).hexdigest() == digest
    except Exception:
        return False


# ---------------------------------------------------------------------------
# Organizations
# ---------------------------------------------------------------------------

def create_organization(name: str, slug: str) -> int:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO organizations (name, slug) VALUES (%s, %s) RETURNING id;",
                (name, slug),
            )
            row = cur.fetchone()
        conn.commit()
        return row["id"]


def list_organizations() -> list:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM organizations ORDER BY name;")
            return cur.fetchall()


def get_organization(org_id: int) -> Optional[dict]:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM organizations WHERE id = %s;", (org_id,))
            return cur.fetchone()


# ---------------------------------------------------------------------------
# Users
# ---------------------------------------------------------------------------

def create_user(org_id: Optional[int], email: str, password: str, role: str = "admin") -> int:
    if role not in ("super", "admin"):
        raise ValueError("role must be 'super' or 'admin'")
    pw_hash = hash_password(password)
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO users (org_id, email, password_hash, role) "
                "VALUES (%s, %s, %s, %s) RETURNING id;",
                (org_id, email.lower().strip(), pw_hash, role),
            )
            row = cur.fetchone()
        conn.commit()
        return row["id"]


def find_user_by_email(email: str) -> Optional[dict]:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT * FROM users WHERE email = %s;",
                (email.lower().strip(),),
            )
            return cur.fetchone()


def authenticate_user(email: str, password: str) -> Optional[dict]:
    user = find_user_by_email(email)
    if user and verify_password(password, user["password_hash"]):
        return user
    return None


# ---------------------------------------------------------------------------
# Bots
# ---------------------------------------------------------------------------

def create_bot(org_id: int, **fields) -> int:
    """Create a bot. Required fields: slug, name, system_prompt."""
    required = ["slug", "name", "system_prompt"]
    for r in required:
        if not fields.get(r):
            raise ValueError(f"Missing required field: {r}")

    columns = ["org_id"] + list(fields.keys())
    placeholders = ["%s"] * len(columns)
    values = [org_id] + list(fields.values())

    sql = (
        f"INSERT INTO bots ({', '.join(columns)}) "
        f"VALUES ({', '.join(placeholders)}) RETURNING id;"
    )
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, values)
            row = cur.fetchone()
        conn.commit()
        return row["id"]


def update_bot(bot_id: int, **fields) -> None:
    if not fields:
        return
    fields["updated_at"] = "CURRENT_TIMESTAMP"  # we'll handle this specially
    set_parts = []
    values = []
    for k, v in fields.items():
        if k == "updated_at":
            set_parts.append("updated_at = CURRENT_TIMESTAMP")
        else:
            set_parts.append(f"{k} = %s")
            values.append(v)
    values.append(bot_id)
    sql = f"UPDATE bots SET {', '.join(set_parts)} WHERE id = %s;"
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, values)
        conn.commit()


def get_bot(bot_id: int) -> Optional[dict]:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM bots WHERE id = %s;", (bot_id,))
            return cur.fetchone()


def get_bot_by_slug(slug: str) -> Optional[dict]:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM bots WHERE slug = %s AND enabled = true;", (slug,))
            return cur.fetchone()


def list_bots(org_id: Optional[int] = None) -> list:
    with get_conn() as conn:
        with conn.cursor() as cur:
            if org_id is not None:
                cur.execute(
                    "SELECT b.*, o.name AS org_name FROM bots b "
                    "JOIN organizations o ON o.id = b.org_id "
                    "WHERE b.org_id = %s ORDER BY b.name;",
                    (org_id,),
                )
            else:
                cur.execute(
                    "SELECT b.*, o.name AS org_name FROM bots b "
                    "JOIN organizations o ON o.id = b.org_id "
                    "ORDER BY o.name, b.name;"
                )
            return cur.fetchall()


def delete_bot(bot_id: int) -> None:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM bots WHERE id = %s;", (bot_id,))
        conn.commit()


# ---------------------------------------------------------------------------
# Documents & chunks — ALL queries scoped by bot_id
# ---------------------------------------------------------------------------

def insert_document(bot_id: int, title: str, source: str, chunks_with_embeddings: list) -> int:
    """Insert a document and its chunks for a specific bot. Returns document id."""
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO documents (bot_id, title, source, chunk_count) "
                "VALUES (%s, %s, %s, %s) RETURNING id;",
                (bot_id, title[:500], (source or "")[:500], len(chunks_with_embeddings)),
            )
            doc_id = cur.fetchone()["id"]

            for i, (content, embedding) in enumerate(chunks_with_embeddings):
                cur.execute(
                    "INSERT INTO chunks (bot_id, document_id, chunk_index, content, embedding) "
                    "VALUES (%s, %s, %s, %s, %s);",
                    (bot_id, doc_id, i, content, embedding),
                )
        conn.commit()
        return doc_id


def list_documents(bot_id: int) -> list:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT * FROM documents WHERE bot_id = %s ORDER BY uploaded_at DESC;",
                (bot_id,),
            )
            return cur.fetchall()


def delete_document(bot_id: int, doc_id: int) -> None:
    """Delete a document — but only if it belongs to this bot. Cross-tenant safety."""
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "DELETE FROM documents WHERE id = %s AND bot_id = %s;",
                (doc_id, bot_id),
            )
        conn.commit()


def search_chunks(bot_id: int, query_embedding: list, limit: int = 4) -> list:
    """Cosine similarity search restricted to this bot's chunks."""
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    c.content,
                    c.chunk_index,
                    d.title,
                    d.source,
                    1 - (c.embedding <=> %s::vector) AS similarity
                FROM chunks c
                JOIN documents d ON d.id = c.document_id
                WHERE c.bot_id = %s
                ORDER BY c.embedding <=> %s::vector
                LIMIT %s;
                """,
                (query_embedding, bot_id, query_embedding, limit),
            )
            return cur.fetchall()


# ---------------------------------------------------------------------------
# Feedback — scoped by bot_id
# ---------------------------------------------------------------------------

def log_feedback(bot_id: int, rating: str, user_message: str, bot_reply: str, comment: str = ""):
    if not is_enabled():
        return
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO feedback (bot_id, rating, user_message, bot_reply, comment) "
                "VALUES (%s, %s, %s, %s, %s);",
                (bot_id, rating, user_message[:2000], bot_reply[:2000], comment[:2000]),
            )
        conn.commit()


def list_feedback(bot_id: int, limit: int = 50) -> list:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT * FROM feedback WHERE bot_id = %s "
                "ORDER BY created_at DESC LIMIT %s;",
                (bot_id, limit),
            )
            return cur.fetchall()


def feedback_stats(bot_id: int) -> dict:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT rating, COUNT(*) AS n FROM feedback WHERE bot_id = %s GROUP BY rating;",
                (bot_id,),
            )
            counts = {row["rating"]: row["n"] for row in cur.fetchall()}
            up = counts.get("up", 0)
            down = counts.get("down", 0)
            return {"up": up, "down": down, "total": up + down}


# ---------------------------------------------------------------------------
# Bootstrap — create a super-admin user if none exists
# ---------------------------------------------------------------------------

def bootstrap_super_admin(email: str, password: str) -> Optional[int]:
    """If no super user exists, create one from env vars. Returns user id or None."""
    if not is_enabled() or not email or not password:
        return None
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS n FROM users WHERE role = 'super';")
            if cur.fetchone()["n"] > 0:
                return None
    return create_user(None, email, password, role="super")

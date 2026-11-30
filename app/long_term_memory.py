
import json
import math
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import httpx
from dotenv import load_dotenv


PROJECT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(dotenv_path=PROJECT_DIR / ".env")

DB_PATH = PROJECT_DIR / "memory" / "long_term_memory.db"

NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY")
NVIDIA_BASE_URL = os.getenv(
    "NVIDIA_BASE_URL",
    "https://integrate.api.nvidia.com/v1",
)
EMBEDDING_MODEL = os.getenv(
    "NVIDIA_EMBEDDING_MODEL",
    "nvidia/nemotron-3.5-embed-1b",
)


def embed_text(text, input_type="passage"):
    """Create an embedding using NVIDIA's embedding API."""

    if not NVIDIA_API_KEY:
        raise ValueError("NVIDIA_API_KEY is missing from the .env file.")

    if input_type not in ("passage", "query"):
        raise ValueError("input_type must be 'passage' or 'query'.")

    response = httpx.post(
        f"{NVIDIA_BASE_URL.rstrip('/')}/embeddings",
        headers={
            "Authorization": f"Bearer {NVIDIA_API_KEY}",
            "Content-Type": "application/json",
        },
        json={
            "model": EMBEDDING_MODEL,
            "input": [text],
            "input_type": input_type,
            "encoding_format": "float",
        },
        timeout=60.0,
    )

    response.raise_for_status()

    result = response.json()
    vector = result["data"][0]["embedding"]

    if not isinstance(vector, list) or not vector:
        raise ValueError("NVIDIA returned an invalid embedding.")

    return vector


def initialize_memory_db():
    """Create the memory database and add the embedding column if needed."""

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS facts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fact TEXT NOT NULL,
                category TEXT DEFAULT 'general',
                created_at TEXT NOT NULL,
                embedding TEXT
            )
            """
        )

        columns = {
            row[1]
            for row in conn.execute("PRAGMA table_info(facts)").fetchall()
        }

        if "embedding" not in columns:
            conn.execute(
                "ALTER TABLE facts ADD COLUMN embedding TEXT"
            )


def save_fact(fact, category="general"):
    """Save a fact and its embedding permanently."""

    if not isinstance(fact, str) or not fact.strip():
        return {"error": "Fact cannot be empty."}

    fact = fact.strip()

    try:
        vector = embed_text(fact, input_type="passage")
    except Exception as exc:
        return {"error": f"Could not create fact embedding: {exc}"}

    initialize_memory_db()

    created_at = datetime.now(timezone.utc).isoformat()

    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute(
            """
            INSERT INTO facts (
                fact, category, created_at, embedding
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                fact,
                category,
                created_at,
                json.dumps(vector),
            ),
        )

        fact_id = cursor.lastrowid

    return {
        "status": "saved",
        "id": fact_id,
        "fact": fact,
        "category": category,
    }


def search_facts(keyword):
    """Find saved facts containing a keyword."""

    if not isinstance(keyword, str) or not keyword.strip():
        return []

    initialize_memory_db()

    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row

        rows = conn.execute(
            """
            SELECT id, fact, category, created_at
            FROM facts
            WHERE fact LIKE ? OR category LIKE ?
            ORDER BY id DESC
            """,
            (
                f"%{keyword.strip()}%",
                f"%{keyword.strip()}%",
            ),
        ).fetchall()

    return [dict(row) for row in rows]


def cosine_similarity(vector_a, vector_b):
    """Calculate cosine similarity between two embedding vectors."""

    if len(vector_a) != len(vector_b):
        return 0.0

    dot_product = sum(
        a * b for a, b in zip(vector_a, vector_b)
    )

    magnitude_a = math.sqrt(sum(a * a for a in vector_a))
    magnitude_b = math.sqrt(sum(b * b for b in vector_b))

    if magnitude_a == 0 or magnitude_b == 0:
        return 0.0

    return dot_product / (magnitude_a * magnitude_b)


def search_similar_facts(query, limit=3):
    """Retrieve facts using semantic similarity."""

    if not isinstance(query, str) or not query.strip():
        return []

    if not isinstance(limit, int) or limit < 1:
        return []

    query_vector = embed_text(
        query.strip(),
        input_type="query",
    )

    initialize_memory_db()

    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row

        rows = conn.execute(
            """
            SELECT id, fact, category, created_at, embedding
            FROM facts
            ORDER BY id DESC
            """
        ).fetchall()

        results = []

        for row in rows:
            embedding = row["embedding"]

            # Add embeddings to older facts that were saved
            # before semantic memory was introduced.
            if not embedding:
                fact_vector = embed_text(
                    row["fact"],
                    input_type="passage",
                )

                embedding = json.dumps(fact_vector)

                conn.execute(
                    """
                    UPDATE facts
                    SET embedding = ?
                    WHERE id = ?
                    """,
                    (embedding, row["id"]),
                )

            fact_vector = json.loads(embedding)

            similarity = cosine_similarity(
                query_vector,
                fact_vector,
            )

            results.append({
                "id": row["id"],
                "fact": row["fact"],
                "category": row["category"],
                "created_at": row["created_at"],
                "similarity": similarity,
            })

    results.sort(
        key=lambda item: item["similarity"],
        reverse=True,
    )

    return results[:limit]


def get_all_facts():
    """Return all saved facts."""

    initialize_memory_db()

    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row

        rows = conn.execute(
            """
            SELECT id, fact, category, created_at
            FROM facts
            ORDER BY id DESC
            """
        ).fetchall()

    return [dict(row) for row in rows]

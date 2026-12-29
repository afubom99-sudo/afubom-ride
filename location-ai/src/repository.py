import sqlite3
from pathlib import Path

class LandmarkRepository:
    def __init__(self, db_path: str | Path):
        self.db_path = str(db_path)
        self._create_schema()

    def _connect(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _create_schema(self):
        with self._connect() as conn:
            conn.executescript("""
            CREATE TABLE IF NOT EXISTS landmarks (
                id TEXT PRIMARY KEY, name TEXT NOT NULL, neighborhood TEXT,
                category TEXT, latitude REAL, longitude REAL, description TEXT,
                verification_status TEXT, source_url TEXT, coordinate_source TEXT,
                plus_code TEXT, active INTEGER
            );
            CREATE TABLE IF NOT EXISTS aliases (
                alias_id TEXT PRIMARY KEY, landmark_id TEXT, alias TEXT,
                language TEXT, alias_status TEXT, source_url TEXT
            );
            CREATE TABLE IF NOT EXISTS pickup_points (
                pickup_point_id TEXT PRIMARY KEY, landmark_id TEXT, label TEXT,
                latitude REAL, longitude REAL, direction TEXT,
                verification_status TEXT, verified_at TEXT, verification_method TEXT
            );
            CREATE TABLE IF NOT EXISTS search_feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                query TEXT NOT NULL,
                landmark_id TEXT,
                helpful INTEGER NOT NULL,
                reviewed INTEGER DEFAULT 0,
                created_at TEXT NOT NULL
            );
            """)

    def import_landmarks(self, landmarks, aliases):
        with self._connect() as conn:
            confirmed_aliases = [tuple(row) for row in conn.execute(
                "SELECT alias_id, landmark_id, alias, language, alias_status, source_url FROM aliases WHERE alias_id LIKE 'FB-%'"
            ).fetchall()]
            conn.execute("DELETE FROM landmarks")
            conn.execute("DELETE FROM aliases")
            conn.executemany("INSERT INTO landmarks VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", [
                (r["id"], r["name"], r.get("neighborhood", ""), r["category"],
                 r.get("latitude") or None, r.get("longitude") or None, r.get("description", ""),
                 r["verification_status"], r.get("source_url", ""), r.get("coordinate_source", ""),
                 r.get("plus_code", ""), int(r.get("active", 1))) for r in landmarks
            ])
            conn.executemany("INSERT INTO aliases VALUES (?,?,?,?,?,?)", [
                (r["alias_id"], r["landmark_id"], r["alias"], r.get("language", "en"),
                 r["alias_status"], r.get("source_url", "")) for r in aliases
            ])
            conn.executemany("INSERT INTO aliases VALUES (?,?,?,?,?,?)", confirmed_aliases)

    def all_landmarks(self):
        with self._connect() as conn:
            return [dict(r) for r in conn.execute("SELECT * FROM landmarks WHERE active=1")]

    def aliases(self):
        with self._connect() as conn:
            return [dict(r) for r in conn.execute("SELECT * FROM aliases")]

    def get_landmark(self, landmark_id):
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM landmarks WHERE id=?", (landmark_id,)).fetchone()
            return dict(row) if row else None

    def list_landmarks(self, limit=100, offset=0):
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM landmarks WHERE active=1 ORDER BY id LIMIT ? OFFSET ?", (limit, offset)).fetchall()
            return [dict(r) for r in rows]

    def record_feedback(self, query: str, landmark_id: str | None, helpful: bool):
        from datetime import datetime, timezone
        from src.normalization import normalize

        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO search_feedback (query, landmark_id, helpful, reviewed, created_at) VALUES (?,?,?,?,?)",
                (normalize(query), landmark_id, int(helpful), 0, now),
            )
            if helpful and landmark_id:
                landmark = conn.execute("SELECT id FROM landmarks WHERE id=?", (landmark_id,)).fetchone()
                if landmark:
                    alias = normalize(query)
                    existing = conn.execute(
                        "SELECT alias_id FROM aliases WHERE landmark_id=? AND lower(alias)=?",
                        (landmark_id, alias),
                    ).fetchone()
                    if not existing:
                        alias_id = f"FB-{self._next_alias_number(conn)}"
                        conn.execute(
                            "INSERT INTO aliases VALUES (?,?,?,?,?,?)",
                            (alias_id, landmark_id, alias, "customer-confirmed", "confirmed", ""),
                        )

    def _next_alias_number(self, conn):
        row = conn.execute(
            "SELECT COALESCE(MAX(CAST(substr(alias_id, 4) AS INTEGER)), 0) FROM aliases WHERE alias_id LIKE 'FB-%'"
        ).fetchone()
        return int(row[0]) + 1

    def feedback_stats(self):
        with self._connect() as conn:
            return dict(conn.execute(
                "SELECT COUNT(*) AS total, SUM(helpful) AS helpful, SUM(reviewed) AS reviewed FROM search_feedback"
            ).fetchone())

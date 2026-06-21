from __future__ import annotations

import json
import sqlite3
from pathlib import Path


def get_connection(db_path: str | Path = "artifacts/eval.db") -> sqlite3.Connection:
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    return conn


def ensure_schema(conn: sqlite3.Connection) -> None:
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS eval_runs (
            run_id TEXT PRIMARY KEY,
            created_at TEXT NOT NULL,
            prompt_version TEXT NOT NULL,
            model_name TEXT NOT NULL,
            total_cases INTEGER NOT NULL,
            passed_cases INTEGER NOT NULL,
            pass_rate REAL NOT NULL,
            avg_faithfulness REAL NOT NULL,
            avg_latency_ms REAL NOT NULL,
            total_tokens INTEGER NOT NULL,
            status TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS eval_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            run_id TEXT NOT NULL,
            case_id TEXT NOT NULL,
            category TEXT NOT NULL,
            predicted_category TEXT NOT NULL,
            exact_category_match INTEGER NOT NULL,
            summary_faithfulness REAL NOT NULL,
            latency_ms REAL NOT NULL,
            total_tokens INTEGER,
            passed INTEGER NOT NULL,
            difficulty TEXT NOT NULL,
            FOREIGN KEY (run_id) REFERENCES eval_runs(run_id)
        );

        CREATE INDEX IF NOT EXISTS idx_eval_results_run ON eval_results(run_id);
        CREATE INDEX IF NOT EXISTS idx_eval_results_case ON eval_results(case_id);
    """)
    conn.commit()


def save_run(conn: sqlite3.Connection, summary: dict, results: list[dict]) -> str:
    existing = conn.execute("SELECT 1 FROM eval_runs WHERE run_id = ?", (summary["run_id"],)).fetchone()
    if existing:
        raise ValueError(f"Run '{summary['run_id']}' already exists")
    conn.execute(
        """INSERT INTO eval_runs
           (run_id, created_at, prompt_version, model_name, total_cases, passed_cases,
            pass_rate, avg_faithfulness, avg_latency_ms, total_tokens, status)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            summary["run_id"],
            summary["created_at"],
            summary["prompt_version"],
            summary["model_name"],
            summary["total_cases"],
            summary["passed_cases"],
            summary["pass_rate"],
            summary["avg_faithfulness"],
            summary["avg_latency_ms"],
            summary["total_tokens"],
            summary["status"],
        ),
    )

    for r in results:
        conn.execute(
            """INSERT INTO eval_results
               (run_id, case_id, category, predicted_category, exact_category_match,
                summary_faithfulness, latency_ms, total_tokens, passed, difficulty)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                summary["run_id"],
                r["case_id"],
                r["category"],
                r["predicted_category"],
                int(r["exact_category_match"]),
                r["summary_faithfulness"],
                r["latency_ms"],
                r["total_tokens"],
                int(r["passed"]),
                r["difficulty"],
            ),
        )

    conn.commit()
    return summary["run_id"]


def load_previous_run(conn: sqlite3.Connection) -> dict | None:
    row = conn.execute(
        "SELECT * FROM eval_runs ORDER BY created_at DESC LIMIT 1"
    ).fetchone()
    if row is None:
        return None
    run_id = row["run_id"]
    results = conn.execute(
        "SELECT * FROM eval_results WHERE run_id = ?", (run_id,)
    ).fetchall()
    return {
        "summary": dict(row),
        "results": [dict(r) for r in results],
    }

"""Lightweight SQLite persistence for test runs and structured Sarvam feedback exports."""

from __future__ import annotations

import csv
import io
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DB_PATH = Path(__file__).parent / "gauntlet_feedback.db"


def _conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with _conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                language_code TEXT NOT NULL,
                speaker TEXT NOT NULL,
                script TEXT NOT NULL,
                pro_request_id TEXT,
                pro_warnings TEXT,
                pro_latency_ms INTEGER,
                flash_latency_ms INTEGER,
                emotion_landed TEXT,
                tag_spoken_aloud TEXT,
                pronunciation_ok TEXT,
                fade_noticeable TEXT,
                winner TEXT,
                notes TEXT
            )
            """
        )
        conn.commit()


def insert_feedback(entry: dict[str, Any]) -> int:
    now = datetime.now(timezone.utc).isoformat()
    with _conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO feedback (
                created_at, language_code, speaker, script,
                pro_request_id, pro_warnings, pro_latency_ms, flash_latency_ms,
                emotion_landed, tag_spoken_aloud, pronunciation_ok, fade_noticeable,
                winner, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                now,
                entry.get("language_code", ""),
                entry.get("speaker", ""),
                entry.get("script", ""),
                entry.get("pro_request_id", ""),
                json.dumps(entry.get("pro_warnings", []), ensure_ascii=False),
                entry.get("pro_latency_ms", 0),
                entry.get("flash_latency_ms", 0),
                entry.get("emotion_landed", "yes"),
                entry.get("tag_spoken_aloud", "no"),
                entry.get("pronunciation_ok", "yes"),
                entry.get("fade_noticeable", "no"),
                entry.get("winner", "pro"),
                entry.get("notes", ""),
            ),
        )
        conn.commit()
        return int(cur.lastrowid)


def list_feedback(limit: int = 200) -> list[dict[str, Any]]:
    with _conn() as conn:
        rows = conn.execute(
            "SELECT * FROM feedback ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    results = []
    for r in rows:
        item = dict(r)
        try:
            item["pro_warnings"] = json.loads(item["pro_warnings"] or "[]")
        except Exception:
            item["pro_warnings"] = []
        results.append(item)
    return results


def export_markdown() -> str:
    rows = list_feedback(500)
    lines = [
        "# BhashaGauntlet — Beta TTS Product Feedback Report",
        "",
        f"Total logged evaluations: **{len(rows)}**",
        "",
    ]
    if not rows:
        lines.append("_No feedback logged yet._")
        return "\n".join(lines)

    pro_wins = sum(1 for r in rows if r["winner"] == "pro")
    tag_spoken = sum(1 for r in rows if r["tag_spoken_aloud"] == "yes")
    fade_seen = sum(1 for r in rows if r["fade_noticeable"] == "yes")
    lines += [
        f"- **Pro preferred:** {pro_wins}/{len(rows)}",
        f"- **Tag read aloud bugs:** {tag_spoken}",
        f"- **Emotion fade observed:** {fade_seen}",
        "",
        "| # | Lang | Voice | Request ID | Winner | Emotion | Tag Spoken? | Fade? | Latency (Pro/Flash) | Warnings | Notes |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        warn_str = "; ".join(r["pro_warnings"]) if r["pro_warnings"] else "none"
        notes = (r["notes"] or "").replace("\n", " ").replace("|", "/")
        lines.append(
            f"| {r['id']} | `{r['language_code']}` | `{r['speaker']}` | `{r['pro_request_id'] or '-'}` | "
            f"{r['winner']} | {r['emotion_landed']} | {r['tag_spoken_aloud']} | {r['fade_noticeable']} | "
            f"{r['pro_latency_ms']}ms / {r['flash_latency_ms']}ms | {warn_str} | {notes} |"
        )
    return "\n".join(lines)


def export_csv() -> str:
    rows = list_feedback(500)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "id",
            "created_at",
            "language_code",
            "speaker",
            "script",
            "pro_request_id",
            "pro_warnings",
            "pro_latency_ms",
            "flash_latency_ms",
            "emotion_landed",
            "tag_spoken_aloud",
            "pronunciation_ok",
            "fade_noticeable",
            "winner",
            "notes",
        ]
    )
    for r in rows:
        writer.writerow(
            [
                r["id"],
                r["created_at"],
                r["language_code"],
                r["speaker"],
                r["script"],
                r["pro_request_id"],
                "; ".join(r["pro_warnings"]),
                r["pro_latency_ms"],
                r["flash_latency_ms"],
                r["emotion_landed"],
                r["tag_spoken_aloud"],
                r["pronunciation_ok"],
                r["fade_noticeable"],
                r["winner"],
                r["notes"],
            ]
        )
    return buf.getvalue()

"""StudyMate AI MCP server.

The model in the ChatGPT conversation handles question understanding and reasoning.
These tools provide user-controlled course-note search and mistake tracking.
"""
from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP

APP_DIR = Path(os.environ.get("STUDYMATE_DATA_DIR", ".studymate"))
APP_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = APP_DIR / "studymate.sqlite3"
NOTES_DIR = Path(os.environ.get("STUDYMATE_NOTES_DIR", "course_notes"))

mcp = FastMCP("StudyMate AI")


def db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS mistakes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                question TEXT NOT NULL,
                answer TEXT NOT NULL,
                explanation TEXT NOT NULL DEFAULT '',
                subject TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)


@mcp.tool()
def search_course_notes(query: str, max_results: int = 5) -> str:
    """Search plain-text/Markdown course materials in the configured notes folder."""
    if not query.strip():
        return "请提供检索关键词。"
    if not NOTES_DIR.exists():
        return "尚未配置课程资料目录。请将你有权使用的 .txt 或 .md 资料放入 course_notes/。"
    terms = [x.lower() for x in query.split() if x.strip()]
    hits: list[tuple[int, str, str]] = []
    for path in NOTES_DIR.rglob("*"):
        if path.suffix.lower() not in {".txt", ".md"} or not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        lower = text.lower()
        score = sum(lower.count(term) for term in terms)
        if score:
            hits.append((score, str(path), text[:12000]))
    hits.sort(reverse=True)
    if not hits:
        return "课程资料中没有找到匹配内容。"
    limit = max(1, min(max_results, 10))
    return "\n\n".join(
        f"资料：{name}（匹配度：{score}）\n{body[:3500]}"
        for score, name, body in hits[:limit]
    )


@mcp.tool()
def save_mistake(
    question: str,
    answer: str,
    explanation: str = "",
    subject: str = "",
) -> str:
    """Save a mistake after the learner has checked the answer."""
    if not question.strip() or not answer.strip():
        return "题目和答案不能为空。"
    with db() as conn:
        cur = conn.execute(
            "INSERT INTO mistakes(question, answer, explanation, subject) VALUES (?, ?, ?, ?)",
            (question.strip(), answer.strip(), explanation.strip(), subject.strip()),
        )
        mistake_id = cur.lastrowid
    return f"已保存错题，编号：{mistake_id}。"


@mcp.tool()
def list_mistakes(subject: str = "", limit: int = 20) -> str:
    """List saved mistakes, optionally filtered by subject."""
    limit = max(1, min(limit, 100))
    with db() as conn:
        if subject.strip():
            rows = conn.execute(
                "SELECT id, question, answer, explanation, subject, created_at "
                "FROM mistakes WHERE subject LIKE ? ORDER BY id DESC LIMIT ?",
                (f"%{subject.strip()}%", limit),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT id, question, answer, explanation, subject, created_at "
                "FROM mistakes ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
    if not rows:
        return "目前没有错题记录。"
    return json.dumps([dict(row) for row in rows], ensure_ascii=False, indent=2)


init_db()

if __name__ == "__main__":
    mcp.run()

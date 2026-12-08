"""StudyMate AI: a small, user-controlled MCP service for study materials.

ChatGPT handles image understanding and answer reasoning in the conversation.
This server exposes note search and mistake-book tools; it does not automate
Chaoxing, access another app's screen, or submit answers.
"""
from __future__ import annotations

import hmac
import json
import os
import re
import sqlite3
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP

APP_DIR = Path(os.environ.get("STUDYMATE_DATA_DIR", ".studymate")).expanduser()
APP_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = Path(os.environ.get("STUDYMATE_DB_PATH", str(APP_DIR / "studymate.sqlite3"))).expanduser()
DB_PATH.parent.mkdir(parents=True, exist_ok=True)
NOTES_DIR = Path(os.environ.get("STUDYMATE_NOTES_DIR", "course_notes")).expanduser()
TRANSPORT = os.environ.get("STUDYMATE_TRANSPORT", "stdio").lower()
HOST = os.environ.get("HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", os.environ.get("STUDYMATE_PORT", "8000")))
ACCESS_TOKEN = os.environ.get("STUDYMATE_ACCESS_TOKEN", "").strip()

mcp = FastMCP("StudyMate AI", host=HOST, streamable_http_path="/mcp")


def db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=15)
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
        conn.execute("CREATE INDEX IF NOT EXISTS idx_mistakes_subject ON mistakes(subject)")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS assignment_drafts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                course TEXT NOT NULL DEFAULT '',
                title TEXT NOT NULL,
                prompt TEXT NOT NULL DEFAULT '',
                draft TEXT NOT NULL,
                notes TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_assignment_drafts_course ON assignment_drafts(course)")


def _terms(query: str) -> list[str]:
    """Split English words and Chinese runs into searchable terms."""
    terms: list[str] = []
    for part in re.findall(r"[A-Za-z0-9_]+|[\u4e00-\u9fff]+", query.lower()):
        if re.fullmatch(r"[\u4e00-\u9fff]+", part):
            if len(part) <= 2:
                terms.append(part)
            else:
                terms.extend(part[i:i + 2] for i in range(len(part) - 1))
        else:
            terms.append(part)
    return list(dict.fromkeys(t for t in terms if t))


@mcp.tool()
def search_course_notes(query: str, max_results: int = 5) -> str:
    """Search .txt and .md files in course_notes/ using Chinese bigrams and English words."""
    terms = _terms(query.strip())
    if not terms:
        return "请提供有效的检索关键词。"
    if not NOTES_DIR.exists():
        return "还没有课程资料。请把你有权使用的 .txt 或 .md 文件放入 course_notes/ 后重试。"
    hits: list[tuple[int, str, str]] = []
    for path in NOTES_DIR.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in {".txt", ".md"}:
            continue
        try:
            body = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        lower = body.lower()
        score = sum(lower.count(term) for term in terms)
        if score:
            hits.append((score, path.name, body[:10000]))
    hits.sort(key=lambda item: item[0], reverse=True)
    if not hits:
        return "课程资料中没有找到匹配内容。"
    limit = max(1, min(int(max_results), 10))
    return "\n\n---\n\n".join(
        f"资料：{name}（匹配次数：{score}）\n{body[:4000]}"
        for score, name, body in hits[:limit]
    )


@mcp.tool()
def save_mistake(question: str, answer: str, explanation: str = "", subject: str = "") -> str:
    """Save a question after the learner has checked its answer."""
    question, answer = question.strip(), answer.strip()
    if not question or not answer:
        return "题目和答案不能为空。"
    with db() as conn:
        cur = conn.execute(
            "INSERT INTO mistakes(question, answer, explanation, subject) VALUES (?, ?, ?, ?)",
            (question, answer, explanation.strip(), subject.strip()),
        )
        mistake_id = cur.lastrowid
    return f"已保存错题，编号：{mistake_id}。"


@mcp.tool()
def list_mistakes(subject: str = "", limit: int = 20) -> str:
    """List saved mistakes, optionally filtered by subject."""
    limit = max(1, min(int(limit), 100))
    with db() as conn:
        if subject.strip():
            rows = conn.execute(
                "SELECT id, question, answer, explanation, subject, created_at FROM mistakes "
                "WHERE subject LIKE ? ORDER BY id DESC LIMIT ?",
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


@mcp.tool()
def search_mistakes(query: str, limit: int = 20) -> str:
    """Search saved mistake questions, answers, explanations, and subjects."""
    query = query.strip()
    if not query:
        return "请提供检索关键词。"
    pattern = f"%{query}%"
    with db() as conn:
        rows = conn.execute(
            "SELECT id, question, answer, explanation, subject, created_at FROM mistakes "
            "WHERE question LIKE ? OR answer LIKE ? OR explanation LIKE ? OR subject LIKE ? "
            "ORDER BY id DESC LIMIT ?",
            (pattern, pattern, pattern, pattern, max(1, min(int(limit), 100))),
        ).fetchall()
    if not rows:
        return "没有找到匹配的错题。"
    return json.dumps([dict(row) for row in rows], ensure_ascii=False, indent=2)


@mcp.tool()
def delete_mistake(mistake_id: int) -> str:
    """Delete one mistake by its numeric ID."""
    with db() as conn:
        cur = conn.execute("DELETE FROM mistakes WHERE id = ?", (int(mistake_id),))
    return "已删除该错题。" if cur.rowcount else "没有找到这个编号的错题。"



@mcp.tool()
def save_course_note(course: str, title: str, content: str) -> str:
    """Save a course note as a UTF-8 Markdown file for later searching."""
    course = course.strip()
    title = title.strip()
    content = content.strip()
    if not course or not title or not content:
        return "课程名称、标题和内容都不能为空。"
    if len(content) > 50000:
        return "资料内容过长（最多 50000 字符），请拆分后保存。"
    NOTES_DIR.mkdir(parents=True, exist_ok=True)
    safe_course = re.sub(r"[^A-Za-z0-9_\-\u4e00-\u9fff]+", "_", course).strip("_")[:40] or "课程"
    safe_title = re.sub(r"[^A-Za-z0-9_\-\u4e00-\u9fff]+", "_", title).strip("_")[:60] or "笔记"
    import uuid
    path = NOTES_DIR / f"{safe_course}_{safe_title}_{uuid.uuid4().hex[:8]}.md"
    path.write_text(f"# {title}\n\n课程：{course}\n\n{content}\n", encoding="utf-8")
    return f"已保存课程资料：{path.name}。之后可用 search_course_notes 检索。"

@mcp.tool()
def save_assignment_draft(
    title: str,
    draft: str,
    course: str = "",
    prompt: str = "",
    notes: str = "",
) -> str:
    """Save a ChatGPT-written assignment draft for the learner to review and edit."""
    title, draft = title.strip(), draft.strip()
    if not title or not draft:
        return "作业标题和正文不能为空。"
    if len(draft) > 60000 or len(prompt) > 30000 or len(notes) > 10000:
        return "内容过长：正文最多 60000 字符，要求最多 30000 字符，备注最多 10000 字符。"
    with db() as conn:
        cur = conn.execute(
            "INSERT INTO assignment_drafts(course, title, prompt, draft, notes) VALUES (?, ?, ?, ?, ?)",
            (course.strip(), title, prompt.strip(), draft, notes.strip()),
        )
        draft_id = cur.lastrowid
    return f"已保存作业草稿，编号：{draft_id}。请在提交前自行核对课程要求和事实准确性。"


@mcp.tool()
def list_assignment_drafts(course: str = "", limit: int = 20) -> str:
    """List saved assignment drafts without returning their full contents."""
    limit = max(1, min(int(limit), 100))
    with db() as conn:
        if course.strip():
            rows = conn.execute(
                "SELECT id, course, title, created_at, updated_at FROM assignment_drafts "
                "WHERE course LIKE ? ORDER BY id DESC LIMIT ?",
                (f"%{course.strip()}%", limit),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT id, course, title, created_at, updated_at FROM assignment_drafts "
                "ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
    if not rows:
        return "目前没有保存的作业草稿。"
    return json.dumps([dict(row) for row in rows], ensure_ascii=False, indent=2)


@mcp.tool()
def get_assignment_draft(draft_id: int) -> str:
    """Retrieve the full text and original prompt of one saved assignment draft."""
    with db() as conn:
        row = conn.execute(
            "SELECT id, course, title, prompt, draft, notes, created_at, updated_at "
            "FROM assignment_drafts WHERE id = ?", (int(draft_id),)
        ).fetchone()
    if not row:
        return "没有找到这个编号的作业草稿。"
    return json.dumps(dict(row), ensure_ascii=False, indent=2)


@mcp.tool()
def delete_assignment_draft(draft_id: int) -> str:
    """Delete one saved assignment draft by its numeric ID."""
    with db() as conn:
        cur = conn.execute("DELETE FROM assignment_drafts WHERE id = ?", (int(draft_id),))
    return "已删除作业草稿。" if cur.rowcount else "没有找到这个编号的作业草稿。"


def run_http() -> None:
    """Run the MCP Streamable HTTP endpoint with mandatory bearer-token auth."""
    if not ACCESS_TOKEN:
        raise RuntimeError(
            "远程 HTTP 模式必须设置 STUDYMATE_ACCESS_TOKEN；请使用足够长的随机令牌。"
        )
    try:
        import uvicorn
        from starlette.responses import JSONResponse
        from starlette.routing import Route
    except ImportError as exc:
        raise RuntimeError("HTTP 模式依赖 uvicorn 和 starlette，请先安装 requirements.txt。") from exc

    async def health(_request: Any) -> JSONResponse:
        return JSONResponse({"ok": True, "service": "StudyMate AI"})

    class BearerAuthMiddleware:
        def __init__(self, app: Any):
            self.app = app

        async def __call__(self, scope: dict, receive: Any, send: Any) -> None:
            if scope["type"] != "http":
                await self.app(scope, receive, send)
                return
            path = scope.get("path", "")
            if path == "/health":
                await self.app(scope, receive, send)
                return
            headers = dict(scope.get("headers", []))
            supplied = headers.get(b"authorization", b"").decode("latin1")
            expected = f"Bearer {ACCESS_TOKEN}"
            if not hmac.compare_digest(supplied, expected):
                response = JSONResponse({"error": "Unauthorized"}, status_code=401)
                await response(scope, receive, send)
                return
            await self.app(scope, receive, send)

    app = mcp.streamable_http_app()
    app.add_route("/health", health, methods=["GET"])
    app.add_middleware(BearerAuthMiddleware)
    uvicorn.run(app, host=HOST, port=PORT, log_level="info")


from chaoxing_parser import parse_chaoxing_page_text

@mcp.tool()
def parse_chaoxing_page(page_text: str) -> str:
    """Parse learner-supplied text from a Chaoxing page. Read-only."""
    return parse_chaoxing_page_text(page_text)


init_db()

if __name__ == "__main__":
    if TRANSPORT in {"http", "streamable-http", "streamable_http"}:
        run_http()
    elif TRANSPORT == "stdio":
        mcp.run(transport="stdio")
    else:
        raise SystemExit("STUDYMATE_TRANSPORT 只能是 stdio 或 streamable-http")

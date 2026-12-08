"""Safe, offline parsing helpers for text explicitly supplied from Chaoxing pages.

This module never logs in, stores credentials, clicks controls, submits work, or
performs attendance actions. It only structures text supplied by the learner.
"""
from __future__ import annotations

import json
import re
from typing import Any

MAX_INPUT_CHARS = 30_000
QUESTION_START = re.compile(
    r"^\\s*(?:(?:第\\s*)?(\\d{1,3})\\s*(?:题|[.、)）:] )|"
    r"(\\d{1,3})[.、)]\\s+)(.*)$"
)
OPTION_LINE = re.compile(r"^\\s*([A-HＡ-Ｈ])\\s*[.、．)）:：]\\s*(.*)$", re.I)
QUESTION_TYPES = ("单选题", "多选题", "判断题", "填空题", "简答题", "论述题")
CHALLENGE_MARKERS = ("滑动验证", "安全验证", "请输入验证码", "图形验证码", "短信验证码")


def parse_chaoxing_page_text(page_text: str) -> str:
    """Structure learner-provided Chaoxing page text into question blocks."""
    if not isinstance(page_text, str) or not page_text.strip():
        return json.dumps({"ok": False, "message": "请先提供从学习通页面复制的文字。"}, ensure_ascii=False)
    if len(page_text) > MAX_INPUT_CHARS:
        return json.dumps(
            {"ok": False, "message": f"内容超过 {MAX_INPUT_CHARS} 字符，请分段处理。"},
            ensure_ascii=False,
        )

    lines = [re.sub(r"\\s+", " ", line).strip() for line in page_text.splitlines()]
    lines = [line for line in lines if line]
    questions: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None

    def flush() -> None:
        nonlocal current
        if current is not None:
            current["stem"] = "\\n".join(current["stem_lines"]).strip()
            current["options"] = current.pop("option_map")
            current.pop("stem_lines", None)
            questions.append(current)
            current = None

    for line in lines:
        match = QUESTION_START.match(line)
        option = OPTION_LINE.match(line)
        if match:
            flush()
            number = match.group(1) or match.group(2)
            first_line = match.group(3) or ""
            current = {
                "number": int(number),
                "type": next((kind for kind in QUESTION_TYPES if kind in line), ""),
                "stem_lines": [first_line] if first_line else [],
                "option_map": {},
            }
        elif current is not None and option:
            current["option_map"][option.group(1).upper()] = option.group(2).strip()
        elif current is not None:
            current["stem_lines"].append(line)

    flush()
    challenge = any(marker in page_text for marker in CHALLENGE_MARKERS)
    result: dict[str, Any] = {
        "ok": True,
        "source": "user_supplied_page_text",
        "page_type": "question_page" if questions else "text_page",
        "line_count": len(lines),
        "question_count": len(questions),
        "questions": questions,
        "verification_warning": (
            "页面文字可能包含验证码或安全验证提示；请由本人完成验证。"
            if challenge else ""
        ),
        "plain_text": page_text.strip() if not questions else "",
        "note": "仅解析用户提供的文字；不会登录、点击、提交或执行签到。",
    }
    return json.dumps(result, ensure_ascii=False, indent=2)

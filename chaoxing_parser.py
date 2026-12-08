"""Offline parser for learner-supplied Chaoxing page text."""
from __future__ import annotations
import json
import re
from typing import Any

MAX_INPUT_CHARS = 30000
QUESTION_START = re.compile(r"^\s*(?:(?:第\s*)?(\d{1,3})\s*(?:题|[.、)）:])|(\d{1,3})[.、)]\s+)(.*)$")
OPTION_LINE = re.compile(r"^\s*([A-HＡ-Ｈ])\s*[.、．)）:：]\s*(.*)$", re.I)
QUESTION_TYPES = ("单选题", "多选题", "判断题", "填空题", "简答题", "论述题")
CHALLENGE_MARKERS = ("滑动验证", "安全验证", "请输入验证码", "图形验证码", "短信验证码")

def parse_chaoxing_page_text(page_text: str) -> str:
    """Structure supplied text only; never logs in, clicks, submits, or signs in."""
    if not isinstance(page_text, str) or not page_text.strip():
        return json.dumps({"ok": False, "message": "请先提供从学习通页面复制的文字。"}, ensure_ascii=False)
    if len(page_text) > MAX_INPUT_CHARS:
        return json.dumps({"ok": False, "message": f"内容超过 {MAX_INPUT_CHARS} 字符，请分段处理。"}, ensure_ascii=False)
    lines = [re.sub(r"\s+", " ", x).strip() for x in page_text.splitlines()]
    lines = [x for x in lines if x]
    questions: list[dict[str, Any]] = []
    current = None
    def flush():
        nonlocal current
        if current is not None:
            current["stem"] = "\n".join(current.pop("stem_lines")).strip()
            current["options"] = current.pop("option_map")
            questions.append(current)
            current = None
    for line in lines:
        match, option = QUESTION_START.match(line), OPTION_LINE.match(line)
        if match:
            flush()
            number = match.group(1) or match.group(2)
            current = {"number": int(number), "type": next((x for x in QUESTION_TYPES if x in line), ""),
                       "stem_lines": [match.group(3)] if match.group(3) else [], "option_map": {}}
        elif current is not None and option:
            current["option_map"][option.group(1).upper()] = option.group(2).strip()
        elif current is not None:
            current["stem_lines"].append(line)
    flush()
    challenge = any(x in page_text for x in CHALLENGE_MARKERS)
    return json.dumps({
        "ok": True, "source": "user_supplied_page_text",
        "page_type": "question_page" if questions else "text_page",
        "line_count": len(lines), "question_count": len(questions), "questions": questions,
        "verification_warning": "页面可能要求安全验证，请由本人完成。" if challenge else "",
        "plain_text": page_text.strip() if not questions else "",
        "note": "仅解析用户提供的文字；不会登录、点击、提交或执行签到。"
    }, ensure_ascii=False, indent=2)

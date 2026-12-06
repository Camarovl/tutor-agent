"""功能① 知识点问答：检索本地知识点 → 拼提示词 → 调模型 → 返回 markdown。"""

from __future__ import annotations

import re
import sys

from app import knowledge, llm_client, prompts

#: retrieve_knowledge 的默认返回条数（默认 4 条）
_DEFAULT_LIMIT = 4

#: 命中片段里 explain 截断长度，避免把整段讲解塞进提示词
_EXPLAIN_CLIP = 120

# 中文分词用 2-gram（相邻两字）+ 英文单词，不引入分词库。

_CJK_RE = re.compile(r"[\u4e00-\u9fff]+")
_ASCII_RE = re.compile(r"[a-zA-Z][a-zA-Z0-9_]*")


def _grams(text: str) -> set[str]:
    """把一段文字切成「汉字 2-gram + 英文单词」的集合。"""
    raw = (text or "").lower()
    grams: set[str] = set()

    for segment in _CJK_RE.findall(raw):
        if len(segment) == 1:
            grams.add(segment)
        for i in range(len(segment) - 1):
            grams.add(segment[i : i + 2])

    for word in _ASCII_RE.findall(raw):
        if len(word) >= 2:
            grams.add(word)
    return grams


def _overlap(query_grams: set[str], text: str) -> float:
    """查询词与一段文本的重叠率：命中数 / 查询词数，取值 0~1。"""
    if not query_grams:
        return 0.0
    target = _grams(text)
    if not target:
        return 0.0
    return len(query_grams & target) / len(query_grams)


# ------------------------------------------------------------
# 检索
# ------------------------------------------------------------
def retrieve_knowledge(question: str, limit: int = _DEFAULT_LIMIT) -> list[dict]:
    """在已有知识点中按 2-gram 重叠度找相关的几条，名字命中权重更高。"""
    query = (question or "").strip()
    if not query:
        return []

    try:
        points = knowledge.all_knowledge_points()
    except Exception:
        # 库还没建好时不要让问答整体挂掉：当作没有参考资料，让模型凭自己的知识答。
        return []

    query_grams = _grams(query)
    scored: list[tuple[float, dict]] = []

    for point in points:
        name = point.get("name") or ""
        explain = point.get("explain") or ""
        name_score = _overlap(query_grams, name)
        explain_score = _overlap(query_grams, explain) if explain else 0.0
        score = name_score * 2.0 + explain_score
        if score <= 0:
            continue
        clipped = explain[: _EXPLAIN_CLIP] + ("…" if len(explain) > _EXPLAIN_CLIP else "")
        scored.append(
            (
                score,
                {
                    "kp_id": point.get("id"),
                    "name": name,
                    "chapter_id": point.get("chapter_id"),
                    "chapter_name": point.get("chapter_name"),
                    "explain": clipped,
                    "score": round(score, 4),
                },
            )
        )

    scored.sort(key=lambda item: (-item[0], item[1].get("name") or ""))
    try:
        count = max(1, int(limit))
    except (TypeError, ValueError):
        count = _DEFAULT_LIMIT
    return [item[1] for item in scored[:count]]


# ------------------------------------------------------------
# 历史清洗
# ------------------------------------------------------------
def _clean_history(history: list[dict] | None) -> list[dict]:
    """清洗对话历史：只保留 role / content，丢弃错误消息，并保证首条不是 assistant。"""
    cleaned: list[dict] = []
    for message in history or []:
        if not isinstance(message, dict):
            continue
        if message.get("source") == "error":
            continue
        role = message.get("role")
        content = message.get("content")
        if role not in ("user", "assistant"):
            continue
        if not isinstance(content, str) or not content.strip():
            continue
        cleaned.append({"role": role, "content": content})

    while cleaned and cleaned[0]["role"] == "assistant":
        cleaned.pop(0)

    return cleaned


# ------------------------------------------------------------
# 对外接口
# ------------------------------------------------------------
def answer(
    question: str,
    subject: str = prompts.SUBJECT_DEFAULT,
    style: str = "简洁",
    history: list[dict] | None = None,
) -> str:
    """回答一个高等数学问题，返回 markdown。

    失败（LLMError）向上抛：界面已经做了 try/except，会把异常显示成
    「这次调用失败了」并标记 source="error"，比在这里吞掉更容易定位问题。
    """
    text = (question or "").strip()
    if not text:
        return "请先输入一个[高等数学]的问题，例如「洛必达法则什么时候能用？」"

    hits = retrieve_knowledge(text)
    messages = prompts.build_qa_messages(
        question=text,
        hits=hits,
        subject=(subject or prompts.SUBJECT_DEFAULT).strip() or prompts.SUBJECT_DEFAULT,
        style=style,
        history=_clean_history(history),
    )
    result = llm_client.chat(messages, purpose="qa")
    reply = (result.text or "").strip()
    if not reply:
        # 技术细节进 stderr，异常 message 只给用户看
        print(
            f"[qa] 模型返回空回答（completion_tokens={result.completion_tokens}, "
            f"reasoning_tokens={result.reasoning_tokens}）",
            file=sys.stderr,
        )
        raise llm_client.LLMError("模型这次没有给出内容，请重试或换个问法")
    return reply


def list_subject_topics() -> list[str]:
    """返回 15 个章节名，作为界面上展示的课程覆盖范围（界面当前未调用，保留为扩展）。"""
    try:
        return [row.get("name") or row.get("id") for row in knowledge.chapter_candidates()]
    except Exception:
        return []

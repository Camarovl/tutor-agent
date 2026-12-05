"""知识点挂载：章节候选、知识点查重与新建。

知识点在错题归类时产生；新建前先查重，命中就复用，避免同义条目并存。
"""

from __future__ import annotations

import re
import sqlite3
import unicodedata

from . import db

# 知识点 id 约定：kp_ + 名称规范化后的指纹（小写、去标点、去空白），同名永远得到同一 id。

# 相似度比较时忽略的虚词；不参与 id 生成，也不改动入库名字。
_STOPWORDS = (
    "求一下", "求", "计算", "如何", "怎么", "怎样", "关于", "请问",
    "什么是", "什么叫", "的定义", "的概念", "定义", "概念", "问题", "题目",
    "的", "了",
)
_STOPWORD_RE = re.compile("|".join(map(re.escape, sorted(_STOPWORDS, key=len, reverse=True))))

# 名称里允许保留的字符：汉字、字母、数字。
_KEEP_RE = re.compile(r"[^\u4e00-\u9fff0-9a-z]+")


# ============================================================
# 名称规范化
# ============================================================
def _normalize(text: str) -> str:
    """把名字规范化成一个可比较的形式。

    「不定的积分」「不定积分」「 不定 积分 」→ 都变成「不定积分」

    步骤：全角转半角 → 统一小写 → 去掉无区分度的词 → 只留汉字/字母/数字。
    """
    if not text:
        return ""
    s = unicodedata.normalize("NFKC", text).lower().strip()
    s = _STOPWORD_RE.sub("", s)
    return _KEEP_RE.sub("", s)


def _make_kp_id(name: str) -> str:
    """由名字生成确定性的知识点 id：kp_ + 规范化后的名字。"""
    key = _normalize(name) or "unnamed"
    return "kp_" + key


# ============================================================
# 相似度判断
# ============================================================
def _core(text: str) -> str:
    """去掉虚字（的/了等）后的核心形式，只用于相似度比较。

    「不定的积分」→「不定积分」
    """
    return _normalize(text).replace("的", "").replace("了", "")


def _is_same_concept(a: str, b: str) -> bool:
    """判断两个名称是否指同一概念：核心形式相同、子串包含、字符构成相同，命中任一即视为相同。"""
    ca, cb = _core(a), _core(b)
    if not ca or not cb:
        return False

    # ① 核心形式相同
    if ca == cb:
        return True

    short, long = (ca, cb) if len(ca) <= len(cb) else (cb, ca)

    # ② 子串包含 + 长度占比 + 只差一个字以内
    if len(short) >= 2 and short in long:
        ratio = len(short) / len(long)
        if ratio >= 0.8 and (len(long) - len(short)) <= 1:
            return True

    # ③ 字符完全相同、只是顺序不同
    if len(ca) >= 2 and sorted(ca) == sorted(cb):
        return True

    return False


# ============================================================
# 只读查询（供提示词注入与界面展示）
# ============================================================
def chapter_candidates() -> list[dict]:
    """返回 15 个章节的 id / name / brief。

    🔴 这是 AI 唯一允许挂靠的层级 —— 禁止发明新章节。
    """
    return db.chapter_rows()


def all_knowledge_points() -> list[dict]:
    """返回现有全部知识点（id / name / chapter_id / chapter_name），供提示词注入候选列表。

    顺序：按章节，再按名字，保证提示词内容稳定、可复现。
    """
    return db.list_kps_with_chapter()


def ensure_valid_chapter(chapter_id: str) -> bool:
    """校验章节 id 是否合法。

    🔴 这是「知识库自由生长但不乱」的边界：
    返回 False 时调用方必须拒绝新建，不能静默归到其他章节。
    """
    if not chapter_id:
        return False
    return db.chapter_exists(chapter_id)


# ============================================================
# 🔴 核心：查重 → 命中复用 → 未命中才新建
# ============================================================
def find_or_create(
    name_hint: str,
    chapter_id: str,
    context: str | None = None,
) -> str:
    """查找同名或近似知识点，命中则复用，否则在指定章节下新建并返回 id。"""
    name = (name_hint or "").strip()
    if not name:
        raise ValueError("知识点名字不能为空")
    if not ensure_valid_chapter(chapter_id):
        raise ValueError(f"章节 id 不合法：{chapter_id!r}（只能是 15 个章节之一）")

    # ① 精确匹配：一模一样名字直接命中，省掉后面全表比较
    target_core = _core(name)
    hit = db.find_kp_by_name(name)
    if hit is not None:
        return hit["id"]

    # ② 相似度匹配：知识点表不大，全量拉出来比即可
    for r in db.list_kps():
        if _core(r["name"]) == target_core or _is_same_concept(name, r["name"]):
            return r["id"]

    # ④ 都没命中 → 新建
    new_id = _make_kp_id(name)
    try:
        db.insert_kp(new_id, name, chapter_id, context, "intake")
        return new_id
    except sqlite3.IntegrityError:
        # id 或 name 撞了：说明刚好有人并发建了同名的，直接复用它的 id。
        # 这是可预期的竞争，不算错误。
        row = db.find_kp_by_id_or_name(new_id, name)
        if row is not None:
            return row["id"]
        raise

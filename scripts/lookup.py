#!/usr/bin/env python3
"""Hymmnos 全量词典查询工具（零外部依赖）。

支持功能：
1. 批量按 Hymmnos 词形查词（精确匹配、Pastalie 感音动词/想母音前缀自动拆解、模糊兜底）
2. 按英文 / 中文 / 日文释义反查（整词/完整释义优先于子串）
3. 按方言（dialect）和词性（class）过滤，支持紧凑文本和 JSON 两种输出
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

# 定位词典数据库（相对脚本路径，不受当前工作目录影响）
LEXICON_PATH = Path(__file__).resolve().parent.parent / "references" / "lexicon-full.json"

# Pastalie 合法想母音集合（按长度降序匹配，避免被单字母截断）
PASTALIE_VOWELS = (
    "LYA", "LYI", "LYU", "LYE", "LYO", "LYN",
    "YA", "YI", "YU", "YE", "YO", "YN",
    "A", "I", "U", "E", "O", "N",
)
PASTALIE_VOWEL_PREFIX_RE = re.compile(
    r"^(" + "|".join(PASTALIE_VOWELS) + r")([a-z][a-z_'-]*)$"
)
# Pastalie 感音动词常见后缀
PASTALIE_SUFFIXES = (
    ("eh", "passive (-eh)"),
    ("aye", "desire (-aye)"),
    ("za", "nominalization (-za)"),
)


def load_entries() -> list[dict[str, Any]]:
    """加载 lexicon-full.json 中的全部词条。"""
    if not LEXICON_PATH.exists():
        sys.stderr.write(f"Error: lexicon file not found at {LEXICON_PATH}\n")
        sys.exit(1)
    with LEXICON_PATH.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    entries = data.get("entries")
    if not isinstance(entries, list):
        sys.stderr.write("Error: invalid lexicon-full.json schema (expected 'entries' list)\n")
        sys.exit(1)
    return entries


def build_indexes(entries: list[dict[str, Any]]) -> tuple[dict[str, list[dict[str, Any]]], dict[str, list[dict[str, Any]]]]:
    """构建小写精确索引与 Pastalie 模板骨架索引。"""
    exact_idx: dict[str, list[dict[str, Any]]] = {}
    template_idx: dict[str, list[dict[str, Any]]] = {}

    for entry in entries:
        word = entry.get("word", "")
        if not word:
            continue
        exact_idx.setdefault(word.lower(), []).append(entry)

        # 仅对包含句点且含字母的 Pastalie 模板建立去点骨架索引
        if "." in word and any(ch.isalpha() for ch in word):
            skeleton = word.replace(".", "").lower()
            if skeleton:
                template_idx.setdefault(skeleton, []).append(entry)

    return exact_idx, template_idx


def filter_entries(
    entries: list[dict[str, Any]],
    dialect: str | None,
    word_class: str | None,
) -> list[dict[str, Any]]:
    """按方言和词性过滤词条列表。"""
    result = entries
    if dialect:
        d_low = dialect.lower()
        result = [e for e in result if d_low in e.get("dialect", "").lower()]
    if word_class:
        c_low = word_class.lower()
        result = [e for e in result if c_low in e.get("class", "").lower()]
    return result


def strip_token_punctuation(token: str) -> str:
    """清理常见句子标点，但保留本身就是符号词条的标记（如 /. ! ? -> Xc= <-x）。"""
    if token in {"/.", "!", "?", "->", "=>", ">>", "<-x", "Xc=", ":/", "/:"}:
        return token
    cleaned = token.strip()
    # 剥离 Pastalie 句终执行符与常见标点
    if cleaned.endswith("/.") and len(cleaned) > 2:
        cleaned = cleaned[:-2]
    cleaned = cleaned.strip(",;!?\"'()[]{}")
    if cleaned.endswith(".") and not cleaned.endswith("..") and cleaned.count(".") == 1:
        # 保留 Pastalie 单点模板如 x.
        if len(cleaned) > 2:
            cleaned = cleaned[:-1]
    return cleaned


def extract_uppercase_runs(token: str) -> list[str]:
    """提取 Pastalie 变位词中按顺序填入库句点的大写想母音片段。"""
    return re.findall(r"[A-Z]+", token)


def decode_pastalie(
    token: str,
    exact_idx: dict[str, list[dict[str, Any]]],
    template_idx: dict[str, list[dict[str, Any]]],
) -> tuple[str | None, list[dict[str, Any]]]:
    """尝试将 Pastalie 变位感音动词、x. 主语限定词或所有格前缀名词还原到基础词条。"""
    # 1. 尝试带/不带后缀的感音动词模板还原（需要包含大写字母或本身是纯小写骨架）
    candidates: list[tuple[str, str | None]] = [(token, None)]
    for suf, label in PASTALIE_SUFFIXES:
        if token.endswith(suf) and len(token) > len(suf) + 1:
            candidates.append((token[: -len(suf)], label))

    for stem, suffix_label in candidates:
        has_upper = any(ch.isupper() for ch in stem)
        if not has_upper:
            continue
        skeleton = "".join(ch for ch in stem if ch.islower())
        if skeleton and skeleton in template_idx:
            vowels = extract_uppercase_runs(stem)
            detail = f"Pastalie template match (vowels: {', '.join(vowels)})"
            if suffix_label:
                detail += f" + {suffix_label}"
            return detail, template_idx[skeleton]

    # 2. 尝试 Pastalie 名词所有格/情感前缀（如 Agasar, YAhalun, LYAglansee, Agasar_chroche）
    base_part, sep, owner_part = token.partition("_")
    m = PASTALIE_VOWEL_PREFIX_RE.match(base_part)
    if m:
        prefix, noun = m.group(1), m.group(2)
        if noun.lower() in exact_idx:
            detail = f"Pastalie noun prefix '{prefix}' + '{noun}'"
            if sep and owner_part:
                detail += f" (modifier/owner: '{owner_part}')"
            return detail, exact_idx[noun.lower()]

    # 3. 尝试无点骨架直接查模板（如用户输入 hmmr 或 cz）
    low = token.lower()
    if low in template_idx:
        return "Pastalie template skeleton match", template_idx[low]

    return None, []


def lookup_word(
    raw_token: str,
    entries: list[dict[str, Any]],
    exact_idx: dict[str, list[dict[str, Any]]],
    template_idx: dict[str, list[dict[str, Any]]],
    dialect: str | None,
    word_class: str | None,
    limit: int,
) -> dict[str, Any]:
    """查询单个 Hymmnos 词条，返回匹配类型、拆解说明与命中列表。"""
    token = strip_token_punctuation(raw_token)
    low = token.lower()

    # 1. 精确匹配（区分大小写完全一致 vs 仅大小写折叠一致）
    exact_hits = filter_entries(exact_idx.get(low, []), dialect, word_class)
    case_exact = [e for e in exact_hits if e.get("word") == token]
    if case_exact:
        return {
            "query": raw_token,
            "normalized": token,
            "match_type": "exact",
            "analysis": None,
            "matches": case_exact[:limit],
        }

    # 2. Pastalie 形态学拆解；若输入含内部大写（如 xE）且同时存在小写词条（xe），优先展示 Pastalie 并保留折叠候选
    analysis, pastalie_hits = decode_pastalie(token, exact_idx, template_idx)
    pastalie_hits = filter_entries(pastalie_hits, dialect, word_class)
    has_internal_upper = any(ch.isupper() for ch in token[1:])

    if pastalie_hits and (not exact_hits or has_internal_upper):
        combined = list(pastalie_hits)
        seen_ids = {id(e) for e in combined}
        extra_note = analysis
        if exact_hits:
            extras = [e for e in exact_hits if id(e) not in seen_ids]
            if extras:
                combined.extend(extras)
                extra_note = f"{analysis}; also case-insensitive exact match"
        return {
            "query": raw_token,
            "normalized": token,
            "match_type": "pastalie",
            "analysis": extra_note,
            "matches": combined[:limit],
        }

    if exact_hits:
        return {
            "query": raw_token,
            "normalized": token,
            "match_type": "exact",
            "analysis": None,
            "matches": exact_hits[:limit],
        }

    # 3. 前缀/子串模糊兜底
    prefix_hits: list[dict[str, Any]] = []
    substr_hits: list[dict[str, Any]] = []
    for entry in entries:
        w = entry.get("word", "").lower()
        if not w:
            continue
        if w.startswith(low):
            prefix_hits.append(entry)
        elif low in w:
            substr_hits.append(entry)

    fuzzy_hits = filter_entries(prefix_hits + substr_hits, dialect, word_class)
    if fuzzy_hits:
        return {
            "query": raw_token,
            "normalized": token,
            "match_type": "fuzzy",
            "analysis": "No exact match; showing prefix/substring candidates",
            "matches": fuzzy_hits[:limit],
        }

    return {
        "query": raw_token,
        "normalized": token,
        "match_type": "not_found",
        "analysis": "Not found in lexicon-full.json",
        "matches": [],
    }


def search_meaning(
    query: str,
    entries: list[dict[str, Any]],
    lang: str | None,
    dialect: str | None,
    word_class: str | None,
    limit: int,
) -> list[dict[str, Any]]:
    """按英文/中文/日文释义反查 Hymmnos 词条，按相关度排序。"""
    field_map = {
        "en": ["meaning_en"],
        "cn": ["meaning_cn"],
        "zh": ["meaning_cn"],
        "ja": ["meaning_ja"],
        "jp": ["meaning_ja"],
    }
    fields = field_map.get(lang.lower(), ["meaning_en", "meaning_cn", "meaning_ja"]) if lang else ["meaning_en", "meaning_cn", "meaning_ja"]

    q_low = query.strip().lower()
    is_ascii = all(ord(ch) < 128 for ch in q_low)
    word_boundary_re = re.compile(rf"\b{re.escape(q_low)}\b") if is_ascii else None

    scored: list[tuple[int, str, dict[str, Any]]] = []
    candidates = filter_entries(entries, dialect, word_class)

    for entry in candidates:
        best_rank: int | None = None
        for f in fields:
            val = (entry.get(f) or "").strip()
            if not val:
                continue
            val_low = val.lower()
            # 切分常见释义分隔符，判断整项完全相等
            parts = [p.strip() for p in re.split(r"[,;/、，；（）()]", val_low) if p.strip()]
            if val_low == q_low or q_low in parts:
                rank = 0
            elif word_boundary_re is not None and word_boundary_re.search(val_low):
                rank = 1
            elif q_low in val_low:
                rank = 2
            else:
                continue
            if best_rank is None or rank < best_rank:
                best_rank = rank

        # 若三语释义均未命中，兜底检索 notes 与 pron
        if best_rank is None and not lang:
            extra = f"{entry.get('pron', '')} {entry.get('notes', '')}".lower()
            if q_low in extra:
                best_rank = 3

        if best_rank is not None:
            scored.append((best_rank, entry.get("word", "").lower(), entry))

    scored.sort(key=lambda item: (item[0], item[1]))
    return [item[2] for item in scored[:limit]]


def format_entry_line(entry: dict[str, Any]) -> str:
    """将单条词典记录格式化为紧凑易读的单行文本。"""
    word = entry.get("word", "")
    wclass = entry.get("class", "-")
    dialect = entry.get("dialect", "-")
    pron = entry.get("pron", "")
    en = entry.get("meaning_en", "")
    cn = entry.get("meaning_cn", "")
    ja = entry.get("meaning_ja", "")
    notes = entry.get("notes", "")

    header = f"  - {word} [{wclass} | {dialect}]"
    if pron:
        header += f" ({pron})"

    meanings = []
    if en:
        meanings.append(f"EN: {en}")
    if cn:
        meanings.append(f"CN: {cn}")
    if ja:
        meanings.append(f"JA: {ja}")
    line = f"{header} — {' | '.join(meanings)}"
    # 过滤仅重复 JP/EN 释义的冗余 notes，只保留有额外说明的注释
    is_redundant_note = bool(notes) and notes.startswith("JP:") and "| EN:" in notes and "(" not in notes and "（" not in notes
    if notes and not is_redundant_note and len(notes) <= 140:
        line += f"  [note: {notes}]"
    return line


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Query the 1,335-entry Hymmnos lexicon (references/lexicon-full.json).",
    )
    parser.add_argument(
        "words",
        nargs="*",
        help="One or more Hymmnos words or inflected Pastalie forms to look up (e.g. chs hymmnos hEmmErYE/.).",
    )
    parser.add_argument(
        "-m", "--meaning",
        help="Reverse-lookup by English, Chinese, or Japanese meaning (e.g. -m sing, -m 孤独, -m 歌う).",
    )
    parser.add_argument(
        "--lang",
        choices=["en", "cn", "zh", "ja", "jp"],
        help="Restrict --meaning search to one language field (meaning_en, meaning_cn, or meaning_ja).",
    )
    parser.add_argument(
        "--dialect",
        help="Filter results by dialect substring (e.g. Central, Pastalie, Kurt, Metafalss, Alpha, Cluster).",
    )
    parser.add_argument(
        "--class",
        dest="word_class",
        help="Filter results by word class substring (e.g. v., n., E.v., E.s., adj., part.).",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=10,
        help="Maximum matches to return per query (default: 10).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output machine-readable JSON.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv if argv is not None else sys.argv[1:])
    if not args.words and not args.meaning:
        sys.stderr.write("Usage: lookup.py <word...> OR lookup.py -m <meaning> (use -h for help)\n")
        return 2

    entries = load_entries()
    exact_idx, template_idx = build_indexes(entries)

    if args.meaning:
        hits = search_meaning(
            args.meaning,
            entries,
            lang=args.lang,
            dialect=args.dialect,
            word_class=args.word_class,
            limit=args.limit,
        )
        if args.json:
            print(json.dumps({"meaning_query": args.meaning, "count": len(hits), "matches": hits}, ensure_ascii=False, indent=2))
        else:
            print(f"[Meaning search: {args.meaning}] ({len(hits)} shown)")
            if not hits:
                print("  (no matches)")
            for e in hits:
                print(format_entry_line(e))
        return 0

    results = [
        lookup_word(
            w,
            entries,
            exact_idx,
            template_idx,
            dialect=args.dialect,
            word_class=args.word_class,
            limit=args.limit,
        )
        for w in args.words
    ]

    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        for res in results:
            tag = res["match_type"].upper()
            header = f"[{res['query']}] ({tag})"
            if res["analysis"]:
                header += f" — {res['analysis']}"
            print(header)
            for e in res["matches"]:
                print(format_entry_line(e))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

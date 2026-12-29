#!/usr/bin/env python3
"""
Personal Knowledge Base Manager (zero third-party dependencies).
Supports:
  - rebuild: Parse all markdown docs, regenerate INDEX.md & SQLite FTS5 (.kb_index.db)
  - search : Fast full-text + title/tag search (supports Chinese & English)
  - read   : Read a document by relative path
  - upsert : Create or update a markdown document, rebuild index, and optionally git push
  - sync   : git pull --rebase + rebuild index
"""

import argparse
import datetime
import json
import os
import re
import sqlite3
import subprocess
import sys
from pathlib import Path

KB_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = KB_ROOT / ".kb_index.db"
INDEX_PATH = KB_ROOT / "INDEX.md"

CATEGORIES = {
    "01-company": "公司项目",
    "02-foreign-trade": "外贸相关",
    "03-personal": "个人沉淀",
    "04-other": "其它",
}


def ensure_dirs():
    for cat in CATEGORIES:
        (KB_ROOT / cat).mkdir(parents=True, exist_ok=True)


def parse_frontmatter(text: str):
    """Parse simple YAML frontmatter (title, category, tags, summary, updated, sources)."""
    meta = {
        "title": "",
        "category": "",
        "tags": [],
        "summary": "",
        "updated": "",
        "sources": [],
    }
    body = text
    m = re.match(r"^---\s*\r?\n(.*?)\r?\n---\s*\r?\n?(.*)$", text, re.S)
    if not m:
        return meta, body

    fm_raw, body = m.group(1), m.group(2)
    for line in fm_raw.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        k, v = line.split(":", 1)
        k = k.strip().lower()
        v = v.strip()
        if k in ("tags", "sources"):
            if v.startswith("[") and v.endswith("]"):
                items = [x.strip().strip("'\"") for x in v[1:-1].split(",") if x.strip()]
                meta[k] = items
            elif v:
                meta[k] = [x.strip().strip("'\"") for x in v.split(",") if x.strip()]
        else:
            meta[k] = v.strip("'\"")
    return meta, body


def build_frontmatter(title: str, category: str, tags: list, summary: str, updated: str, sources: list):
    tags_clean = [str(t).strip() for t in tags if str(t).strip()]
    sources_clean = [str(s).strip() for s in sources if str(s).strip()]
    lines = [
        "---",
        f"title: {title}",
        f"category: {category}",
        f"tags: [{', '.join(tags_clean)}]",
        f"summary: {summary}",
        f"updated: {updated}",
    ]
    if sources_clean:
        lines.append(f"sources: [{', '.join(sources_clean)}]")
    lines.append("---")
    return "\n".join(lines) + "\n\n"


def cjk_tokenize(text: str) -> str:
    """Insert spaces between CJK bigrams/chars so SQLite FTS5 unicode61 matches Chinese cleanly."""
    if not text:
        return ""
    tokens = []
    # Keep ASCII words intact, split CJK into unigrams + bigrams
    for part in re.findall(r"[A-Za-z0-9_.\-]+|[\u4e00-\u9fff]+", text):
        if re.match(r"^[\u4e00-\u9fff]+$", part):
            for ch in part:
                tokens.append(ch)
            for i in range(len(part) - 1):
                tokens.append(part[i : i + 2])
        else:
            tokens.append(part.lower())
    return " ".join(tokens)


def cjk_query_terms(query: str, include_unigrams: bool = False):
    """Build precision query tokens: prefer CJK bigrams for >=2-char Chinese words to avoid single-char noise."""
    if not query:
        return []
    terms = []
    seen = set()
    for part in re.findall(r"[A-Za-z0-9_.\-]+|[\u4e00-\u9fff]+", query):
        if re.match(r"^[\u4e00-\u9fff]+$", part):
            if len(part) == 1:
                if part not in seen:
                    seen.add(part)
                    terms.append(part)
            else:
                for i in range(len(part) - 1):
                    bg = part[i : i + 2]
                    if bg not in seen:
                        seen.add(bg)
                        terms.append(bg)
                if include_unigrams:
                    for ch in part:
                        if ch not in seen:
                            seen.add(ch)
                            terms.append(ch)
        else:
            w = part.lower()
            if w not in seen:
                seen.add(w)
                terms.append(w)
    return terms


def iter_kb_docs():
    docs = []
    for cat in CATEGORIES:
        cat_dir = KB_ROOT / cat
        if not cat_dir.exists():
            continue
        for md in sorted(cat_dir.rglob("*.md")):
            rel = md.relative_to(KB_ROOT).as_posix()
            raw = md.read_text(encoding="utf-8", errors="replace")
            meta, body = parse_frontmatter(raw)
            title = meta["title"] or md.stem
            category = meta["category"] or cat
            summary = meta["summary"]
            if not summary:
                # Fallback: first non-heading non-empty line
                for ln in body.splitlines():
                    s = ln.strip()
                    if s and not s.startswith("#") and not s.startswith(">") and not s.startswith("---"):
                        summary = re.sub(r"[*_`\[\]]", "", s)[:100]
                        break
            updated = meta["updated"] or datetime.date.fromtimestamp(md.stat().st_mtime).isoformat()
            docs.append(
                {
                    "path": rel,
                    "title": title,
                    "category": category,
                    "tags": meta["tags"],
                    "summary": summary,
                    "updated": updated,
                    "sources": meta["sources"],
                    "body": body,
                }
            )
    return docs


def rebuild_index():
    ensure_dirs()
    docs = iter_kb_docs()

    # 1. Build SQLite FTS5 index
    if DB_PATH.exists():
        try:
            DB_PATH.unlink()
        except OSError:
            pass

    conn = sqlite3.connect(str(DB_PATH))
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE docs (
            path TEXT PRIMARY KEY,
            title TEXT,
            category TEXT,
            tags TEXT,
            summary TEXT,
            updated TEXT,
            body TEXT
        )
        """
    )
    cur.execute(
        """
        CREATE VIRTUAL TABLE docs_fts USING fts5(
            path UNINDEXED,
            title_tok,
            tags_tok,
            summary_tok,
            body_tok
        )
        """
    )
    for d in docs:
        tags_str = ", ".join(d["tags"])
        cur.execute(
            "INSERT INTO docs VALUES (?, ?, ?, ?, ?, ?, ?)",
            (d["path"], d["title"], d["category"], tags_str, d["summary"], d["updated"], d["body"]),
        )
        cur.execute(
            "INSERT INTO docs_fts VALUES (?, ?, ?, ?, ?)",
            (
                d["path"],
                cjk_tokenize(d["title"]),
                cjk_tokenize(tags_str),
                cjk_tokenize(d["summary"]),
                cjk_tokenize(d["body"]),
            ),
        )
    conn.commit()
    conn.close()

    # 2. Generate INDEX.md
    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [
        "# 个人知识库总索引（INDEX）",
        "",
        f"> 自动生成于 `{now_str}` · 共收录 **{len(docs)}** 篇知识卡片。",
        "> 维护原则：**新增前必先查重；同主题直接更新合并，绝不新建冗余副本。**",
        "",
    ]
    for cat, cat_name in CATEGORIES.items():
        cat_docs = [d for d in docs if d["category"] == cat or d["path"].startswith(cat + "/")]
        lines.append(f"## {cat_name} (`{cat}/`) — {len(cat_docs)} 篇")
        lines.append("")
        if not cat_docs:
            lines.append("_暂无记录_")
            lines.append("")
            continue
        lines.append("| 文档 | 标签 | 摘要 | 更新日期 |")
        lines.append("| :--- | :--- | :--- | :--- |")
        for d in sorted(cat_docs, key=lambda x: x["updated"], reverse=True):
            t_link = f"[{d['title']}]({d['path']})"
            tags_s = " / ".join(d["tags"][:6]) if d["tags"] else "-"
            sum_s = d["summary"].replace("|", "｜").replace("\n", " ")
            lines.append(f"| {t_link} | {tags_s} | {sum_s} | {d['updated']} |")
        lines.append("")

    INDEX_PATH.write_text("\n".join(lines), encoding="utf-8")
    return {"total_docs": len(docs), "index_path": str(INDEX_PATH), "db_path": str(DB_PATH)}


def search_kb(query: str, category: str = "", limit: int = 8):
    if not DB_PATH.exists():
        rebuild_index()

    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    terms = cjk_query_terms(query, include_unigrams=False)
    if not terms:
        sql = "SELECT path, title, category, tags, summary, updated FROM docs"
        params = []
        if category:
            sql += " WHERE category = ?"
            params.append(category)
        sql += " ORDER BY updated DESC LIMIT ?"
        params.append(limit)
        rows = [dict(r) for r in cur.execute(sql, params).fetchall()]
        conn.close()
        return rows

    def run_fts(term_list):
        expr = " OR ".join(f'"{t.replace(chr(34), "")}"' for t in term_list[:20])
        sql = """
            SELECT d.path, d.title, d.category, d.tags, d.summary, d.updated,
                   bm25(docs_fts, 0.0, 10.0, 6.0, 4.0, 1.0) AS score
            FROM docs_fts f
            JOIN docs d ON d.path = f.path
            WHERE docs_fts MATCH ?
        """
        params = [expr]
        if category:
            sql += " AND d.category = ?"
            params.append(category)
        sql += " ORDER BY score ASC LIMIT ?"
        params.append(limit)
        return [dict(r) for r in cur.execute(sql, params).fetchall()]

    rows = []
    try:
        rows = run_fts(terms)
        if not rows:
            # Fallback 1: exact LIKE substring match
            like = f"%{query.strip()}%"
            sql_fb = """
                SELECT path, title, category, tags, summary, updated, 0.0 AS score
                FROM docs
                WHERE (title LIKE ? OR tags LIKE ? OR summary LIKE ? OR body LIKE ?)
            """
            fb_params = [like, like, like, like]
            if category:
                sql_fb += " AND category = ?"
                fb_params.append(category)
            sql_fb += " LIMIT ?"
            fb_params.append(limit)
            rows = [dict(r) for r in cur.execute(sql_fb, fb_params).fetchall()]
        if not rows:
            # Fallback 2: broader unigram FTS
            broad = cjk_query_terms(query, include_unigrams=True)
            if broad and broad != terms:
                rows = run_fts(broad)
    except sqlite3.OperationalError:
        like = f"%{query.strip()}%"
        sql_fb = """
            SELECT path, title, category, tags, summary, updated, 0.0 AS score
            FROM docs
            WHERE (title LIKE ? OR tags LIKE ? OR summary LIKE ? OR body LIKE ?)
        """
        fb_params = [like, like, like, like]
        if category:
            sql_fb += " AND category = ?"
            fb_params.append(category)
        sql_fb += " LIMIT ?"
        fb_params.append(limit)
        rows = [dict(r) for r in cur.execute(sql_fb, fb_params).fetchall()]
    conn.close()
    return rows


def git_run(args):
    proc = subprocess.run(
        ["git", "-C", str(KB_ROOT)] + args,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return proc.returncode, proc.stdout.strip(), proc.stderr.strip()


def sync_pull():
    # Only pull if remote branch exists
    rc, out, err = git_run(["rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}"])
    if rc == 0:
        rc2, out2, err2 = git_run(["pull", "--rebase"])
        rebuild_index()
        return {"pulled": rc2 == 0, "stdout": out2, "stderr": err2}
    rebuild_index()
    return {"pulled": False, "stdout": "No upstream branch yet", "stderr": ""}


def sync_push(commit_message: str):
    git_run(["add", "-A"])
    rc_diff, out_diff, _ = git_run(["status", "--porcelain"])
    if not out_diff:
        return {"committed": False, "pushed": False, "message": "Nothing to commit"}

    rc_c, out_c, err_c = git_run(["commit", "-m", commit_message])
    if rc_c != 0:
        return {"committed": False, "pushed": False, "message": err_c or out_c}

    # Ensure branch is main
    rc_b, branch, _ = git_run(["rev-parse", "--abbrev-ref", "HEAD"])
    branch = branch or "main"
    rc_p, out_p, err_p = git_run(["push", "-u", "origin", branch])
    return {
        "committed": True,
        "pushed": rc_p == 0,
        "branch": branch,
        "stdout": out_p,
        "stderr": err_p,
    }


def upsert_doc(rel_path: str, title: str, category: str, tags: list, summary: str, content: str, sources=None, push=False, commit_msg=""):
    ensure_dirs()
    rel_path = rel_path.replace("\\", "/").lstrip("/")
    if category not in CATEGORIES:
        raise ValueError(f"Invalid category '{category}'. Must be one of: {list(CATEGORIES.keys())}")
    if not rel_path.startswith(category + "/"):
        rel_path = f"{category}/{Path(rel_path).name}"
    if not rel_path.endswith(".md"):
        rel_path += ".md"

    target = KB_ROOT / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)

    # Merge existing sources if updating an existing doc
    existing_sources = []
    if target.exists():
        old_meta, _ = parse_frontmatter(target.read_text(encoding="utf-8", errors="replace"))
        existing_sources = old_meta.get("sources", [])
    merged_sources = list(dict.fromkeys(existing_sources + (sources or [])))

    today = datetime.date.today().isoformat()
    # Strip any accidental frontmatter in content
    _, clean_body = parse_frontmatter(content)
    full_text = build_frontmatter(title, category, tags, summary, today, merged_sources) + clean_body.lstrip()
    target.write_text(full_text, encoding="utf-8")

    idx_info = rebuild_index()
    res = {"path": rel_path, "updated": today, "index": idx_info}
    if push:
        msg = commit_msg or f"kb: update {rel_path}"
        res["git"] = sync_push(msg)
    return res


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Personal KB Manager")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("rebuild", help="Rebuild INDEX.md and SQLite FTS5 index")

    p_search = sub.add_parser("search", help="Search knowledge base")
    p_search.add_argument("query", nargs="?", default="")
    p_search.add_argument("--category", default="")
    p_search.add_argument("--limit", type=int, default=8)

    p_read = sub.add_parser("read", help="Read a document by relative path")
    p_read.add_argument("path")

    p_sync = sub.add_parser("sync", help="Pull latest and rebuild index")
    p_sync.add_argument("--push", action="store_true")
    p_sync.add_argument("--message", default="kb: sync knowledge base")

    args = parser.parse_args()
    if args.cmd == "rebuild":
        print(json.dumps(rebuild_index(), ensure_ascii=False, indent=2))
    elif args.cmd == "search":
        print(json.dumps(search_kb(args.query, args.category, args.limit), ensure_ascii=False, indent=2))
    elif args.cmd == "read":
        p = KB_ROOT / args.path
        if not p.exists():
            print(f"Not found: {args.path}", file=sys.stderr)
            sys.exit(1)
        print(p.read_text(encoding="utf-8", errors="replace"))
    elif args.cmd == "sync":
        if args.push:
            rebuild_index()
            print(json.dumps(sync_push(args.message), ensure_ascii=False, indent=2))
        else:
            print(json.dumps(sync_pull(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

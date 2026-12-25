#!/usr/bin/env python3
"""
Extract clean user/assistant conversation digests from Antigravity brain/*/transcript.jsonl.
Automatically resolves truncated assistant responses from transcript_full.jsonl when available.
"""

import argparse
import datetime
import json
import os
import re
from pathlib import Path

BRAIN_DIR = Path(os.path.expanduser("~")) / ".gemini" / "antigravity" / "brain"


def clean_user_text(text: str) -> str:
    m = re.search(r"<USER_REQUEST>(.*?)</USER_REQUEST>", text, re.S)
    if m:
        text = m.group(1)
    text = re.sub(r"<ADDITIONAL_METADATA>.*?</ADDITIONAL_METADATA>", "", text, flags=re.S)
    text = re.sub(r"<SYSTEM_MESSAGE>.*?</SYSTEM_MESSAGE>", "", text, flags=re.S)
    text = re.sub(r"<USER_SETTINGS_CHANGE>.*?</USER_SETTINGS_CHANGE>", "", text, flags=re.S)
    return text.strip()


def load_full_map(full_path: Path, needed_steps: set) -> dict:
    if not needed_steps or not full_path.exists():
        return {}
    out = {}
    with full_path.open("r", encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            si = rec.get("step_index")
            if si in needed_steps and isinstance(rec.get("content"), str):
                out[si] = rec["content"]
    return out


def parse_transcript(conv_dir: Path, max_chars_per_msg: int = 4000):
    t_path = conv_dir / ".system_generated" / "logs" / "transcript.jsonl"
    full_path = conv_dir / ".system_generated" / "logs" / "transcript_full.jsonl"
    raw_turns = []
    needed_full = set()

    with t_path.open("r", encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue

            rtype = rec.get("type", "")
            source = rec.get("source", "")
            si = rec.get("step_index")
            content = rec.get("content")
            trunc = rec.get("truncated_fields") or []

            if rtype == "USER_INPUT" and source == "USER_EXPLICIT" and isinstance(content, str):
                txt = clean_user_text(content)
                if txt:
                    raw_turns.append(("USER", si, txt, "content" in trunc))
                    if "content" in trunc:
                        needed_full.add(si)
            elif rtype == "PLANNER_RESPONSE" and isinstance(content, str) and content.strip():
                raw_turns.append(("ASSISTANT", si, content.strip(), "content" in trunc))
                if "content" in trunc:
                    needed_full.add(si)

    full_map = load_full_map(full_path, needed_full)
    turns = []
    for role, si, txt, is_trunc in raw_turns:
        if is_trunc and si in full_map:
            txt = clean_user_text(full_map[si]) if role == "USER" else full_map[si].strip()
        if txt:
            turns.append((role, txt[:max_chars_per_msg]))
    return turns


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    # Clean previous md files
    for old in out_dir.glob("*.md"):
        old.unlink()

    catalog = []
    for conv_dir in sorted(BRAIN_DIR.iterdir()):
        if not conv_dir.is_dir():
            continue
        t_path = conv_dir / ".system_generated" / "logs" / "transcript.jsonl"
        if not t_path.exists():
            continue
        turns = parse_transcript(conv_dir)
        user_count = sum(1 for t in turns if t[0] == "USER")
        asst_count = sum(1 for t in turns if t[0] == "ASSISTANT")
        if user_count == 0:
            continue  # Skip subagent-only conversations

        mtime = datetime.datetime.fromtimestamp(t_path.stat().st_mtime).strftime("%Y-%m-%d %H:%M")
        first_user = next((t[1].replace("\n", " ")[:120] for t in turns if t[0] == "USER"), "")
        out_md = out_dir / f"{conv_dir.name}.md"
        md_lines = [f"# Conversation {conv_dir.name}", f"- Last Modified: {mtime}", f"- User Turns: {user_count} | Assistant Turns: {asst_count}", ""]
        for r, txt in turns:
            md_lines.append(f"## {r}\n{txt}\n")
        out_md.write_text("\n".join(md_lines), encoding="utf-8")

        catalog.append(
            {
                "conv_id": conv_dir.name,
                "mtime": mtime,
                "user_turns": user_count,
                "assistant_turns": asst_count,
                "digest_kb": round(out_md.stat().st_size / 1024, 1),
                "first_user": first_user,
            }
        )

    (out_dir / "_catalog.json").write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Extracted {len(catalog)} user conversations -> {out_dir}")
    for c in sorted(catalog, key=lambda x: x["mtime"], reverse=True):
        print(f"{c['mtime']} | {c['conv_id'][:8]} | U:{c['user_turns']:3d} A:{c['assistant_turns']:3d} | {c['digest_kb']:6.1f} KB | {c['first_user'][:65]}")


if __name__ == "__main__":
    main()

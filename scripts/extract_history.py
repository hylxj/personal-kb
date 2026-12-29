#!/usr/bin/env python3
r"""
Extract clean user/assistant conversation digests from Antigravity brain/*/transcript.jsonl.
Supports TRUE step-level incremental extraction:
  --incremental : Only extract turns NEWER than .kb_state.json (by last_step_index, or by created_at
                  for legacy string-mtime state entries). Auto-splits large deltas into <=36KB chunks
                  so agents never hit read_file truncation, and skips self-automation transcripts.
  --mark-done   : Advance .kb_state.json watermarks (mtime + last_step_index) using the exact
                  _watermarks.json snapshot written by the preceding extract run (or all conversations
                  when --all is passed / no snapshot exists).
"""

import argparse
import datetime
import json
import os
import re
from pathlib import Path

BRAIN_DIR = Path(os.path.expanduser("~")) / ".gemini" / "antigravity" / "brain"
STATE_PATH = Path(__file__).resolve().parent.parent / ".kb_state.json"
SELF_AUTOMATION_PREFIX = "执行每日个人知识库（D:\\personal-kb）增量自动沉淀任务"
MAX_CHUNK_BYTES = 36 * 1024  # Keep every digest file safely under 46KB read_file cap


def clean_user_text(text: str) -> str:
    m = re.search(r"<USER_REQUEST>(.*?)</USER_REQUEST>", text, re.S)
    if m:
        text = m.group(1)
    text = re.sub(r"<ADDITIONAL_METADATA>.*?</ADDITIONAL_METADATA>", "", text, flags=re.S)
    text = re.sub(r"<SYSTEM_MESSAGE>.*?</SYSTEM_MESSAGE>", "", text, flags=re.S)
    text = re.sub(r"<USER_SETTINGS_CHANGE>.*?</USER_SETTINGS_CHANGE>", "", text, flags=re.S)
    return text.strip()


def parse_iso_utc_ts(iso_str: str):
    if not iso_str or not isinstance(iso_str, str):
        return None
    s = iso_str.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        dt = datetime.datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=datetime.timezone.utc)
        return dt.timestamp()
    except Exception:
        return None


def parse_local_mtime_ts(mtime_str: str):
    if not mtime_str or not isinstance(mtime_str, str):
        return None
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
        try:
            dt = datetime.datetime.strptime(mtime_str.strip(), fmt)
            # Treat naive string as local machine time (e.g. Asia/Shanghai)
            return dt.timestamp()
        except ValueError:
            continue
    return None


def format_local_ts(ts):
    if ts is None:
        return ""
    try:
        return datetime.datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M")
    except Exception:
        return ""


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


def parse_transcript(
    conv_dir: Path,
    after_step_index: int = -1,
    after_ts=None,
    max_chars_per_msg: int = 3500,
):
    """Parse transcript turns newer than after_step_index (or after_ts for legacy state).

    Returns: (turns, max_step_index, first_user_preview, is_self_automation)
    Each turn is (role, step_index, local_time_str, text).
    """
    t_path = conv_dir / ".system_generated" / "logs" / "transcript.jsonl"
    full_path = conv_dir / ".system_generated" / "logs" / "transcript_full.jsonl"
    raw_turns = []
    needed_full = set()
    max_step = -1
    first_user_preview = ""
    is_self_automation = False

    with t_path.open("r", encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue

            si = rec.get("step_index")
            if isinstance(si, int) and si > max_step:
                max_step = si

            rtype = rec.get("type", "")
            source = rec.get("source", "")
            content = rec.get("content")
            trunc = rec.get("truncated_fields") or []
            created_ts = parse_iso_utc_ts(rec.get("created_at", ""))

            # Inspect very first explicit user turn for topic preview & self-automation detection
            if not first_user_preview and rtype == "USER_INPUT" and source == "USER_EXPLICIT" and isinstance(content, str):
                u0 = clean_user_text(content)
                if u0:
                    first_user_preview = u0.replace("\n", " ")[:120]
                    if u0.startswith(SELF_AUTOMATION_PREFIX):
                        is_self_automation = True

            # Incremental filter: step_index takes precedence; else fall back to legacy timestamp
            if after_step_index >= 0:
                if isinstance(si, int) and si <= after_step_index:
                    continue
            elif after_ts is not None and created_ts is not None:
                # Add 60s buffer for minute-precision legacy mtime strings
                if created_ts <= after_ts + 59:
                    continue

            if rtype == "USER_INPUT" and source == "USER_EXPLICIT" and isinstance(content, str):
                txt = clean_user_text(content)
                if txt:
                    raw_turns.append(("USER", si, created_ts, txt, "content" in trunc))
                    if "content" in trunc:
                        needed_full.add(si)
            elif rtype == "PLANNER_RESPONSE" and isinstance(content, str) and content.strip():
                raw_turns.append(("ASSISTANT", si, created_ts, content.strip(), "content" in trunc))
                if "content" in trunc:
                    needed_full.add(si)

    full_map = load_full_map(full_path, needed_full)
    turns = []
    for role, si, created_ts, txt, is_trunc in raw_turns:
        if is_trunc and si in full_map:
            txt = clean_user_text(full_map[si]) if role == "USER" else full_map[si].strip()
        if txt:
            if len(txt) > max_chars_per_msg:
                txt = txt[:max_chars_per_msg] + "\n...[truncated]"
            turns.append((role, si, format_local_ts(created_ts), txt))
    return turns, max_step, first_user_preview, is_self_automation


def write_chunked_digests(out_dir: Path, conv_id: str, mtime: str, turns: list, prev_step: int, max_step: int):
    """Write turns into one file (or multiple <=MAX_CHUNK_BYTES parts) so every file fits in one read_file."""
    u_cnt = sum(1 for t in turns if t[0] == "USER")
    a_cnt = sum(1 for t in turns if t[0] == "ASSISTANT")
    header_base = [
        f"# Conversation {conv_id}",
        f"- Last Modified: {mtime}",
        f"- Step Range: {prev_step + 1 if prev_step >= 0 else 0} .. {max_step}",
        f"- New Turns: User={u_cnt} | Assistant={a_cnt}",
        "",
    ]
    blocks = []
    for role, si, ts_str, txt in turns:
        tag = f"## {role} (step {si}{', ' + ts_str if ts_str else ''})\n{txt}\n"
        blocks.append(tag)

    full_text = "\n".join(header_base + blocks)
    if len(full_text.encode("utf-8")) <= MAX_CHUNK_BYTES:
        out_md = out_dir / f"{conv_id}.md"
        out_md.write_text(full_text, encoding="utf-8")
        return [out_md]

    # Split into clean turn-aligned parts
    parts = []
    cur_blocks = []
    cur_bytes = len(("\n".join(header_base)).encode("utf-8")) + 64
    for b in blocks:
        b_bytes = len(b.encode("utf-8")) + 2
        if cur_blocks and cur_bytes + b_bytes > MAX_CHUNK_BYTES:
            parts.append(cur_blocks)
            cur_blocks = [b]
            cur_bytes = len(("\n".join(header_base)).encode("utf-8")) + 64 + b_bytes
        else:
            cur_blocks.append(b)
            cur_bytes += b_bytes
    if cur_blocks:
        parts.append(cur_blocks)

    written = []
    total_parts = len(parts)
    for idx, p_blocks in enumerate(parts, 1):
        out_md = out_dir / f"{conv_id}_part{idx}of{total_parts}.md"
        part_hdr = list(header_base)
        part_hdr.insert(1, f"- Part: {idx} / {total_parts}")
        out_md.write_text("\n".join(part_hdr + p_blocks), encoding="utf-8")
        written.append(out_md)
    return written


def load_state():
    if STATE_PATH.exists():
        try:
            return json.loads(STATE_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"last_full_ingest": "", "processed_conversations": {}}


def save_state(state: dict):
    STATE_PATH.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def parse_prev_entry(entry):
    """Return (prev_mtime_str, prev_step_index_int, prev_legacy_ts_or_None)."""
    if isinstance(entry, dict):
        pm = str(entry.get("mtime") or "")
        ps = entry.get("last_step_index")
        ps_int = int(ps) if isinstance(ps, int) else -1
        return pm, ps_int, (parse_local_mtime_ts(pm) if ps_int < 0 else None)
    if isinstance(entry, str) and entry.strip():
        return entry.strip(), -1, parse_local_mtime_ts(entry.strip())
    return "", -1, None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-dir", default=str(Path(__file__).resolve().parent.parent / "scratch" / "incremental"))
    parser.add_argument("--incremental", action="store_true", help="Only extract turns new since .kb_state.json")
    parser.add_argument("--mark-done", action="store_true", help="Advance .kb_state.json watermarks from latest extract snapshot")
    parser.add_argument("--all", action="store_true", help="With --mark-done: snapshot all current conversations")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    wm_path = out_dir / "_watermarks.json"

    state = load_state()
    processed = state.get("processed_conversations", {})

    if args.mark_done:
        if not args.all and wm_path.exists():
            try:
                snap = json.loads(wm_path.read_text(encoding="utf-8"))
                if isinstance(snap, dict) and snap:
                    processed.update(snap)
                    state["processed_conversations"] = processed
                    state["last_incremental_sync"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    save_state(state)
                    print(f"Updated {STATE_PATH} with {len(snap)} extracted conversation watermarks (total tracked: {len(processed)}).")
                    return
            except Exception:
                pass

        # Fallback / --all: snapshot current mtime + max_step_index for every conversation
        all_wm = {}
        for conv_dir in sorted(BRAIN_DIR.iterdir()):
            if not conv_dir.is_dir():
                continue
            t_path = conv_dir / ".system_generated" / "logs" / "transcript.jsonl"
            if not t_path.exists():
                continue
            mtime = datetime.datetime.fromtimestamp(t_path.stat().st_mtime).strftime("%Y-%m-%d %H:%M")
            max_step = -1
            with t_path.open("r", encoding="utf-8", errors="replace") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        si = json.loads(line).get("step_index")
                        if isinstance(si, int) and si > max_step:
                            max_step = si
                    except json.JSONDecodeError:
                        continue
            all_wm[conv_dir.name] = {"mtime": mtime, "last_step_index": max_step}
        processed.update(all_wm)
        state["processed_conversations"] = processed
        state["last_incremental_sync"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        save_state(state)
        print(f"Updated {STATE_PATH} with all {len(all_wm)} conversation watermarks.")
        return

    # Extraction mode: clean old digest files
    for old in out_dir.glob("*.md"):
        old.unlink()

    catalog = []
    watermarks = {}
    skipped_self = 0

    for conv_dir in sorted(BRAIN_DIR.iterdir()):
        if not conv_dir.is_dir():
            continue
        t_path = conv_dir / ".system_generated" / "logs" / "transcript.jsonl"
        if not t_path.exists():
            continue
        mtime = datetime.datetime.fromtimestamp(t_path.stat().st_mtime).strftime("%Y-%m-%d %H:%M")

        prev_mtime, prev_step, prev_ts = parse_prev_entry(processed.get(conv_dir.name))
        if args.incremental and prev_mtime and prev_mtime >= mtime and prev_step >= 0:
            continue

        turns, max_step, first_user, is_self = parse_transcript(
            conv_dir,
            after_step_index=(prev_step if args.incremental else -1),
            after_ts=(prev_ts if args.incremental else None),
        )
        if is_self or not first_user:
            if is_self:
                skipped_self += 1
            if is_self or conv_dir.name in processed:
                watermarks[conv_dir.name] = {"mtime": mtime, "last_step_index": max_step}
            continue

        user_count = sum(1 for t in turns if t[0] == "USER")
        asst_count = sum(1 for t in turns if t[0] == "ASSISTANT")
        if user_count == 0 and asst_count == 0:
            # No new turns, still record upgraded step watermark if legacy entry
            if conv_dir.name in processed:
                watermarks[conv_dir.name] = {"mtime": mtime, "last_step_index": max_step}
            continue

        files_written = write_chunked_digests(out_dir, conv_dir.name, mtime, turns, prev_step, max_step)
        total_kb = round(sum(p.stat().st_size for p in files_written) / 1024, 1)
        watermarks[conv_dir.name] = {"mtime": mtime, "last_step_index": max_step}

        first_new_user = next((t[3].replace("\n", " ")[:120] for t in turns if t[0] == "USER"), first_user)
        catalog.append(
            {
                "conv_id": conv_dir.name,
                "mtime": mtime,
                "prev_step": prev_step,
                "max_step": max_step,
                "user_turns": user_count,
                "assistant_turns": asst_count,
                "files": [p.name for p in files_written],
                "digest_kb": total_kb,
                "first_new_user": first_new_user,
            }
        )

    wm_path.write_text(json.dumps(watermarks, ensure_ascii=False, indent=2), encoding="utf-8")
    (out_dir / "_catalog.json").write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"Extracted {len(catalog)} {'incremental ' if args.incremental else ''}conversations"
        f"{f' (skipped {skipped_self} self-sync runs)' if skipped_self else ''} -> {out_dir}"
    )
    for c in sorted(catalog, key=lambda x: x["mtime"], reverse=True):
        part_tag = f" ({len(c['files'])} parts)" if len(c["files"]) > 1 else ""
        print(
            f"{c['mtime']} | {c['conv_id'][:8]} | step:{c['prev_step']}->{c['max_step']} "
            f"| U:{c['user_turns']:3d} A:{c['assistant_turns']:3d} | {c['digest_kb']:5.1f} KB{part_tag} "
            f"| {c['first_new_user'][:60]}"
        )


if __name__ == "__main__":
    main()

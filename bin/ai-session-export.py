#!/usr/bin/env python3
"""UDO v3 "Bassoon" — Crash-Proof, Secret-Redacted Multi-Harness Session Exporter.

Converts native AI CLI JSONL/JSON session logs (Claude Code, Antigravity,
Codex CLI, Gemini CLI) into clean, portable, secret-redacted Markdown files.

Dual-writes idempotently (keyed by session_id):
  1. <project>/project-data/sessions/YYYY-MM-DD-HHMM-<tool>-<short_id>.md
     (ONLY if <project>/project-data/ already exists — never pollutes other repos)
  2. ~/Documents/AI-Sessions/<project-name>/YYYY-MM-DD-HHMM-<tool>-<short_id>.md
     (always mirrored to your personal account-proof archive)

Usage:
  ai-session-export.py --hook                  # Claude Code Stop/PreCompact/SessionEnd hook
  ai-session-export.py --sync [--days 7|--all] # Sync recent/all logs across all tools
  ai-session-export.py --file PATH --tool TOOL [--dry-run] [--out PATH]
"""

import argparse
import datetime
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

HOME = Path.home()
VAULT_ROOT = HOME / "AI-Sessions"
CACHE_DIR = HOME / ".cache" / "udo-v3"
STATE_CACHE = CACHE_DIR / "export-state.json"
SYNC_LOG = CACHE_DIR / "sync.log"
PROJECTS_ROOTS = [
    HOME / "Documents" / "Projects",
    HOME / "Projects",
    HOME / "projects",
    HOME / "code",
]

MAX_TOOL_OUTPUT_CHARS = 25000  # Avoid multi-MB binary/base64 dumps while keeping real CLI output verbatim

# ---------------------------------------------------------------------------
# Secret Redaction (runs BEFORE any Markdown file is written to disk)
# ---------------------------------------------------------------------------

SECRET_PATTERNS: List[Tuple[re.Pattern, str]] = [
    # Private key blocks
    (
        re.compile(
            r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z0-9 ]*PRIVATE KEY-----",
            re.MULTILINE,
        ),
        "[REDACTED:PRIVATE_KEY]",
    ),
    # Anthropic / OpenAI / Stripe / generic sk- keys
    (re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}\b"), "[REDACTED:ANTHROPIC_KEY]"),
    (re.compile(r"\bsk-(?:proj-|live-|test-)?[A-Za-z0-9_-]{24,}\b"), "[REDACTED:API_KEY]"),
    # GitHub tokens
    (re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b"), "[REDACTED:GITHUB_TOKEN]"),
    (re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"), "[REDACTED:GITHUB_PAT]"),
    # Google API keys
    (re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"), "[REDACTED:GOOGLE_API_KEY]"),
    # Slack tokens
    (re.compile(r"\bxox[baprs]-[0-9A-Za-z-]{15,}\b"), "[REDACTED:SLACK_TOKEN]"),
    # AWS access keys
    (re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"), "[REDACTED:AWS_ACCESS_KEY]"),
    # Bearer tokens
    (re.compile(r"(Bearer\s+)[A-Za-z0-9._~+/=-]{20,}", re.IGNORECASE), r"\1[REDACTED:BEARER_TOKEN]"),
    # JWTs (3 base64url segments)
    (
        re.compile(r"\beyJ[A-Za-z0-9_-]{15,}\.eyJ[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{15,}\b"),
        "[REDACTED:JWT]",
    ),
    # Credentialed URLs (postgres://user:pass@host, etc.)
    (
        re.compile(r"\b(postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis|amqp|https?)://([^:/\s@]+):([^@\s]{4,})@"),
        r"\1://\2:[REDACTED:PASSWORD]@",
    ),
    # .env-style secret assignments
    (
        re.compile(
            r"(?im)^(\s*(?:export\s+)?[A-Z0-9_]*(?:API_KEY|SECRET_KEY|ACCESS_TOKEN|REFRESH_TOKEN|AUTH_TOKEN|PRIVATE_KEY|PASSWORD|PASSWD|CLIENT_SECRET|SERVICE_ROLE_KEY|WEBHOOK_SECRET|SIGNING_SECRET)\s*=\s*)(['\"]?)([^\s'\"#\n]{8,})\2"
        ),
        r"\1\2[REDACTED:ENV_SECRET]\2",
    ),
]


def redact_secrets(text: str) -> str:
    if not text:
        return text
    out = text
    for pat, repl in SECRET_PATTERNS:
        out = pat.sub(repl, out)
    return out


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def log_err(msg: str) -> None:
    try:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open(SYNC_LOG, "a", encoding="utf-8") as fp:
            fp.write(f"[{ts}] {msg}\n")
    except Exception:
        pass


def atomic_write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(content, encoding="utf-8")
    os.replace(tmp, path)


def safe_slug(name: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9._-]+", "-", name.strip()).strip("-")
    return slug or "misc"


def parse_iso_dt(raw: Any) -> Optional[datetime.datetime]:
    if not raw or not isinstance(raw, str):
        return None
    try:
        s = raw.replace("Z", "+00:00")
        return datetime.datetime.fromisoformat(s).astimezone()
    except Exception:
        return None


def safe_is_dir(p: Path) -> bool:
    try:
        return p.is_dir()
    except OSError:
        return False


def project_root_from_cwd(cwd: Optional[str]) -> Tuple[Optional[Path], str]:
    """Resolve the project directory and clean vault folder name from a cwd path."""
    if not cwd:
        return None, "_unmapped"
    p = Path(cwd)
    # If cwd is inside a subfolder like <proj>/UDO or <proj>/UDO-v2.0, check parent
    if p.name in ("UDO", "UDO-v2.0", "UDO Project"):
        if not safe_is_dir(p / "project-data"):
            p = p.parent
    for base in PROJECTS_ROOTS:
        try:
            rel = p.relative_to(base)
            parts = rel.parts
            if parts:
                return p, safe_slug(parts[0]) if len(parts) == 1 else safe_slug(parts[0]) + (f"__{safe_slug(parts[1])}" if len(parts) >= 2 and safe_is_dir(base / parts[0] / parts[1]) and not safe_is_dir(base / parts[0] / ".git") else "")
        except Exception:
            continue
    return (p if safe_is_dir(p) else None), safe_slug(p.name or "home")


def format_tool_block(name: str, args_text: str = "", output_text: str = "") -> str:
    parts = [f"> **Tool:** `{name}`"]
    if args_text:
        args_clean = args_text.strip()
        if len(args_clean) > 400:
            parts.append(
                f"<details><summary>Tool input ({len(args_clean):,} chars)</summary>\n\n```\n{args_clean[:4000]}\n```\n\n</details>"
            )
        else:
            parts.append(f"```text\n{args_clean}\n```")
    if output_text:
        out_clean = output_text.strip()
        truncated_note = ""
        if len(out_clean) > MAX_TOOL_OUTPUT_CHARS:
            truncated_note = f" (truncated from {len(out_clean):,} chars)"
            out_clean = out_clean[:MAX_TOOL_OUTPUT_CHARS] + "\n... [truncated]"
        if len(out_clean) > 350 or "\n" in out_clean:
            parts.append(
                f"<details><summary>Tool output ({len(out_clean):,} chars{truncated_note})</summary>\n\n```text\n{out_clean}\n```\n\n</details>"
            )
        else:
            parts.append(f"```text\n{out_clean}\n```")
    return "\n\n".join(parts)


# ---------------------------------------------------------------------------
# Tool-Specific Parsers
# ---------------------------------------------------------------------------

def parse_claude_jsonl(path: Path, fallback_cwd: Optional[str] = None) -> Optional[Dict[str, Any]]:
    turns: List[Dict[str, Any]] = []
    session_id = path.stem
    cwd = fallback_cwd
    started_dt: Optional[datetime.datetime] = None
    model = ""

    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return None

    for line in lines:
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue

        if obj.get("isSidechain"):
            continue
        if not cwd and obj.get("cwd"):
            cwd = obj["cwd"]
        if obj.get("sessionId"):
            session_id = str(obj["sessionId"])

        rtype = obj.get("type")
        if rtype not in ("user", "assistant"):
            continue

        ts = parse_iso_dt(obj.get("timestamp"))
        if ts and started_dt is None:
            started_dt = ts

        msg = obj.get("message") or {}
        if rtype == "assistant" and msg.get("model") and not model:
            model = str(msg["model"])

        content = msg.get("content")
        blocks: List[str] = []

        if isinstance(content, str):
            text = content.strip()
            if text:
                blocks.append(text)
        elif isinstance(content, list):
            for item in content:
                if not isinstance(item, dict):
                    continue
                itype = item.get("type")
                if itype == "text":
                    t = (item.get("text") or "").strip()
                    if t:
                        blocks.append(t)
                elif itype == "tool_use":
                    tname = item.get("name", "tool")
                    tinput = item.get("input", {})
                    if isinstance(tinput, dict):
                        # Prefer concise summary for bash/read/edit
                        if "command" in tinput:
                            arg_s = str(tinput["command"])
                        elif "file_path" in tinput:
                            arg_s = str(tinput["file_path"])
                        else:
                            arg_s = json.dumps(tinput, ensure_ascii=False)[:1200]
                    else:
                        arg_s = str(tinput)[:1200]
                    blocks.append(format_tool_block(tname, args_text=arg_s))
                elif itype == "tool_result":
                    res_c = item.get("content")
                    if isinstance(res_c, list):
                        res_s = "\n".join(
                            str(x.get("text", "")) for x in res_c if isinstance(x, dict)
                        )
                    else:
                        res_s = str(res_c or "")
                    if res_s.strip():
                        blocks.append(format_tool_block("tool_result", output_text=res_s))
                # Skip raw "thinking" blocks to keep transcripts crisp and readable

        if blocks:
            role = "User" if rtype == "user" else "Assistant"
            # Collapse pure tool_result user messages into Tool Output section
            if rtype == "user" and isinstance(content, list) and all(
                isinstance(x, dict) and x.get("type") == "tool_result" for x in content
            ):
                role = "Tool Output"
            turns.append({"role": role, "ts": ts, "body": "\n\n".join(blocks)})

    if not any(t["role"] == "User" for t in turns):
        return None

    return {
        "tool": "claude",
        "session_id": session_id,
        "cwd": cwd,
        "model": model,
        "started_dt": started_dt or datetime.datetime.fromtimestamp(path.stat().st_mtime).astimezone(),
        "source_file": str(path),
        "turns": turns,
    }


def parse_antigravity_jsonl(path: Path, include_subagents: bool = False) -> Optional[Dict[str, Any]]:
    conv_id = path.parent.parent.parent.name  # brain/<conv-id>/.system_generated/logs/transcript.jsonl
    turns: List[Dict[str, Any]] = []
    started_dt: Optional[datetime.datetime] = None
    model = ""
    detected_cwd: Optional[str] = None
    has_human_input = False

    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return None

    # Match macOS (/Users/x/Documents/Projects/proj), Linux (/home/x/.../Projects/proj), or Windows (C:\Users\x\Documents\Projects\proj)
    proj_re = re.compile(r"(?:/(?:Users|home)/[^/\s\"']+|(?:[A-Za-z]:[/\\]Users[/\\][^/\\\s\"']+))(?:[/\\]Documents)?[/\\][Pp]rojects[/\\]([^/\\\s\"'<>|]+)")
    proj_counts: Dict[str, int] = {}

    for line in lines:
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue

        ts = parse_iso_dt(obj.get("created_at"))
        if ts and started_dt is None:
            started_dt = ts

        rtype = obj.get("type", "")
        content = obj.get("content") or ""
        if not isinstance(content, str):
            content = json.dumps(content, ensure_ascii=False)

        for m in proj_re.finditer(content[:4000]):
            cand_name = m.group(1)
            if cand_name and not cand_name.startswith("."):
                proj_counts[cand_name] = proj_counts.get(cand_name, 0) + 1

        if rtype == "USER_INPUT":
            src = str(obj.get("source") or "").lower()
            if src == "user_explicit":
                has_human_input = True
            text = re.sub(r"</?USER_REQUEST>\s*", "", content).strip()
            if text:
                turns.append({"role": "User", "ts": ts, "body": text})

        elif rtype == "PLANNER_RESPONSE":
            if obj.get("model") and not model:
                model = str(obj["model"])
            blocks: List[str] = []
            text = content.strip()
            if text:
                blocks.append(text)
            for tc in obj.get("tool_calls") or []:
                if isinstance(tc, dict):
                    tname = tc.get("name") or tc.get("tool") or "tool"
                    targs = tc.get("args") or tc.get("arguments") or ""
                    if isinstance(targs, dict):
                        arg_s = json.dumps(targs, ensure_ascii=False)[:1000]
                    else:
                        arg_s = str(targs)[:1000]
                    blocks.append(format_tool_block(str(tname), args_text=arg_s))
            if blocks:
                turns.append({"role": "Assistant", "ts": ts, "body": "\n\n".join(blocks)})

        elif rtype == "GENERIC":
            text = content.strip()
            if text and len(text) > 5:
                turns.append({"role": "Tool Output", "ts": ts, "body": format_tool_block("output", output_text=text)})

    # Skip subagent-only conversations unless explicitly requested
    if not turns:
        return None
    if not include_subagents and not has_human_input:
        return None
    # Heuristic: Antigravity subagent prompts often start with parent-delegated "Audit the..." with only 1 turn and no follow-up
    # Check if there is a conversation metadata file or first USER_INPUT is a real interactive prompt
    if not any(t["role"] == "User" for t in turns):
        return None

    if proj_counts:
        top_proj, top_n = max(proj_counts.items(), key=lambda x: x[1])
        total_n = sum(proj_counts.values())
        # Use top project if dominant (>40% of project refs), else tag as _unmapped workspace-wide
        if top_n / max(total_n, 1) >= 0.4:
            base = next((b for b in PROJECTS_ROOTS if safe_is_dir(b)), PROJECTS_ROOTS[0])
            detected_cwd = str(base / top_proj)
        else:
            detected_cwd = None

    return {
        "tool": "antigravity",
        "session_id": conv_id,
        "cwd": detected_cwd,
        "model": model,
        "started_dt": started_dt or datetime.datetime.fromtimestamp(path.stat().st_mtime).astimezone(),
        "source_file": str(path),
        "turns": turns,
    }


def parse_codex_jsonl(path: Path) -> Optional[Dict[str, Any]]:
    turns: List[Dict[str, Any]] = []
    session_id = path.stem
    cwd: Optional[str] = None
    started_dt: Optional[datetime.datetime] = None
    model = ""

    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return None

    for line in lines:
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue

        ts = parse_iso_dt(obj.get("timestamp"))
        if ts and started_dt is None:
            started_dt = ts

        rtype = obj.get("type")
        payload = obj.get("payload") or {}
        if not isinstance(payload, dict):
            continue

        if rtype == "session_meta":
            if payload.get("id"):
                session_id = str(payload["id"])
            if payload.get("cwd"):
                cwd = str(payload["cwd"])
            if payload.get("model"):
                model = str(payload["model"])
        elif rtype == "response_item":
            role_raw = payload.get("role")
            if role_raw in ("user", "assistant"):
                c_list = payload.get("content") or []
                texts = [
                    str(x.get("text", "")).strip()
                    for x in c_list
                    if isinstance(x, dict) and x.get("text")
                ]
                body = "\n\n".join(t for t in texts if t)
                if body:
                    turns.append({"role": "User" if role_raw == "user" else "Assistant", "ts": ts, "body": body})
            elif payload.get("type") == "function_call":
                turns.append(
                    {
                        "role": "Assistant",
                        "ts": ts,
                        "body": format_tool_block(str(payload.get("name", "tool")), args_text=str(payload.get("arguments", ""))),
                    }
                )
            elif payload.get("type") == "function_call_output":
                out_s = str(payload.get("output", ""))
                if out_s.strip():
                    turns.append({"role": "Tool Output", "ts": ts, "body": format_tool_block("tool_result", output_text=out_s)})

    if not any(t["role"] == "User" for t in turns):
        return None

    return {
        "tool": "codex",
        "session_id": session_id,
        "cwd": cwd,
        "model": model,
        "started_dt": started_dt or datetime.datetime.fromtimestamp(path.stat().st_mtime).astimezone(),
        "source_file": str(path),
        "turns": turns,
    }


# ---------------------------------------------------------------------------
# Markdown Renderer & Dual-Writer
# ---------------------------------------------------------------------------

def render_markdown(session: Dict[str, Any], project_slug: str) -> str:
    started = session["started_dt"].strftime("%Y-%m-%d %H:%M:%S %Z")
    exported = datetime.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")
    header = [
        "---",
        f'tool: "{session["tool"]}"',
        f'session_id: "{session["session_id"]}"',
        f'project: "{project_slug}"',
        f'cwd: "{session.get("cwd") or ""}"',
        f'model: "{session.get("model") or ""}"',
        f'started_at: "{started}"',
        f'exported_at: "{exported}"',
        "redacted: true",
        "---",
        "",
        f'# Session Transcript — {project_slug} ({session["tool"]})',
        "",
    ]

    sections: List[str] = []
    for turn in session["turns"]:
        ts_str = turn["ts"].strftime("%H:%M:%S") if turn.get("ts") else ""
        heading = f'## {turn["role"]}' + (f" ({ts_str})" if ts_str else "")
        sections.append(f"{heading}\n\n{turn['body']}")

    raw_md = "\n".join(header) + "\n" + "\n\n---\n\n".join(sections) + "\n"
    return redact_secrets(raw_md)


def export_session(session: Dict[str, Any], dry_run: bool = False, custom_out: Optional[Path] = None) -> List[Path]:
    proj_dir, project_slug = project_root_from_cwd(session.get("cwd"))
    short_id = safe_slug(session["session_id"])[:8]
    stamp = session["started_dt"].strftime("%Y-%m-%d-%H%M")
    filename = f"{stamp}-{session['tool']}-{short_id}.md"

    md = render_markdown(session, project_slug)
    written: List[Path] = []

    if custom_out:
        if not dry_run:
            atomic_write(custom_out, md)
        written.append(custom_out)
        return written

    # Destination 1: Always write to personal account-proof vault
    vault_file = VAULT_ROOT / project_slug / filename
    if not dry_run:
        atomic_write(vault_file, md)
    written.append(vault_file)

    # Destination 2: Write into project-data/sessions/ ONLY if project-data/ exists
    try:
        if proj_dir and (proj_dir / "project-data").is_dir():
            proj_file = proj_dir / "project-data" / "sessions" / filename
            if not dry_run:
                atomic_write(proj_file, md)
            written.append(proj_file)
    except OSError:
        # Under macOS launchd TCC, ~/Documents/ may be restricted; vault write already succeeded.
        pass

    return written


# ---------------------------------------------------------------------------
# Sync Cache & Multi-Harness Discovery
# ---------------------------------------------------------------------------

def load_cache() -> Dict[str, Any]:
    try:
        return json.loads(STATE_CACHE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_cache(cache: Dict[str, Any]) -> None:
    try:
        atomic_write(STATE_CACHE, json.dumps(cache, indent=2))
    except Exception as exc:
        log_err(f"save_cache failed: {exc}")


def discover_sources(days: Optional[int] = 7) -> List[Tuple[str, Path]]:
    cutoff = (time.time() - days * 86400) if days is not None else 0.0
    found: List[Tuple[str, Path]] = []

    # 1. Claude Code
    claude_dir = HOME / ".claude" / "projects"
    if claude_dir.is_dir():
        for p in claude_dir.rglob("*.jsonl"):
            try:
                if p.stat().st_mtime >= cutoff:
                    found.append(("claude", p))
            except OSError:
                continue

    # 2. Antigravity
    ag_dir = HOME / ".gemini" / "antigravity" / "brain"
    if ag_dir.is_dir():
        for conv in ag_dir.iterdir():
            if not conv.is_dir():
                continue
            logs_dir = conv / ".system_generated" / "logs"
            cand = logs_dir / "transcript_full.jsonl"
            if not cand.is_file():
                cand = logs_dir / "transcript.jsonl"
            if cand.is_file():
                try:
                    if cand.stat().st_mtime >= cutoff:
                        found.append(("antigravity", cand))
                except OSError:
                    continue

    # 3. Codex CLI
    codex_dir = HOME / ".codex" / "sessions"
    if codex_dir.is_dir():
        for p in codex_dir.rglob("*.jsonl"):
            try:
                if p.stat().st_mtime >= cutoff:
                    found.append(("codex", p))
            except OSError:
                continue

    return found


def parse_by_tool(tool: str, path: Path, fallback_cwd: Optional[str] = None, include_subagents: bool = False) -> Optional[Dict[str, Any]]:
    if tool == "claude":
        return parse_claude_jsonl(path, fallback_cwd=fallback_cwd)
    if tool == "antigravity":
        return parse_antigravity_jsonl(path, include_subagents=include_subagents)
    if tool == "codex":
        return parse_codex_jsonl(path)
    return None


def run_sync(days: Optional[int], dry_run: bool = False, quiet: bool = False, include_subagents: bool = False) -> int:
    cache = load_cache()
    sources = discover_sources(days=days)
    exported_count = 0
    skipped_count = 0

    for tool, src in sources:
        try:
            st = src.stat()
        except OSError:
            continue
        key = str(src)
        prev = cache.get(key)
        if prev and prev.get("mtime") == st.st_mtime and prev.get("size") == st.st_size:
            skipped_count += 1
            continue

        session = parse_by_tool(tool, src, include_subagents=include_subagents)
        if not session:
            # Remember skipped empty/sidechain files so we don't re-parse every 60s
            if not dry_run:
                cache[key] = {"mtime": st.st_mtime, "size": st.st_size, "skipped": True}
            continue

        outs = export_session(session, dry_run=dry_run)
        exported_count += 1
        if not dry_run:
            cache[key] = {
                "mtime": st.st_mtime,
                "size": st.st_size,
                "outs": [str(o) for o in outs],
            }
        if not quiet:
            print(f"exported [{tool}] -> {outs[0]}")

    if not dry_run:
        save_cache(cache)
        udo_cli = Path(__file__).resolve().parent / "udo"
        if udo_cli.is_file():
            import subprocess
            # 1. Refresh remote UDO-v3 self-update status at most once every 24 hours
            self_cache = CACHE_DIR / "self-update.json"
            try:
                needs_self = (not self_cache.is_file()) or (time.time() - self_cache.stat().st_mtime > 24 * 3600)
                if needs_self:
                    subprocess.run([sys.executable, str(udo_cli), "self-check", "--quiet"], timeout=20, check=False)
            except Exception as exc:
                log_err(f"daily self-check skipped: {exc}")

            # 2. Refresh cached skills.sh update status at most once every 7 days
            skills_cache = CACHE_DIR / "skills-check.json"
            try:
                needs_skills = (not skills_cache.is_file()) or (time.time() - skills_cache.stat().st_mtime > 7 * 86400)
                if needs_skills:
                    subprocess.run([sys.executable, str(udo_cli), "skills-check", "--quiet"], timeout=45, check=False)
            except Exception as exc:
                log_err(f"weekly skills-check skipped: {exc}")

    if not quiet:
        print(f"sync complete: {exported_count} exported, {skipped_count} unchanged")
    return 0


def run_hook() -> int:
    """Handle Claude Code Stop / PreCompact / SessionEnd hook silently (never blocks)."""
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
    except Exception:
        payload = {}

    try:
        tpath = payload.get("transcript_path")
        cwd = payload.get("cwd")
        if tpath:
            src = Path(tpath)
            if src.is_file():
                session = parse_claude_jsonl(src, fallback_cwd=cwd)
                if session:
                    outs = export_session(session, dry_run=False)
                    # Update cache so launchd doesn't redo identical work
                    st = src.stat()
                    cache = load_cache()
                    cache[str(src)] = {
                        "mtime": st.st_mtime,
                        "size": st.st_size,
                        "outs": [str(o) for o in outs],
                    }
                    save_cache(cache)
    except Exception as exc:
        log_err(f"hook export error: {exc}")

    sys.stdout.write(json.dumps({"suppressOutput": True}))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="UDO v3 Multi-Harness Session Transcript Exporter")
    parser.add_argument("--hook", action="store_true", help="Run as Claude Code Stop/PreCompact/SessionEnd hook")
    parser.add_argument("--sync", action="store_true", help="Sync transcripts across Claude, Antigravity, and Codex")
    parser.add_argument("--days", type=int, default=7, help="With --sync, only scan logs modified within N days (default: 7)")
    parser.add_argument("--all", action="store_true", help="With --sync, scan ALL historical logs regardless of age")
    parser.add_argument("--include-subagents", action="store_true", help="Include Antigravity subagent transcripts")
    parser.add_argument("--file", type=str, help="Export a single transcript file")
    parser.add_argument("--tool", choices=["claude", "antigravity", "codex"], help="Tool type for --file")
    parser.add_argument("--out", type=str, help="Optional explicit output path for --file")
    parser.add_argument("--dry-run", action="store_true", help="Parse and print targets without writing files")
    parser.add_argument("--quiet", action="store_true", help="Suppress stdout summary")
    args = parser.parse_args()

    if args.hook:
        return run_hook()

    if args.file:
        if not args.tool:
            print("ERROR: --tool is required with --file", file=sys.stderr)
            return 1
        src = Path(args.file)
        session = parse_by_tool(args.tool, src, include_subagents=args.include_subagents)
        if not session:
            print("No exportable user turns found.", file=sys.stderr)
            return 1
        outs = export_session(session, dry_run=args.dry_run, custom_out=Path(args.out) if args.out else None)
        if not args.quiet:
            for o in outs:
                print(f"{'[dry-run] ' if args.dry_run else ''}wrote: {o}")
        return 0

    if args.sync:
        return run_sync(
            days=None if args.all else args.days,
            dry_run=args.dry_run,
            quiet=args.quiet,
            include_subagents=args.include_subagents,
        )

    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())

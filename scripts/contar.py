#!/usr/bin/env python3
"""Conta estatísticas verificáveis dos arquivos locais de sessão do OpenAI Codex.

Não abre o banco de autenticação nem transmite conteúdo. Custos, linhas alteradas,
commits e duração real de programação não são estimáveis com confiança pelos logs.
"""
import argparse
import collections
import datetime as dt
import json
import os
import pathlib
import sys


def codex_home():
    return pathlib.Path(os.environ.get("CODEX_HOME") or pathlib.Path.home() / ".codex").expanduser()


def session_files(home):
    """Sessões em instalações atuais usam rollout-*.jsonl; tolera outros .jsonl."""
    found = []
    for name in ("sessions", "archived_sessions"):
        root = home / name
        if root.is_dir():
            found.extend(p for p in root.rglob("*.jsonl") if p.is_file())
    return sorted(set(found))


def timestamp(value):
    if not value:
        return None
    try:
        result = dt.datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        if result.tzinfo is None:
            result = result.replace(tzinfo=dt.timezone.utc)
        return result.astimezone()
    except (ValueError, TypeError, OverflowError):
        return None


def is_model_id(value):
    """Keep actual model identifiers; exclude internal orchestration modes."""
    name = str(value).strip().lower()
    return name.startswith(("gpt-", "o1", "o3", "o4", "codex-")) and name != "codex-auto-review"


def read_session(path):
    """Stream a JSONL file, ignoring malformed/truncated lines and unknown events."""
    meta = {}
    items = []
    seen_records = set()
    try:
        with path.open(encoding="utf-8", errors="replace") as stream:
            for line in stream:
                try:
                    event = json.loads(line)
                except (ValueError, TypeError):
                    continue
                if not isinstance(event, dict):
                    continue
                kind, payload = event.get("type"), event.get("payload") or {}
                if not isinstance(payload, dict):
                    continue
                if kind == "session_meta" and not meta:
                    meta = payload
                elif kind == "turn_context":
                    # Context can name an internal review/override mode, not the
                    # model that generated the turn. Model ranking comes from usage.
                    continue
                elif kind == "response_item":
                    typ, role = payload.get("type"), payload.get("role")
                    when = timestamp(event.get("timestamp"))
                    if not when:
                        continue
                    if typ == "message" and role in ("user", "assistant"):
                        # Count exchange messages, never inspect or export prompt text.
                        if payload.get("content") is not None and not (isinstance(payload.get("content"), list) and not payload.get("content")):
                            key = ("message", payload.get("id") or (role, when.isoformat()))
                            if key not in seen_records:
                                seen_records.add(key)
                                items.append((when, role, None, None))
                    elif typ in ("function_call", "custom_tool_call"):
                        name = payload.get("name")
                        if name:
                            key = ("tool", payload.get("call_id") or payload.get("id") or (name, when.isoformat()))
                            if key not in seen_records:
                                seen_records.add(key)
                                items.append((when, "tool", str(name), None))
                elif kind == "token_usage_record":
                    # The `usage` and `turn_token_usage` describe the same turn.
                    # Never sum `thread_token_usage`, which is cumulative.
                    usage = payload.get("turn_token_usage") or payload.get("usage") or {}
                    response_id = payload.get("response_id") or payload.get("turn_id") or event.get("ordinal")
                    if not isinstance(usage, dict) or response_id in seen_records:
                        continue
                    seen_records.add(response_id)
                    when = timestamp(event.get("timestamp"))
                    if when:
                        model = payload.get("model")
                        if model and is_model_id(model):
                            items.append((when, "model", str(model), None))
                        items.append((when, "tokens", usage, None))
    except OSError:
        return meta, []
    return meta, items


def collect(home, year=None, start=None, end=None):
    files = session_files(home)
    sessions = {}
    for path in files:
        meta, items = read_session(path)
        sid = str(meta.get("session_id") or meta.get("id") or path.stem)
        rec = sessions.setdefault(sid, {"meta": meta, "items": [], "files": set()})
        rec["items"].extend(items)
        rec["files"].add(str(path))

    all_items = []
    for sid, rec in sessions.items():
        unique = {}
        for item in rec["items"]:
            when, kind, value, _ = item
            key = (when.isoformat(), kind, json.dumps(value, sort_keys=True, ensure_ascii=False) if isinstance(value, dict) else value)
            unique.setdefault(key, item)
        for item in unique.values():
            all_items.append((sid, *item[:3]))

    # Collect sanitized folder labels separately for on-screen use only.
    project_labels = {}
    for sid, rec in sessions.items():
        cwd = (rec.get("meta") or {}).get("cwd")
        if cwd:
            project_labels[sid] = pathlib.Path(str(cwd)).name or "Projeto"

    dates = sorted({x[1].date() for x in all_items})
    available = sorted({d.year for d in dates})
    if start:
        start_date = dt.date.fromisoformat(start)
    else:
        start_date = dt.date(year or dt.date.today().year, 1, 1) if year else None
    if end:
        end_date = dt.date.fromisoformat(end)
    else:
        end_date = dt.date(year or dt.date.today().year, 12, 31) if year else None
    selected = [x for x in all_items if (start_date is None or x[1].date() >= start_date)
                and (end_date is None or x[1].date() <= end_date)]

    prompts, responses, tools, models = [], [], collections.Counter(), collections.Counter()
    totals = collections.Counter()
    daily = collections.Counter()
    project_sessions = collections.Counter()
    session_activity = collections.defaultdict(list)
    session_tokens = collections.Counter()
    for sid, when, kind, value in selected:
        if kind == "user": prompts.append((sid, when))
        elif kind == "assistant": responses.append((sid, when))
        elif kind == "tool": tools[value] += 1
        elif kind == "model": models[value] += 1
        elif kind == "tokens":
            # Per-turn values only; cumulative thread totals intentionally omitted.
            for key in ("input_tokens", "output_tokens", "cached_input_tokens", "cache_write_input_tokens", "reasoning_output_tokens", "total_tokens"):
                value_n = value.get(key)
                if isinstance(value_n, (int, float)) and value_n >= 0:
                    totals[key] += value_n
                    session_tokens[sid] += value_n if key == "total_tokens" else 0
        daily[when.date().isoformat()] += 1
        session_activity[sid].append(when)
    for sid in session_activity:
        label = project_labels.get(sid)
        if label:
            project_sessions[label] += 1

    days = sorted(daily)
    dates_active = [dt.date.fromisoformat(d) for d in days]
    streak = best = 0
    streak_start = best_start = best_end = None
    for day in dates_active:
        if streak_start is None or (day - dates_active[dates_active.index(day)-1]).days != 1:
            streak, streak_start = 1, day
        else:
            streak += 1
        if streak > best:
            best, best_start, best_end = streak, streak_start, day

    hourly = collections.Counter(x[1].hour for x in prompts)
    session_durations = {}
    for sid, stamps in session_activity.items():
        stamps.sort()
        # Recorded interaction time estimate: sum gaps <= 15 minutes.
        session_durations[sid] = sum((b-a).total_seconds() for a,b in zip(stamps, stamps[1:])
                                     if (b-a).total_seconds() <= 900)
    start_value = min(days) if days else None
    end_value = max(days) if days else None
    return {
        "period": {"start": start.isoformat() if start else start_value,
                   "end": end.isoformat() if end else end_value, "year": year,
                   "available_years": available, "history": year is None and start is None and end is None},
        "sessions": len(session_activity), "prompts": len(prompts), "responses": len(responses),
        "messages": len(prompts) + len(responses), "days_active": len(days),
        "average_sessions_per_active_day": round(len(session_activity)/len(days), 2) if days else 0,
        "average_messages_per_session": round((len(prompts)+len(responses))/len(session_activity), 2) if session_activity else 0,
        "longest_streak_days": best, "streak_start": best_start.isoformat() if best_start else None,
        "streak_end": best_end.isoformat() if best_end else None,
        "peak_day": max(daily, key=daily.get) if daily else None,
        "peak_month": collections.Counter(d[:7] for d in days).most_common(1)[0][0] if days else None,
        "peak_hour": hourly.most_common(1)[0][0] if hourly else None,
        "longest_session_recorded_hours": round(max(session_durations.values(), default=0)/3600, 2),
        "recorded_interaction_hours_estimate": round(sum(session_durations.values())/3600, 2),
        "tokens": dict(totals), "models": dict(models), "tools": dict(tools),
        "projects": len(project_sessions), "top_projects": list(project_sessions.most_common(8)),
        "largest_token_session": max(session_tokens.values(), default=0),
        "daily_activity": dict(daily), "sessions_detected": len(sessions),
        "session_files": len(files), "available_years": available,
        "privacy": {"conversation_text_saved": False, "absolute_paths_included": False},
        "limitations": ["Cost is unavailable: Codex sessions do not establish subscription charges or a reliable API price.",
                        "Code lines, commits, file writes and programming languages are unavailable from these records.",
                        "Recorded interaction time sums gaps up to 15 minutes; it is an estimate, not measured active time."]
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--saida", required=True)
    ap.add_argument("--ano", type=int, default=None, help="Year to analyze (default: current year)")
    ap.add_argument("--inicio", help="Start date YYYY-MM-DD")
    ap.add_argument("--fim", help="End date YYYY-MM-DD")
    ap.add_argument("--pasta", help="Codex home (defaults to CODEX_HOME or ~/.codex)")
    ap.add_argument("--historico", action="store_true", help="Analyze all available dates")
    args = ap.parse_args()
    home = pathlib.Path(args.pasta).expanduser() if args.pasta else codex_home()
    year = None if args.historico or args.inicio or args.fim else (args.ano or dt.date.today().year)
    data = collect(home, year=year, start=args.inicio, end=args.fim)
    data["generated_at"] = dt.datetime.now().astimezone().isoformat()
    if data["sessions_detected"] == 0:
        sys.exit(f"Não encontrei sessões Codex em {home} (sessions/ ou archived_sessions/).")
    out = pathlib.Path(args.saida).expanduser()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(data, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

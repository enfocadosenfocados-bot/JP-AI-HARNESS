from __future__ import annotations

import ipaddress
import json
import re
import shutil
import socket
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from freefall.skill_learner import AGENTS_SKILLS_DIR, REPO_ROOT, _slugify

HOME_DIR = Path.home()
ANDROMEDA_DIR = HOME_DIR / ".andromeda"
TASKS_FILE = ANDROMEDA_DIR / "teach_tasks.json"
RUNS_FILE = ANDROMEDA_DIR / "teach_runs.json"
USER_SKILLS_DIR = ANDROMEDA_DIR / "skills"
WORKFLOWS_ROOT = REPO_ROOT / "downloads" / "andromeda_teach_tasks"

_LOCK = threading.RLock()
_ACTIVE_SESSION: dict[str, Any] | None = None

_SECRET_KEY_RE = re.compile(
    r"(password|passwd|pwd|token|secret|cookie|authorization|api[_-]?key|bearer|credential|session[_-]?id|private[_-]?key)",
    re.I,
)
_SECRET_VAL_RE = re.compile(
    r"(bearer\s+[a-zA-Z0-9._\-]{8,}|sk-[a-zA-Z0-9_\-]{12,}|rk_live_[a-zA-Z0-9]{10,}|ghp_[a-zA-Z0-9]{16,}|xox[baprs]-[a-zA-Z0-9\-]{10,})",
    re.I,
)
_SUPPORTED_ACTIONS = {
    "navigate",
    "api_call",
    "click",
    "type",
    "extract",
    "assert",
    "wait",
    "scroll",
    "shortcut",
    "hitl_pause",
}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _epoch_to_iso(ep: float) -> str:
    return datetime.fromtimestamp(ep, tz=timezone.utc).isoformat()


def _is_safe_public_url(url: str) -> tuple[bool, str]:
    raw = (url or "").strip()
    if not raw:
        return False, "URL is empty."
    parsed = urllib.parse.urlsplit(raw)
    if parsed.scheme not in ("http", "https"):
        return False, f"Unsupported URL scheme: {parsed.scheme!r}. Only http/https allowed."
    host = (parsed.hostname or "").strip().lower()
    if not host:
        return False, "Missing hostname."
    if host in ("localhost", "0.0.0.0", "::1") or host.endswith((".local", ".internal", ".localhost")):
        return False, f"Blocked local/internal host: {host}"

    def _check_ip(ip_str: str) -> tuple[bool, str]:
        try:
            ip_obj = ipaddress.ip_address(ip_str)
            if (
                ip_obj.is_private
                or ip_obj.is_loopback
                or ip_obj.is_link_local
                or ip_obj.is_multicast
                or ip_obj.is_reserved
                or ip_obj.is_unspecified
            ):
                return False, f"Blocked private/reserved IP: {ip_str}"
            return True, ""
        except ValueError:
            return True, ""

    # Literal IP check
    ok_lit, reason_lit = _check_ip(host)
    if not ok_lit:
        return False, reason_lit

    # DNS resolution check (best effort, reject if resolves to private/loopback)
    try:
        infos = socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80), proto=socket.IPPROTO_TCP)
        for info in infos:
            ip_str = info[4][0]
            ok_ip, reason_ip = _check_ip(ip_str)
            if not ok_ip:
                return False, reason_ip
    except socket.gaierror:
        # Allow offline DNS gracefully when merely recording; run will surface fetch error
        pass
    return True, ""


def _redact_value(key_hint: str, value: Any) -> tuple[Any, bool]:
    if not isinstance(value, str):
        return value, False
    val = value.strip()
    if not val:
        return value, False
    # Safe vault placeholders are explicitly preserved
    if val.lower().startswith("vault:") or val == "[REDACTED_BY_ANDROMEDA]":
        return val, False
    if _SECRET_KEY_RE.search(key_hint or ""):
        return "[REDACTED_BY_ANDROMEDA]", True
    if _SECRET_VAL_RE.search(val):
        redacted = _SECRET_VAL_RE.sub("[REDACTED_BY_ANDROMEDA]", val)
        return redacted, True
    return value, False


def _load_json_list(path: Path) -> list[dict[str, Any]]:
    try:
        if not path.exists():
            return []
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def _save_json_list(path: Path, items: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(items, indent=2, ensure_ascii=False), encoding="utf-8")


def _load_json_dict(path: Path) -> dict[str, Any]:
    try:
        if not path.exists():
            return {}
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _save_json_dict(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def _find_task(items: list[dict[str, Any]], task_id_or_slug: str) -> tuple[int, dict[str, Any] | None]:
    needle = (task_id_or_slug or "").strip().lower()
    if not needle:
        return -1, None
    for idx, t in enumerate(items):
        if str(t.get("id") or "").lower() == needle or str(t.get("slug") or "").lower() == needle:
            return idx, t
    return -1, None


def _render_skill_md(task: dict[str, Any]) -> str:
    slug = task["slug"]
    name = task["name"]
    goal = task.get("goal") or task.get("description") or f"Automated taught workflow: {name}"
    steps_md = []
    for st in task.get("steps") or []:
        parts = [f"{st.get('index', '?')}. **`{st.get('action')}`**"]
        if st.get("target"):
            parts.append(f"target=`{st['target']}`")
        if st.get("value"):
            parts.append(f"value=`{st['value']}`")
        if st.get("assertOp"):
            parts.append(f"assert=`{st['assertOp']}:{st.get('assertExpected', '')}`")
        if st.get("hitlReason"):
            parts.append(f"HITL=`{st['hitlReason']}`")
        if st.get("note"):
            parts.append(f"— {st['note']}")
        steps_md.append(" ".join(parts))

    sched_line = (
        f"Every {task.get('intervalHours')}h (cron: `{task.get('cronExpr') or 'interval'}`)"
        if task.get("scheduleEnabled") and int(task.get("intervalHours") or 0) > 0
        else "Manual on-demand"
    )
    return (
        f"---\n"
        f"name: teach-{slug}\n"
        f"description: Taught 24/7 automation '{name}' ({len(task.get('steps') or [])} steps). {goal[:140]}\n"
        f"---\n\n"
        f"# Teach-a-Task: {name}\n\n"
        f"- **Task ID:** `{task['id']}`\n"
        f"- **Mode:** `{task.get('mode', 'hybrid')}`\n"
        f"- **Schedule:** {sched_line}\n"
        f"- **Workflow JSON:** `{task.get('workflowPath', '')}`\n\n"
        f"## Goal\n{goal}\n\n"
        f"## Deterministic Steps\n" + "\n".join(steps_md) + "\n\n"
        f"## Replay Command\n"
        f"```bash\n"
        f"curl -X POST http://127.0.0.1:4849/teach-task/run \\\n"
        f"  -H 'Content-Type: application/json' \\\n"
        f"  -d '{{\"taskId\": \"{slug}\"}}'\n"
        f"```\n"
    )


def _try_macro_start(name: str) -> bool:
    try:
        from freefall.harness_ecosystem_v2 import MACRO_RECORDER  # type: ignore
    except Exception:
        try:
            from freefall.macro_recorder import MACRO_RECORDER  # type: ignore
        except Exception:
            try:
                from freefall.win_bridge_api import MACRO_RECORDER  # type: ignore
            except Exception:
                return False
    try:
        MACRO_RECORDER.start(name)
        return True
    except Exception:
        return False


def _try_macro_stop(desc: str) -> list[dict[str, Any]]:
    rec = None
    for mod_name in ("freefall.harness_ecosystem_v2", "freefall.macro_recorder", "freefall.win_bridge_api"):
        try:
            mod = __import__(mod_name, fromlist=["MACRO_RECORDER"])
            rec = getattr(mod, "MACRO_RECORDER", None)
            if rec is not None:
                break
        except Exception:
            continue
    if rec is None:
        return []
    try:
        res = rec.stop_and_save_skill(desc)
        raw_steps = res.get("steps") if isinstance(res, dict) else []
        return raw_steps if isinstance(raw_steps, list) else []
    except Exception:
        return []


def start_teach_session(
    name: str,
    goal: str = "",
    target_url: str = "",
    mode: str = "hybrid",
    language: str = "es",
) -> dict[str, Any]:
    global _ACTIVE_SESSION
    clean_name = (name or "").strip()
    if not clean_name:
        return {"ok": False, "statusCode": 400, "error": "Task name is required."}

    clean_url = (target_url or "").strip()
    if clean_url:
        safe, reason = _is_safe_public_url(clean_url)
        if not safe:
            return {"ok": False, "statusCode": 400, "error": reason}

    clean_mode = (mode or "hybrid").strip().lower()
    if clean_mode not in ("hybrid", "browser_guided", "desktop_visual"):
        clean_mode = "hybrid"

    slug = _slugify(clean_name)[:48] or f"task-{uuid.uuid4().hex[:6]}"
    sess_id = f"tsess-{uuid.uuid4().hex[:8]}"
    steps: list[dict[str, Any]] = []
    if clean_url:
        steps.append({
            "index": 1,
            "action": "navigate",
            "target": clean_url,
            "value": "",
            "selector": "",
            "note": "Initial taught URL",
            "waitMs": 0,
            "redacted": False,
            "recordedAt": _now_iso(),
        })

    macro_active = _try_macro_start(slug)
    with _LOCK:
        _ACTIVE_SESSION = {
            "sessionId": sess_id,
            "name": clean_name,
            "slug": slug,
            "goal": (goal or "").strip() or clean_name,
            "targetUrl": clean_url,
            "mode": clean_mode,
            "language": (language or "es").strip().lower()[:5],
            "startedAt": _now_iso(),
            "_startedMono": time.monotonic(),
            "macroActive": macro_active,
            "steps": steps,
            "redactedCount": 0,
        }
        snap = {k: v for k, v in _ACTIVE_SESSION.items() if not k.startswith("_")}
    return {"ok": True, "recording": True, "session": snap}


def record_teach_step(
    action: str,
    target: str = "",
    value: str = "",
    selector: str = "",
    x: int | float | None = None,
    y: int | float | None = None,
    note: str = "",
    wait_ms: int = 0,
    hitl_reason: str = "",
    assert_op: str = "contains",
    assert_expected: str = "",
) -> dict[str, Any]:
    global _ACTIVE_SESSION
    act = (action or "").strip().lower()
    if act not in _SUPPORTED_ACTIONS:
        return {"ok": False, "statusCode": 400, "error": f"Unsupported action '{act}'. Allowed: {sorted(_SUPPORTED_ACTIONS)}"}

    with _LOCK:
        if not _ACTIVE_SESSION:
            return {"ok": False, "statusCode": 409, "error": "No active Teach-a-Task recording session."}

    clean_target = (target or "").strip()
    if act in ("navigate", "api_call") and clean_target:
        safe, reason = _is_safe_public_url(clean_target)
        if not safe:
            return {"ok": False, "statusCode": 400, "error": reason}

    # Redact secrets strictly across value, target hint, and note
    hint = f"{clean_target} {selector} {note}"
    safe_val, did_redact_val = _redact_value(hint, value)
    safe_note, did_redact_note = _redact_value("note", note)
    redacted_flag = bool(did_redact_val or did_redact_note)

    with _LOCK:
        if not _ACTIVE_SESSION:
            return {"ok": False, "statusCode": 409, "error": "Recording session ended."}
        idx = len(_ACTIVE_SESSION["steps"]) + 1
        step: dict[str, Any] = {
            "index": idx,
            "action": act,
            "target": clean_target,
            "value": safe_val if isinstance(safe_val, str) else str(safe_val or ""),
            "selector": (selector or "").strip(),
            "note": safe_note if isinstance(safe_note, str) else str(safe_note or ""),
            "waitMs": max(0, min(5000, int(wait_ms or 0))),
            "redacted": redacted_flag,
            "recordedAt": _now_iso(),
        }
        if x is not None:
            step["x"] = float(x)
        if y is not None:
            step["y"] = float(y)
        if act == "hitl_pause":
            step["hitlReason"] = (hitl_reason or safe_note or "Human approval / 2FA checkpoint").strip()
        if act == "assert":
            step["assertOp"] = (assert_op or "contains").strip().lower()
            step["assertExpected"] = str(assert_expected if assert_expected != "" else (safe_val or ""))
        _ACTIVE_SESSION["steps"].append(step)
        if redacted_flag:
            _ACTIVE_SESSION["redactedCount"] = int(_ACTIVE_SESSION.get("redactedCount", 0)) + 1
        snap = {k: v for k, v in _ACTIVE_SESSION.items() if not k.startswith("_")}

    return {"ok": True, "step": step, "stepsCount": len(snap["steps"]), "redacted": redacted_flag, "session": snap}


def stop_and_compile_teach_session(
    description: str = "",
    interval_hours: int = 0,
    cron_expr: str = "",
    auto_schedule: bool = False,
) -> dict[str, Any]:
    global _ACTIVE_SESSION
    with _LOCK:
        if not _ACTIVE_SESSION:
            return {"ok": False, "statusCode": 409, "error": "No active Teach-a-Task recording session."}
        sess = _ACTIVE_SESSION
        _ACTIVE_SESSION = None

    macro_steps = _try_macro_stop(description or sess["goal"]) if sess.get("macroActive") else []
    compiled_steps = list(sess.get("steps") or [])
    for ms in macro_steps:
        if isinstance(ms, dict):
            ev_act = str(ms.get("action") or ms.get("type") or "").lower()
            if ev_act in _SUPPORTED_ACTIONS and len(compiled_steps) < 50:
                sv, did_r = _redact_value(str(ms.get("target") or ""), ms.get("value") or "")
                compiled_steps.append({
                    "index": len(compiled_steps) + 1,
                    "action": ev_act,
                    "target": str(ms.get("target") or ""),
                    "value": str(sv or ""),
                    "selector": str(ms.get("selector") or ""),
                    "note": "Captured via MacroRecorder",
                    "waitMs": 0,
                    "redacted": did_r,
                    "recordedAt": _now_iso(),
                })

    if not compiled_steps:
        return {"ok": False, "statusCode": 400, "error": "Recorded session has 0 steps. Add at least one step before compiling."}

    # Ensure sequential indices
    for i, st in enumerate(compiled_steps, 1):
        st["index"] = i

    slug = sess["slug"]
    task_id = f"teach-{uuid.uuid4().hex[:8]}"
    wf_dir = WORKFLOWS_ROOT / slug
    wf_dir.mkdir(parents=True, exist_ok=True)
    wf_path = wf_dir / "workflow.json"

    hrs = max(0, int(interval_hours or 0))
    sched_enabled = bool(auto_schedule or hrs > 0 or (cron_expr or "").strip())
    if sched_enabled and hrs <= 0:
        hrs = 24
    next_ep = (time.time() + hrs * 3600) if sched_enabled else 0.0

    skill_dir = USER_SKILLS_DIR / f"teach-{slug}"
    skill_dir.mkdir(parents=True, exist_ok=True)
    skill_path = skill_dir / "SKILL.md"

    task: dict[str, Any] = {
        "id": task_id,
        "slug": slug,
        "name": sess["name"],
        "goal": (description or sess["goal"] or sess["name"]).strip(),
        "description": (description or sess["goal"] or "").strip(),
        "mode": sess["mode"],
        "language": sess["language"],
        "steps": compiled_steps,
        "stepsCount": len(compiled_steps),
        "redactedCount": sum(1 for s in compiled_steps if s.get("redacted")),
        "workflowPath": str(wf_path),
        "skillPath": str(skill_path),
        "scheduleEnabled": sched_enabled,
        "intervalHours": hrs,
        "cronExpr": (cron_expr or "").strip(),
        "nextRunEpoch": next_ep,
        "nextRunAt": _epoch_to_iso(next_ep) if sched_enabled else "",
        "runsCount": 0,
        "lastRunAt": "",
        "lastStatus": "compiled",
        "runs": [],
        "createdAt": _now_iso(),
        "updatedAt": _now_iso(),
    }

    wf_path.write_text(json.dumps(task, indent=2, ensure_ascii=False), encoding="utf-8")
    skill_md = _render_skill_md(task)
    skill_path.write_text(skill_md, encoding="utf-8")
    try:
        agent_skill_dir = AGENTS_SKILLS_DIR / f"teach-{slug}"
        agent_skill_dir.mkdir(parents=True, exist_ok=True)
        (agent_skill_dir / "SKILL.md").write_text(skill_md, encoding="utf-8")
    except Exception:
        pass

    with _LOCK:
        tasks = [t for t in _load_json_list(TASKS_FILE) if t.get("slug") != slug]
        tasks.insert(0, task)
        _save_json_list(TASKS_FILE, tasks)

    return {"ok": True, "task": task, "workflowPath": str(wf_path), "skillPath": str(skill_path)}


def _json_dot_get(obj: Any, path_expr: str) -> Any:
    cur = obj
    for part in path_expr.split("."):
        if not part:
            continue
        if isinstance(cur, dict):
            cur = cur.get(part)
        elif isinstance(cur, list) and part.isdigit():
            idx = int(part)
            cur = cur[idx] if 0 <= idx < len(cur) else None
        else:
            return None
    return cur


class _SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        abs_url = urllib.parse.urljoin(req.full_url, newurl)
        safe, reason = _is_safe_public_url(abs_url)
        if not safe:
            raise ValueError(f"Redirect blocked (SSRF protection): {reason}")
        return super().redirect_request(req, fp, code, msg, headers, abs_url)


def _fetch_public_url(url: str, timeout: int = 18) -> tuple[int, str, Any]:
    safe, reason = _is_safe_public_url(url)
    if not safe:
        raise ValueError(reason)
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; AndromedaOS/2.1; +https://andromeda-os.com)",
            "Accept": "application/json,text/html,text/plain,*/*",
        },
    )
    opener = urllib.request.build_opener(_SafeRedirectHandler())
    with opener.open(req, timeout=timeout) as resp:
        code = int(getattr(resp, "status", 200))
        body = resp.read(250_000).decode("utf-8", errors="ignore")
    parsed_json = None
    try:
        parsed_json = json.loads(body)
    except Exception:
        parsed_json = None
    return code, body, parsed_json


def _apply_vars(text: str, variables: dict[str, Any]) -> str:
    out = text
    for k, v in (variables or {}).items():
        out = out.replace("{{" + str(k) + "}}", str(v))
    return out


def _execute_steps(
    task: dict[str, Any],
    start_index: int,
    ctx: dict[str, Any],
    prior_results: list[dict[str, Any]],
    variables: dict[str, Any],
    dry_run: bool,
    run_id: str,
) -> dict[str, Any]:
    steps = list(task.get("steps") or [])
    results = list(prior_results)
    final_status = "completed"
    paused_step: int | None = None
    hitl_reason = ""
    error_msg = ""

    for st in steps:
        idx = int(st.get("index") or 0)
        if idx < start_index:
            continue
        t0 = time.monotonic()
        act = str(st.get("action") or "")
        target = _apply_vars(str(st.get("target") or ""), variables)
        value = _apply_vars(str(st.get("value") or ""), variables)

        try:
            if act in ("navigate", "api_call"):
                if dry_run:
                    ctx["lastStatus"] = 200
                    ctx["lastBody"] = f"[dry_run] {target}"
                    ctx["lastJson"] = None
                    results.append({"step": idx, "action": act, "status": "pass", "detail": f"dry_run {target}", "latencyMs": 1})
                else:
                    code, body, js = _fetch_public_url(target)
                    ctx["lastStatus"] = code
                    ctx["lastBody"] = body
                    ctx["lastJson"] = js
                    ctx["lastUrl"] = target
                    ok_http = 200 <= code < 400
                    results.append({
                        "step": idx,
                        "action": act,
                        "status": "pass" if ok_http else "failed",
                        "httpStatus": code,
                        "bytes": len(body),
                        "isJson": js is not None,
                        "detail": f"HTTP {code} · {len(body)} bytes",
                        "latencyMs": int((time.monotonic() - t0) * 1000),
                    })
                    if not ok_http:
                        final_status = "failed"
                        error_msg = f"Step {idx} HTTP {code}"
                        break

            elif act == "extract":
                key = target or f"extract_{idx}"
                expr = value.strip()
                extracted: Any = ""
                if expr.startswith("json:") and ctx.get("lastJson") is not None:
                    val = _json_dot_get(ctx["lastJson"], expr[5:].strip())
                    extracted = val
                elif expr.startswith("regex:"):
                    m = re.search(expr[6:].strip(), str(ctx.get("lastBody") or ""), re.I | re.S)
                    extracted = m.group(1) if (m and m.groups()) else (m.group(0) if m else "")
                elif expr.lower() == "title":
                    m = re.search(r"<title[^>]*>(.*?)</title>", str(ctx.get("lastBody") or ""), re.I | re.S)
                    extracted = m.group(1).strip() if m else ""
                else:
                    raw = ctx.get("lastBody") or ""
                    extracted = raw[:400] if isinstance(raw, str) else str(raw)[:400]
                ctx.setdefault("extracted", {})[key] = extracted
                preview = str(extracted)[:140]
                results.append({
                    "step": idx,
                    "action": act,
                    "status": "pass",
                    "key": key,
                    "preview": preview,
                    "detail": f"extracted '{key}' ({len(str(extracted))} chars)",
                    "latencyMs": int((time.monotonic() - t0) * 1000),
                })

            elif act == "assert":
                op = str(st.get("assertOp") or "contains").lower()
                expected = _apply_vars(str(st.get("assertExpected") or value or ""), variables)
                subject = ctx.get("extracted", {}).get(target) if (target and target in ctx.get("extracted", {})) else ctx.get("lastBody", "")
                subject_str = json.dumps(subject, ensure_ascii=False) if isinstance(subject, (dict, list)) else str(subject or "")
                passed = False
                if op == "contains":
                    passed = expected.lower() in subject_str.lower()
                elif op == "min_length":
                    need = int(float(expected or 1))
                    if isinstance(subject, (list, dict)):
                        passed = len(subject) >= need
                    else:
                        passed = len(subject_str) >= need
                elif op == "status_ok":
                    code = int(ctx.get("lastStatus") or 0)
                    passed = 200 <= code < 400
                elif op == "json_key":
                    passed = isinstance(ctx.get("lastJson"), dict) and _json_dot_get(ctx["lastJson"], expected) is not None
                elif op == "equals":
                    passed = subject_str.strip() == expected.strip()
                else:
                    passed = expected.lower() in subject_str.lower()

                results.append({
                    "step": idx,
                    "action": act,
                    "status": "pass" if passed else "failed",
                    "assertOp": op,
                    "expected": expected[:120],
                    "detail": f"{op} '{expected[:60]}' -> {'PASS' if passed else 'FAIL'}",
                    "latencyMs": int((time.monotonic() - t0) * 1000),
                })
                if not passed:
                    final_status = "failed"
                    error_msg = f"Assertion failed at step {idx}: {op} '{expected[:80]}'"
                    break

            elif act == "hitl_pause":
                final_status = "paused_hitl"
                paused_step = idx
                hitl_reason = str(st.get("hitlReason") or st.get("note") or "Human approval / 2FA checkpoint")
                results.append({
                    "step": idx,
                    "action": act,
                    "status": "paused_hitl",
                    "hitlReason": hitl_reason,
                    "detail": f"Paused awaiting human approval: {hitl_reason}",
                    "latencyMs": int((time.monotonic() - t0) * 1000),
                })
                break

            elif act == "wait":
                ms = max(0, min(2000, int(st.get("waitMs") or 200)))
                if not dry_run:
                    time.sleep(ms / 1000.0)
                results.append({
                    "step": idx,
                    "action": act,
                    "status": "pass",
                    "detail": f"waited {ms}ms",
                    "latencyMs": int((time.monotonic() - t0) * 1000),
                })

            else:
                # click / type / scroll / shortcut (visual recorded action)
                ms = max(0, min(500, int(st.get("waitMs") or 40)))
                if not dry_run and ms > 0:
                    time.sleep(ms / 1000.0)
                safe_disp = "[REDACTED_BY_ANDROMEDA]" if st.get("redacted") else value[:60]
                results.append({
                    "step": idx,
                    "action": act,
                    "status": "pass",
                    "target": target or st.get("selector", ""),
                    "detail": f"{act} {target or st.get('selector', '')} {safe_disp}".strip(),
                    "latencyMs": int((time.monotonic() - t0) * 1000),
                })

        except Exception as exc:
            final_status = "failed"
            error_msg = f"Step {idx} ({act}) error: {exc}"
            results.append({
                "step": idx,
                "action": act,
                "status": "failed",
                "detail": str(exc),
                "latencyMs": int((time.monotonic() - t0) * 1000),
            })
            break

    passed_count = sum(1 for r in results if r.get("status") == "pass")
    # Save/update run state
    with _LOCK:
        runs = _load_json_dict(RUNS_FILE)
        # Keep lean copy of ctx (truncate lastBody to keep disk small)
        lean_ctx = {
            "lastStatus": ctx.get("lastStatus"),
            "lastUrl": ctx.get("lastUrl"),
            "lastBody": str(ctx.get("lastBody") or "")[:4000],
            "extracted": ctx.get("extracted") or {},
        }
        runs[run_id] = {
            "runId": run_id,
            "taskId": task["id"],
            "taskSlug": task["slug"],
            "status": final_status,
            "pausedStep": paused_step,
            "hitlReason": hitl_reason,
            "error": error_msg,
            "passedSteps": passed_count,
            "totalSteps": len(steps),
            "stepResults": results,
            "context": lean_ctx,
            "variables": variables,
            "dryRun": dry_run,
            "updatedAt": _now_iso(),
        }
        # Cap runs cache to last 60 runs
        if len(runs) > 60:
            oldest = sorted(runs.items(), key=lambda kv: str(kv[1].get("updatedAt") or ""))[:-60]
            for k, _ in oldest:
                runs.pop(k, None)
        _save_json_dict(RUNS_FILE, runs)

        # Update task run history
        tasks = _load_json_list(TASKS_FILE)
        tidx, tobj = _find_task(tasks, task["id"])
        if tidx >= 0 and tobj is not None:
            tobj["lastRunAt"] = _now_iso()
            tobj["lastStatus"] = final_status
            if final_status != "paused_hitl":
                tobj["runsCount"] = int(tobj.get("runsCount") or 0) + 1
            hist = list(tobj.get("runs") or [])
            hist.append({
                "runId": run_id,
                "status": final_status,
                "passedSteps": passed_count,
                "totalSteps": len(steps),
                "at": _now_iso(),
            })
            tobj["runs"] = hist[-15:]
            tobj["updatedAt"] = _now_iso()
            if tobj.get("scheduleEnabled") and int(tobj.get("intervalHours") or 0) > 0:
                nep = time.time() + int(tobj["intervalHours"]) * 3600
                tobj["nextRunEpoch"] = nep
                tobj["nextRunAt"] = _epoch_to_iso(nep)
            _save_json_list(TASKS_FILE, tasks)

    extracted_out = {
        k: (str(v)[:200] if not isinstance(v, (int, float, bool)) else v)
        for k, v in (ctx.get("extracted") or {}).items()
    }
    is_ok = final_status in ("completed", "paused_hitl")
    return {
        "ok": is_ok,
        "runId": run_id,
        "taskId": task["id"],
        "taskSlug": task["slug"],
        "status": final_status,
        "pausedStep": paused_step,
        "hitlReason": hitl_reason,
        "passedSteps": passed_count,
        "totalSteps": len(steps),
        "stepResults": results,
        "extracted": extracted_out,
        "error": error_msg or None,
    }


def run_teach_task(
    task_id_or_slug: str,
    variables: dict[str, Any] | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    with _LOCK:
        tasks = _load_json_list(TASKS_FILE)
        _, task = _find_task(tasks, task_id_or_slug)
    if not task:
        return {"ok": False, "statusCode": 404, "error": f"Teach task not found: {task_id_or_slug}"}
    run_id = f"trun-{uuid.uuid4().hex[:8]}"
    return _execute_steps(task, 1, {"extracted": {}}, [], variables or {}, bool(dry_run), run_id)


def resume_teach_run(run_id: str, approval_note: str = "Approved by user") -> dict[str, Any]:
    with _LOCK:
        runs = _load_json_dict(RUNS_FILE)
        run = runs.get(run_id)
        if not run:
            return {"ok": False, "statusCode": 404, "error": f"Run not found: {run_id}"}
        if run.get("status") != "paused_hitl":
            return {"ok": False, "statusCode": 409, "error": f"Run is not paused at HITL (status={run.get('status')})."}
        tasks = _load_json_list(TASKS_FILE)
        _, task = _find_task(tasks, str(run.get("taskId") or ""))
    if not task:
        return {"ok": False, "statusCode": 404, "error": "Parent teach task no longer exists."}

    prior = list(run.get("stepResults") or [])
    paused_idx = int(run.get("pausedStep") or 1)
    # Mark paused step as approved/pass
    for pr in prior:
        if int(pr.get("step") or 0) == paused_idx and pr.get("status") == "paused_hitl":
            pr["status"] = "pass"
            pr["detail"] = f"HITL approved: {approval_note}"
    ctx = dict(run.get("context") or {"extracted": {}})
    # Restore lastJson if body looks like JSON
    try:
        ctx["lastJson"] = json.loads(str(ctx.get("lastBody") or ""))
    except Exception:
        ctx["lastJson"] = None
    return _execute_steps(
        task,
        paused_idx + 1,
        ctx,
        prior,
        dict(run.get("variables") or {}),
        bool(run.get("dryRun", False)),
        run_id,
    )


def schedule_teach_task(
    task_id_or_slug: str,
    interval_hours: int = 24,
    cron_expr: str = "",
    enabled: bool = True,
) -> dict[str, Any]:
    with _LOCK:
        tasks = _load_json_list(TASKS_FILE)
        idx, task = _find_task(tasks, task_id_or_slug)
        if idx < 0 or task is None:
            return {"ok": False, "statusCode": 404, "error": f"Teach task not found: {task_id_or_slug}"}
        hrs = max(1, int(interval_hours or 24)) if enabled else 0
        task["scheduleEnabled"] = bool(enabled)
        task["intervalHours"] = hrs
        task["cronExpr"] = (cron_expr or "").strip() if enabled else ""
        if enabled:
            nep = time.time() + hrs * 3600
            task["nextRunEpoch"] = nep
            task["nextRunAt"] = _epoch_to_iso(nep)
        else:
            task["nextRunEpoch"] = 0.0
            task["nextRunAt"] = ""
        task["updatedAt"] = _now_iso()
        _save_json_list(TASKS_FILE, tasks)
    # Refresh SKILL.md metadata
    try:
        sp = Path(str(task.get("skillPath") or ""))
        if sp.parent.exists():
            sp.write_text(_render_skill_md(task), encoding="utf-8")
    except Exception:
        pass
    return {"ok": True, "task": task}


def cancel_recording() -> dict[str, Any]:
    global _ACTIVE_SESSION
    with _LOCK:
        had = _ACTIVE_SESSION is not None
        _ACTIVE_SESSION = None
    return {"ok": True, "cancelled": had}


def get_teach_status() -> dict[str, Any]:
    with _LOCK:
        sess = None
        if _ACTIVE_SESSION:
            sess = {k: v for k, v in _ACTIVE_SESSION.items() if not k.startswith("_")}
            sess["elapsedSeconds"] = int(max(0, time.monotonic() - float(_ACTIVE_SESSION.get("_startedMono") or time.monotonic())))
        tasks = _load_json_list(TASKS_FILE)
        runs = _load_json_dict(RUNS_FILE)
    paused = [r for r in runs.values() if r.get("status") == "paused_hitl"]
    return {
        "ok": True,
        "recording": sess is not None,
        "session": sess,
        "tasksCount": len(tasks),
        "scheduledCount": sum(1 for t in tasks if t.get("scheduleEnabled")),
        "pausedRuns": [{"runId": r["runId"], "taskSlug": r["taskSlug"], "hitlReason": r.get("hitlReason", "")} for r in paused],
    }


def list_teach_tasks() -> dict[str, Any]:
    with _LOCK:
        tasks = _load_json_list(TASKS_FILE)
    return {"ok": True, "total": len(tasks), "tasks": tasks}


def get_teach_task(task_id_or_slug: str) -> dict[str, Any]:
    with _LOCK:
        tasks = _load_json_list(TASKS_FILE)
        _, task = _find_task(tasks, task_id_or_slug)
    if not task:
        return {"ok": False, "statusCode": 404, "error": f"Teach task not found: {task_id_or_slug}"}
    return {"ok": True, "task": task}


def delete_teach_task(task_id_or_slug: str) -> dict[str, Any]:
    with _LOCK:
        tasks = _load_json_list(TASKS_FILE)
        idx, task = _find_task(tasks, task_id_or_slug)
        if idx < 0 or task is None:
            return {"ok": False, "statusCode": 404, "error": f"Teach task not found: {task_id_or_slug}"}
        slug = str(task.get("slug") or "")
        tasks.pop(idx)
        _save_json_list(TASKS_FILE, tasks)

    # Clean workflow JSON & compiled SKILL.md
    if slug:
        wf_dir = (WORKFLOWS_ROOT / slug).resolve()
        if WORKFLOWS_ROOT.resolve() in wf_dir.parents and wf_dir.exists():
            shutil.rmtree(wf_dir, ignore_errors=True)
        sk_dir = (USER_SKILLS_DIR / f"teach-{slug}").resolve()
        if USER_SKILLS_DIR.resolve() in sk_dir.parents and sk_dir.exists():
            shutil.rmtree(sk_dir, ignore_errors=True)
        try:
            ag_sk = (AGENTS_SKILLS_DIR / f"teach-{slug}").resolve()
            if AGENTS_SKILLS_DIR.resolve() in ag_sk.parents and ag_sk.exists():
                shutil.rmtree(ag_sk, ignore_errors=True)
        except Exception:
            pass
    return {"ok": True, "deleted": slug, "taskId": task["id"]}


class TeachTaskDaemon:
    def __init__(self) -> None:
        self._started = False

    def start(self) -> None:
        if self._started:
            return
        self._started = True

        def _loop() -> None:
            while True:
                try:
                    now = time.time()
                    for t in list(_load_json_list(TASKS_FILE)):
                        if not t.get("scheduleEnabled"):
                            continue
                        nep = float(t.get("nextRunEpoch") or 0)
                        if nep > 0 and now >= nep:
                            threading.Thread(target=run_teach_task, args=(t["id"],), daemon=True).start()
                except Exception:
                    pass
                time.sleep(60)

        threading.Thread(target=_loop, daemon=True).start()


TEACH_TASK_DAEMON = TeachTaskDaemon()

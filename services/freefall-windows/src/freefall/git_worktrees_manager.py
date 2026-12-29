"""ANDROMEDA OS — Parallel Git Worktrees Manager for Multi-Agent Isolation.

Allows Org & Swarm / coding agents to work in parallel on isolated Git branches
without stepping on each other's files, inspect diffs cleanly, merge with
automatic conflict detection/abort, and prune removed worktrees safely.
"""

from __future__ import annotations

import re
import subprocess
import time
from pathlib import Path
from typing import Any

_SLUG_RE = re.compile(r"[^a-zA-Z0-9._-]+")


def _slugify(value: str, fallback: str = "agent") -> str:
    cleaned = _SLUG_RE.sub("-", str(value or "").strip().lower()).strip("-._")
    return cleaned[:32] or fallback


def _git(args: list[str], cwd: Path, timeout: int = 30) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )


def _repo_root(repo_path: str) -> Path | None:
    p = Path(str(repo_path or "").strip()).expanduser()
    if not p.exists() or not p.is_dir():
        return None
    res = _git(["rev-parse", "--show-toplevel"], p)
    if res.returncode != 0:
        return None
    return Path(res.stdout.strip())


def _current_branch(repo_dir: Path) -> str:
    res = _git(["rev-parse", "--abbrev-ref", "HEAD"], repo_dir)
    if res.returncode == 0 and res.stdout.strip() and res.stdout.strip() != "HEAD":
        return res.stdout.strip()
    return "main"


def _dirty_count(wt_path: Path) -> int:
    if not wt_path.exists():
        return 0
    res = _git(["status", "--porcelain"], wt_path)
    if res.returncode != 0:
        return 0
    return sum(1 for ln in res.stdout.splitlines() if ln.strip())


def list_worktrees(repo_path: str) -> dict[str, Any]:
    root = _repo_root(repo_path)
    if not root:
        return {"ok": False, "error": f"No es un repositorio Git válido: {repo_path}"}
    res = _git(["worktree", "list", "--porcelain"], root)
    if res.returncode != 0:
        return {"ok": False, "error": res.stderr.strip() or "git worktree list failed"}

    items: list[dict[str, Any]] = []
    cur: dict[str, Any] = {}
    root_resolved = root.resolve()

    def _flush() -> None:
        if not cur.get("path"):
            return
        wt_p = Path(cur["path"])
        branch = str(cur.get("branch") or "")
        if branch.startswith("refs/heads/"):
            branch = branch[len("refs/heads/"):]
        is_main = wt_p.resolve() == root_resolved if wt_p.exists() else False
        items.append(
            {
                "path": str(wt_p),
                "head": str(cur.get("head") or "")[:10],
                "branch": branch,
                "isMain": is_main,
                "isAgent": branch.startswith("andromeda/"),
                "dirtyFiles": _dirty_count(wt_p),
                "detached": bool(cur.get("detached")),
            }
        )

    for raw in res.stdout.splitlines():
        ln = raw.strip()
        if not ln:
            _flush()
            cur = {}
            continue
        if ln.startswith("worktree "):
            cur["path"] = ln[len("worktree "):].strip()
        elif ln.startswith("HEAD "):
            cur["head"] = ln[len("HEAD "):].strip()
        elif ln.startswith("branch "):
            cur["branch"] = ln[len("branch "):].strip()
        elif ln == "detached":
            cur["detached"] = True
    _flush()

    return {
        "ok": True,
        "repoRoot": str(root),
        "defaultBranch": _current_branch(root),
        "count": len(items),
        "worktrees": items,
    }


def create_agent_worktrees(
    repo_path: str,
    roles: list[str] | str,
    base_branch: str = "",
    task_slug: str = "",
) -> dict[str, Any]:
    root = _repo_root(repo_path)
    if not root:
        return {"ok": False, "error": f"No es un repositorio Git válido: {repo_path}"}

    if isinstance(roles, str):
        role_list = [r.strip() for r in roles.split(",") if r.strip()]
    else:
        role_list = [str(r.get("name") or r.get("role") if isinstance(r, dict) else r).strip() for r in (roles or [])]
        role_list = [r for r in role_list if r]
    if not role_list:
        role_list = ["agent-1"]

    base = str(base_branch or "").strip() or _current_branch(root)
    t_slug = _slugify(task_slug or time.strftime("task-%m%d-%H%M%S"), fallback="task")
    wt_root = root.parent / ".andromeda-worktrees" / _slugify(root.name, "repo")
    wt_root.mkdir(parents=True, exist_ok=True)

    created: list[dict[str, Any]] = []
    errors: list[str] = []
    for idx, role in enumerate(role_list[:12], start=1):
        r_slug = _slugify(role, f"role-{idx}")
        branch = f"andromeda/{t_slug}-{r_slug}"
        target_dir = wt_root / f"{t_slug}-{r_slug}"
        if target_dir.exists():
            branch = f"{branch}-{idx}"
            target_dir = wt_root / f"{t_slug}-{r_slug}-{idx}"
        res = _git(["worktree", "add", "-b", branch, str(target_dir), base], root)
        if res.returncode == 0:
            created.append(
                {
                    "role": role,
                    "branch": branch,
                    "baseBranch": base,
                    "path": str(target_dir),
                }
            )
        else:
            errors.append(f"{role}: {res.stderr.strip() or res.stdout.strip()}")

    return {
        "ok": len(created) > 0,
        "repoRoot": str(root),
        "baseBranch": base,
        "taskSlug": t_slug,
        "created": created,
        "errors": errors,
    }


def diff_worktree(worktree_path: str, base_branch: str = "") -> dict[str, Any]:
    wt = _repo_root(worktree_path)
    if not wt:
        return {"ok": False, "error": f"Worktree inválido: {worktree_path}"}
    st = _git(["status", "--short"], wt).stdout.strip()
    diff_uncommitted = _git(["diff", "HEAD"], wt).stdout
    diff_committed = ""
    if base_branch:
        c_res = _git(["diff", f"{base_branch}...HEAD"], wt)
        if c_res.returncode == 0:
            diff_committed = c_res.stdout
    combined = (diff_committed + ("\n" if diff_committed and diff_uncommitted else "") + diff_uncommitted).strip()
    stat_res = _git(["diff", "--stat", "HEAD"], wt).stdout.strip()
    if base_branch and not stat_res:
        stat_res = _git(["diff", "--stat", f"{base_branch}...HEAD"], wt).stdout.strip()
    return {
        "ok": True,
        "path": str(wt),
        "branch": _current_branch(wt),
        "statusShort": st,
        "stat": stat_res,
        "diff": combined[:12000],
        "truncated": len(combined) > 12000,
    }


def merge_worktree(
    repo_path: str,
    branch: str,
    commit_message: str = "",
    auto_commit_dirty: bool = True,
    remove_after: bool = False,
) -> dict[str, Any]:
    root = _repo_root(repo_path)
    if not root:
        return {"ok": False, "error": f"No es un repositorio Git válido: {repo_path}"}
    clean_branch = str(branch or "").strip()
    if not clean_branch or clean_branch in ("main", "master"):
        return {"ok": False, "error": "Rama de worktree inválida o protegida."}

    wt_info = list_worktrees(str(root))
    target = next((w for w in wt_info.get("worktrees", []) if w.get("branch") == clean_branch), None)

    committed = False
    if target and auto_commit_dirty and int(target.get("dirtyFiles") or 0) > 0:
        wt_dir = Path(target["path"])
        _git(["add", "-A"], wt_dir)
        msg = str(commit_message or f"feat(agent): changes from {clean_branch}").strip()
        c_res = _git(
            ["-c", "user.name=ANDROMEDA Agent", "-c", "user.email=agents@andromeda-os.com", "commit", "-m", msg],
            wt_dir,
        )
        if c_res.returncode == 0:
            committed = True

    m_msg = str(commit_message or f"Merge agent worktree {clean_branch}").strip()
    m_res = _git(
        ["-c", "user.name=ANDROMEDA Agent", "-c", "user.email=agents@andromeda-os.com", "merge", "--no-ff", "-m", m_msg, clean_branch],
        root,
    )
    if m_res.returncode != 0:
        conflict_txt = (m_res.stdout + "\n" + m_res.stderr).strip()
        _git(["merge", "--abort"], root)
        return {
            "ok": False,
            "conflict": True,
            "branch": clean_branch,
            "autoCommitted": committed,
            "error": conflict_txt[:1500] or "Merge conflict detected; merge aborted cleanly.",
        }

    removed = False
    if remove_after and target:
        rem = remove_worktree(str(root), worktree_path=target["path"], branch=clean_branch, delete_branch=True)
        removed = bool(rem.get("ok"))

    return {
        "ok": True,
        "conflict": False,
        "branch": clean_branch,
        "mergedInto": _current_branch(root),
        "autoCommitted": committed,
        "removedAfter": removed,
        "summary": (m_res.stdout or "").strip()[:1000],
    }


def remove_worktree(
    repo_path: str,
    worktree_path: str = "",
    branch: str = "",
    delete_branch: bool = True,
) -> dict[str, Any]:
    root = _repo_root(repo_path)
    if not root:
        return {"ok": False, "error": f"No es un repositorio Git válido: {repo_path}"}
    wt_info = list_worktrees(str(root))
    target = None
    if worktree_path:
        target = next((w for w in wt_info.get("worktrees", []) if Path(w["path"]).resolve() == Path(worktree_path).resolve()), None)
    elif branch:
        target = next((w for w in wt_info.get("worktrees", []) if w.get("branch") == branch), None)

    if target and target.get("isMain"):
        return {"ok": False, "error": "No se puede eliminar el worktree principal."}

    target_path = target["path"] if target else worktree_path
    target_branch = (target["branch"] if target else branch).strip()

    if target_path:
        r_rm = _git(["worktree", "remove", "--force", target_path], root)
        if r_rm.returncode != 0 and Path(target_path).exists():
            return {"ok": False, "error": r_rm.stderr.strip() or "git worktree remove failed"}
    _git(["worktree", "prune"], root)

    branch_deleted = False
    if delete_branch and target_branch and target_branch not in ("main", "master") and target_branch.startswith("andromeda/"):
        rb = _git(["branch", "-D", target_branch], root)
        branch_deleted = rb.returncode == 0

    return {
        "ok": True,
        "removedPath": target_path,
        "deletedBranch": target_branch if branch_deleted else "",
    }

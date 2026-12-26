"""JP AI HARNESS — Orca Bot, Session & Workspace Migrator + Remote Connector.

Supports:
1. Local migration from original Orca (%APPDATA%\\orca) -> JP AI HARNESS (%APPDATA%\\orca-dev)
   with automatic timestamped backup, SQLite WAL checkpointing, and exclusion of device-bound keys.
2. Portable .jpbot.zip export/import (bots + SQLite sessions + memory) with path remapping between PCs.
3. Remote Orca pairing via `orca environment add --pairing-code <code>`.
"""

from __future__ import annotations

import json
import os
import shutil
import sqlite3
import subprocess
import time
import zipfile
from pathlib import Path
from typing import Any

APPDATA = Path(os.environ.get("APPDATA", str(Path.home() / "AppData" / "Roaming")))
ORCA_ORIG_DIR = APPDATA / "orca"
ORCA_DEV_DIR = APPDATA / "orca-dev"
BOTS_HOME_DIR = Path.home() / ".orca" / "bots"
WORKSPACE_ROOT = Path(__file__).resolve().parents[4]
MIGRATIONS_DIR = WORKSPACE_ROOT / "downloads" / "orca-migrations"

SAFE_DB_FILES = (
    "agent-session-domain.db",
    "bot-items.sqlite",
    "bot-work.sqlite",
    "orchestration.db",
)
SAFE_DIRS = (
    "agy-sessions",
    "bot-memory-history",
    "bot-linked-skills",
    "profiles",
)
# Never copy device-bound keys or encrypted browser cookies
EXCLUDED_NAMES = {
    "agent-session-authority.key",
    "orca-e2ee-keypair.json",
    "Cookies",
    "Cookies-journal",
    "Local State",
    "Login Data",
    "Network",
    "Cache",
    "Code Cache",
    "GPUCache",
}


def _dir_size_mb(path: Path) -> float:
    if not path.exists():
        return 0.0
    total = 0
    for root, _dirs, files in os.walk(path):
        for fn in files:
            try:
                total += (Path(root) / fn).stat().st_size
            except Exception:
                pass
    return round(total / (1024 * 1024), 2)


def _copy_sqlite_safe(src_db: Path, dst_db: Path) -> dict[str, Any]:
    """Safely copy a SQLite database using the online backup API (handles WAL cleanly)."""
    dst_db.parent.mkdir(parents=True, exist_ok=True)
    # Remove stale WAL/SHM next to destination so SQLite opens cleanly
    for suffix in ("-wal", "-shm", "-journal"):
        stale = Path(str(dst_db) + suffix)
        if stale.exists():
            try:
                stale.unlink()
            except Exception:
                pass
    try:
        src_conn = sqlite3.connect(f"file:{src_db}?mode=ro", uri=True, timeout=10.0)
        dst_conn = sqlite3.connect(str(dst_db), timeout=10.0)
        with dst_conn:
            src_conn.backup(dst_conn)
        dst_conn.close()
        src_conn.close()
        return {"file": src_db.name, "ok": True, "method": "sqlite-backup", "bytes": dst_db.stat().st_size}
    except Exception as exc:
        # Fallback to raw file copy if SQLite lock prevents URI ro
        try:
            shutil.copy2(src_db, dst_db)
            return {"file": src_db.name, "ok": True, "method": "copy2-fallback", "bytes": dst_db.stat().st_size}
        except Exception as exc2:
            return {"file": src_db.name, "ok": False, "error": f"{exc} / {exc2}"}


def inspect_orca_sources() -> dict[str, Any]:
    bots = []
    if BOTS_HOME_DIR.exists():
        for p in sorted(BOTS_HOME_DIR.iterdir()):
            if p.is_dir():
                bots.append(
                    {
                        "name": p.name,
                        "path": str(p),
                        "hasSoul": (p / "SOUL.md").exists(),
                        "hasMemory": (p / "MEMORY.md").exists(),
                        "hasAgents": (p / "AGENTS.md").exists(),
                    }
                )

    def _summarize(base: Path) -> dict[str, Any]:
        if not base.exists():
            return {"exists": False, "path": str(base), "dbs": []}
        dbs = []
        for name in SAFE_DB_FILES:
            fp = base / name
            if fp.exists():
                dbs.append({"name": name, "mb": round(fp.stat().st_size / (1024 * 1024), 2)})
        return {
            "exists": True,
            "path": str(base),
            "dbs": dbs,
            "agySessionsCount": len(list((base / "agy-sessions").glob("*"))) if (base / "agy-sessions").exists() else 0,
            "profilesExists": (base / "profiles").exists(),
        }

    return {
        "ok": True,
        "botsHome": str(BOTS_HOME_DIR),
        "bots": bots,
        "orcaOriginal": _summarize(ORCA_ORIG_DIR),
        "jpAiHarness": _summarize(ORCA_DEV_DIR),
        "migrationsDir": str(MIGRATIONS_DIR),
    }


def migrate_local_orca(
    source_dir: str | None = None,
    target_dir: str | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Migrate bots, chats, sessions, and workspaces from original Orca -> JP AI HARNESS."""
    src = Path(source_dir) if source_dir else ORCA_ORIG_DIR
    dst = Path(target_dir) if target_dir else ORCA_DEV_DIR
    if not src.exists():
        return {"ok": False, "error": f"No existe la carpeta origen: {src}"}
    if src.resolve() == dst.resolve():
        return {"ok": False, "error": "Origen y destino son la misma carpeta."}

    plan_dbs = [name for name in SAFE_DB_FILES if (src / name).exists()]
    plan_dirs = [d for d in SAFE_DIRS if (src / d).exists()]

    if dry_run:
        return {
            "ok": True,
            "dryRun": True,
            "source": str(src),
            "target": str(dst),
            "dbsToCopy": plan_dbs,
            "dirsToCopy": plan_dirs,
            "excludedKeys": sorted(EXCLUDED_NAMES),
        }

    ts = time.strftime("%Y%m%d-%H%M%S")
    backup_dir = MIGRATIONS_DIR / f"backup-target-{ts}"
    backup_dir.mkdir(parents=True, exist_ok=True)

    # 1. Backup existing target DBs before overwriting
    backed_up: list[str] = []
    for name in SAFE_DB_FILES:
        cur = dst / name
        if cur.exists():
            res = _copy_sqlite_safe(cur, backup_dir / name)
            if res.get("ok"):
                backed_up.append(name)

    # 2. Copy SQLite DBs safely
    db_results = []
    for name in plan_dbs:
        db_results.append(_copy_sqlite_safe(src / name, dst / name))

    # 3. Copy safe directories (excluding keys/caches)
    dir_results = []
    for dname in plan_dirs:
        sdir = src / dname
        ddir = dst / dname
        copied_files = 0
        for root, dirs, files in os.walk(sdir):
            dirs[:] = [d for d in dirs if d not in EXCLUDED_NAMES]
            rel = Path(root).relative_to(sdir)
            out_dir = ddir / rel
            out_dir.mkdir(parents=True, exist_ok=True)
            for fn in files:
                if fn in EXCLUDED_NAMES:
                    continue
                sf = Path(root) / fn
                df = out_dir / fn
                try:
                    shutil.copy2(sf, df)
                    copied_files += 1
                except Exception:
                    pass
        dir_results.append({"dir": dname, "filesCopied": copied_files})

    return {
        "ok": all(r.get("ok") for r in db_results),
        "source": str(src),
        "target": str(dst),
        "backupDir": str(backup_dir),
        "backedUpDbs": backed_up,
        "dbResults": db_results,
        "dirResults": dir_results,
        "note": "Reinicia JP AI HARNESS (Orca) para cargar los bots y sesiones migrados.",
    }


def export_bots_bundle(output_name: str = "", include_sessions_db: bool = True) -> dict[str, Any]:
    """Export bots (~/.orca/bots) + optional SQLite databases into a portable .jpbot.zip."""
    MIGRATIONS_DIR.mkdir(parents=True, exist_ok=True)
    ts = time.strftime("%Y%m%d-%H%M%S")
    fname = output_name.strip() if output_name.strip() else f"jp-orca-bundle-{ts}.jpbot.zip"
    if not fname.endswith(".zip"):
        fname += ".zip"
    zip_path = MIGRATIONS_DIR / fname

    manifest: dict[str, Any] = {
        "exportedAt": ts,
        "sourceHome": str(Path.home()),
        "bots": [],
        "dbs": [],
    }

    tmp_stage = MIGRATIONS_DIR / f"_stage_{ts}"
    tmp_stage.mkdir(parents=True, exist_ok=True)
    try:
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            # Bots folder
            if BOTS_HOME_DIR.exists():
                for bot_dir in sorted(BOTS_HOME_DIR.iterdir()):
                    if not bot_dir.is_dir():
                        continue
                    manifest["bots"].append(bot_dir.name)
                    for root, _dirs, files in os.walk(bot_dir):
                        for fn in files:
                            fp = Path(root) / fn
                            arc = Path("bots") / fp.relative_to(BOTS_HOME_DIR)
                            zf.write(fp, str(arc))

            # Optional DBs (prefer original Orca if present, else orca-dev)
            db_source = ORCA_ORIG_DIR if (ORCA_ORIG_DIR / "agent-session-domain.db").exists() else ORCA_DEV_DIR
            if include_sessions_db and db_source.exists():
                for name in SAFE_DB_FILES:
                    sp = db_source / name
                    if sp.exists():
                        staged = tmp_stage / name
                        res = _copy_sqlite_safe(sp, staged)
                        if res.get("ok") and staged.exists():
                            zf.write(staged, f"appdata/{name}")
                            manifest["dbs"].append(name)

            zf.writestr("manifest.json", json.dumps(manifest, indent=2, ensure_ascii=False))
    finally:
        shutil.rmtree(tmp_stage, ignore_errors=True)

    return {
        "ok": True,
        "zipPath": str(zip_path),
        "sizeMb": round(zip_path.stat().st_size / (1024 * 1024), 2),
        "manifest": manifest,
    }


def import_bots_bundle(
    zip_path: str,
    remap_old_prefix: str = "",
    remap_new_prefix: str = "",
    import_dbs: bool = False,
) -> dict[str, Any]:
    """Import a portable .jpbot.zip into ~/.orca/bots (and optionally %APPDATA%\\orca-dev)."""
    zp = Path(str(zip_path or "").strip())
    if not zp.exists():
        return {"ok": False, "error": f"No existe el archivo: {zp}"}
    imported_bots: set[str] = set()
    imported_files = 0
    imported_dbs: list[str] = []

    with zipfile.ZipFile(zp, "r") as zf:
        for member in zf.namelist():
            if member.endswith("/") or ".." in Path(member).parts:
                continue
            if member.startswith("bots/"):
                rel = Path(member).relative_to("bots")
                if rel.parts:
                    imported_bots.add(rel.parts[0])
                dest = BOTS_HOME_DIR / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                raw = zf.read(member)
                if remap_old_prefix and remap_new_prefix and dest.suffix.lower() in (".md", ".json", ".txt"):
                    try:
                        text = raw.decode("utf-8").replace(remap_old_prefix, remap_new_prefix)
                        raw = text.encode("utf-8")
                    except Exception:
                        pass
                dest.write_bytes(raw)
                imported_files += 1
            elif import_dbs and member.startswith("appdata/"):
                fname = Path(member).name
                if fname in SAFE_DB_FILES:
                    dest = ORCA_DEV_DIR / fname
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes(zf.read(member))
                    imported_dbs.append(fname)

    return {
        "ok": True,
        "zipPath": str(zp),
        "importedBots": sorted(imported_bots),
        "importedFiles": imported_files,
        "importedDbs": imported_dbs,
    }


def connect_remote_orca(pairing_code: str) -> dict[str, Any]:
    """Run `orca environment add --pairing-code <code>` to connect to another Orca instance."""
    code = str(pairing_code or "").strip()
    if not code:
        return {"ok": False, "error": "Pega el código de emparejamiento (obtenido con `orca serve` en el otro PC)."}
    try:
        proc = subprocess.run(
            ["orca", "environment", "add", "--pairing-code", code],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=30,
        )
        return {
            "ok": proc.returncode == 0,
            "returncode": proc.returncode,
            "stdout": (proc.stdout or "")[-1500:],
            "stderr": (proc.stderr or "")[-1000:],
        }
    except FileNotFoundError:
        return {
            "ok": False,
            "error": "El CLI `orca` no está en PATH. Ejecuta `orca environment add --pairing-code " + code + "` dentro de una terminal de Orca.",
        }
    except Exception as exc:
        return {"ok": False, "error": str(exc)}

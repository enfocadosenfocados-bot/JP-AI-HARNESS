"""ANDROMEDA OS — Pluggable Cloud 24/7 Instance Provisioner.

Supports two isolated provisioning backends:
1. `local-systemd` (Phase 1: 0–10 Cloud clients on a single VPS):
   - Dedicated isolated directory: /var/lib/andromeda-tenants/<slug>/
   - Dedicated systemd unit with strict cgroup caps:
     MemoryMax=1536M, CPUQuota=100%, TasksMax=128
   - Dedicated port allocated in 5100..5199 running the Bridge + Mobile PWA
   - No tenant can starve CPU/RAM of other tenants or the host!
2. `hetzner-api` (Phase 2: 10+ Cloud clients scaling horizontally):
   - Calls Hetzner Cloud API (POST https://api.hetzner.cloud/v1/servers)
   - Creates a dedicated €4.50–€6/mo cx22 (4GB RAM / 2 vCPU) Ubuntu 24.04 server
   - Passes cloud-init user_data to auto-install ANDROMEDA OS
"""

from __future__ import annotations

import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

TENANTS_ROOT = Path("/var/lib/andromeda-tenants")
SYSTEMD_DIR = Path("/etc/systemd/system")
BRIDGE_DIR = Path("/root/JP-AI-HARNESS/services/freefall-windows")
UV_PYTHON = BRIDGE_DIR / ".venv" / "bin" / "python"
PUBLIC_HOST = os.environ.get("ANDROMEDA_PUBLIC_HOST", "77.216.162.95")

PORT_MIN = 5100
PORT_MAX = 5199


def _safe_slug(raw: str) -> str:
    s = re.sub(r"[^a-z0-9-]+", "-", (raw or "").strip().lower()).strip("-")
    return s[:24] or "tenant"


def _unit_name(slug: str) -> str:
    return f"andromeda-tenant-{slug}.service"


def _is_port_free(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.2)
        return s.connect_ex(("127.0.0.1", port)) != 0


def _allocate_port(reserved: set[int] | None = None) -> int:
    used = reserved or set()
    for port in range(PORT_MIN, PORT_MAX + 1):
        if port not in used and _is_port_free(port):
            return port
    raise RuntimeError("No hay puertos disponibles en el rango 5100-5199.")


def _run(cmd: list[str], timeout: int = 15) -> tuple[int, str]:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.returncode, (r.stdout + r.stderr).strip()
    except Exception as exc:
        return 1, str(exc)


def _health_check(port: int, retries: int = 8) -> bool:
    for _ in range(retries):
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=1.5) as resp:
                if resp.status == 200:
                    return True
        except Exception:
            time.sleep(0.5)
    return False


def _provision_local_systemd(slug: str, reserved_ports: set[int] | None = None, access_token: str = "") -> dict[str, Any]:
    TENANTS_ROOT.mkdir(parents=True, exist_ok=True)
    tenant_dir = TENANTS_ROOT / slug
    andromeda_dir = tenant_dir / ".andromeda"
    andromeda_dir.mkdir(parents=True, exist_ok=True)

    unit_path = SYSTEMD_DIR / _unit_name(slug)
    port_file = tenant_dir / "port.txt"
    if port_file.exists():
        try:
            port = int(port_file.read_text(encoding="utf-8").strip())
        except Exception:
            port = _allocate_port(reserved_ports)
    else:
        port = _allocate_port(reserved_ports)
    port_file.write_text(str(port), encoding="utf-8")

    token_file = tenant_dir / "access_token.txt"
    tok = (access_token or "").strip()
    if not tok and token_file.exists():
        tok = token_file.read_text(encoding="utf-8").strip()
    if not tok:
        tok = secrets.token_urlsafe(24)
    token_file.write_text(tok, encoding="utf-8")

    skills_mem = tenant_dir / "skills_memory.json"
    if not skills_mem.exists():
        skills_mem.write_text("[]", encoding="utf-8")

    # Per-tenant allow-listed LLM/runtime env ONLY — never expose host GITHUB_TOKEN, admin tokens, or billing keys
    SAFE_TENANT_ENV_KEYS = ("DEEPSEEK_API_KEY", "OPENROUTER_API_KEY", "FREEFALL_PROVIDER", "OLLAMA_DEFAULT_MODEL", "OLLAMA_HOST")
    host_env: dict[str, str] = {}
    host_env_file = Path("/root/JP-AI-HARNESS/.env.vps")
    if host_env_file.exists():
        for raw_ln in host_env_file.read_text(encoding="utf-8", errors="ignore").splitlines():
            ln = raw_ln.strip()
            if not ln or ln.startswith("#") or "=" not in ln:
                continue
            k, v = ln.split("=", 1)
            k = k.strip()
            if k in SAFE_TENANT_ENV_KEYS:
                host_env[k] = v.strip().strip('"').strip("'")
    tenant_env_map: dict[str, str] = {}
    tenant_env_path = tenant_dir / "tenant.env"
    if tenant_env_path.exists():
        for raw_ln in tenant_env_path.read_text(encoding="utf-8", errors="ignore").splitlines():
            ln = raw_ln.strip()
            if not ln or ln.startswith("#") or "=" not in ln:
                continue
            k, v = ln.split("=", 1)
            k = k.strip()
            if k in SAFE_TENANT_ENV_KEYS and v.strip():
                tenant_env_map[k] = v.strip()
    for k in SAFE_TENANT_ENV_KEYS:
        if not tenant_env_map.get(k):
            val = host_env.get(k) or os.environ.get(k, "").strip()
            if val:
                tenant_env_map[k] = val
    env_lines = [f"{k}={tenant_env_map[k]}" for k in SAFE_TENANT_ENV_KEYS if tenant_env_map.get(k)]
    tenant_env_path.write_text("\n".join(env_lines) + ("\n" if env_lines else ""), encoding="utf-8")
    os.chmod(tenant_env_path, 0o600)

    python_bin = str(UV_PYTHON) if UV_PYTHON.exists() else "python3"
    # Inline safe launcher ensures tenant bridge listens on assigned port with isolated HOME
    launcher = tenant_dir / "run_tenant_bridge.py"
    launcher.write_text(
        f"""import os, sys
from pathlib import Path
sys.path.insert(0, "{BRIDGE_DIR / 'src'}")
os.environ["HOME"] = "{tenant_dir}"
os.environ["FREEFALL_BRIDGE_HOST"] = "0.0.0.0"
os.environ["FREEFALL_BRIDGE_PORT"] = "{port}"
os.environ["FREEFALL_WIN_HOST"] = "0.0.0.0"
os.environ["FREEFALL_WIN_PORT"] = "{port}"
os.environ["ANDROMEDA_TENANT_SLUG"] = "{slug}"
os.environ["ANDROMEDA_WEB_URL"] = "http://127.0.0.1:4880"
os.environ["ANDROMEDA_ACCESS_TOKEN"] = "{tok}"
from http.server import ThreadingHTTPServer
from freefall import win_bridge_api as api
cron_runner = lambda task_prompt: api.run_freefall_task(task_prompt, live=True, mode="autonomous")
api.SCHEDULER.start(cron_runner)
api.WATCHDOG.start(cron_runner)
api.SUPER_REFRESH_DAEMON.start()
api.RESEARCH_REFRESH_DAEMON.start()
port = {port}
server = ThreadingHTTPServer(("0.0.0.0", port), api.FreefallWinHandler)
print(f"ANDROMEDA tenant '{slug}' listening on 0.0.0.0:{{port}}", flush=True)
server.serve_forever()
""",
        encoding="utf-8",
    )

    unit_content = f"""[Unit]
Description=ANDROMEDA OS Cloud 24/7 Tenant ({slug})
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory={tenant_dir}
Environment=HOME={tenant_dir}
EnvironmentFile=-{tenant_dir}/tenant.env
Environment=PYTHONPATH={BRIDGE_DIR / 'src'}
ExecStart={python_bin} {launcher}
Restart=always
RestartSec=3
MemoryMax=1536M
CPUQuota=100%
TasksMax=128

[Install]
WantedBy=multi-user.target
"""
    unit_path.write_text(unit_content, encoding="utf-8")

    _run(["systemctl", "daemon-reload"])
    _run(["systemctl", "enable", _unit_name(slug)])
    rc, out = _run(["systemctl", "restart", _unit_name(slug)])
    if rc != 0:
        return {"ok": False, "error": f"No se pudo iniciar systemd unit: {out}"}

    # Open port in UFW if UFW is installed & active
    rc_ufw, out_ufw = _run(["ufw", "status"])
    if rc_ufw == 0 and "Status: active" in out_ufw:
        _run(["ufw", "allow", f"{port}/tcp"])

    healthy = _health_check(port)
    status = "online" if healthy else "starting"
    _write_state(slug, {"slug": slug, "status": "running" if healthy else "starting", "port": port, "lastActivityAt": time.time(), "sleepCount": 0, "wakeCount": 0})
    return {
        "ok": True,
        "slug": slug,
        "backend": "local-systemd",
        "port": port,
        "host": PUBLIC_HOST,
        "url": f"http://{PUBLIC_HOST}:{port}",
        "mobileUrl": f"http://{PUBLIC_HOST}:{port}/mobile?token={tok}",
        "accessToken": tok,
        "memoryLimit": "1536M",
        "cpuQuota": "100%",
        "tasksMax": 128,
        "status": status,
        "unit": _unit_name(slug),
    }


def _provision_hetzner(slug: str, hetzner_token: str) -> dict[str, Any]:
    token = (hetzner_token or "").strip()
    if not token:
        return {
            "ok": False,
            "error": "Falta HETZNER_API_TOKEN. Configúralo en /admin → Stripe, Hetzner & Releases.",
        }
    cloud_init = (
        "#!/bin/bash\n"
        "apt-get update -y && apt-get install -y git curl\n"
        "git clone https://github.com/enfocadosenfocados-bot/JP-AI-HARNESS.git /root/ANDROMEDA-OS\n"
        "cd /root/ANDROMEDA-OS && chmod +x scripts/install-andromeda-vps.sh\n"
        f"export ANDROMEDA_TENANT_SLUG={slug}\n"
        "./scripts/install-andromeda-vps.sh\n"
    )
    payload = json.dumps(
        {
            "name": f"andromeda-{slug}",
            "server_type": "cx22",
            "image": "ubuntu-24.04",
            "location": "nbg1",
            "user_data": cloud_init,
            "labels": {"product": "andromeda-os", "tenant": slug},
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        "https://api.hetzner.cloud/v1/servers",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            srv = data.get("server") or {}
            ip = ((srv.get("public_net") or {}).get("ipv4") or {}).get("ip") or ""
            return {
                "ok": True,
                "slug": slug,
                "backend": "hetzner-api",
                "serverId": srv.get("id"),
                "host": ip,
                "port": 4849,
                "url": f"http://{ip}:4849" if ip else "",
                "mobileUrl": f"http://{ip}:4849/mobile" if ip else "",
                "memoryLimit": "4096M (cx22 dedicado)",
                "status": "provisioning",
            }
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="ignore")
        return {"ok": False, "error": f"Hetzner API HTTP {exc.code}: {body[:300]}"}
    except Exception as exc:
        return {"ok": False, "error": f"Hetzner API error: {exc}"}


def provision_instance(
    slug: str,
    plan: str = "CLOUD",
    backend: str = "local-systemd",
    hetzner_token: str = "",
    reserved_ports: set[int] | None = None,
    access_token: str = "",
) -> dict[str, Any]:
    clean = _safe_slug(slug)
    if backend == "hetzner-api":
        return _provision_hetzner(clean, hetzner_token)
    return _provision_local_systemd(clean, reserved_ports=reserved_ports, access_token=access_token)


def control_instance(slug: str, action: str) -> dict[str, Any]:
    clean = _safe_slug(slug)
    act = (action or "status").strip().lower()
    unit = _unit_name(clean)
    unit_path = SYSTEMD_DIR / unit
    tenant_dir = TENANTS_ROOT / clean

    if act == "status":
        rc, out = _run(["systemctl", "is-active", unit])
        return {"ok": True, "slug": clean, "status": out if rc == 0 else (out or "stopped")}

    if act in ("start", "stop", "restart"):
        rc, out = _run(["systemctl", act, unit])
        time.sleep(0.5)
        _, st = _run(["systemctl", "is-active", unit])
        return {
            "ok": rc == 0,
            "slug": clean,
            "action": act,
            "status": "online" if st == "active" else st,
            "detail": out,
        }

    if act == "delete":
        port = None
        port_file = tenant_dir / "port.txt"
        if port_file.exists():
            try:
                port = int(port_file.read_text(encoding="utf-8").strip())
            except Exception:
                pass
        _run(["systemctl", "disable", "--now", unit])
        if unit_path.exists():
            unit_path.unlink(missing_ok=True)
        _run(["systemctl", "daemon-reload"])
        if port is not None:
            rc_ufw, out_ufw = _run(["ufw", "status"])
            if rc_ufw == 0 and "Status: active" in out_ufw:
                _run(["ufw", "delete", "allow", f"{port}/tcp"])
        if tenant_dir.exists():
            shutil.rmtree(tenant_dir, ignore_errors=True)
        return {"ok": True, "slug": clean, "action": "delete", "status": "deleted"}

    return {"ok": False, "error": f"Acción no soportada: {act}"}


# ---------------------------------------------------------------------------
# Sandstorm-Style Auto-Sleep / Wake-on-Demand & Runtime Capabilities (v2.1.4)
# ---------------------------------------------------------------------------

def _state_file(slug: str) -> Path:
    return TENANTS_ROOT / _safe_slug(slug) / "state.json"


def _read_state(slug: str) -> dict[str, Any]:
    sf = _state_file(slug)
    if sf.exists():
        try:
            d = json.loads(sf.read_text(encoding="utf-8"))
            if isinstance(d, dict):
                return d
        except Exception:
            pass
    return {"slug": _safe_slug(slug), "status": "unknown", "lastActivityAt": time.time(), "sleepCount": 0, "wakeCount": 0}


def _write_state(slug: str, data: dict[str, Any]) -> None:
    sf = _state_file(slug)
    sf.parent.mkdir(parents=True, exist_ok=True)
    sf.write_text(json.dumps(data, indent=2), encoding="utf-8")


def touch_tenant_activity(slug: str) -> dict[str, Any]:
    clean = _safe_slug(slug)
    st = _read_state(clean)
    st["slug"] = clean
    st["lastActivityAt"] = time.time()
    _write_state(clean, st)
    return st


def get_cloud_runtime_capabilities() -> dict[str, Any]:
    """Detect /dev/kvm, Sandstorm/Firecracker binaries, host RAM/CPU, and tenant sleep telemetry."""
    kvm_path = Path("/dev/kvm")
    kvm_exists = kvm_path.exists()
    kvm_readable = bool(kvm_exists and os.access(kvm_path, os.R_OK | os.W_OK))
    sandstorm_bin = shutil.which("sandstorm") or ""
    firecracker_bin = shutil.which("firecracker") or ""

    mem_total_gb = 0.0
    mem_avail_gb = 0.0
    try:
        for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
            if line.startswith("MemTotal:"):
                mem_total_gb = round(int(line.split()[1]) / (1024 * 1024), 2)
            elif line.startswith("MemAvailable:"):
                mem_avail_gb = round(int(line.split()[1]) / (1024 * 1024), 2)
    except Exception:
        pass

    running_cnt = 0
    sleeping_cnt = 0
    tenants_summary: list[dict[str, Any]] = []
    if TENANTS_ROOT.exists():
        for d in sorted(TENANTS_ROOT.iterdir()):
            if not d.is_dir():
                continue
            slug = d.name
            unit = _unit_name(slug)
            _, act_st = _run(["systemctl", "is-active", unit])
            st = _read_state(slug)
            is_running = act_st == "active"
            if is_running:
                running_cnt += 1
            else:
                sleeping_cnt += 1
            tenants_summary.append(
                {
                    "slug": slug,
                    "active": is_running,
                    "stateStatus": "running" if is_running else ("sleeping" if st.get("status") == "sleeping" else act_st),
                    "lastActivityAt": st.get("lastActivityAt", 0),
                    "sleepCount": int(st.get("sleepCount") or 0),
                    "wakeCount": int(st.get("wakeCount") or 0),
                }
            )

    rec_mode = (
        "hetzner-baremetal-sandstorm-kvm"
        if (kvm_readable and (sandstorm_bin or firecracker_bin))
        else "local-systemd + sandstorm-autosleep"
    )
    return {
        "ok": True,
        "kvmExists": kvm_exists,
        "kvmReadable": kvm_readable,
        "sandstormInstalled": bool(sandstorm_bin),
        "firecrackerInstalled": bool(firecracker_bin),
        "cpuCores": os.cpu_count() or 1,
        "ramTotalGb": mem_total_gb,
        "ramAvailGb": mem_avail_gb,
        "tenantsRunning": running_cnt,
        "tenantsSleeping": sleeping_cnt,
        "tenants": tenants_summary,
        "recommendedMode": rec_mode,
    }


def sleep_tenant(slug: str) -> dict[str, Any]:
    clean = _safe_slug(slug)
    unit = _unit_name(clean)
    unit_path = SYSTEMD_DIR / unit
    if not unit_path.exists():
        return {"ok": False, "slug": clean, "error": f"Tenant unit not found: {unit}"}
    rc, out = _run(["systemctl", "stop", unit])
    st = _read_state(clean)
    st["slug"] = clean
    st["status"] = "sleeping"
    st["sleptAt"] = time.time()
    st["sleepCount"] = int(st.get("sleepCount") or 0) + 1
    _write_state(clean, st)
    return {
        "ok": rc == 0,
        "slug": clean,
        "status": "sleeping" if rc == 0 else "error",
        "freedRamEstimateMb": 1536,
        "detail": out,
    }


def wake_tenant(slug: str) -> dict[str, Any]:
    clean = _safe_slug(slug)
    unit = _unit_name(clean)
    tenant_dir = TENANTS_ROOT / clean
    unit_path = SYSTEMD_DIR / unit
    if not unit_path.exists():
        return {"ok": False, "slug": clean, "error": f"Tenant unit not found: {unit}"}
    t0 = time.monotonic()
    rc, out = _run(["systemctl", "start", unit])
    port = 0
    pf = tenant_dir / "port.txt"
    if pf.exists():
        try:
            port = int(pf.read_text(encoding="utf-8").strip())
        except Exception:
            port = 0
    healthy = _health_check(port, retries=12) if (rc == 0 and port) else False
    wake_ms = int((time.monotonic() - t0) * 1000)
    st = _read_state(clean)
    st["slug"] = clean
    st["status"] = "running" if (rc == 0) else "error"
    st["lastActivityAt"] = time.time()
    st["wokeAt"] = time.time()
    st["wakeCount"] = int(st.get("wakeCount") or 0) + 1
    if port:
        st["port"] = port
    _write_state(clean, st)
    return {
        "ok": rc == 0,
        "slug": clean,
        "status": "running" if rc == 0 else "error",
        "healthy": healthy,
        "port": port,
        "wakeMs": wake_ms,
        "detail": out,
    }


def pause_idle_tenants(idle_minutes: float = 30.0) -> dict[str, Any]:
    cutoff = time.time() - max(0.05, float(idle_minutes)) * 60.0
    slept: list[str] = []
    skipped_active: list[str] = []
    errors: list[dict[str, str]] = []
    if not TENANTS_ROOT.exists():
        return {"ok": True, "idleMinutes": idle_minutes, "slept": slept, "skippedActive": skipped_active, "errors": errors}
    for d in sorted(TENANTS_ROOT.iterdir()):
        if not d.is_dir():
            continue
        slug = d.name
        unit = _unit_name(slug)
        if not (SYSTEMD_DIR / unit).exists():
            continue
        _, act_st = _run(["systemctl", "is-active", unit])
        if act_st != "active":
            continue
        st = _read_state(slug)
        last_act = float(st.get("lastActivityAt") or 0.0)
        if last_act > cutoff:
            skipped_active.append(slug)
            continue
        res = sleep_tenant(slug)
        if res.get("ok"):
            slept.append(slug)
        else:
            errors.append({"slug": slug, "error": str(res.get("error") or res.get("detail") or "stop failed")})
    return {
        "ok": len(errors) == 0,
        "idleMinutes": float(idle_minutes),
        "slept": slept,
        "skippedActive": skipped_active,
        "errors": errors,
    }


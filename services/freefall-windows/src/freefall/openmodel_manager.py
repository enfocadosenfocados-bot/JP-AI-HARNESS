"""ANDROMEDA OS — OpenModel & Ollama Manager.

Provides:
- Curated 0 MB cloud-free models/routers (freellmapi/auto-free + opencode/*-free)
- Curated local Ollama models (coding & uncensored)
- Real-time hardware inspection (CPU, RAM, disk, GPU/VRAM, Ollama availability)
- Compatibility scoring tailored to the host machine
- Background streaming `ollama pull` progress tracking
- Model deletion, real inference testing, and persisted active model selection
"""

from __future__ import annotations

import json
import os
import platform
import re
import shutil
import subprocess
import threading
import time
from pathlib import Path
from typing import Any

import httpx

OLLAMA_BASE = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
ANDROMEDA_DIR = Path.home() / ".andromeda"
ACTIVE_MODEL_FILE = ANDROMEDA_DIR / "active_model.json"
SAFE_MODEL_RE = re.compile(r"^[a-zA-Z0-9._:/-]+$")

CURATED_OPEN_MODELS: list[dict[str, Any]] = [
    # 0 MB Instant Cloud-Free Router & Models
    {
        "id": "freellmapi/auto-free",
        "ollamaName": "",
        "label": "FreeLLMAPI Auto-Free Router",
        "provider": "freellmapi",
        "kind": "router",
        "category": "router",
        "sizeGb": 0.0,
        "sizeLabel": "0 MB",
        "minRamGb": 0.0,
        "recRamGb": 0.0,
        "uncensored": False,
        "cost": "$0 · 0 MB",
        "tag": "0 MB · Listo",
        "description": "Router gratuito automático sin descargas (FreeLLMAPI / OpenRouter Free / Groq / fallback a Ollama local).",
    },
    {
        "id": "opencode/iceman-free",
        "ollamaName": "",
        "label": "OpenCode · Iceman Free",
        "provider": "opencode",
        "kind": "cloud-free",
        "category": "cloud-free",
        "sizeGb": 0.0,
        "sizeLabel": "0 MB",
        "minRamGb": 0.0,
        "recRamGb": 0.0,
        "uncensored": False,
        "cost": "$0 · 0 MB",
        "tag": "0 MB · Cloud Free",
        "description": "Modelo gratuito remoto vía ecosistema OpenCode / router automático.",
    },
    {
        "id": "opencode/mimo-v2.6-flash-free",
        "ollamaName": "",
        "label": "OpenCode · MiMo V2.6 Flash Free",
        "provider": "opencode",
        "kind": "cloud-free",
        "category": "cloud-free",
        "sizeGb": 0.0,
        "sizeLabel": "0 MB",
        "minRamGb": 0.0,
        "recRamGb": 0.0,
        "uncensored": False,
        "cost": "$0 · 0 MB",
        "tag": "0 MB · Cloud Free",
        "description": "Modelo rápido gratuito para tareas de código y chat general.",
    },
    {
        "id": "opencode/muse-ember-1.1-free",
        "ollamaName": "",
        "label": "OpenCode · Muse Ember 1.1 Free",
        "provider": "opencode",
        "kind": "cloud-free",
        "category": "cloud-free",
        "sizeGb": 0.0,
        "sizeLabel": "0 MB",
        "minRamGb": 0.0,
        "recRamGb": 0.0,
        "uncensored": False,
        "cost": "$0 · 0 MB",
        "tag": "0 MB · Cloud Free",
        "description": "Modelo gratuito creativo y de redacción sin consumo de disco local.",
    },
    {
        "id": "opencode/nemotron-3.5-lightning-free",
        "ollamaName": "",
        "label": "OpenCode · Nemotron 3.5 Lightning Free",
        "provider": "opencode",
        "kind": "cloud-free",
        "category": "cloud-free",
        "sizeGb": 0.0,
        "sizeLabel": "0 MB",
        "minRamGb": 0.0,
        "recRamGb": 0.0,
        "uncensored": False,
        "cost": "$0 · 0 MB",
        "tag": "0 MB · Cloud Free",
        "description": "Modelo NVIDIA Nemotron gratuito de baja latencia.",
    },
    {
        "id": "opencode/nemotron-3.5-super-vl-free",
        "ollamaName": "",
        "label": "OpenCode · Nemotron 3.5 Super VL Free",
        "provider": "opencode",
        "kind": "cloud-free",
        "category": "cloud-free",
        "sizeGb": 0.0,
        "sizeLabel": "0 MB",
        "minRamGb": 0.0,
        "recRamGb": 0.0,
        "uncensored": False,
        "cost": "$0 · 0 MB",
        "tag": "0 MB · Cloud Free",
        "description": "Modelo multimodal visión+lenguaje gratuito en la nube.",
    },
    {
        "id": "opencode/deepseek-v4.1-flash-free",
        "ollamaName": "",
        "label": "OpenCode · DeepSeek V4.1 Flash Free",
        "provider": "opencode",
        "kind": "cloud-free",
        "category": "cloud-free",
        "sizeGb": 0.0,
        "sizeLabel": "0 MB",
        "minRamGb": 0.0,
        "recRamGb": 0.0,
        "uncensored": False,
        "cost": "$0 · 0 MB",
        "tag": "0 MB · Cloud Free",
        "description": "Modelo de razonamiento y programación rápido en capa gratuita.",
    },
    # Local Ollama Models (1-click pull)
    {
        "id": "ollama/qwen2.5-coder:1.5b",
        "ollamaName": "qwen2.5-coder:1.5b",
        "label": "Qwen 2.5 Coder 1.5B (Ultra ligero)",
        "provider": "ollama",
        "kind": "ollama",
        "category": "coding",
        "sizeGb": 1.0,
        "sizeLabel": "~1.0 GB",
        "minRamGb": 3.0,
        "recRamGb": 4.0,
        "uncensored": False,
        "cost": "$0 local",
        "tag": "Programación · Ligero",
        "description": "Ideal para laptops con 4 GB de RAM. Rápido para scripts, código y autocompletado offline.",
    },
    {
        "id": "ollama/huihui_ai/qwen2.5-abliterate:3b",
        "ollamaName": "huihui_ai/qwen2.5-abliterate:3b",
        "label": "Qwen 2.5 Abliterate 3B (Uncensored)",
        "provider": "ollama",
        "kind": "ollama",
        "category": "uncensored",
        "sizeGb": 1.9,
        "sizeLabel": "~1.9 GB",
        "minRamGb": 4.0,
        "recRamGb": 6.0,
        "uncensored": True,
        "cost": "$0 local",
        "tag": "Uncensored · 3B",
        "description": "Modelo local sin censura compacto y veloz. Corre fluido en la mayoría de PCs y VPS.",
    },
    {
        "id": "ollama/qwen2.5-coder:7b",
        "ollamaName": "qwen2.5-coder:7b",
        "label": "Qwen 2.5 Coder 7B (Especialista Código)",
        "provider": "ollama",
        "kind": "ollama",
        "category": "coding",
        "sizeGb": 4.7,
        "sizeLabel": "~4.7 GB",
        "minRamGb": 8.0,
        "recRamGb": 12.0,
        "uncensored": False,
        "cost": "$0 local",
        "tag": "Programación · 7B",
        "description": "Excelente modelo local para arquitectura, depuración, Python, TypeScript y Rust.",
    },
    {
        "id": "ollama/huihui_ai/qwen2.5-abliterate:7b",
        "ollamaName": "huihui_ai/qwen2.5-abliterate:7b",
        "label": "Qwen 2.5 Abliterate 7B (Uncensored)",
        "provider": "ollama",
        "kind": "ollama",
        "category": "uncensored",
        "sizeGb": 4.7,
        "sizeLabel": "~4.7 GB",
        "minRamGb": 8.0,
        "recRamGb": 12.0,
        "uncensored": True,
        "cost": "$0 local",
        "tag": "Uncensored · 7B",
        "description": "Potente modelo sin censura para investigación, automatización y tareas avanzadas locales.",
    },
    {
        "id": "ollama/dolphin-llama3:8b",
        "ollamaName": "dolphin-llama3:8b",
        "label": "Dolphin Llama 3 8B (Uncensored)",
        "provider": "ollama",
        "kind": "ollama",
        "category": "uncensored",
        "sizeGb": 4.7,
        "sizeLabel": "~4.7 GB",
        "minRamGb": 8.0,
        "recRamGb": 12.0,
        "uncensored": True,
        "cost": "$0 local",
        "tag": "Uncensored · 8B",
        "description": "Basado en Llama 3 8B fine-tuned sin restricciones innecesarias. Gran calidad en español e inglés.",
    },
    {
        "id": "openrouter/inclusionai/ling-3.3-flash",
        "ollamaName": "",
        "label": "inclusionAI · Ling-3.3-flash (560B MoE · 1M ctx)",
        "provider": "openrouter",
        "kind": "cloud-api",
        "category": "cloud-api",
        "sizeGb": 320.0,
        "sizeLabel": "Cloud API (~320 GB local)",
        "minRamGb": 280.0,
        "recRamGb": 360.0,
        "activeParams": "25B",
        "totalParams": "560B",
        "contextWindow": "1M",
        "license": "MIT",
        "cloudApiOnly": True,
        "uncensored": False,
        "cost": "OpenRouter / vLLM GPU",
        "tag": "560B MoE · 25B activos · MIT",
        "description": "Modelo multimodal nativo (texto/imagen/video) con 1M contexto y licencia MIT. Requiere ~320 GB RAM/VRAM si se auto-aloja; úsalo vía OpenRouter API o servidor vLLM 0.36.0 remoto.",
    },
]

_PULL_LOCK = threading.Lock()
_PULL_JOBS: dict[str, dict[str, Any]] = {}


def _strip_ollama_prefix(name: str) -> str:
    n = (name or "").strip()
    if n.startswith("ollama/"):
        return n.split("/", 1)[1]
    return n


def _ram_info_gb() -> tuple[float, float]:
    meminfo = Path("/proc/meminfo")
    if meminfo.exists():
        try:
            vals: dict[str, int] = {}
            for line in meminfo.read_text(encoding="utf-8", errors="ignore").splitlines():
                parts = line.split(":")
                if len(parts) == 2:
                    key = parts[0].strip()
                    num = parts[1].strip().split(" ")[0]
                    if num.isdigit():
                        vals[key] = int(num)
            total_kb = vals.get("MemTotal", 0)
            avail_kb = vals.get("MemAvailable", vals.get("MemFree", 0))
            if total_kb > 0:
                return round(total_kb / (1024 * 1024), 1), round(avail_kb / (1024 * 1024), 1)
        except Exception:
            pass
    try:
        import psutil  # type: ignore

        vm = psutil.virtual_memory()
        return round(vm.total / (1024**3), 1), round(vm.available / (1024**3), 1)
    except Exception:
        pass
    try:
        pages = os.sysconf("SC_PHYS_PAGES")
        page_size = os.sysconf("SC_PAGE_SIZE")
        total = (pages * page_size) / (1024**3)
        return round(total, 1), round(total * 0.5, 1)
    except Exception:
        return 0.0, 0.0


def _detect_gpu() -> tuple[str, float]:
    if shutil.which("nvidia-smi"):
        try:
            out = subprocess.check_output(
                ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
                stderr=subprocess.DEVNULL,
                text=True,
                timeout=3,
            ).strip()
            if out:
                first = out.splitlines()[0].split(",")
                name = first[0].strip()
                vram_mb = float(first[1].strip()) if len(first) > 1 else 0.0
                return name, round(vram_mb / 1024.0, 1)
        except Exception:
            pass
    if platform.system().lower() == "darwin" and platform.machine().lower() in ("arm64", "aarch64"):
        return "Apple Silicon (Memoria Unificada)", 0.0
    return "CPU (sin GPU dedicada detectada)", 0.0


def _list_ollama_tags() -> tuple[bool, list[dict[str, Any]]]:
    try:
        with httpx.Client(timeout=2.0) as client:
            r = client.get(f"{OLLAMA_BASE}/api/tags")
            if r.status_code == 200:
                return True, list(r.json().get("models") or [])
    except Exception:
        pass
    return False, []


def detect_hardware() -> dict[str, Any]:
    ram_total, ram_free = _ram_info_gb()
    try:
        du = shutil.disk_usage(str(Path.home()))
        disk_free = round(du.free / (1024**3), 1)
        disk_total = round(du.total / (1024**3), 1)
    except Exception:
        disk_free, disk_total = 0.0, 0.0
    gpu_name, vram_gb = _detect_gpu()
    ollama_online, _ = _list_ollama_tags()
    return {
        "platform": platform.system().lower(),
        "arch": platform.machine().lower(),
        "cpuCores": os.cpu_count() or 1,
        "ramTotalGb": ram_total,
        "ramFreeGb": ram_free,
        "diskFreeGb": disk_free,
        "diskTotalGb": disk_total,
        "gpuName": gpu_name,
        "vramGb": vram_gb,
        "ollamaInstalled": bool(shutil.which("ollama")),
        "ollamaOnline": ollama_online,
    }


def evaluate_compatibility(model: dict[str, Any], hw: dict[str, Any]) -> dict[str, str]:
    size_gb = float(model.get("sizeGb") or 0.0)
    if size_gb <= 0.0:
        return {
            "status": "recommended",
            "reason": "0 MB — listo para usar al instante sin descargar ni gastar RAM local.",
        }
    ram_total = float(hw.get("ramTotalGb") or 0.0)
    vram_gb = float(hw.get("vramGb") or 0.0)
    disk_free = float(hw.get("diskFreeGb") or 0.0)
    min_ram = float(model.get("minRamGb") or 4.0)
    rec_ram = float(model.get("recRamGb") or 8.0)

    if disk_free > 0 and disk_free < (size_gb + 1.5):
        return {
            "status": "incompatible",
            "reason": f"Espacio insuficiente en disco ({disk_free:.1f} GB libres, se recomiendan {size_gb + 1.5:.1f} GB).",
        }

    effective_mem = max(ram_total, vram_gb)
    if model.get("kind") == "cloud-api":
        if effective_mem >= min_ram:
            return {
                "status": "recommended",
                "reason": f"Compatible vía API remota o auto-alojamiento vLLM ({ram_total:.1f} GB RAM).",
            }
        return {
            "status": "cloud-api",
            "reason": f"Solo vía Cloud API (OpenRouter / vLLM remoto): auto-alojar requiere ~{min_ram:.0f} GB RAM/VRAM (equipo: {ram_total:.1f} GB).",
        }
    if effective_mem > 0 and effective_mem < min_ram:
        return {
            "status": "incompatible",
            "reason": f"Requiere al menos {min_ram:.0f} GB de RAM (detectados {ram_total:.1f} GB).",
        }
    if effective_mem > 0 and effective_mem < rec_ram:
        return {
            "status": "tight",
            "reason": f"RAM justa ({ram_total:.1f} GB / ideal {rec_ram:.0f} GB). Funcionará más lento.",
        }
    if vram_gb >= size_gb + 1.0:
        return {
            "status": "recommended",
            "reason": f"Compatible con aceleración GPU ({vram_gb:.1f} GB VRAM · {disk_free:.1f} GB libres).",
        }
    return {
        "status": "recommended",
        "reason": f"Compatible con tu equipo ({ram_total:.1f} GB RAM · {disk_free:.1f} GB disco libre).",
    }


def get_selected_model() -> str:
    if ACTIVE_MODEL_FILE.exists():
        try:
            data = json.loads(ACTIVE_MODEL_FILE.read_text(encoding="utf-8"))
            val = str(data.get("modelId") or "").strip()
            if val:
                return val
        except Exception:
            pass
    return "freellmapi/auto-free"


def select_default_model(model_id: str) -> dict[str, Any]:
    clean = (model_id or "").strip()
    if not clean:
        return {"ok": False, "statusCode": 400, "error": "modelId requerido"}
    allowed: set[str] = set()
    for base in CURATED_OPEN_MODELS:
        if base.get("id"):
            allowed.add(str(base["id"]))
        if base.get("ollamaName"):
            allowed.add(str(base["ollamaName"]))
            allowed.add(f"ollama/{base['ollamaName']}")
    try:
        _online, raw_tags = _list_ollama_tags()
        for t in raw_tags:
            nm = str(t.get("name") or "").strip()
            if nm:
                allowed.add(nm)
                allowed.add(f"ollama/{nm}")
    except Exception:
        pass
    try:
        vllm_st = get_vllm_status()
        for vm in (vllm_st.get("models") or []):
            allowed.add(f"vllm/{vm}")
            allowed.add(str(vm))
    except Exception:
        pass
    try:
        from freefall.model_router_catalog import get_models_catalog

        for cm in (get_models_catalog().get("models") or []):
            if cm.get("id"):
                allowed.add(str(cm["id"]))
    except Exception:
        pass
    if clean.startswith(("codex/", "claude/", "opencode/", "antigravity/", "openai/", "anthropic/", "gemini/", "deepseek/", "openrouter/", "groq/", "cerebras/", "github/", "mistral/", "freellmapi/", "ollama/", "vllm/")):
        allowed.add(clean)
    if clean not in allowed:
        return {
            "ok": False,
            "statusCode": 400,
            "error": f"Modelo desconocido o no instalado: '{clean}'. Usa un ID del catálogo, Ollama instalado o vLLM conectado.",
        }
    ANDROMEDA_DIR.mkdir(parents=True, exist_ok=True)
    payload = {"modelId": clean, "updatedAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    ACTIVE_MODEL_FILE.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return {"ok": True, "selectedModel": clean, "savedTo": str(ACTIVE_MODEL_FILE)}


def get_pull_status() -> dict[str, Any]:
    with _PULL_LOCK:
        return {"ok": True, "downloads": {k: dict(v) for k, v in _PULL_JOBS.items()}}


def get_openmodels_status() -> dict[str, Any]:
    hw = detect_hardware()
    ollama_online, raw_tags = _list_ollama_tags()
    hw["ollamaOnline"] = ollama_online

    installed_map: dict[str, dict[str, Any]] = {}
    installed_names: list[str] = []
    for t in raw_tags:
        name = str(t.get("name") or "").strip()
        if name:
            installed_map[name] = t
            installed_names.append(name)

    with _PULL_LOCK:
        downloads = {k: dict(v) for k, v in _PULL_JOBS.items()}

    models: list[dict[str, Any]] = []
    seen_ollama: set[str] = set()
    for base in CURATED_OPEN_MODELS:
        m = dict(base)
        if m["kind"] in ("router", "cloud-free", "cloud-api"):
            m["installed"] = m["kind"] != "cloud-api"
            m["installedBytes"] = 0
            if m.get("cloudApiOnly"):
                eff = max(float(hw.get("ramTotalGb") or 0.0), float(hw.get("gpuVramGb") or 0.0))
                m["fitsLocalHardware"] = eff >= float(m.get("minRamGb") or 280.0)
            m["compatibility"] = evaluate_compatibility(m, hw)
            m["activeDownload"] = None
        else:
            oname = str(m["ollamaName"])
            seen_ollama.add(oname)
            tag_info = installed_map.get(oname)
            m["installed"] = tag_info is not None
            m["installedBytes"] = int((tag_info or {}).get("size") or 0)
            if m["installedBytes"] > 0:
                m["sizeLabel"] = f"{m['installedBytes'] / (1024**3):.1f} GB"
            m["compatibility"] = evaluate_compatibility(m, hw)
            m["activeDownload"] = downloads.get(oname)
        models.append(m)

    for name in sorted(installed_names):
        if name in seen_ollama:
            continue
        tag_info = installed_map.get(name) or {}
        sz_bytes = int(tag_info.get("size") or 0)
        sz_gb = round(sz_bytes / (1024**3), 1) if sz_bytes else 2.0
        is_unc = any(k in name.lower() for k in ("abliterat", "dolphin", "uncensor"))
        extra = {
            "id": f"ollama/{name}",
            "ollamaName": name,
            "label": f"{name} (Local instalado)",
            "provider": "ollama",
            "kind": "ollama",
            "category": "uncensored" if is_unc else "coding",
            "sizeGb": sz_gb,
            "sizeLabel": f"{sz_gb:.1f} GB",
            "minRamGb": max(3.0, round(sz_gb * 1.5, 1)),
            "recRamGb": max(4.0, round(sz_gb * 2.2, 1)),
            "uncensored": is_unc,
            "cost": "$0 local",
            "tag": "Local · Instalado",
            "description": "Modelo adicional detectado automáticamente en tu Ollama local.",
            "installed": True,
            "installedBytes": sz_bytes,
            "activeDownload": downloads.get(name),
        }
        extra["compatibility"] = evaluate_compatibility(extra, hw)
        models.append(extra)

    vllm_st = get_vllm_status()
    if vllm_st.get("connected"):
        for vm in vllm_st.get("models") or []:
            models.append(
                {
                    "id": f"vllm/{vm}",
                    "ollamaName": "",
                    "label": f"vLLM Remoto · {vm}",
                    "provider": "vllm",
                    "kind": "vllm",
                    "category": "vllm",
                    "sizeGb": 0.0,
                    "sizeLabel": "Remoto GPU",
                    "minRamGb": 0.0,
                    "recRamGb": 0.0,
                    "uncensored": False,
                    "cost": "Tu servidor vLLM",
                    "tag": f"vLLM ({vllm_st.get('apiProtocol', 'auto')})",
                    "description": f"Modelo servido por {vllm_st.get('baseUrl', '')}.",
                    "installed": True,
                    "installedBytes": 0,
                    "activeDownload": None,
                    "compatibility": {"status": "recommended", "reason": "Conectado vía servidor vLLM 0.36.0 remoto."},
                }
            )

    return {
        "ok": True,
        "hardware": hw,
        "installedOllamaModels": installed_names,
        "downloads": downloads,
        "selectedModel": get_selected_model(),
        "vllm": vllm_st,
        "models": models,
    }


def _ensure_ollama_running() -> bool:
    online, _ = _list_ollama_tags()
    if online:
        return True
    ollama_bin = shutil.which("ollama")
    if not ollama_bin:
        return False
    try:
        subprocess.Popen(
            [ollama_bin, "serve"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        for _ in range(12):
            time.sleep(0.5)
            online, _ = _list_ollama_tags()
            if online:
                return True
    except Exception:
        pass
    return False


def _pull_worker(model_name: str) -> None:
    try:
        if not _ensure_ollama_running():
            with _PULL_LOCK:
                _PULL_JOBS[model_name] = {
                    "model": model_name,
                    "status": "Ollama no está activo o no está instalado en este equipo.",
                    "percent": 0,
                    "completedMb": 0,
                    "totalMb": 0,
                    "done": True,
                    "error": "Instala Ollama primero desde https://ollama.com/download",
                }
            return

        with httpx.Client(timeout=None) as client:
            with client.stream(
                "POST",
                f"{OLLAMA_BASE}/api/pull",
                json={"name": model_name, "stream": True},
            ) as resp:
                if resp.status_code != 200:
                    with _PULL_LOCK:
                        _PULL_JOBS[model_name] = {
                            "model": model_name,
                            "status": f"HTTP {resp.status_code}",
                            "percent": 0,
                            "completedMb": 0,
                            "totalMb": 0,
                            "done": True,
                            "error": f"Ollama devolvió HTTP {resp.status_code}",
                        }
                    return
                for line in resp.iter_lines():
                    if not line:
                        continue
                    try:
                        ev = json.loads(line)
                    except Exception:
                        continue
                    if ev.get("error"):
                        with _PULL_LOCK:
                            _PULL_JOBS[model_name] = {
                                "model": model_name,
                                "status": "Error",
                                "percent": 0,
                                "completedMb": 0,
                                "totalMb": 0,
                                "done": True,
                                "error": str(ev["error"]),
                            }
                        return
                    completed = float(ev.get("completed") or 0.0)
                    total = float(ev.get("total") or 0.0)
                    pct = (
                        round((completed / total) * 100.0, 1)
                        if total > 0
                        else (100.0 if ev.get("status") == "success" else 0.0)
                    )
                    with _PULL_LOCK:
                        _PULL_JOBS[model_name] = {
                            "model": model_name,
                            "status": str(ev.get("status") or "descargando..."),
                            "percent": pct,
                            "completedMb": round(completed / (1024 * 1024), 1),
                            "totalMb": round(total / (1024 * 1024), 1),
                            "done": ev.get("status") == "success",
                            "error": None,
                        }
        with _PULL_LOCK:
            job = _PULL_JOBS.get(model_name) or {}
            if not job.get("done"):
                job.update({"status": "success", "percent": 100.0, "done": True, "error": None})
                _PULL_JOBS[model_name] = job
    except Exception as exc:
        with _PULL_LOCK:
            _PULL_JOBS[model_name] = {
                "model": model_name,
                "status": "Error",
                "percent": 0,
                "completedMb": 0,
                "totalMb": 0,
                "done": True,
                "error": str(exc),
            }


def start_ollama_pull(model_name: str) -> dict[str, Any]:
    clean = _strip_ollama_prefix(model_name)
    if not clean or not SAFE_MODEL_RE.match(clean):
        return {"ok": False, "error": "Nombre de modelo inválido."}
    if not shutil.which("ollama"):
        return {
            "ok": False,
            "error": "Ollama no está instalado en este equipo. Pulsa 'Instalar Ollama' primero.",
            "ollamaMissing": True,
            "downloadUrl": "https://ollama.com/download",
        }
    with _PULL_LOCK:
        existing = _PULL_JOBS.get(clean)
        if existing and not existing.get("done"):
            return {"ok": True, "model": clean, "alreadyRunning": True, "job": existing}
        _PULL_JOBS[clean] = {
            "model": clean,
            "status": "Iniciando descarga...",
            "percent": 0,
            "completedMb": 0,
            "totalMb": 0,
            "done": False,
            "error": None,
        }
    t = threading.Thread(target=_pull_worker, args=(clean,), daemon=True)
    t.start()
    return {"ok": True, "model": clean, "started": True}


def delete_ollama_model(model_name: str) -> dict[str, Any]:
    clean = _strip_ollama_prefix(model_name)
    if not clean or not SAFE_MODEL_RE.match(clean):
        return {"ok": False, "error": "Nombre de modelo inválido."}
    try:
        with httpx.Client(timeout=20.0) as client:
            r = client.request("DELETE", f"{OLLAMA_BASE}/api/delete", json={"name": clean})
            if r.status_code in (200, 204):
                with _PULL_LOCK:
                    _PULL_JOBS.pop(clean, None)
                return {"ok": True, "model": clean, "deleted": True}
            return {"ok": False, "error": f"Ollama devolvió HTTP {r.status_code}: {r.text[:200]}"}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def test_openmodel(model_id: str) -> dict[str, Any]:
    mid = (model_id or "").strip() or "freellmapi/auto-free"
    t0 = time.monotonic()
    if mid.startswith(("codex/", "claude/", "opencode/", "antigravity/", "openai/", "anthropic/", "gemini/")):
        from freefall.model_router_catalog import call_llm_with_model

        used, reply = call_llm_with_model(
            "Responde de forma ultra breve.",
            "Responde exactamente OK",
            model_id=mid,
            temperature=0.0,
            timeout=65.0,
            use_cache=False,
        )
        latency_ms = int((time.monotonic() - t0) * 1000)
        if reply and used != "fallback":
            return {"ok": True, "model": mid, "providerUsed": used, "reply": reply, "latencyMs": latency_ms}
        return {"ok": False, "model": mid, "error": f"No se obtuvo respuesta de {mid}", "latencyMs": latency_ms}
    if mid.startswith("ollama/") or any(
        m.get("ollamaName") == mid for m in CURATED_OPEN_MODELS if m.get("ollamaName")
    ):
        oname = _strip_ollama_prefix(mid)
        try:
            with httpx.Client(timeout=65.0) as client:
                r = client.post(
                    f"{OLLAMA_BASE}/v1/chat/completions",
                    headers={"Authorization": "Bearer ollama", "Content-Type": "application/json"},
                    json={
                        "model": oname,
                        "messages": [
                            {"role": "system", "content": "Responde de forma ultra breve."},
                            {"role": "user", "content": "Responde exactamente OK"},
                        ],
                        "temperature": 0.0,
                        "max_tokens": 16,
                    },
                )
            latency_ms = int((time.monotonic() - t0) * 1000)
            if r.status_code == 200:
                reply = str(r.json()["choices"][0]["message"]["content"]).strip()
                return {
                    "ok": True,
                    "model": f"ollama/{oname}",
                    "providerUsed": f"ollama/{oname}",
                    "reply": reply,
                    "latencyMs": latency_ms,
                }
            return {
                "ok": False,
                "model": f"ollama/{oname}",
                "error": f"HTTP {r.status_code}: {r.text[:200]}",
                "latencyMs": latency_ms,
            }
        except Exception as exc:
            return {
                "ok": False,
                "model": f"ollama/{oname}",
                "error": str(exc),
                "latencyMs": int((time.monotonic() - t0) * 1000),
            }

    try:
        from freefall.model_router_catalog import call_llm_with_model

        provider_used, reply = call_llm_with_model(
            system_prompt="Responde de forma ultra breve.",
            user_prompt="Responde exactamente OK",
            model_id=mid,
            temperature=0.0,
            timeout=65.0,
            max_tokens=16,
        )
        latency_ms = int((time.monotonic() - t0) * 1000)
        if reply:
            return {
                "ok": True,
                "model": mid,
                "providerUsed": provider_used,
                "reply": reply,
                "latencyMs": latency_ms,
            }
        return {
            "ok": False,
            "model": mid,
            "providerUsed": provider_used,
            "error": "No se obtuvo respuesta de ningún proveedor (inicia FreeLLMAPI :3001, añade una API key gratuita o descarga un modelo Ollama).",
            "latencyMs": latency_ms,
        }
    except Exception as exc:
        return {"ok": False, "model": mid, "error": str(exc), "latencyMs": int((time.monotonic() - t0) * 1000)}




# ---------------------------------------------------------------------------
# Remote vLLM 0.36.0 Server Connector (OpenAI + Anthropic /v1/messages)
# ---------------------------------------------------------------------------

VLLM_CONFIG_FILE = ANDROMEDA_DIR / "vllm_config.json"


def validate_vllm_url(raw_url: str) -> str:
    """Validate remote vLLM base URL safely (blocks file://, javascript:, metadata IP)."""
    from urllib.parse import urlparse

    u = (raw_url or "").strip().rstrip("/")
    if not u:
        raise ValueError("baseUrl es obligatorio.")
    if any(ch in u for ch in (" ", "\n", "\r", "\t", ";", "|", "`", "$")):
        raise ValueError("baseUrl contiene caracteres no permitidos.")
    parsed = urlparse(u)
    if parsed.scheme not in ("http", "https"):
        raise ValueError("Solo se permiten esquemas http:// o https:// para vLLM.")
    host = (parsed.hostname or "").strip().lower()
    if not host:
        raise ValueError("baseUrl no tiene host válido.")
    if host in ("169.254.169.254", "metadata.google.internal", "metadata"):
        raise ValueError("Host bloqueado por seguridad (metadata endpoint).")
    return u


def _load_vllm_config() -> dict[str, Any]:
    if not VLLM_CONFIG_FILE.exists():
        return {}
    try:
        data = json.loads(VLLM_CONFIG_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _save_vllm_config(data: dict[str, Any]) -> None:
    VLLM_CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
    VLLM_CONFIG_FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    try:
        os.chmod(VLLM_CONFIG_FILE, 0o600)
    except Exception:
        pass


def get_vllm_status() -> dict[str, Any]:
    cfg = _load_vllm_config()
    if not cfg.get("baseUrl"):
        return {
            "ok": True,
            "connected": False,
            "baseUrl": "",
            "apiProtocol": "auto",
            "hasApiKey": False,
            "models": [],
        }
    return {
        "ok": True,
        "connected": True,
        "baseUrl": str(cfg.get("baseUrl") or ""),
        "apiProtocol": str(cfg.get("apiProtocol") or "auto"),
        "hasApiKey": bool(cfg.get("apiKey")),
        "models": list(cfg.get("models") or []),
        "connectedAt": str(cfg.get("connectedAt") or ""),
    }


def connect_vllm_server(base_url: str, api_key: str = "", api_protocol: str = "auto") -> dict[str, Any]:
    try:
        clean_url = validate_vllm_url(base_url)
    except ValueError as exc:
        return {"ok": False, "statusCode": 400, "error": str(exc)}

    proto = (api_protocol or "auto").strip().lower()
    if proto not in ("auto", "openai", "anthropic"):
        return {"ok": False, "statusCode": 400, "error": "apiProtocol inválido (auto, openai, anthropic)."}

    key = (api_key or "").strip() or "EMPTY"
    models_url = clean_url if clean_url.endswith("/v1") else f"{clean_url}/v1"
    hdrs = {"Authorization": f"Bearer {key}", "x-api-key": key}
    t0 = time.monotonic()
    try:
        with httpx.Client(timeout=15.0) as client:
            r = client.get(f"{models_url}/models", headers=hdrs)
            if r.status_code != 200:
                return {
                    "ok": False,
                    "statusCode": 502,
                    "error": f"vLLM /v1/models respondió HTTP {r.status_code}: {r.text[:240]}",
                }
            payload = r.json()
    except Exception as exc:
        return {"ok": False, "statusCode": 502, "error": f"No se pudo conectar a vLLM ({clean_url}): {exc}"}

    raw_list = payload.get("data") if isinstance(payload, dict) else []
    discovered = []
    for item in (raw_list or []):
        mid = str((item or {}).get("id") or "").strip()
        if mid:
            discovered.append(mid)
    latency_ms = int((time.monotonic() - t0) * 1000)
    cfg = {
        "baseUrl": clean_url,
        "apiKey": (api_key or "").strip(),
        "apiProtocol": proto,
        "models": discovered,
        "connectedAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    _save_vllm_config(cfg)
    return {
        "ok": True,
        "connected": True,
        "baseUrl": clean_url,
        "apiProtocol": proto,
        "hasApiKey": bool(cfg["apiKey"]),
        "models": discovered,
        "latencyMs": latency_ms,
    }


def disconnect_vllm_server() -> dict[str, Any]:
    if VLLM_CONFIG_FILE.exists():
        VLLM_CONFIG_FILE.unlink(missing_ok=True)
    return {"ok": True, "connected": False, "models": []}


def get_install_ollama_info() -> dict[str, Any]:
    return {
        "ok": True,
        "installed": bool(shutil.which("ollama")),
        "downloadUrl": "https://ollama.com/download",
        "commands": {
            "linux": "curl -fsSL https://ollama.com/install.sh | sh",
            "macos": "brew install ollama",
            "windows": "winget install Ollama.Ollama",
        },
    }

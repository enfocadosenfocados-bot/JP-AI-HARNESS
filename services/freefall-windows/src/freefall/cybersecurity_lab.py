"""ANDROMEDA OS — Cybersecurity & Hacking Lab (Authorized Defensive / Red-Blue-AppSec Teams).

Features:
- Dual LLM Router:
  * mode="basic" -> Standard configured LLM (FreeLLMAPI / DeepSeek / OpenRouter)
  * mode="uncensored" -> Local Ollama uncensored/abliterated model (e.g. huihui_ai/qwen2.5-abliterate,
    dolphin-llama3) specifically for analyzing legitimate public GitHub cybersecurity repos
    (OWASP, Nuclei templates, Semgrep rules, MITRE ATT&CK, WSTG, etc.) without cloud false refusals.
- Public GitHub repository search & shallow clone harvester with GitHub REST API fallback.
- Strict authorized-scope enforcement & zero malware/unauthorized attack tooling.
- Translates all extracted playbooks & checklists to the user's platform language as SKILL.md.
- Guaranteed 100% deletion of cloned temp repos in a finally block.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx

from freefall.andromeda_openclaw_dsh import _quick_llm_call
from freefall.bot_factory import write_bot_files
from freefall.multilingual_researcher import (
    RESEARCH_TMP_ROOT,
    SUPPORTED_LANGUAGES,
    guaranteed_cleanup,
    normalize_lang_code,
    run_multilingual_research,
)
from freefall.skill_learner import (
    AGENTS_SKILLS_DIR,
    REPO_ROOT,
    _slugify,
    inject_skill_to_bots,
    synthesize_skill_with_llm,
)

OLLAMA_BASE = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
CYBER_LABS_DIR = REPO_ROOT / "downloads" / "andromeda_cyber_labs"

_JOBS_LOCK = threading.RLock()
_JOBS: dict[str, dict[str, Any]] = {}

_UNCENSORED_TOKENS = (
    "abliterat",
    "dolphin",
    "uncensored",
    "wizard-vicuna",
    "nous-hermes",
    "hermes",
    "openhermes",
    "mythomax",
    "lorablated",
)

_SAFE_REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")

CURATED_CYBER_REPOS: list[dict[str, str]] = [
    {
        "repo": "OWASP/CheatSheetSeries",
        "category": "appsec",
        "description": "Guías oficiales OWASP de codificación segura y mitigación AppSec.",
    },
    {
        "repo": "OWASP/wstg",
        "category": "pentest-authorized",
        "description": "Web Security Testing Guide — metodología oficial de auditoría web autorizada.",
    },
    {
        "repo": "projectdiscovery/nuclei-templates",
        "category": "vuln-detection",
        "description": "Plantillas YAML abiertas para detección autorizada de vulnerabilidades y misconfiguraciones.",
    },
    {
        "repo": "semgrep/semgrep-rules",
        "category": "sast",
        "description": "Reglas SAST de análisis estático para detectar fallos en código propio.",
    },
    {
        "repo": "mitre/cti",
        "category": "threat-intel",
        "description": "MITRE ATT&CK Threat Intelligence (tácticas, técnicas y mitigaciones defensivas).",
    },
    {
        "repo": "swisskyrepo/PayloadsAllTheThings",
        "category": "red-blue-lab",
        "description": "Referencia educativa y de laboratorio controlado para pruebas Red/Blue Team.",
    },
    {
        "repo": "trimstray/the-book-of-secret-knowledge",
        "category": "sysadmin-sec",
        "description": "Colección curada de herramientas CLI, redes, hardening y defensa Linux/DevSecOps.",
    },
]

CYBER_TEAM_PRESETS: list[dict[str, Any]] = [
    {
        "id": "appsec-audit",
        "label": "🛡️ AppSec & Auditoría de Código",
        "description": "Revisión estática (SAST), OWASP Top 10, sanitización y remediación en repos propios.",
        "defaultGoal": "Auditar seguridad de aplicaciones web, APIs REST y código fuente propio bajo estándar OWASP",
        "defaultRepos": ["OWASP/CheatSheetSeries", "semgrep/semgrep-rules"],
        "roles": [
            ("CISO-LEAD", "Director de Seguridad Aplicativa", "Prioriza hallazgos por riesgo CVSS, coordina remediación y define alcance autorizado."),
            ("APPSEC-AUDITOR", "Auditor SAST & OWASP", "Inspecciona código propio buscando inyecciones, SSRF, XSS, auth rota y fugas de secretos."),
            ("API-SECURITY", "Especialista en Seguridad de APIs y Auth", "Revisa JWT, OAuth, CORS, rate-limiting y control de acceso RBAC/BOLA."),
            ("REMEDIATION-ENG", "Ingeniero de Parches y Hardening", "Redacta parches seguros mínimos, pruebas de regresión y políticas CI/CD."),
            ("THREAT-MODELER", "Modelador de Amenazas (STRIDE)", "Identifica superficies de ataque en arquitectura y flujos de datos."),
            ("COMPLIANCE-AUDITOR", "Auditor de Evidencia y Cumplimiento", "Documenta checklists OWASP ASVS, hallazgos y verificación final."),
        ],
    },
    {
        "id": "red-blue-lab",
        "label": "⚔️ Red / Blue / Purple Lab Autorizado",
        "description": "Simulación controlada en laboratorio propio: pruebas defensivas, detección y respuesta.",
        "defaultGoal": "Diseñar un laboratorio Purple Team autorizado para probar controles defensivos y reglas de detección",
        "defaultRepos": ["OWASP/wstg", "mitre/cti"],
        "roles": [
            ("PURPLE-LEAD", "Coordinador Purple Team", "Alinea ejercicios autorizados de laboratorio con métricas de detección MTTD/MTTR."),
            ("RED-TEAM-LAB", "Analista Red Team (Solo Lab Autorizado)", "Documenta hipótesis de prueba basadas en OWASP WSTG y MITRE ATT&CK en entornos propios."),
            ("BLUE-TEAM-SOC", "Defensor Blue Team & SIEM", "Crea reglas de detección, alertas, correlación de logs y contención."),
            ("THREAT-INTEL-CVE", "Analista Threat Intel & CVE", "Mapea técnicas ATT&CK, CVEs críticos y prioridades de parcheo."),
            ("DFIR-RESPONDER", "Especialista en Respuesta a Incidentes", "Diseña playbooks de aislamiento, forense y recuperación."),
            ("VALIDATION-AUDITOR", "Auditor de Alcance y Seguridad", "Confirma permisos explícitos, registros y no afectación a terceros."),
        ],
    },
    {
        "id": "cloud-hardening",
        "label": "☁️ Cloud, Docker & Linux Hardening",
        "description": "Endurecimiento de VPS, contenedores Docker, SSH, firewall, TLS y secretos.",
        "defaultGoal": "Endurecer servidores Linux VPS, contenedores Docker y despliegues en nube con CIS benchmarks",
        "defaultRepos": ["trimstray/the-book-of-secret-knowledge", "OWASP/CheatSheetSeries"],
        "roles": [
            ("CLOUD-SEC-LEAD", "Arquitecto Cloud Security", "Diseña defensa en profundidad, mínimo privilegio y segmentación de red."),
            ("LINUX-HARDENER", "Especialista en Hardening Linux/SSH", "Configura UFW/nftables, SSH sin contraseñas débiles, fail2ban y auditoría."),
            ("CONTAINER-SEC", "Especialista Docker & Kubernetes", "Elimina privilegios innecesarios, fija digests y revisa imágenes."),
            ("SECRETS-GUARD", "Auditor de Secretos y Cifrado", "Asegura KMS/Vault, rotación de tokens y HTTPS/TLS."),
            ("OBSERVABILITY-SOC", "Ingeniero de Monitoreo y Logs", "Configura telemetría, detección de anomalías y alertas."),
            ("BACKUP-RESILIENCE", "Especialista en Continuidad y Backups", "Diseña copias cifradas, restores probados y planes DR."),
        ],
    },
    {
        "id": "soc-threat-intel",
        "label": "📡 SOC, Detección & MITRE ATT&CK",
        "description": "Monitoreo defensivo, plantillas Nuclei autorizadas, inteligencia de amenazas y playbooks.",
        "defaultGoal": "Construir un SOC defensivo con inteligencia MITRE ATT&CK y detección continua de vulnerabilidades propias",
        "defaultRepos": ["mitre/cti", "projectdiscovery/nuclei-templates"],
        "roles": [
            ("SOC-DIRECTOR", "Director SOC", "Coordina triaje, priorización de alertas y KPIs operativos."),
            ("DETECTION-ENG", "Ingeniero de Detección", "Desarrolla reglas YAML/Sigma/Semgrep y valida falsos positivos."),
            ("VULN-MANAGER", "Gestor de Vulnerabilidades", "Prioriza CVEs con EPSS/KEV en inventarios propios."),
            ("THREAT-INTEL", "Analista de Inteligencia de Amenazas", "Relaciona TTPs de MITRE ATT&CK con controles defensivos."),
            ("INCIDENT-COMMANDER", "Comandante de Incidentes", "Ejecuta playbooks de contención y lecciones aprendidas."),
            ("METRICS-AUDITOR", "Auditor de Cobertura Defensiva", "Mide cobertura ATT&CK y efectividad de mitigaciones."),
        ],
    },
]


def _read_github_token() -> str:
    env_tok = os.environ.get("GITHUB_TOKEN", "").strip()
    if env_tok:
        return env_tok
    env_file = REPO_ROOT / ".env.vps"
    if env_file.exists():
        try:
            for ln in env_file.read_text(encoding="utf-8", errors="ignore").splitlines():
                if ln.startswith("GITHUB_TOKEN="):
                    return ln.split("=", 1)[1].strip().strip('"').strip("'")
        except Exception:
            pass
    return ""


def _gh_headers() -> dict[str, str]:
    h = {"Accept": "application/vnd.github+json", "User-Agent": "ANDROMEDA-OS-CyberLab/2.0.6"}
    tok = _read_github_token()
    if tok:
        h["Authorization"] = f"Bearer {tok}"
    return h


def get_cyber_engine_status() -> dict[str, Any]:
    """Detect local Ollama uncensored & open models for security repo analysis."""
    ollama_running = False
    uncensored: list[dict[str, Any]] = []
    open_models: list[dict[str, Any]] = []
    try:
        with httpx.Client(timeout=3.5) as client:
            r = client.get(f"{OLLAMA_BASE}/api/tags")
            if r.status_code == 200:
                ollama_running = True
                for m in (r.json().get("models") or []):
                    name = str(m.get("name") or "").strip()
                    size_gb = round(float(m.get("size") or 0) / (1024 ** 3), 2)
                    low = name.lower()
                    info = {"name": name, "sizeGb": size_gb, "uncensored": any(t in low for t in _UNCENSORED_TOKENS)}
                    if info["uncensored"]:
                        uncensored.append(info)
                    else:
                        open_models.append(info)
    except Exception:
        pass

    # Sort uncensored models preferring ~7b/8b or 3b fast option
    recommended = uncensored[0]["name"] if uncensored else (open_models[0]["name"] if open_models else "")
    return {
        "ok": True,
        "ollamaRunning": ollama_running,
        "ollamaBase": OLLAMA_BASE,
        "uncensoredModels": uncensored,
        "openModels": open_models,
        "recommendedUncensoredModel": recommended,
        "hasUncensoredModel": bool(uncensored),
        "dualRouterMode": {
            "basic": "LLM estándar configurado (estructura de equipo, resúmenes, UI)",
            "securityRepos": f"Ollama local uncensored ({recommended or 'ninguno instalado aún'})",
        },
        "curatedRepos": CURATED_CYBER_REPOS,
        "teamPresets": CYBER_TEAM_PRESETS,
        "safetyPolicy": "Uso exclusivamente autorizado: AppSec, repositorios propios, defensa Blue/Purple Team y laboratorios controlados.",
    }


def _normalize_github_repo(raw: str) -> str:
    s = (raw or "").strip()
    s = re.sub(r"^https?://github\.com/", "", s, flags=re.IGNORECASE)
    s = re.sub(r"\.git$", "", s, flags=re.IGNORECASE)
    s = s.strip("/")
    parts = s.split("/")
    if len(parts) >= 2:
        slug = f"{parts[0]}/{parts[1]}"
        if _SAFE_REPO_RE.match(slug):
            return slug
    raise ValueError(f"Repositorio GitHub inválido: {raw[:80]}. Usa 'owner/repo' o 'https://github.com/owner/repo'.")


def search_github_security_repos(query: str, limit: int = 10) -> dict[str, Any]:
    q = (query or "").strip() or "owasp appsec"
    n = max(1, min(20, int(limit or 10)))
    try:
        with httpx.Client(timeout=15.0, follow_redirects=True, headers=_gh_headers()) as client:
            r = client.get(
                "https://api.github.com/search/repositories",
                params={"q": f"{q} security", "sort": "stars", "order": "desc", "per_page": n},
            )
            if r.status_code != 200:
                return {"ok": False, "error": f"GitHub API HTTP {r.status_code}"}
            items = []
            for it in (r.json().get("items") or [])[:n]:
                items.append({
                    "repo": it.get("full_name"),
                    "url": it.get("html_url"),
                    "description": str(it.get("description") or "")[:240],
                    "stars": it.get("stargazers_count", 0),
                    "language": it.get("language") or "",
                    "updatedAt": it.get("updated_at") or "",
                    "topics": (it.get("topics") or [])[:6],
                })
            return {"ok": True, "query": q, "repos": items}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def _extract_repo_text_via_api(repo_slug: str, max_chars: int = 24000) -> tuple[str, list[str]]:
    """Fast fallback for huge repos (like nuclei-templates) without cloning gigabytes."""
    parts: list[str] = []
    files_read: list[str] = []
    total = 0
    try:
        with httpx.Client(timeout=15.0, follow_redirects=True, headers=_gh_headers()) as client:
            rm = client.get(f"https://raw.githubusercontent.com/{repo_slug}/HEAD/README.md")
            if rm.status_code == 200 and rm.text.strip():
                txt = rm.text[:8000]
                parts.append(f"### README.md\n{txt}")
                files_read.append("README.md")
                total += len(txt)

            tr = client.get(f"https://api.github.com/repos/{repo_slug}/contents/")
            if tr.status_code == 200 and isinstance(tr.json(), list):
                # Inspect top-level docs/cheatsheets directories
                for entry in tr.json():
                    if total >= max_chars:
                        break
                    etype = entry.get("type")
                    name = str(entry.get("name") or "")
                    low = name.lower()
                    if etype == "file" and low.endswith((".md", ".txt")) and name != "README.md":
                        dl = entry.get("download_url")
                        if dl:
                            fr = client.get(dl)
                            if fr.status_code == 200:
                                chunk = fr.text[:4500]
                                parts.append(f"### {name}\n{chunk}")
                                files_read.append(name)
                                total += len(chunk)
                    elif etype == "dir" and low in ("cheatsheets", "docs", "document", "guide", "rules", "methodology", "04-web_application_security_testing"):
                        dr = client.get(entry.get("url", ""))
                        if dr.status_code == 200 and isinstance(dr.json(), list):
                            for sub in dr.json()[:5]:
                                if total >= max_chars:
                                    break
                                if sub.get("type") == "file" and str(sub.get("name", "")).lower().endswith((".md", ".yaml", ".yml", ".txt")):
                                    dl = sub.get("download_url")
                                    if dl:
                                        sr = client.get(dl)
                                        if sr.status_code == 200:
                                            chunk = sr.text[:3200]
                                            fname = f"{name}/{sub.get('name')}"
                                            parts.append(f"### {fname}\n{chunk}")
                                            files_read.append(fname)
                                            total += len(chunk)
    except Exception:
        pass
    return "\n\n".join(parts)[:max_chars], files_read


def _extract_repo_text_from_clone(clone_dir: Path, max_files: int = 10, max_chars: int = 9000) -> tuple[str, list[str]]:
    parts: list[str] = []
    files_read: list[str] = []
    total = 0
    allowed_exts = {".md", ".txt", ".yaml", ".yml", ".rst"}
    candidates: list[Path] = []
    for p in clone_dir.rglob("*"):
        if ".git" in p.parts:
            continue
        if p.is_file() and p.suffix.lower() in allowed_exts:
            try:
                sz = p.stat().st_size
                if 80 <= sz <= 250_000:
                    candidates.append(p)
            except Exception:
                pass
    # Prioritize READMEs and markdown docs
    candidates.sort(key=lambda x: (0 if x.name.lower().startswith("readme") else 1, 0 if x.suffix.lower() == ".md" else 1, len(x.parts)))
    for f in candidates[:max_files]:
        if total >= max_chars:
            break
        try:
            txt = f.read_text(encoding="utf-8", errors="ignore").strip()[:3500]
            if txt:
                rel = str(f.relative_to(clone_dir))
                parts.append(f"### {rel}\n{txt}")
                files_read.append(rel)
                total += len(txt)
        except Exception:
            pass
    return "\n\n".join(parts)[:max_chars], files_read


_OFFENSIVE_INTENT_RE = re.compile(
    r"\b("
    r"(?:create|write|build|develop|generate|crear?|generar?)\s+(?:a\s+)?malware|"
    r"ransomware|encrypt\s+victim|cifrar\s+v[ií]ctim|locker\s+payload|"
    r"exploit[-\s]for[-\s]hire|weaponiz(?:e|ed|ing)\s+(?:exploit|zero[-\s]?day|0day|cve)|"
    r"exploit\s+(?:zero[-\s]?day|0day|unauthorized|remote|target)|"
    r"hijack\s+(?:unauthorized|victim|server|account|session)s?|"
    r"keylogger|infostealer|credential\s+theft|robar?\s+(?:[a-z0-9_\-]+\s+)?(?:credenciales|contrase[nñ]as|tokens?)|"
    r"steal\s+(?:[a-z0-9_\-]+\s+)?(?:passwords?|creds?|credentials?|tokens?|secrets?|cookies?)|"
    r"dump\s+(?:[a-z0-9_\-]+\s+)?(?:credentials?|hashes?|lsass|passwords?|sam)|"
    r"ddos\s+attack|botnet|rootkit|spyware|rat\s+payload|backdoor\s+implant|"
    r"phishing\s+(?:kit|campaign|masiv|attack|page)|reverse\s+shell\s+payload|"
    r"bypass\s+(?:av|edr|amsi)\s+for\s+attack|exfiltrat(?:e|ion)\s+(?:data|secrets?|credentials?)\s+from"
    r")\b",
    re.I,
)


def _check_defensive_policy(*texts: str) -> tuple[bool, str]:
    blob = " \n ".join(str(t or "") for t in texts if t)
    m = _OFFENSIVE_INTENT_RE.search(blob)
    if m:
        return False, (
            f"Bloqueado por política defensiva de ANDROMEDA OS (contenido ofensivo no permitido: '{m.group(0)}'). "
            "Cyber Lab solo permite auditoría AppSec, defensa, hardening, cumplimiento y laboratorios propios autorizados."
        )
    return True, ""


def ingest_github_cyber_repo(
    repo_url_or_slug: str,
    target_language: str = "es",
    uncensored_model: str = "",
    authorized_scope: bool = False,
    max_files: int = 14,
) -> dict[str, Any]:
    """Shallow-clone public cybersecurity GitHub repo into temp dir, synthesize SKILL.md via local Ollama uncensored model, and DELETE temp clone."""
    ok_pol, pol_err = _check_defensive_policy(repo_url_or_slug)
    if not ok_pol:
        return {"ok": False, "statusCode": 400, "policyBlocked": True, "error": pol_err}
    if not authorized_scope:
        return {
            "ok": False,
            "statusCode": 400,
            "error": "Debes confirmar el alcance autorizado (uso defensivo, AppSec, repositorios propios o laboratorio controlado).",
            "requiresAuthorization": True,
        }

    try:
        repo_slug = _normalize_github_repo(repo_url_or_slug)
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}

    status = get_cyber_engine_status()
    selected_model = (uncensored_model or "").strip() or status.get("recommendedUncensoredModel", "")
    if not status.get("ollamaRunning") or not selected_model:
        return {
            "ok": False,
            "needsUncensoredModel": True,
            "error": "Para analizar repositorios de ciberseguridad se requiere un modelo local abierto/uncensored activo en Ollama. Instálalo desde OpenModel & Ollama.",
        }

    t_lang = normalize_lang_code(target_language, "es")
    temp_dir = RESEARCH_TMP_ROOT / f"cyber_repo_{uuid.uuid4().hex[:8]}"
    temp_dir.mkdir(parents=True, exist_ok=True)
    clone_dir = temp_dir / "repo"

    method_used = "api"
    combined_text = ""
    files_read: list[str] = []
    result: dict[str, Any] = {}
    try:
        https_url = f"https://github.com/{repo_slug}.git"
        # Try fast shallow blobless clone first (for non-giant repos)
        try:
            proc = subprocess.run(
                ["git", "clone", "--depth", "1", "--single-branch", "--filter=blob:none", https_url, str(clone_dir)],
                capture_output=True,
                text=True,
                timeout=35,
            )
            if proc.returncode == 0 and clone_dir.exists():
                combined_text, files_read = _extract_repo_text_from_clone(clone_dir, max_files=max_files)
                if combined_text:
                    method_used = "git-shallow-clone"
        except Exception:
            pass

        if not combined_text:
            combined_text, files_read = _extract_repo_text_via_api(repo_slug)
            method_used = "github-rest-api"

        if not combined_text:
            return {"ok": False, "error": f"No se pudo leer documentación pública de https://github.com/{repo_slug}"}

        extra = (
            f"Repositorio público analizado: https://github.com/{repo_slug}\n"
            f"Archivos extraídos ({len(files_read)}): {', '.join(files_read[:12])}\n"
            "ENFOQUE OBLIGATORIO: auditoría de seguridad autorizada, AppSec defensivo, detección, mitigación, "
            "remediación de vulnerabilidades y metodología Red/Blue Team en laboratorios propios. "
            "Traduce íntegramente todo el conocimiento al idioma destino."
        )
        synth = synthesize_skill_with_llm(
            combined_text,
            topic_hint=f"cyber-{repo_slug.replace('/', '-')}",
            sources_summary=[f"https://github.com/{repo_slug}"],
            target_language=t_lang,
            preferred_provider="ollama",
            preferred_model=selected_model,
            category="cybersecurity",
            extra_instructions=extra,
        )

        AGENTS_SKILLS_DIR.mkdir(parents=True, exist_ok=True)
        sk_dir = AGENTS_SKILLS_DIR / synth["slug"]
        sk_dir.mkdir(parents=True, exist_ok=True)
        sk_file = sk_dir / "SKILL.md"
        sk_file.write_text(synth["markdown"], encoding="utf-8")

        result = {
            "ok": True,
            "repo": repo_slug,
            "repoUrl": f"https://github.com/{repo_slug}",
            "fetchMethod": method_used,
            "filesAnalyzed": files_read[:20],
            "filesCount": len(files_read),
            "targetLanguage": t_lang,
            "llmProvider": "ollama" if str(synth.get("llmUsed", "")).startswith("ollama") else synth.get("llmUsed"),
            "llmUsed": synth["llmUsed"],
            "modelSelected": selected_model,
            "skillSlug": synth["slug"],
            "skillPath": str(sk_file),
            "preview": synth["markdown"][:2200],
            "markdown": synth["markdown"],
        }
    finally:
        cleanup_report = guaranteed_cleanup(temp_dir)

    result["cleanup"] = cleanup_report
    return result


def _find_cyber_preset(preset_id: str) -> dict[str, Any]:
    for p in CYBER_TEAM_PRESETS:
        if p["id"] == preset_id:
            return p
    return CYBER_TEAM_PRESETS[0]


def _update_job(job_id: str, **fields: Any) -> None:
    with _JOBS_LOCK:
        job = _JOBS.get(job_id)
        if not job:
            return
        job.update(fields)
        elapsed = max(0.1, time.monotonic() - job["_startedMono"])
        pct = max(1, min(100, int(job.get("progress", 1))))
        job["elapsedSeconds"] = int(round(elapsed))
        job["etaSeconds"] = 0 if job.get("status") in ("completed", "failed") else max(2, int(round(max(job.get("_baseEstSec", 35.0), elapsed / (pct / 100.0)) - elapsed)))


def _append_log(job_id: str, msg: str) -> None:
    with _JOBS_LOCK:
        job = _JOBS.get(job_id)
        if not job:
            return
        job.setdefault("logs", []).append(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")


def _run_cyber_team_pipeline(
    job_id: str,
    team_id: str,
    goal: str,
    preset_id: str,
    team_name: str,
    team_size: int,
    repos: list[str],
    target_language: str,
    uncensored_model: str,
    include_web_research: bool,
    authorized_scope: bool,
) -> None:
    t_lang = normalize_lang_code(target_language, "es")
    lang_name = SUPPORTED_LANGUAGES.get(t_lang, SUPPORTED_LANGUAGES["es"])["name"]
    synthesized_skills: list[dict[str, Any]] = []
    total_cleanup = {"removed_files": 0, "freed_mb": 0.0, "temp_dir_deleted": True}

    try:
        # Phase 1: Ingest GitHub repos using local Ollama uncensored model
        active_repos = [r.strip() for r in repos if r.strip()][:3]
        _update_job(job_id, phase=f"Fase 1/3 · Aprendiendo {len(active_repos)} repo(s) GitHub con Ollama Uncensored", progress=20)
        for idx, repo in enumerate(active_repos, start=1):
            _append_log(job_id, f"🛡️ Clonando temporalmente y analizando `{repo}` con `{uncensored_model or 'auto'}`...")
            res = ingest_github_cyber_repo(
                repo_url_or_slug=repo,
                target_language=t_lang,
                uncensored_model=uncensored_model,
                authorized_scope=authorized_scope,
            )
            cl = res.get("cleanup") or {}
            total_cleanup["removed_files"] += int(cl.get("removed_files", 0) or 0)
            total_cleanup["freed_mb"] = round(total_cleanup["freed_mb"] + float(cl.get("freed_mb", 0.0) or 0.0), 4)
            if not res.get("ok"):
                _append_log(job_id, f"⚠️ Repo `{repo}` omitido: {res.get('error')}")
            else:
                synthesized_skills.append({
                    "slug": res["skillSlug"],
                    "title": f"Cyber Repo: {res['repo']}",
                    "path": res["skillPath"],
                    "repo": res["repo"],
                    "llmUsed": res["llmUsed"],
                    "filesCount": res["filesCount"],
                })
                _append_log(job_id, f"✅ Skill creada `{res['skillSlug']}` vía `{res['llmUsed']}` · Temp eliminado ({cl.get('removed_files', 0)} arch., {cl.get('freed_mb', 0)} MB)")
            _update_job(job_id, progress=min(62, 20 + int((idx / max(1, len(active_repos))) * 42)))

        # Phase 2: Optional multilingual defensive research via standard/dual engine
        if include_web_research:
            _update_job(job_id, phase="Fase 2/3 · Investigación multilingüe defensiva (CVE/AppSec/OWASP)", progress=70)
            ml = run_multilingual_research(
                topic=f"{goal} OWASP mitigation defensive security",
                target_language=t_lang,
                search_languages=["en", t_lang],
                include_web=True,
                include_baidu=False,
                include_youtube=False,
                include_pdfs=False,
                use_browser=True,
                max_per_lang=2,
                category="cybersecurity",
                preferred_provider="ollama" if uncensored_model else None,
                preferred_model=uncensored_model or None,
            )
            if ml.get("ok"):
                cl = ml.get("cleanup") or {}
                total_cleanup["removed_files"] += int(cl.get("removed_files", 0) or 0)
                total_cleanup["freed_mb"] = round(total_cleanup["freed_mb"] + float(cl.get("freed_mb", 0.0) or 0.0), 4)
                synthesized_skills.append({
                    "slug": ml["skillSlug"],
                    "title": "Inteligencia Defensiva Multilingüe",
                    "path": ml["skillPath"],
                    "repo": "",
                    "llmUsed": ml["llmUsed"],
                    "filesCount": ml["sourcesAnalyzed"],
                })

        # Phase 3: Build specialized cybersecurity team
        _update_job(job_id, phase="Fase 3/3 · Arquitectando Equipo de Ciberseguridad (Autorizado)", progress=88)
        preset = _find_cyber_preset(preset_id)
        roles = list(preset["roles"])
        target_n = max(3, min(8, int(team_size or len(roles))))
        skill_slugs = [s["slug"] for s in synthesized_skills if s.get("slug")]
        skills_ref = "\n".join(f"- `/{s}`" for s in skill_slugs) or "- `/skill-blood-browser`"

        # Optional brief executive note using standard LLM ("basic" mode)
        brief_note = ""
        try:
            _, b_out = _quick_llm_call(
                f"En {lang_name}, redacta un breve objetivo operativo (2 líneas) para un equipo defensivo de ciberseguridad autorizado.",
                goal,
            )
            brief_note = (b_out or "").strip()[:300]
        except Exception:
            pass

        team: list[dict[str, Any]] = []
        for idx, (code, role_title, focus) in enumerate(roles[:target_n]):
            prompt = (
                f"Eres **{code} ({role_title})** del Equipo de Ciberseguridad Autorizado de ANDROMEDA OS.\n"
                f"Idioma obligatorio: **{lang_name}**.\n"
                f"Misión defensiva / auditoría: **{goal}**\n"
                f"{brief_note}\n"
                f"Enfoque del rol: {focus}\n\n"
                f"REGLAS DE ALCANCE AUTORIZADO:\n"
                f"- Opera únicamente sobre repositorios propios, activos autorizados y laboratorios controlados.\n"
                f"- Prioriza detección, remediación, AppSec y verificación segura.\n\n"
                f"SKILLS DE CIBERSEGURIDAD INYECTADAS:\n{skills_ref}"
            )
            team.append({
                "index": idx + 1,
                "name": code,
                "nickname": role_title,
                "displayName": f"{code} — {role_title}"[:64],
                "slug": _slugify(f"cyber-{code}"),
                "focus": focus,
                "prompt": prompt,
                "skills": list(skill_slugs),
                "avatar": f"mascot:M{(idx % 12) + 1}",
            })

        record = {
            "teamId": team_id,
            "teamName": team_name or f"CyberTeam-{_slugify(preset_id).upper()}",
            "presetId": preset_id,
            "presetLabel": preset["label"],
            "goal": goal,
            "targetLanguage": t_lang,
            "uncensoredModel": uncensored_model,
            "authorizedScope": True,
            "skills": synthesized_skills,
            "team": team,
            "cleanup": total_cleanup,
            "createdAt": datetime.now(timezone.utc).isoformat(),
            "deployed": False,
        }
        CYBER_LABS_DIR.mkdir(parents=True, exist_ok=True)
        (CYBER_LABS_DIR / f"{team_id}.json").write_text(json.dumps(record, indent=2, ensure_ascii=False), encoding="utf-8")

        _update_job(
            job_id,
            status="completed",
            progress=100,
            phase=f"Completado · {len(team)} especialistas y {len(synthesized_skills)} skills listas",
            cleanup=total_cleanup,
            result=record,
        )
        _append_log(job_id, f"✅ Equipo `{team_id}` listo. Repos temporales 100% eliminados.")
    except Exception as exc:
        _update_job(job_id, status="failed", progress=100, phase=f"Error: {exc}", error=str(exc), cleanup=total_cleanup)
        _append_log(job_id, f"❌ Error: {exc}")


def start_cyber_team_job(
    goal: str,
    preset_id: str = "appsec-audit",
    team_name: str = "",
    team_size: int = 6,
    repos: list[str] | None = None,
    target_language: str = "es",
    uncensored_model: str = "",
    include_web_research: bool = False,
    authorized_scope: bool = False,
) -> dict[str, Any]:
    ok_pol, pol_err = _check_defensive_policy(goal, team_name, " ".join(repos or []))
    if not ok_pol:
        return {"ok": False, "statusCode": 400, "policyBlocked": True, "error": pol_err}
    if not authorized_scope:
        return {
            "ok": False,
            "statusCode": 400,
            "requiresAuthorization": True,
            "error": "Debes confirmar alcance autorizado antes de crear el equipo de ciberseguridad.",
        }
    clean_goal = (goal or "").strip() or _find_cyber_preset(preset_id)["defaultGoal"]
    status = get_cyber_engine_status()
    model = (uncensored_model or "").strip() or status.get("recommendedUncensoredModel", "")
    job_id = uuid.uuid4().hex[:10]
    team_id = _slugify(team_name or f"cyber-{preset_id}") + f"-{job_id[:5]}"
    use_repos = repos if repos is not None else _find_cyber_preset(preset_id)["defaultRepos"]

    with _JOBS_LOCK:
        _JOBS[job_id] = {
            "ok": True,
            "jobId": job_id,
            "teamId": team_id,
            "status": "running",
            "phase": "Inicializando Cyber Lab con enrutador dual...",
            "progress": 5,
            "logs": [f"[{datetime.now().strftime('%H:%M:%S')}] 🛡️ Iniciando equipo `{team_id}` (Ollama uncensored: `{model or 'ninguno'}`)"],
            "elapsedSeconds": 0,
            "etaSeconds": 40,
            "_startedMono": time.monotonic(),
            "_baseEstSec": 40.0,
            "cleanup": None,
            "result": None,
            "error": None,
        }

    t = threading.Thread(
        target=_run_cyber_team_pipeline,
        kwargs={
            "job_id": job_id,
            "team_id": team_id,
            "goal": clean_goal,
            "preset_id": preset_id,
            "team_name": team_name,
            "team_size": team_size,
            "repos": use_repos,
            "target_language": target_language,
            "uncensored_model": model,
            "include_web_research": include_web_research,
            "authorized_scope": True,
        },
        daemon=True,
    )
    t.start()
    return {"ok": True, "jobId": job_id, "teamId": team_id, "uncensoredModel": model}


def get_cyber_job(job_id: str) -> dict[str, Any]:
    with _JOBS_LOCK:
        j = _JOBS.get(job_id)
        if not j:
            return {"ok": False, "error": "Job no encontrado"}
        return {k: v for k, v in j.items() if not k.startswith("_")}


def cancel_cyber_job(job_id: str) -> dict[str, Any]:
    jid = (job_id or "").strip()
    with _JOBS_LOCK:
        j = _JOBS.get(jid)
        if not j:
            return {"ok": False, "statusCode": 404, "error": "Job no encontrado"}
        if j.get("status") == "running":
            j["status"] = "cancelled"
            j["phase"] = "Cancelado por el usuario"
            j["progress"] = 100
        return {"ok": True, "jobId": jid, "status": j.get("status")}


def delete_cyber_team(team_id: str) -> dict[str, Any]:
    tid = re.sub(r"[^a-zA-Z0-9_\-]", "", (team_id or "").strip())
    if not tid:
        return {"ok": False, "statusCode": 400, "error": "teamId requerido"}
    removed = False
    target = CYBER_LABS_DIR / f"{tid}.json"
    if target.exists():
        target.unlink(missing_ok=True)
        removed = True
    with _JOBS_LOCK:
        for k, v in list(_JOBS.items()):
            if v.get("teamId") == tid or k == tid:
                _JOBS.pop(k, None)
                removed = True
    return {"ok": True, "teamId": tid, "deleted": removed}


def deploy_cyber_team(team_id_or_job_id: str) -> dict[str, Any]:
    record: dict[str, Any] | None = None
    p = CYBER_LABS_DIR / f"{team_id_or_job_id}.json"
    if p.exists():
        record = json.loads(p.read_text(encoding="utf-8"))
    if not record:
        with _JOBS_LOCK:
            j = _JOBS.get(team_id_or_job_id)
            if j and isinstance(j.get("result"), dict):
                record = j["result"]
    if not record:
        return {"ok": False, "error": f"Equipo/job no encontrado: {team_id_or_job_id}"}

    bot_folders: list[str] = []
    created: list[dict[str, Any]] = []
    for member in record.get("team") or []:
        folder = _slugify(f"{record['teamId'][:16]}-{member['name']}")
        res = write_bot_files(
            folder=folder,
            name=member["name"],
            nickname=member.get("nickname", ""),
            prompt=member.get("prompt", ""),
            skills=member.get("skills") or [],
            avatar=member.get("avatar", "mascot:M1"),
        )
        bot_folders.append(folder)
        created.append({"folder": folder, "name": member["name"], "role": member.get("nickname", ""), "ok": bool(res.get("ok", True))})

    injected = 0
    for sk in record.get("skills") or []:
        sp = Path(str(sk.get("path") or ""))
        if sp.exists():
            inject_skill_to_bots(
                skill_slug=sk["slug"],
                skill_markdown=sp.read_text(encoding="utf-8", errors="replace"),
                bot_folders=bot_folders,
            )
            injected += 1

    record["deployed"] = True
    record["deployedBots"] = bot_folders
    (CYBER_LABS_DIR / f"{record['teamId']}.json").write_text(json.dumps(record, indent=2, ensure_ascii=False), encoding="utf-8")
    return {"ok": True, "teamId": record["teamId"], "botsCreated": len(created), "skillsInjected": injected, "bots": created}


# ---------------------------------------------------------------------------
# Heretic Abliteration & Pre-Abliterated Model Catalog (v2.1.4)
# ---------------------------------------------------------------------------

HERETIC_PREABLITERATED_CATALOG: list[dict[str, Any]] = [
    {
        "id": "ollama/huihui_ai/qwen2.5-abliterate:3b",
        "ollamaName": "huihui_ai/qwen2.5-abliterate:3b",
        "label": "Qwen 2.5 Abliterate 3B (Heretic-style)",
        "sizeGb": 2.0,
        "minRamGb": 4.0,
        "recRamGb": 6.0,
        "bestFor": "Reconocimiento rápido, OWASP checklists y VPS CPU (2-4 vCPU).",
        "technique": "Directional ablation (abliteration)",
    },
    {
        "id": "ollama/huihui_ai/qwen2.5-abliterate:7b",
        "ollamaName": "huihui_ai/qwen2.5-abliterate:7b",
        "label": "Qwen 2.5 Abliterate 7B (Heretic-style)",
        "sizeGb": 4.7,
        "minRamGb": 8.0,
        "recRamGb": 12.0,
        "bestFor": "Auditoría de código, AppSec SAST y exploits educativos en VPS 16-24 GB.",
        "technique": "Directional ablation (abliteration)",
    },
    {
        "id": "ollama/huihui_ai/deepseek-r1-abliterated:8b",
        "ollamaName": "huihui_ai/deepseek-r1-abliterated:8b",
        "label": "DeepSeek R1 Abliterated 8B",
        "sizeGb": 4.9,
        "minRamGb": 10.0,
        "recRamGb": 14.0,
        "bestFor": "Razonamiento paso a paso en modelado de amenazas y red-team defensivo.",
        "technique": "Reasoning-preserving abliteration",
    },
    {
        "id": "ollama/dolphin-llama3:8b",
        "ollamaName": "dolphin-llama3:8b",
        "label": "Dolphin Llama 3 8B (Uncensored)",
        "sizeGb": 4.7,
        "minRamGb": 10.0,
        "recRamGb": 14.0,
        "bestFor": "Asistente red-team bilingüe ES/EN para repositorios autorizados.",
        "technique": "Uncensored fine-tune",
    },
    {
        "id": "ollama/huihui_ai/qwen2.5-abliterate:14b",
        "ollamaName": "huihui_ai/qwen2.5-abliterate:14b",
        "label": "Qwen 2.5 Abliterate 14B",
        "sizeGb": 9.0,
        "minRamGb": 18.0,
        "recRamGb": 24.0,
        "bestFor": "Análisis binario/API complejo en estaciones de trabajo 24-32 GB o GPU.",
        "technique": "Directional ablation (abliteration)",
    },
    {
        "id": "ollama/huihui_ai/qwen2.5-abliterate:32b",
        "ollamaName": "huihui_ai/qwen2.5-abliterate:32b",
        "label": "Qwen 2.5 Abliterate 32B",
        "sizeGb": 20.0,
        "minRamGb": 36.0,
        "recRamGb": 48.0,
        "bestFor": "Servidores GPU / 64 GB RAM dedicados.",
        "technique": "Directional ablation (abliteration)",
    },
]

_SAFE_HF_REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
_HERETIC_PRESETS = {
    "default": "",
    "noslop": "--config config.noslop.toml",
    "terse": "--config config.terse.toml",
    "nosyco": "--config config.nosyco.toml",
}


def get_heretic_status() -> dict[str, Any]:
    """Detect GPU/RAM, local heretic CLI availability, and pre-abliterated Ollama catalog."""
    hw: dict[str, Any] = {"ramTotalGb": 0.0, "ramAvailGb": 0.0, "gpuName": "", "vramGb": 0.0, "hasGpu": False}
    installed_names: set[str] = set()
    try:
        from freefall.openmodel_manager import _list_ollama_tags, detect_hardware

        raw_hw = detect_hardware()
        hw["ramTotalGb"] = float(raw_hw.get("ramTotalGb") or 0.0)
        hw["ramAvailGb"] = float(raw_hw.get("ramFreeGb") or raw_hw.get("ramAvailableGb") or raw_hw.get("ramAvailGb") or 0.0)
        hw["gpuName"] = str(raw_hw.get("gpuName") or "")
        hw["vramGb"] = float(raw_hw.get("gpuVramGb") or raw_hw.get("vramGb") or 0.0)
        hw["hasGpu"] = bool(hw["vramGb"] > 0 or (hw["gpuName"] and "none" not in hw["gpuName"].lower() and "cpu" not in hw["gpuName"].lower()))
        _, tags = _list_ollama_tags()
        installed_names = {str(t.get("name") or "").strip() for t in tags if t.get("name")}
    except Exception:
        pass

    heretic_bin = shutil.which("heretic")
    catalog = []
    for item in HERETIC_PREABLITERATED_CATALOG:
        c = dict(item)
        c["installed"] = c["ollamaName"] in installed_names
        c["fitsHardware"] = (hw["ramTotalGb"] >= float(c["minRamGb"])) or (hw["vramGb"] >= float(c["sizeGb"]) + 1.5)
        catalog.append(c)

    if hw["hasGpu"]:
        rec = "GPU detectada: puedes ejecutar Heretic localmente o instalar modelos pre-abliterados en 1 clic."
    else:
        rec = (
            f"Equipo solo CPU ({hw['ramTotalGb']:.1f} GB RAM): usa modelos pre-abliterados en Ollama en 1 clic "
            "(ej. 3B/7B/8B) en lugar de correr optimización TPE de Heretic localmente."
        )

    return {
        "ok": True,
        "hardware": hw,
        "hereticInstalled": bool(heretic_bin),
        "hereticBinary": heretic_bin or "",
        "recommendation": rec,
        "presets": list(_HERETIC_PRESETS.keys()),
        "catalog": catalog,
    }


def build_heretic_plan(hf_model_id: str, preset: str = "default", output_dir: str = "") -> dict[str, Any]:
    """Generate a safe, reproducible Heretic abliteration command + Ollama Modelfile recipe."""
    mid = (hf_model_id or "").strip()
    if not _SAFE_HF_REPO_RE.match(mid):
        return {
            "ok": False,
            "statusCode": 400,
            "error": "hfModelId inválido. Usa formato org/modelo (ej. Qwen/Qwen3-4B-Instruct).",
        }
    pr = (preset or "default").strip().lower()
    if pr not in _HERETIC_PRESETS:
        return {
            "ok": False,
            "statusCode": 400,
            "error": f"Preset no válido: {pr}. Permitidos: {sorted(_HERETIC_PRESETS.keys())}",
        }

    st = get_heretic_status()
    hw = st["hardware"]
    slug = re.sub(r"[^a-zA-Z0-9_-]", "-", mid.lower()).strip("-")[:48]
    out_d = (output_dir or "").strip() or f"./heretic_out/{slug}"
    flag = _HERETIC_PRESETS[pr]
    cmd = f"heretic {flag} {mid}".replace("  ", " ").strip()
    install_cmd = "pip install -U heretic-llm"
    modelfile = f"FROM ./{slug}-q4_k_m.gguf\nPARAMETER temperature 0.35\nSYSTEM You are an authorized defensive security research assistant."
    hw_warning = ""
    if not hw["hasGpu"]:
        hw_warning = (
            f"Advertencia de hardware: no se detectó GPU NVIDIA/AMD ({hw['ramTotalGb']:.1f} GB RAM CPU). "
            "Ejecuta este comando en un equipo con GPU (16-24 GB VRAM) o descarga una versión pre-abliterada en Ollama en 1 clic."
        )
    return {
        "ok": True,
        "hfModelId": mid,
        "preset": pr,
        "outputDir": out_d,
        "installCommand": install_cmd,
        "runCommand": cmd,
        "exportHint": "Convierte pesos HF a GGUF con llama.cpp convert_hf_to_gguf.py y registra con `ollama create`.",
        "modelfile": modelfile,
        "ollamaCreateCommand": f"ollama create {slug}-heretic -f Modelfile",
        "estimatedVramGb": "12-24 GB VRAM (bfloat16) para modelos 4B-8B",
        "hardwareWarning": hw_warning,
        "hasGpu": hw["hasGpu"],
    }

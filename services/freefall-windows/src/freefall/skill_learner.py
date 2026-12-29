from __future__ import annotations

import base64
import json
import os
import re
import shutil
import subprocess
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx


REPO_ROOT = Path(__file__).resolve().parents[4]
AGENTS_SKILLS_DIR = Path.home() / ".agents" / "skills"
ORCA_BOTS_DIR = Path.home() / ".orca" / "bots"
BOT_GROUPS_DIR = REPO_ROOT / "downloads" / "bot_groups"
LEARN_TMP_ROOT = REPO_ROOT / "downloads" / "learn_tmp"


def _slugify(text: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "-", (text or "").strip().lower()).strip("-")
    return s[:56] or f"skill-{uuid.uuid4().hex[:6]}"


def find_rust_engine() -> str | None:
    """Locate compiled jp-rust-engine binary (Linux or Windows)."""
    in_path = shutil.which("jp-rust-engine")
    if in_path:
        return in_path
    candidates = [
        REPO_ROOT / "services" / "jp-rust-engine" / "target" / "release" / "jp-rust-engine",
        REPO_ROOT / "services" / "jp-rust-engine" / "target" / "release" / "jp-rust-engine.exe",
    ]
    for c in candidates:
        if c.exists():
            return str(c)
    return None


def rust_clean_temp(temp_dir: Path) -> dict[str, Any]:
    """Delete a temporary directory using jp-rust-engine if available, else Python."""
    rust_bin = find_rust_engine()
    if rust_bin:
        try:
            proc = subprocess.run(
                [rust_bin, "clean-temp", "--dir", str(temp_dir)],
                capture_output=True,
                text=True,
                timeout=30,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                return json.loads(proc.stdout.strip())
        except Exception:
            pass
    removed_files = 0
    freed_bytes = 0
    if temp_dir.exists():
        for p in temp_dir.rglob("*"):
            if p.is_file():
                removed_files += 1
                try:
                    freed_bytes += p.stat().st_size
                except Exception:
                    pass
        shutil.rmtree(temp_dir, ignore_errors=True)
    return {
        "ok": True,
        "engine": "python-fallback",
        "dir": str(temp_dir),
        "removed_files": removed_files,
        "freed_bytes": freed_bytes,
        "freed_mb": round(freed_bytes / (1024 * 1024), 4),
    }


def rust_scrape_urls(urls: list[str], max_chars: int = 7000) -> tuple[str, list[dict[str, Any]]]:
    """Scrape URLs in parallel using jp-rust-engine, falling back to httpx."""
    clean_urls = [u.strip() for u in urls if u.strip().startswith("http")]
    if not clean_urls:
        return "none", []
    rust_bin = find_rust_engine()
    if rust_bin:
        try:
            proc = subprocess.run(
                [rust_bin, "scrape-batch", "--urls-json", json.dumps(clean_urls), "--max-chars", str(max_chars)],
                capture_output=True,
                text=True,
                timeout=45,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                data = json.loads(proc.stdout.strip())
                return "jp-rust-engine", data.get("results", [])
        except Exception:
            pass

    results: list[dict[str, Any]] = []
    with httpx.Client(timeout=15.0, follow_redirects=True, headers={"User-Agent": "Mozilla/5.0 JP-AI-HARNESS"}) as client:
        for u in clean_urls:
            try:
                r = client.get(u)
                text = re.sub(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>", " ", r.text, flags=re.I)
                text = re.sub(r"<[^>]+>", " ", text)
                text = re.sub(r"\s+", " ", text).strip()[:max_chars]
                results.append({"url": u, "ok": True, "title": u, "text": text, "chars": len(text)})
            except Exception as exc:
                results.append({"url": u, "ok": False, "title": "", "text": "", "chars": 0, "error": str(exc)})
    return "python-fallback", results


def _extract_pdf_text(path: Path, max_chars: int = 24000) -> str:
    try:
        from pypdf import PdfReader  # type: ignore

        reader = PdfReader(str(path))
        parts = []
        total = 0
        for page in reader.pages:
            txt = (page.extract_text() or "").strip()
            if txt:
                parts.append(txt)
                total += len(txt)
                if total >= max_chars:
                    break
        return "\n\n".join(parts)[:max_chars]
    except Exception as exc:
        return f"[PDF {path.name}: no se pudo extraer texto: {exc}]"



def _resolve_ytdlp_bin() -> str:
    """Resolve yt-dlp from active Python venv first, then system PATH."""
    import shutil
    import sys

    names = ["yt-dlp.exe", "yt-dlp"] if os.name == "nt" else ["yt-dlp"]
    vbin = Path(sys.executable).resolve().parent
    for nm in names:
        cand = vbin / nm
        if cand.is_file():
            return str(cand)
    found = shutil.which("yt-dlp")
    return found or ""


def _extract_youtube_text(url: str, temp_dir: Path) -> str:
    try:
        out_tmpl = str(temp_dir / "yt_%(id)s.%(ext)s")
        cmd = [
            (_resolve_ytdlp_bin() or "yt-dlp"),
            "--skip-download",
            "--write-auto-sub",
            "--write-sub",
            "--sub-lang",
            "es,en,zh-Hans,zh-Hant,zh,fr,de,ja,pt",
            "--sub-format",
            "vtt",
            "--print",
            "TITLE:%(title)s",
            "--print",
            "DESC:%(description).1200s",
            "-o",
            out_tmpl,
            url,
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=35)
        parts = []
        if proc.stdout.strip():
            parts.append(proc.stdout.strip())
        for vtt in temp_dir.glob("yt_*.vtt"):
            raw = vtt.read_text(encoding="utf-8", errors="ignore")
            cleaned = re.sub(r"WEBVTT[\s\S]*?\n\n", "", raw)
            cleaned = re.sub(r"\d{2}:\d{2}:\d{2}\.\d{3}\s*-->\s*[^\n]+", "", cleaned)
            cleaned = re.sub(r"<[^>]+>", "", cleaned)
            lines = []
            for ln in cleaned.splitlines():
                s = ln.strip()
                if s and (not lines or lines[-1] != s):
                    lines.append(s)
            parts.append(" ".join(lines)[:16000])
        return "\n".join(parts).strip()
    except Exception as exc:
        return f"[YouTube {url}: {exc}]"


_LANG_NAMES = {
    "es": "Español",
    "en": "English",
    "pt": "Português",
    "fr": "Français",
    "de": "Deutsch",
    "zh": "中文 (Simplified Chinese)",
    "ja": "日本語",
    "ko": "한국어",
    "ru": "Русский",
    "tr": "Türkçe",
}


def synthesize_skill_with_llm(
    combined_text: str,
    topic_hint: str = "",
    sources_summary: list[str] | None = None,
    target_language: str = "es",
    preferred_provider: str | None = None,
    preferred_model: str | None = None,
    category: str = "general",
    extra_instructions: str = "",
) -> dict[str, Any]:
    """Synthesize a production-ready SKILL.md using DeepSeek, OpenRouter, or local Ollama (incl. uncensored)."""
    trimmed = combined_text[:8500] if preferred_provider == "ollama" else combined_text[:28000]
    hint = topic_hint.strip() or "Conocimiento Aprendido"
    slug = _slugify(f"skill-{hint}")
    t_code = (target_language or "es").strip().lower().split("-")[0]
    lang_name = _LANG_NAMES.get(t_code, "Español")

    sys_prompt = (
        "Eres un Arquitecto Senior de Skills para agentes IA (ANDROMEDA OS). "
        "A partir del material fuente entregado (que puede estar en múltiples idiomas), traduce y extrae "
        "TODO el conocimiento accionable, frameworks, pasos exactos, fórmulas, reglas, errores a evitar y checklists, "
        f"y redacta un archivo SKILL.md profesional íntegramente en **{lang_name}** listo para inyectar a bots autónomos. "
        "Incluye frontmatter YAML con `name`, `description`, `category` y `language`."
    )
    if extra_instructions:
        sys_prompt += f"\nInstrucciones adicionales: {extra_instructions}"
    user_prompt = (
        f"Tema / Nombre sugerido: {hint}\n"
        f"Categoría: {category}\n"
        f"Idioma destino obligatorio: {lang_name} ({t_code})\n"
        f"Fuentes procesadas: {', '.join(sources_summary or [])}\n\n"
        f"MATERIAL FUENTE:\n{trimmed}\n\n"
        f"Devuelve SOLO el contenido completo del archivo SKILL.md (empezando con ---)."
    )

    deepseek_key = os.getenv("DEEPSEEK_API_KEY", "").strip()
    openrouter_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    # Also check opencode auth.json for DeepSeek key
    if not deepseek_key:
        oc_auth = Path.home() / ".local" / "share" / "opencode" / "auth.json"
        if oc_auth.exists():
            try:
                auth_data = json.loads(oc_auth.read_text(encoding="utf-8"))
                deepseek_key = str(auth_data.get("deepseek", {}).get("key", "")).strip()
            except Exception:
                pass

    endpoints: list[tuple[str, str, str, str]] = []
    if deepseek_key:
        endpoints.append(("deepseek", "https://api.deepseek.com/v1/chat/completions", deepseek_key, "deepseek-chat"))
    if openrouter_key:
        endpoints.append(("openrouter", "https://openrouter.ai/api/v1/chat/completions", openrouter_key, "deepseek/deepseek-chat"))
    ollama_model = (preferred_model or "").strip() if preferred_provider == "ollama" else ""
    if not ollama_model:
        ollama_model = os.getenv("OLLAMA_DEFAULT_MODEL", "huihui_ai/qwen2.5-abliterate:7b")
    ollama_ep = ("ollama", "http://127.0.0.1:11434/v1/chat/completions", "ollama", ollama_model)
    if preferred_provider == "ollama":
        endpoints.insert(0, ollama_ep)
    else:
        endpoints.append(ollama_ep)

    llm_used = "deterministic-fallback"
    skill_md = ""
    for provider, url, key, model in endpoints:
        try:
            with httpx.Client(timeout=180.0 if provider == "ollama" else 60.0) as client:
                r = client.post(
                    url,
                    headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                    json={
                        "model": model,
                        "messages": [
                            {"role": "system", "content": sys_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                        "temperature": 0.3,
                        **({"keep_alive": "30m"} if provider == "ollama" else {}),
                    },
                )
                if r.status_code == 200:
                    content = r.json()["choices"][0]["message"]["content"].strip()
                    if content:
                        skill_md = content
                        llm_used = f"{provider}/{model}"
                        break
        except Exception:
            continue

    if not skill_md:
        now_iso = datetime.now(timezone.utc).isoformat()
        skill_md = (
            f"---\nname: {slug}\ndescription: Skill extraída automáticamente sobre {hint}.\ncategory: {category}\nlanguage: {t_code}\n---\n\n"
            f"# {hint}\n\n"
            f"_Generado el {now_iso} a partir de {len(sources_summary or [])} fuente(s)._\n\n"
            f"## Conocimiento Extraído\n\n{trimmed[:6000]}\n"
        )

    # Ensure valid frontmatter
    if not skill_md.startswith("---"):
        skill_md = f"---\nname: {slug}\ndescription: Skill sobre {hint}.\n---\n\n{skill_md}"

    return {"slug": slug, "llmUsed": llm_used, "markdown": skill_md}


def inject_skill_to_bots(
    skill_slug: str,
    skill_markdown: str = "",
    bot_folders: list[str] | None = None,
    group_slug: str = "",
) -> dict[str, Any]:
    """Inject a learned skill into one or more bots or an entire bot group."""
    slug = _slugify(skill_slug)
    if not skill_markdown.strip():
        global_file = AGENTS_SKILLS_DIR / slug / "SKILL.md"
        if global_file.exists():
            skill_markdown = global_file.read_text(encoding="utf-8")
        else:
            return {"ok": False, "error": f"Skill '{slug}' no encontrada."}

    targets: list[str] = list(bot_folders or [])
    if group_slug.strip():
        g_slug = _slugify(group_slug)
        manifest = BOT_GROUPS_DIR / f"{g_slug}.json"
        if manifest.exists():
            try:
                data = json.loads(manifest.read_text(encoding="utf-8"))
                for m in data.get("members", []):
                    fld = m.get("folder")
                    if fld and fld not in targets:
                        targets.append(fld)
            except Exception:
                pass
        elif g_slug == "all" and ORCA_BOTS_DIR.exists():
            for d in ORCA_BOTS_DIR.iterdir():
                if d.is_dir() and d.name not in targets:
                    targets.append(d.name)

    injected: list[str] = []
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    for folder in targets:
        bot_dir = ORCA_BOTS_DIR / folder
        if not bot_dir.exists():
            continue
        sk_dir = bot_dir / "skills" / slug
        sk_dir.mkdir(parents=True, exist_ok=True)
        (sk_dir / "SKILL.md").write_text(skill_markdown, encoding="utf-8")
        mem_file = bot_dir / "MEMORY.md"
        note = f"\n- [{now_iso}] Nueva skill aprendida e inyectada: `{slug}` (ver `skills/{slug}/SKILL.md`).\n"
        existing = mem_file.read_text(encoding="utf-8") if mem_file.exists() else f"# MEMORY — {folder}\n"
        if f"`{slug}`" not in existing:
            mem_file.write_text(existing.rstrip() + note, encoding="utf-8")
        injected.append(folder)

    return {"ok": True, "skillSlug": slug, "injectedCount": len(injected), "injectedBots": injected}


def learn_skills_from_sources(
    files: list[dict[str, Any]] | None = None,
    file_paths: list[str] | None = None,
    urls: list[str] | None = None,
    raw_text: str = "",
    skill_name_hint: str = "",
    target_bots: list[str] | None = None,
    target_group: str = "",
    target_language: str = "es",
    search_languages: list[str] | None = None,
    include_baidu: bool = True,
    use_browser: bool = True,
) -> dict[str, Any]:
    """Extract knowledge from PDFs, texts, images, videos, YouTube, and URLs -> SKILL.md + auto-clean temp."""
    run_id = uuid.uuid4().hex[:10]
    temp_dir = LEARN_TMP_ROOT / run_id
    temp_dir.mkdir(parents=True, exist_ok=True)

    extracted_chunks: list[str] = []
    sources_summary: list[str] = []
    engine_used = "python-fallback"

    try:
        saved_paths: list[Path] = []
        # 1. Uploaded files (base64)
        for idx, f in enumerate(files or []):
            fname = re.sub(r"[^a-zA-Z0-9._-]", "_", str(f.get("name") or f"file_{idx}.txt"))
            b64 = str(f.get("contentBase64") or f.get("content_base64") or "")
            if "," in b64 and b64.startswith("data:"):
                b64 = b64.split(",", 1)[1]
            dest = temp_dir / fname
            if b64:
                dest.write_bytes(base64.b64decode(b64))
                saved_paths.append(dest)
            elif f.get("text"):
                dest.write_text(str(f["text"]), encoding="utf-8")
                saved_paths.append(dest)

        # 2. Local file paths
        for fp in file_paths or []:
            p = Path(fp)
            if p.exists() and p.is_file():
                saved_paths.append(p)

        # Extract text files via Rust engine if available
        rust_bin = find_rust_engine()
        if rust_bin and saved_paths:
            try:
                proc = subprocess.run(
                    [rust_bin, "extract-docs", "--max-chars", "16000", *[str(p) for p in saved_paths]],
                    capture_output=True,
                    text=True,
                    timeout=30,
                )
                if proc.returncode == 0 and proc.stdout.strip():
                    rust_res = json.loads(proc.stdout.strip())
                    engine_used = "jp-rust-engine"
                    for d in rust_res.get("docs", []):
                        if d.get("ok") and d.get("text"):
                            extracted_chunks.append(f"### Archivo: {Path(d['path']).name}\n{d['text']}")
                            sources_summary.append(Path(d["path"]).name)
            except Exception:
                pass

        # Handle PDFs, images, and any non-Rust-extracted files
        already_done = set(sources_summary)
        for p in saved_paths:
            if p.name in already_done:
                continue
            ext = p.suffix.lower()
            if ext == ".pdf":
                txt = _extract_pdf_text(p)
                extracted_chunks.append(f"### PDF: {p.name}\n{txt}")
                sources_summary.append(p.name)
            elif ext in {".txt", ".md", ".csv", ".json", ".html", ".htm"}:
                txt = p.read_text(encoding="utf-8", errors="ignore")[:16000]
                extracted_chunks.append(f"### Texto: {p.name}\n{txt}")
                sources_summary.append(p.name)
            elif ext in {".png", ".jpg", ".jpeg", ".webp"}:
                size_kb = round(p.stat().st_size / 1024, 1)
                extracted_chunks.append(f"### Imagen adjunta: {p.name} ({size_kb} KB) — incluir referencia visual en la skill.")
                sources_summary.append(p.name)
            else:
                size_kb = round(p.stat().st_size / 1024, 1)
                extracted_chunks.append(f"### Archivo multimedia: {p.name} ({size_kb} KB)")
                sources_summary.append(p.name)

        # 3. URLs (YouTube vs Web/PDF)
        web_urls: list[str] = []
        for u in urls or []:
            u_clean = u.strip()
            if not u_clean:
                continue
            if "youtube.com" in u_clean or "youtu.be" in u_clean:
                yt_txt = _extract_youtube_text(u_clean, temp_dir)
                if yt_txt:
                    extracted_chunks.append(f"### YouTube: {u_clean}\n{yt_txt}")
                    sources_summary.append(u_clean)
            else:
                web_urls.append(u_clean)

        if web_urls:
            eng, scraped = rust_scrape_urls(web_urls)
            if eng == "jp-rust-engine":
                engine_used = "jp-rust-engine"
            for item in scraped:
                if item.get("ok") and item.get("text"):
                    extracted_chunks.append(f"### Web: {item.get('title') or item['url']}\n{item['text']}")
                    sources_summary.append(item["url"])

        # 4. Raw text
        if raw_text.strip():
            extracted_chunks.append(f"### Notas / Texto Directo\n{raw_text.strip()[:20000]}")
            sources_summary.append("texto-directo")

        if not extracted_chunks:
            return {"ok": False, "error": "No se proporcionaron fuentes válidas para aprender."}

        synth = synthesize_skill_with_llm(
            "\n\n".join(extracted_chunks),
            topic_hint=skill_name_hint or (sources_summary[0] if sources_summary else "skill-aprendida"),
            sources_summary=sources_summary,
            target_language=target_language,
        )

        # Save globally to ~/.agents/skills/<slug>/SKILL.md
        AGENTS_SKILLS_DIR.mkdir(parents=True, exist_ok=True)
        sk_dir = AGENTS_SKILLS_DIR / synth["slug"]
        sk_dir.mkdir(parents=True, exist_ok=True)
        sk_file = sk_dir / "SKILL.md"
        sk_file.write_text(synth["markdown"], encoding="utf-8")

        injection = None
        if target_bots or target_group:
            injection = inject_skill_to_bots(
                skill_slug=synth["slug"],
                skill_markdown=synth["markdown"],
                bot_folders=target_bots,
                group_slug=target_group,
            )

        return {
            "ok": True,
            "skillSlug": synth["slug"],
            "skillPath": str(sk_file),
            "llmUsed": synth["llmUsed"],
            "engineUsed": engine_used,
            "sourcesCount": len(sources_summary),
            "sources": sources_summary,
            "preview": synth["markdown"][:2200],
            "markdown": synth["markdown"],
            "injection": injection,
        }
    finally:
        cleanup = rust_clean_temp(temp_dir)
        # Attach cleanup info if needed via caller or logs
        _ = cleanup


def list_learned_skills() -> list[dict[str, Any]]:
    if not AGENTS_SKILLS_DIR.exists():
        return []
    out: list[dict[str, Any]] = []
    for d in sorted(AGENTS_SKILLS_DIR.iterdir()):
        sk = d / "SKILL.md"
        if d.is_dir() and sk.exists():
            out.append({"slug": d.name, "path": str(sk), "size": sk.stat().st_size})
    return out

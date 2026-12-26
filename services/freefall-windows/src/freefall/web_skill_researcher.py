from __future__ import annotations

import json
import re
import subprocess
import urllib.parse
import uuid
from pathlib import Path
from typing import Any

import httpx

from freefall.skill_learner import (
    AGENTS_SKILLS_DIR,
    REPO_ROOT,
    _extract_pdf_text,
    _extract_youtube_text,
    inject_skill_to_bots,
    rust_clean_temp,
    rust_scrape_urls,
    synthesize_skill_with_llm,
)


RESEARCH_TMP_ROOT = REPO_ROOT / "downloads" / "research_tmp"


def _ddg_search_urls(query: str, max_results: int = 6) -> list[str]:
    """Discover real web / PDF URLs via DuckDuckGo HTML without requiring an API key."""
    urls: list[str] = []
    try:
        q = urllib.parse.quote_plus(query)
        with httpx.Client(
            timeout=15.0,
            follow_redirects=True,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"},
        ) as client:
            r = client.get(f"https://html.duckduckgo.com/html/?q={q}")
            for match in re.findall(r'uddg=([^"&]+)', r.text):
                decoded = urllib.parse.unquote(match)
                if decoded.startswith("http") and "duckduckgo.com" not in decoded:
                    if decoded not in urls:
                        urls.append(decoded)
                        if len(urls) >= max_results:
                            break
    except Exception:
        pass
    return urls


def _youtube_search_urls(topic: str, max_videos: int = 2) -> list[str]:
    """Find top YouTube video URLs for a topic via yt-dlp flat search."""
    try:
        proc = subprocess.run(
            ["yt-dlp", "--flat-playlist", "--print", "https://www.youtube.com/watch?v=%(id)s", f"ytsearch{max_videos}:{topic}"],
            capture_output=True,
            text=True,
            timeout=25,
        )
        return [ln.strip() for ln in proc.stdout.splitlines() if ln.strip().startswith("http")][:max_videos]
    except Exception:
        return []


def research_topic_to_skills(
    topic: str,
    include_web: bool = True,
    include_youtube: bool = True,
    include_pdfs: bool = True,
    max_sources: int = 6,
    target_bots: list[str] | None = None,
    target_group: str = "",
    target_language: str = "es",
    search_languages: list[str] | None = None,
    include_baidu: bool = True,
    use_browser: bool = True,
) -> dict[str, Any]:
    """Autonomously research a topic across multiple languages (Web, Baidu, Blood Browser, Wikipedia, YouTube, PDFs), translate to user language, synthesize SKILL.md, and wipe temp."""
    if search_languages is not None or include_baidu or use_browser or target_language != "es":
        from freefall.multilingual_researcher import run_multilingual_research

        return run_multilingual_research(
            topic=topic,
            target_language=target_language,
            search_languages=search_languages,
            include_web=include_web,
            include_baidu=include_baidu,
            include_youtube=include_youtube,
            include_pdfs=include_pdfs,
            use_browser=use_browser,
            max_per_lang=max(2, min(4, int(max_sources or 3))),
            target_bots=target_bots,
            target_group=target_group,
        )
    """Autonomously research a topic across Web, YouTube, and PDFs, synthesize SKILL.md, auto-clean temp downloads, and optionally inject to bots/group."""
    clean_topic = (topic or "").strip()
    if not clean_topic:
        return {"ok": False, "error": "Debes indicar un tema para investigar."}

    run_id = uuid.uuid4().hex[:10]
    temp_dir = RESEARCH_TMP_ROOT / run_id
    temp_dir.mkdir(parents=True, exist_ok=True)

    chunks: list[str] = []
    sources: list[str] = []
    engine_used = "python-fallback"
    cleanup_report: dict[str, Any] = {}

    try:
        # 1. Web articles & guides
        if include_web:
            web_urls = _ddg_search_urls(f"{clean_topic} guide playbook strategy", max_results=max_sources)
            if web_urls:
                eng, scraped = rust_scrape_urls(web_urls, max_chars=5500)
                if eng == "jp-rust-engine":
                    engine_used = "jp-rust-engine"
                for item in scraped:
                    if item.get("ok") and item.get("text"):
                        # Save raw artifact temporarily (then auto-cleaned in finally)
                        (temp_dir / f"web_{len(sources)}.txt").write_text(item["text"], encoding="utf-8")
                        chunks.append(f"### Web: {item.get('title') or item['url']}\n{item['text']}")
                        sources.append(item["url"])

        # 2. Public PDFs / slides
        if include_pdfs:
            pdf_urls = _ddg_search_urls(f"{clean_topic} filetype:pdf", max_results=2)
            with httpx.Client(timeout=20.0, follow_redirects=True) as client:
                for idx, pu in enumerate(pdf_urls):
                    try:
                        r = client.get(pu)
                        if r.status_code == 200 and (b"%PDF" in r.content[:16] or pu.lower().endswith(".pdf")):
                            pdf_path = temp_dir / f"doc_{idx}.pdf"
                            pdf_path.write_bytes(r.content)
                            txt = _extract_pdf_text(pdf_path, max_chars=12000)
                            if txt:
                                chunks.append(f"### PDF: {pu}\n{txt}")
                                sources.append(pu)
                    except Exception:
                        continue

        # 3. YouTube videos (metadata + transcripts)
        if include_youtube:
            yt_urls = _youtube_search_urls(clean_topic, max_videos=2)
            for yu in yt_urls:
                yt_txt = _extract_youtube_text(yu, temp_dir)
                if yt_txt and "Sign in to confirm" not in yt_txt:
                    chunks.append(f"### YouTube: {yu}\n{yt_txt}")
                    sources.append(yu)

        if not chunks:
            # Fallback synthesis prompt so the user still gets a structured starter skill even if external sites blocked scraping
            chunks.append(
                f"Tema investigado: {clean_topic}. Genera un playbook completo, frameworks, KPIs, herramientas y checklist operativo profesional."
            )
            sources.append(f"llm-knowledge:{clean_topic}")

        synth = synthesize_skill_with_llm(
            "\n\n".join(chunks),
            topic_hint=clean_topic,
            sources_summary=sources,
        )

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

        result = {
            "ok": True,
            "topic": clean_topic,
            "skillSlug": synth["slug"],
            "skillPath": str(sk_file),
            "llmUsed": synth["llmUsed"],
            "engineUsed": engine_used,
            "sourcesAnalyzed": len(sources),
            "sources": sources,
            "preview": synth["markdown"][:2200],
            "markdown": synth["markdown"],
            "injection": injection,
        }
    finally:
        cleanup_report = rust_clean_temp(temp_dir)

    result["cleanup"] = cleanup_report
    return result


def get_ecosystem_status() -> dict[str, Any]:
    """Return installation status of 100x-engineer-skill, OpenWork (Cowork), Clipy, browser-use, and jp-rust-engine."""
    auto_dir = REPO_ROOT / "downloads" / "auto-tools"
    from freefall.skill_learner import find_rust_engine

    rust_bin = find_rust_engine()
    return {
        "ok": True,
        "rustEngineReady": bool(rust_bin),
        "rustEnginePath": rust_bin or "",
        "engineer100xInstalled": (AGENTS_SKILLS_DIR / "100x" / "SKILL.md").exists(),
        "openworkCoworkCloned": (auto_dir / "openwork").exists(),
        "clipyInstalled": bool(__import__("shutil").which("clipy")),
        "learnedSkillsCount": len(list(AGENTS_SKILLS_DIR.glob("*/SKILL.md"))) if AGENTS_SKILLS_DIR.exists() else 0,
    }

"""ANDROMEDA OS — Exhaustive Multilingual Research Engine.

Searches open web sources across multiple languages (ES, EN, ZH/Baidu, FR, DE, JA, PT, KO, RU),
YouTube videos (yt-dlp), Wikipedia REST APIs, and technical PDFs in parallel.
Uses Blood Browser (v0.1.2) as the primary ultra-light JS rendering engine (~29 MB RAM),
with jp-rust-engine and httpx as automatic fallbacks.
Translates and synthesizes all extracted knowledge into the user's platform language as SKILL.md,
and guarantees 100% deletion of all downloaded temporary files in a finally block.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import uuid
from pathlib import Path
from typing import Any
from urllib.parse import quote_plus, unquote

import httpx

from freefall.andromeda_openclaw_dsh import _quick_llm_call
from freefall.blood_browser_engine import blood_markdown, find_blood_browser
from freefall.skill_learner import (
    AGENTS_SKILLS_DIR,
    REPO_ROOT,
    _extract_pdf_text,
    _extract_youtube_text,
    _resolve_ytdlp_bin,
    _slugify,
    find_rust_engine,
    inject_skill_to_bots,
    rust_clean_temp,
    rust_scrape_urls,
    synthesize_skill_with_llm,
)

RESEARCH_TMP_ROOT = REPO_ROOT / "downloads" / "andromeda_research_tmp"

SUPPORTED_LANGUAGES: dict[str, dict[str, str]] = {
    "es": {"name": "Español", "ddg": "es-es", "wiki": "es", "flag": "🇪🇸"},
    "en": {"name": "English", "ddg": "wt-wt", "wiki": "en", "flag": "🇺🇸"},
    "zh": {"name": "中文 (China / Baidu)", "ddg": "cn-zh", "wiki": "zh", "flag": "🇨🇳"},
    "fr": {"name": "Français", "ddg": "fr-fr", "wiki": "fr", "flag": "🇫🇷"},
    "de": {"name": "Deutsch", "ddg": "de-de", "wiki": "de", "flag": "🇩🇪"},
    "ja": {"name": "日本語", "ddg": "jp-jp", "wiki": "ja", "flag": "🇯🇵"},
    "pt": {"name": "Português", "ddg": "br-pt", "wiki": "pt", "flag": "🇧🇷"},
    "ko": {"name": "한국어", "ddg": "kr-kr", "wiki": "ko", "flag": "🇰🇷"},
    "ru": {"name": "Русский", "ddg": "ru-ru", "wiki": "ru", "flag": "🇷🇺"},
}

DEFAULT_SEARCH_LANGUAGES = ["es", "en", "zh", "fr", "de"]

_BROWSER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9,es;q=0.8,zh-CN;q=0.7,fr;q=0.6",
}


def normalize_lang_code(code: str | None, fallback: str = "es") -> str:
    raw = (code or fallback).strip().lower().replace("_", "-")
    base = raw.split("-", 1)[0]
    if base in SUPPORTED_LANGUAGES:
        return base
    return fallback


def translate_queries_multilingual(topic: str, languages: list[str]) -> dict[str, str]:
    """Translate a topic into idiomatic native search queries for each selected language."""
    clean = topic.strip()
    langs = [normalize_lang_code(l) for l in languages if normalize_lang_code(l) in SUPPORTED_LANGUAGES]
    if not langs:
        langs = ["es", "en", "zh", "fr"]
    # Deduplicate preserving order
    langs = list(dict.fromkeys(langs))

    lang_desc = ", ".join(f'"{l}" ({SUPPORTED_LANGUAGES[l]["name"]})' for l in langs)
    sys_p = (
        "You are a multilingual search query engineer. Translate the user's research topic into concise, "
        "natural, high-recall native search queries (4-8 words each) for each requested language. "
        "Return ONLY valid JSON mapping ISO language code to query string."
    )
    user_p = f"Topic: {clean}\nLanguages: {lang_desc}\nReturn JSON only, e.g. {{{', '.join(f'\"{l}\": \"...\"' for l in langs[:3])}}}"
    result: dict[str, str] = {}
    try:
        _, raw = _quick_llm_call(sys_p, user_p)
        m = re.search(r"\{[\s\S]*\}", raw or "")
        if m:
            parsed = json.loads(m.group(0))
            if isinstance(parsed, dict):
                for l in langs:
                    val = str(parsed.get(l) or "").strip()
                    if val and len(val) <= 140:
                        result[l] = val
    except Exception:
        pass

    # Deterministic fallback ensuring every requested language has a query
    for l in langs:
        if l not in result:
            result[l] = clean
    return result


def _clean_ddg_href(href: str) -> str:
    if "uddg=" in href:
        m = re.search(r"uddg=([^&]+)", href)
        if m:
            return unquote(m.group(1))
    return href


def _ddg_multilang_search(query: str, lang: str, max_urls: int = 4) -> list[dict[str, str]]:
    meta = SUPPORTED_LANGUAGES.get(lang, SUPPORTED_LANGUAGES["en"])
    region = meta["ddg"]
    url = f"https://html.duckduckgo.com/html/?q={quote_plus(query)}&kl={region}"
    items: list[dict[str, str]] = []
    try:
        with httpx.Client(timeout=12.0, follow_redirects=True, headers=_BROWSER_HEADERS) as client:
            r = client.get(url)
            if r.status_code != 200:
                return []
            from bs4 import BeautifulSoup  # type: ignore

            soup = BeautifulSoup(r.text, "html.parser")
            for res in soup.select("div.result")[: max_urls * 2]:
                a = res.select_one("a.result__a")
                if not a:
                    continue
                href = _clean_ddg_href(str(a.get("href") or ""))
                if not href.startswith("http") or "duckduckgo.com" in href:
                    continue
                snip_el = res.select_one("a.result__snippet, div.result__snippet")
                items.append({
                    "url": href,
                    "title": a.get_text(" ", strip=True)[:180],
                    "snippet": snip_el.get_text(" ", strip=True)[:400] if snip_el else "",
                    "lang": lang,
                    "engine": f"duckduckgo-{region}",
                })
                if len(items) >= max_urls:
                    break
    except Exception:
        pass
    return items


def _baidu_search_extract(zh_query: str, max_urls: int = 4) -> list[dict[str, str]]:
    """Search open Baidu web index in Chinese (gracefully returns [] if rate-limited/captcha)."""
    url = f"https://www.baidu.com/s?wd={quote_plus(zh_query)}&rn={max(4, max_urls * 2)}"
    items: list[dict[str, str]] = []
    try:
        headers = {
            **_BROWSER_HEADERS,
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.5",
            "Referer": "https://www.baidu.com/",
        }
        with httpx.Client(timeout=12.0, follow_redirects=True, headers=headers) as client:
            r = client.get(url)
            html = r.text if r.status_code == 200 else ""
        # Skip if anti-bot verification page appears (never bypass)
        if not html or "wappass.baidu.com" in html or "百度安全验证" in html:
            return []
        from bs4 import BeautifulSoup  # type: ignore

        soup = BeautifulSoup(html, "html.parser")
        for div in soup.select("div.result, div.c-container")[: max_urls * 2]:
            h3 = div.select_one("h3 a")
            if not h3:
                continue
            href = str(h3.get("href") or "").strip()
            title = h3.get_text(" ", strip=True)[:180]
            if not href.startswith("http") or not title:
                continue
            snip = div.get_text(" ", strip=True).replace(title, "", 1).strip()[:420]
            items.append({
                "url": href,
                "title": title,
                "snippet": snip,
                "lang": "zh",
                "engine": "baidu",
            })
            if len(items) >= max_urls:
                break
    except Exception:
        pass
    return items


def _wikipedia_multilang_extract(query: str, lang: str, max_articles: int = 2) -> list[dict[str, str]]:
    """Use official multilingual Wikipedia REST/Action API for structured high-trust context."""
    meta = SUPPORTED_LANGUAGES.get(lang, SUPPORTED_LANGUAGES["en"])
    wiki_lang = meta["wiki"]
    api = f"https://{wiki_lang}.wikipedia.org/w/api.php"
    items: list[dict[str, str]] = []
    try:
        with httpx.Client(timeout=12.0, follow_redirects=True, headers={"User-Agent": "ANDROMEDA-OS/2.0.6"}) as client:
            sr = client.get(api, params={
                "action": "query",
                "list": "search",
                "srsearch": query,
                "srlimit": max_articles,
                "format": "json",
            })
            if sr.status_code != 200:
                return []
            hits = (sr.json().get("query") or {}).get("search") or []
            if not hits:
                toks = [t.strip() for t in query.split() if len(t.strip()) >= 2]
                candidates = []
                if len(toks) >= 2:
                    candidates.append(" ".join(toks[:2]))
                if toks:
                    best_tok = max(toks, key=len)
                    if best_tok not in candidates:
                        candidates.append(best_tok)
                for cand in candidates:
                    if cand and cand != query:
                        sr2 = client.get(api, params={"action": "query", "list": "search", "srsearch": cand, "srlimit": max_articles, "format": "json"})
                        if sr2.status_code == 200:
                            hits = (sr2.json().get("query") or {}).get("search") or []
                            if hits:
                                break
            for h in hits[:max_articles]:
                title = str(h.get("title") or "").strip()
                if not title:
                    continue
                er = client.get(api, params={
                    "action": "query",
                    "prop": "extracts",
                    "explaintext": "1",
                    "exchars": "3500",
                    "titles": title,
                    "format": "json",
                })
                content = ""
                if er.status_code == 200:
                    pages = (er.json().get("query") or {}).get("pages") or {}
                    for page in pages.values():
                        content = str(page.get("extract") or "").strip()
                        if content:
                            break
                if content:
                    page_url = f"https://{wiki_lang}.wikipedia.org/wiki/{quote_plus(title.replace(' ', '_'))}"
                    items.append({
                        "url": page_url,
                        "title": title,
                        "snippet": re.sub(r"<[^>]+>", "", str(h.get("snippet") or ""))[:300],
                        "content": content[:4500],
                        "lang": lang,
                        "engine": f"wikipedia-{wiki_lang}",
                    })
    except Exception:
        pass
    return items


def _youtube_multilang_search(query: str, lang: str, max_videos: int = 2) -> list[str]:
    ytdlp = _resolve_ytdlp_bin()
    if not ytdlp:
        return []
    try:
        proc = subprocess.run(
            [ytdlp, "--flat-playlist", "--print", "webpage_url", f"ytsearch{max_videos}:{query}"],
            capture_output=True,
            text=True,
            timeout=20,
        )
        urls = []
        for ln in (proc.stdout or "").splitlines():
            u = ln.strip()
            if u.startswith("http"):
                urls.append(u)
        return urls[:max_videos]
    except Exception:
        return []


def _pdf_multilang_search(query: str, lang: str, max_pdfs: int = 2) -> list[str]:
    hits = _ddg_multilang_search(f"{query} filetype:pdf", lang, max_urls=max_pdfs * 2)
    pdfs = [h["url"] for h in hits if ".pdf" in h["url"].lower()]
    return pdfs[:max_pdfs]


def _scrape_url_best_engine(url: str, use_browser: bool = True) -> tuple[str, str]:
    """Extract clean page content preferring Blood Browser -> jp-rust-engine -> httpx."""
    # 1. Blood Browser (~29 MB RAM, full JS execution -> Markdown)
    if use_browser and find_blood_browser():
        md = blood_markdown(url, max_chars=9000, main_only=True, timeout=18)
        if md and len(md.strip()) >= 120:
            return md.strip(), "blood-browser"

    # 2. jp-rust-engine
    if find_rust_engine():
        try:
            eng_name, scraped_list = rust_scrape_urls([url], max_chars=9000)
            txt = ""
            if isinstance(scraped_list, list):
                for item in scraped_list:
                    if isinstance(item, dict) and item.get("ok") and item.get("text"):
                        txt = str(item["text"]).strip()
                        break
            if txt and len(txt) >= 120:
                return txt[:9000], str(eng_name or "jp-rust-engine")
        except Exception:
            pass

    # 3. httpx + BeautifulSoup fallback
    try:
        with httpx.Client(timeout=12.0, follow_redirects=True, headers=_BROWSER_HEADERS) as client:
            r = client.get(url)
            if r.status_code == 200 and "text/html" in r.headers.get("content-type", "").lower():
                from bs4 import BeautifulSoup  # type: ignore

                soup = BeautifulSoup(r.text, "html.parser")
                for tag in soup(["script", "style", "noscript", "nav", "footer"]):
                    tag.decompose()
                txt = re.sub(r"\n{3,}", "\n\n", soup.get_text("\n", strip=True))
                if len(txt) >= 80:
                    return txt[:9000], "httpx"
    except Exception:
        pass
    return "", "none"


def _harvest_single_language(
    lang: str,
    query: str,
    temp_dir: Path,
    include_web: bool,
    include_baidu: bool,
    include_youtube: bool,
    include_pdfs: bool,
    use_browser: bool,
    max_per_lang: int,
) -> dict[str, Any]:
    """Harvest open sources for one language inside an isolated subfolder."""
    lang_tmp = temp_dir / f"lang_{lang}"
    lang_tmp.mkdir(parents=True, exist_ok=True)
    collected: list[dict[str, Any]] = []
    engines_hit: set[str] = set()

    # 1. Wikipedia API (fast, clean, multilingual encyclopedic/technical grounding)
    for w in _wikipedia_multilang_extract(query, lang, max_articles=1):
        collected.append(w)
        engines_hit.add(w["engine"])

    # 2. Baidu open web search for Chinese
    if lang == "zh" and include_baidu and include_web:
        baidu_hits = _baidu_search_extract(query, max_urls=max_per_lang)
        for bh in baidu_hits[:2]:
            snippet = bh.get("snippet", "")
            content = snippet
            eng = "baidu"
            # Try Blood Browser/httpx only if Baidu link isn't a bare redirect
            if use_browser and find_blood_browser() and "baidu.com/link" not in bh["url"]:
                md, used = _scrape_url_best_engine(bh["url"], use_browser=True)
                if md:
                    content = md
                    eng = f"baidu+{used}"
            if content:
                collected.append({
                    "url": bh["url"],
                    "title": bh["title"],
                    "content": content[:5000],
                    "lang": "zh",
                    "engine": eng,
                })
                engines_hit.add("baidu")

    # 3. DuckDuckGo regional web search + Blood Browser / Rust scraping
    if include_web:
        web_hits = _ddg_multilang_search(query, lang, max_urls=max_per_lang)
        for wh in web_hits[:max_per_lang]:
            if any(c["url"] == wh["url"] for c in collected):
                continue
            txt, eng = _scrape_url_best_engine(wh["url"], use_browser=use_browser)
            if not txt:
                txt = wh.get("snippet", "")
                eng = wh["engine"]
            if txt:
                collected.append({
                    "url": wh["url"],
                    "title": wh["title"],
                    "content": txt[:5500],
                    "lang": lang,
                    "engine": eng,
                })
                engines_hit.add(eng)

    # 4. Technical PDFs (downloaded to temp_dir and wiped after extraction)
    if include_pdfs:
        pdf_urls = _pdf_multilang_search(query, lang, max_pdfs=1)
        for idx, purl in enumerate(pdf_urls):
            pdf_file = lang_tmp / f"doc_{idx}.pdf"
            try:
                with httpx.Client(timeout=15.0, follow_redirects=True, headers=_BROWSER_HEADERS) as client:
                    r = client.get(purl)
                    if r.status_code == 200 and len(r.content) <= 12 * 1024 * 1024:
                        pdf_file.write_bytes(r.content)
                        ptxt = _extract_pdf_text(pdf_file, max_chars=7000)
                        if ptxt and not ptxt.startswith("[PDF "):
                            collected.append({
                                "url": purl,
                                "title": f"PDF ({lang.upper()})",
                                "content": ptxt,
                                "lang": lang,
                                "engine": "pdf-pypdf",
                            })
                            engines_hit.add("pdf-pypdf")
            except Exception:
                pass
            finally:
                pdf_file.unlink(missing_ok=True)

    # 5. YouTube multilingual transcripts
    if include_youtube:
        yt_urls = _youtube_multilang_search(query, lang, max_videos=1)
        for yurl in yt_urls:
            yt_txt = _extract_youtube_text(yurl, lang_tmp)
            if yt_txt and not yt_txt.startswith("[YouTube "):
                collected.append({
                    "url": yurl,
                    "title": f"YouTube ({lang.upper()})",
                    "content": yt_txt[:6000],
                    "lang": lang,
                    "engine": "youtube-ytdlp",
                })
                engines_hit.add("youtube-ytdlp")

    # 6. Zero-key OpenAlex open-knowledge fallback when DDG/Baidu/Wiki all return 0 (prevents rate-limit dead-ends)
    if not collected:
        try:
            oa_toks = [t.strip() for t in query.split() if len(t.strip()) >= 2]
            oa_candidates: list[str] = []
            if oa_toks:
                for cand in (
                    " ".join(oa_toks[:4]),
                    " ".join(oa_toks[:2]),
                    max(oa_toks, key=len),
                ):
                    if cand and cand not in oa_candidates:
                        oa_candidates.append(cand)
            with httpx.Client(timeout=12.0, follow_redirects=True, headers={"User-Agent": "ANDROMEDA-OS/2.1 (mailto:support@andromeda-os.com)"}) as oa_cl:
                for short_oa in oa_candidates:
                    oar = oa_cl.get("https://api.openalex.org/works", params={"search": short_oa, "per-page": 2})
                    if oar.status_code != 200:
                        continue
                    results = (oar.json().get("results") or [])[:2]
                    for w in results:
                        title = str(w.get("title") or "").strip()
                        doi = str(w.get("doi") or w.get("id") or "").strip()
                        yr = w.get("publication_year") or ""
                        inv = w.get("abstract_inverted_index") or {}
                        words: dict[int, str] = {}
                        for tok, idxs in (inv.items() if isinstance(inv, dict) else []):
                            for ix in (idxs or []):
                                words[int(ix)] = str(tok)
                        abst = " ".join(words[k] for k in sorted(words))[:2500]
                        if title and doi:
                            collected.append({
                                "url": doi,
                                "title": f"{title} ({yr})",
                                "snippet": abst[:300],
                                "content": abst or title,
                                "lang": lang,
                                "engine": "openalex",
                            })
                            engines_hit.add("openalex")
                    if collected:
                        break
        except Exception:
            pass

    return {"lang": lang, "query": query, "items": collected, "engines": sorted(engines_hit)}


def guaranteed_cleanup(temp_dir: Path) -> dict[str, Any]:
    """Delete temp_dir completely using jp-rust-engine + shutil.rmtree and report freed MB."""
    files_count = 0
    total_bytes = 0
    if temp_dir.exists():
        for p in temp_dir.rglob("*"):
            if p.is_file():
                files_count += 1
                try:
                    total_bytes += p.stat().st_size
                except Exception:
                    pass
    engine = "shutil"
    try:
        rep = rust_clean_temp(temp_dir)
        if isinstance(rep, dict):
            engine = str(rep.get("engine") or engine)
            files_count = max(files_count, int(rep.get("removed_files", 0) or 0))
            total_bytes = max(total_bytes, int(float(rep.get("freed_mb", 0.0) or 0.0) * 1024 * 1024))
    except Exception:
        pass
    try:
        shutil.rmtree(temp_dir, ignore_errors=True)
    except Exception:
        pass
    return {
        "removed_files": files_count,
        "freed_mb": round(total_bytes / (1024.0 * 1024.0), 4),
        "temp_dir_deleted": not temp_dir.exists(),
        "engine": engine,
    }


def run_multilingual_research(
    topic: str,
    target_language: str = "es",
    search_languages: list[str] | None = None,
    include_web: bool = True,
    include_baidu: bool = True,
    include_youtube: bool = True,
    include_pdfs: bool = True,
    use_browser: bool = True,
    max_per_lang: int = 3,
    extra_instructions: str = "",
    preferred_provider: str | None = None,
    preferred_model: str | None = None,
    category: str = "multilingual-research",
    target_bots: list[str] | None = None,
    target_group: str = "",
) -> dict[str, Any]:
    """Run exhaustive parallel multilingual research, translate to user's language, synthesize SKILL.md, and clean temp."""
    clean_topic = (topic or "").strip()
    if not clean_topic:
        return {"ok": False, "error": "Tema vacío"}

    t_lang = normalize_lang_code(target_language, "es")
    langs = [normalize_lang_code(x) for x in (search_languages or DEFAULT_SEARCH_LANGUAGES)]
    langs = [l for l in dict.fromkeys(langs) if l in SUPPORTED_LANGUAGES]
    if not langs:
        langs = ["es", "en", "zh", "fr"]

    job_token = uuid.uuid4().hex[:10]
    temp_dir = RESEARCH_TMP_ROOT / f"ml_{job_token}"
    temp_dir.mkdir(parents=True, exist_ok=True)

    result: dict[str, Any] = {}
    try:
        queries = translate_queries_multilingual(clean_topic, langs)

        from freefall.persistent_swarm_queue import run_parallel_tasks

        def _worker(task: dict[str, Any]) -> dict[str, Any]:
            lg = str(task["lang"])
            return _harvest_single_language(
                lang=lg,
                query=str(task["query"]),
                temp_dir=temp_dir,
                include_web=include_web,
                include_baidu=include_baidu,
                include_youtube=include_youtube,
                include_pdfs=include_pdfs,
                use_browser=use_browser,
                max_per_lang=max(1, min(4, int(max_per_lang))),
            )

        swarm = run_parallel_tasks(
            kind="multilingual_research",
            title=f"Multilingual: {clean_topic[:70]}",
            tasks=[{"lang": l, "query": queries[l], "role": f"lang-{l}"} for l in langs],
            worker_fn=_worker,
            job_id=f"ml_{job_token}",
            max_workers=min(5, len(langs)),
            max_retries=1,
            ram_limit_mb=1536,
        )

        all_items: list[dict[str, Any]] = []
        sources_by_lang: dict[str, int] = {l: 0 for l in langs}
        engines_used: set[str] = set()
        for tinfo in swarm.get("tasks") or []:
            out = tinfo.get("output") or {}
            if tinfo.get("status") == "completed" and isinstance(out, dict):
                lg = str(out.get("lang") or "")
                for item in out.get("items") or []:
                    all_items.append(item)
                    if lg in sources_by_lang:
                        sources_by_lang[lg] += 1
                    else:
                        sources_by_lang[lg] = 1
                for eng in out.get("engines") or []:
                    engines_used.add(str(eng))

        sources_list = [f"[{it['lang'].upper()}·{it['engine']}] {it['url']}" for it in all_items]
        chunks: list[str] = []
        for it in all_items:
            chunks.append(
                f"### FUENTE [{it['lang'].upper()} | {it['engine']}] — {it['title']}\n"
                f"URL: {it['url']}\n{it['content'][:3200]}"
            )

        if not chunks:
            chunks.append(
                f"No hubo resultados externos accesibles para '{clean_topic}'. "
                f"Consultas multilingües preparadas: {json.dumps(queries, ensure_ascii=False)}. "
                "Genera un playbook profesional accionable con los mejores estándares globales conocidos."
            )
            sources_list.append(f"llm-multilingual:{clean_topic}")
            engines_used.add("llm-knowledge")

        extra = (
            f"Idiomas consultados: {', '.join(f'{l.upper()} ({queries[l]})' for l in langs)}. "
            "Incluye obligatoriamente una sección con tabla 'Fuentes Multilingües Consultadas' (idioma original, motor y URL) "
            "y traduce TODO el conocimiento encontrado al idioma destino."
        )
        if extra_instructions:
            extra = extra + "\n" + extra_instructions

        synth = synthesize_skill_with_llm(
            "\n\n".join(chunks),
            topic_hint=clean_topic,
            sources_summary=sources_list[:20],
            target_language=t_lang,
            preferred_provider=preferred_provider,
            preferred_model=preferred_model,
            category=category,
            extra_instructions=extra,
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
            "targetLanguage": t_lang,
            "languagesSearched": langs,
            "translatedQueries": queries,
            "sourcesByLanguage": sources_by_lang,
            "enginesUsed": sorted(engines_used),
            "engineUsed": "blood-browser+rust" if find_blood_browser() and find_rust_engine() else ("blood-browser" if find_blood_browser() else ("jp-rust-engine" if find_rust_engine() else "python-httpx")),
            "skillSlug": synth["slug"],
            "skillPath": str(sk_file),
            "llmUsed": synth["llmUsed"],
            "sourcesAnalyzed": len(sources_list),
            "sources": sources_list[:30],
            "preview": synth["markdown"][:2500],
            "markdown": synth["markdown"],
            "injection": injection,
            "swarmJobId": swarm.get("jobId"),
        }
    finally:
        cleanup_report = guaranteed_cleanup(temp_dir)

    result["cleanup"] = cleanup_report
    return result

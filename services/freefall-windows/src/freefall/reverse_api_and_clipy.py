"""JP AI HARNESS — Reverse API Engineer + Clipy Timestamp Video Q&A.

Inspired by:
1. kalil0321/reverse-api-engineer (7.6k stars): Intercepts live XHR/fetch/JSON backend
   requests of any website via Playwright and auto-generates a typed Python API client.
2. clipy-recorder/clipy-cli: AI-native screen/video transcript & exact timestamp Q&A
   for YouTube/video links + @clipy/cli wrapper.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

from freefall.autonomous_executor import (
    DOWNLOADS_DIR,
    YOUTUBE_DIR,
    _ensure_yt_dlp,
    _load_deepseek_key,
)

REVERSE_API_DIR = DOWNLOADS_DIR / "reverse-apis"

NOISE_DOMAINS = (
    "google-analytics.com",
    "googletagmanager.com",
    "doubleclick.net",
    "facebook.net",
    "hotjar.com",
    "sentry.io",
    "segment.io",
    "clarity.ms",
)


def reverse_api_capture(
    url: str,
    goal: str = "Extraer los endpoints principales de datos y generar un cliente Python limpio",
    wait_seconds: int = 4,
) -> dict[str, Any]:
    """Browse a target URL with Playwright, capture JSON/XHR/GraphQL backend requests,
    and generate a clean typed Python API client saved to downloads/reverse-apis/."""
    target = str(url or "").strip()
    if not (target.startswith("http://") or target.startswith("https://")):
        return {"ok": False, "error": "URL inválida (debe iniciar con http:// o https://)."}

    try:
        from playwright.sync_api import sync_playwright  # type: ignore
    except Exception as exc:
        return {"ok": False, "error": f"Playwright no disponible: {exc}"}

    REVERSE_API_DIR.mkdir(parents=True, exist_ok=True)
    host = re.sub(r"[^a-zA-Z0-9_-]", "_", urllib.parse.urlparse(target).netloc or "site")
    captured: list[dict[str, Any]] = []

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
                )
            )
            page = context.new_page()

            def on_response(resp) -> None:
                try:
                    req = resp.request
                    rtype = req.resource_type
                    rurl = resp.url
                    ct = (resp.headers.get("content-type") or "").lower()
                    if any(nd in rurl for nd in NOISE_DOMAINS):
                        return
                    if rtype in ("xhr", "fetch") or "application/json" in ct:
                        body_preview = ""
                        try:
                            if "json" in ct or rtype in ("xhr", "fetch"):
                                body_preview = resp.text()[:1200]
                        except Exception:
                            pass
                        captured.append(
                            {
                                "method": req.method,
                                "url": rurl,
                                "status": resp.status,
                                "resourceType": rtype,
                                "contentType": ct,
                                "postData": (req.post_data or "")[:400] if req.post_data else None,
                                "responsePreview": body_preview,
                            }
                        )
                except Exception:
                    pass

            page.on("response", on_response)
            page.goto(target, wait_until="domcontentloaded", timeout=30000)
            page.wait_for_timeout(max(1500, min(10000, int(wait_seconds or 4) * 1000)))
            # Scroll slightly to trigger lazy API calls
            try:
                page.evaluate("window.scrollBy(0, 600)")
                page.wait_for_timeout(1200)
            except Exception:
                pass
            page_title = page.title()
            browser.close()
    except Exception as exc:
        return {"ok": False, "error": f"Error navegando {target}: {exc}"}

    # Deduplicate by method + path
    seen: set[str] = set()
    unique_calls: list[dict[str, Any]] = []
    for c in captured:
        key = f"{c['method']} {c['url'].split('?')[0]}"
        if key not in seen:
            seen.add(key)
            unique_calls.append(c)

    # Save raw HAR-like capture
    ts = time.strftime("%Y%m%d-%H%M%S")
    capture_file = REVERSE_API_DIR / f"{host}_{ts}_capture.json"
    capture_file.write_text(json.dumps(unique_calls[:40], indent=2, ensure_ascii=False), encoding="utf-8")

    # Generate typed Python API client via DeepSeek (or deterministic fallback)
    client_code = ""
    ds_key = _load_deepseek_key()
    if ds_key:
        summary_json = json.dumps(unique_calls[:15], indent=2, ensure_ascii=False)[:10000]
        prompt = (
            f"Sitio analizado: {target} (título: {page_title})\n"
            f"Objetivo del usuario: {goal}\n\n"
            f"Peticiones XHR/Fetch/JSON capturadas detrás de escena:\n{summary_json}\n\n"
            "Genera un cliente Python limpio, tipado y listo para usar usando `httpx` (en un único bloque ```python ... ```). "
            "Si el sitio no disparó llamadas JSON separadas (p. ej. HTML renderizado en servidor), crea un cliente híbrido con `httpx` + `BeautifulSoup` que cumpla el objetivo."
        )
        payload = json.dumps(
            {
                "model": "deepseek-chat",
                "messages": [
                    {
                        "role": "system",
                        "content": "Eres Reverse API Engineer. Generas clientes API Python limpios, tipados y ejecutables sin dependencias innecesarias.",
                    },
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0.2,
                "max_tokens": 1800,
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            "https://api.deepseek.com/v1/chat/completions",
            data=payload,
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {ds_key}"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=45) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                reply = ((((data.get("choices") or [{}])[0]).get("message") or {}).get("content") or "").strip()
                m = re.search(r"```(?:python)?\n([\s\S]*?)```", reply)
                client_code = (m.group(1) if m else reply).strip()
        except Exception:
            pass

    if not client_code:
        client_code = (
            f'"""Auto-generated client for {target}."""\n'
            "import httpx\n\n"
            f"BASE_URL = {target!r}\n\n"
            "def fetch_endpoints() -> list[str]:\n"
            f"    return {[c['url'] for c in unique_calls[:10]]!r}\n"
        )

    client_file = REVERSE_API_DIR / f"{host}_client.py"
    client_file.write_text(client_code + "\n", encoding="utf-8")

    return {
        "ok": True,
        "url": target,
        "pageTitle": page_title,
        "capturedCount": len(unique_calls),
        "endpoints": [{"method": c["method"], "status": c["status"], "url": c["url"]} for c in unique_calls[:20]],
        "captureFile": str(capture_file),
        "clientFile": str(client_file),
        "clientPreview": client_code[:2000],
    }


def _parse_vtt_with_timestamps(vtt_text: str) -> list[dict[str, str]]:
    """Extract timestamped cues `[MM:SS] text` from a VTT subtitle file."""
    cues: list[dict[str, str]] = []
    cur_ts = ""
    buf: list[str] = []
    last_text = ""

    def _flush() -> None:
        nonlocal last_text
        if not cur_ts or not buf:
            return
        txt = re.sub(r"<[^>]+>", "", " ".join(buf))
        txt = re.sub(r"\s+", " ", txt).strip()
        if txt and txt != last_text:
            cues.append({"ts": cur_ts, "text": txt})
            last_text = txt

    for raw in vtt_text.splitlines():
        line = raw.strip()
        m = re.match(r"^(?:\d+:)?(\d{2}:\d{2})\.\d+\s+-->", line)
        if m:
            _flush()
            cur_ts = m.group(1)
            buf = []
        elif not line:
            _flush()
            buf = []
        elif not line.startswith(("WEBVTT", "Kind:", "Language:", "NOTE")) and not re.fullmatch(r"\d+", line):
            buf.append(line)
    _flush()
    return cues


def clipy_youtube_timestamp_qa(url: str, question: str) -> dict[str, Any]:
    """Clipy-style YouTube Q&A: extracts timestamped transcript and answers with exact [MM:SS] citations."""
    clean_url = str(url or "").strip()
    clean_q = str(question or "").strip()
    if not clean_url:
        return {"ok": False, "error": "Pega la URL de YouTube."}
    if not clean_q:
        clean_q = "Resume los puntos clave del video con el minuto exacto de cada uno."
    if not _ensure_yt_dlp():
        return {"ok": False, "error": "No se pudo cargar yt-dlp."}

    import yt_dlp  # type: ignore

    YOUTUBE_DIR.mkdir(parents=True, exist_ok=True)
    title = ""
    vid = ""
    try:
        with yt_dlp.YoutubeDL({"quiet": True, "no_warnings": True, "skip_download": True}) as ydl:
            info = ydl.extract_info(clean_url, download=False)
            vid = str((info or {}).get("id") or "video")
            title = str((info or {}).get("title") or vid)
    except Exception as exc:
        return {"ok": False, "error": f"Error leyendo metadata de YouTube: {exc}"}

    vtt_existing = sorted(YOUTUBE_DIR.glob(f"{vid}*.vtt"))
    if not vtt_existing:
        sub_base = YOUTUBE_DIR / vid
        for langs in (["es"], ["es-419", "es-ES"], ["en"]):
            if sorted(YOUTUBE_DIR.glob(f"{vid}*.vtt")):
                break
            try:
                with yt_dlp.YoutubeDL(
                    {
                        "quiet": True,
                        "no_warnings": True,
                        "skip_download": True,
                        "writesubtitles": True,
                        "writeautomaticsub": True,
                        "subtitleslangs": langs,
                        "subtitlesformat": "vtt",
                        "outtmpl": str(sub_base),
                    }
                ) as ydl:
                    ydl.download([clean_url])
            except Exception:
                pass
        vtt_existing = sorted(YOUTUBE_DIR.glob(f"{vid}*.vtt"))

    if not vtt_existing:
        return {"ok": False, "error": "No se encontraron subtítulos/transcripción para este video."}

    chosen = next((f for f in vtt_existing if ".es" in f.name.lower()), vtt_existing[0])
    cues = _parse_vtt_with_timestamps(chosen.read_text(encoding="utf-8", errors="ignore"))
    timeline = "\n".join(f"[{c['ts']}] {c['text']}" for c in cues)[:14000]

    ds_key = _load_deepseek_key()
    answer = timeline[:2000]
    if ds_key:
        payload = json.dumps(
            {
                "model": "deepseek-chat",
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            "Eres Clipy Video Q&A en JP AI HARNESS. Respondes preguntas sobre videos citando "
                            "SIEMPRE el minuto exacto `[MM:SS]` de cada dato o explicación según la transcripción."
                        ),
                    },
                    {
                        "role": "user",
                        "content": f"Video: {title} ({clean_url})\nPregunta: {clean_q}\n\nTranscripción con timestamps:\n{timeline}",
                    },
                ],
                "temperature": 0.2,
                "max_tokens": 1400,
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            "https://api.deepseek.com/v1/chat/completions",
            data=payload,
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {ds_key}"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=45) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                answer = ((((data.get("choices") or [{}])[0]).get("message") or {}).get("content") or "").strip() or answer
        except Exception:
            pass

    return {
        "ok": True,
        "videoId": vid,
        "title": title,
        "url": clean_url,
        "cuesCount": len(cues),
        "answer": answer,
    }


def get_clipy_and_reverse_api_status() -> dict[str, Any]:
    clipy_bin = shutil.which("clipy")
    clipy_ver = ""
    if clipy_bin:
        try:
            clipy_ver = subprocess.check_output([clipy_bin, "--version"], text=True, timeout=5).strip()
        except Exception:
            pass
    return {
        "ok": True,
        "clipyCliInstalled": bool(clipy_bin),
        "clipyVersion": clipy_ver,
        "reverseApiClientsDir": str(REVERSE_API_DIR),
        "playwrightReady": True,
    }

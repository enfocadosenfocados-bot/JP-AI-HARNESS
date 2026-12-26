"""ANDROMEDA OS — Video & YouTube Studio Engine.

Integrates:
- Local/VPS Video Languages & Repos (OpenMontage, Explainer-Video Three.js, Manim, Stickman Studio, NanoThumbnail/TopCTR)
- Neural Voiceovers (edge-tts — $0 cost, natural Spanish/English voices)
- Real MP4 Rendering (FFmpeg 16:9 YouTube & 9:16 Shorts with title overlay & audio track)
- fal.ai API Connector (Kling Video, Wan 2.1, Flux Image, Talking Avatars / Lipsync) reading FAL_KEY from Andromeda Vault
"""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import subprocess
import uuid
from pathlib import Path
from typing import Any

import httpx

from freefall.andromeda_enterprise import audit_record
from freefall.model_router_catalog import _resolve_key, call_llm_with_model
from freefall.skill_learner import REPO_ROOT, _slugify


VIDEO_OUT_DIR = REPO_ROOT / "downloads" / "andromeda_videos"
REPOS_YOUTUBE_DIR = REPO_ROOT.parent / "repos-youtube"

VIDEO_ENGINES = [
    {"id": "openmontage", "name": "OpenMontage (Edición Programática & Timelines)", "folder": "OpenMontage"},
    {"id": "explainer-3d", "name": "Explainer Video 3D (Three.js / Canvas)", "folder": "explainer-video"},
    {"id": "manim", "name": "Manim Generator (Videos Matemáticos / Técnicos)", "folder": "manim-generator"},
    {"id": "stickman", "name": "Stickman Studio (Animación Viral)", "folder": "Stickman-Studio"},
    {"id": "nanothumbnail", "name": "NanoThumbnail & TopCTR (Miniaturas Alto CTR)", "folder": "NanoThumbnail"},
    {"id": "ffmpeg", "name": "FFmpeg Native Renderer (1080p 16:9 & 9:16)", "folder": ""},
    {"id": "fal-ai", "name": "fal.ai Cloud (Kling, Wan, Flux & Talking Avatars)", "folder": ""},
]

FAL_MODELS = {
    "kling-video": "fal-ai/kling-video/v1.6/standard/text-to-video",
    "wan-video": "fal-ai/wan/v2.1/1.3b/text-to-video",
    "flux-thumbnail": "fal-ai/flux/schnell",
    "talking-avatar": "fal-ai/sadtalker",
}


def get_video_studio_status() -> dict[str, Any]:
    VIDEO_OUT_DIR.mkdir(parents=True, exist_ok=True)
    ffmpeg_ok = bool(shutil.which("ffmpeg"))
    edge_tts_ok = False
    try:
        import edge_tts  # type: ignore  # noqa: F401

        edge_tts_ok = True
    except Exception:
        pass
    fal_key = _resolve_key("FAL_KEY", "fal")
    engines = []
    for e in VIDEO_ENGINES:
        ready = False
        if e["id"] == "ffmpeg":
            ready = ffmpeg_ok
        elif e["id"] == "fal-ai":
            ready = bool(fal_key)
        elif e["folder"]:
            ready = (REPOS_YOUTUBE_DIR / e["folder"]).exists() or (REPO_ROOT / "downloads" / "auto-tools" / e["folder"]).exists()
        engines.append({**e, "ready": ready, "installed": ready})

    recent = [
        {"name": p.name, "filename": p.name, "sizeKb": round(p.stat().st_size / 1024, 1), "downloadUrl": f"/video/download/{p.name}"}
        for p in sorted(VIDEO_OUT_DIR.glob("*"), key=lambda x: x.stat().st_mtime, reverse=True)[:12]
        if p.is_file()
    ]
    return {
        "ok": True,
        "ffmpegReady": ffmpeg_ok,
        "edgeTtsReady": edge_tts_ok,
        "ffmpeg": ffmpeg_ok,
        "edgeTts": edge_tts_ok,
        "falConfigured": bool(fal_key),
        "falKeyConfigured": bool(fal_key),
        "engines": engines,
        "falModels": list(FAL_MODELS.keys()),
        "recentOutputs": recent,
        "renders": recent,
    }


def generate_youtube_package(
    topic: str,
    format_type: str = "16:9",
    style: str = "documental",
    model_id: str = "auto",
    video_format: str | None = None,
) -> dict[str, Any]:
    fmt = video_format or format_type or "16:9"
    clean = (topic or "").strip()
    if not clean:
        return {"ok": False, "error": "Escribe el tema del video."}
    sys_p = (
        "Eres el Director Creativo de ANDROMEDA Video & YouTube Studio. "
        "Genera un paquete completo de producción en español con: "
        "1) 3 Títulos de alto CTR + concepto de Thumbnail, "
        "2) Hook irresistible (primeros 15 segundos), "
        "3) Guión hablado listo para narrar (sin acotaciones raras), "
        "4) Lista de escenas / B-roll / comandos para OpenMontage / fal.ai, "
        "5) Descripción SEO + capítulos."
    )
    llm_used, script = call_llm_with_model(
        sys_p,
        f"Tema: {clean}\nFormato: {fmt}\nEstilo visual: {style}",
        model_id=model_id,
    )
    audit_record("VIDEO-STUDIO", "VIDEO-STUDIO", "video.script", "ok", f"Guión YouTube generado ({fmt}): {clean[:60]}")
    return {"ok": True, "topic": clean, "format": fmt, "style": style, "llmUsed": llm_used, "package": script}


def generate_voiceover_mp3(text: str, voice: str = "es-MX-DaliaNeural", filename_hint: str = "voiceover") -> dict[str, Any]:
    clean = (text or "").strip()
    if not clean:
        return {"ok": False, "error": "Escribe el texto para narrar."}
    VIDEO_OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_name = f"{_slugify(filename_hint)[:28]}_{uuid.uuid4().hex[:6]}.mp3"
    out_path = VIDEO_OUT_DIR / out_name
    try:
        import edge_tts  # type: ignore

        async def _run() -> None:
            comm = edge_tts.Communicate(clean[:3500], voice=voice)
            await comm.save(str(out_path))

        asyncio.run(_run())
        return {
            "ok": True,
            "voice": voice,
            "filename": out_name,
            "path": str(out_path),
            "sizeKb": round(out_path.stat().st_size / 1024, 1),
            "downloadUrl": f"/video/download/{out_name}",
        }
    except Exception as exc:
        return {"ok": False, "error": f"Error generando voiceover con edge-tts: {exc}"}


def render_quick_mp4(
    title: str,
    narration_text: str = "",
    aspect: str = "16:9",
    voice: str = "es-MX-DaliaNeural",
    script_text: str | None = None,
    aspect_ratio: str | None = None,
    bg_color: str = "#0b1120",
) -> dict[str, Any]:
    """Generate a real MP4 video with neural edge-tts voiceover + FFmpeg cosmic dark-mode visual."""
    if not shutil.which("ffmpeg"):
        return {"ok": False, "error": "FFmpeg no está instalado en el sistema."}

    final_text = (script_text if script_text is not None else narration_text) or title
    final_aspect = aspect_ratio or aspect or "16:9"
    vo = generate_voiceover_mp3(final_text, voice=voice, filename_hint=title or "video")
    if not vo.get("ok"):
        return vo

    VIDEO_OUT_DIR.mkdir(parents=True, exist_ok=True)
    mp4_name = f"{_slugify(title or 'andromeda-video')[:28]}_{uuid.uuid4().hex[:6]}.mp4"
    mp4_path = VIDEO_OUT_DIR / mp4_name
    size = "1080x1920" if final_aspect == "9:16" else "1280x720"
    safe_title = (title or "ANDROMEDA VIDEO STUDIO").replace(":", " ").replace("'", "").replace('"', "")[:56]

    cmd = [
        "ffmpeg",
        "-y",
        "-f",
        "lavfi",
        "-i",
        f"color=c=#070b16:s={size}:r=30",
        "-i",
        vo["path"],
        "-vf",
        f"drawbox=x=40:y=40:w=iw-80:h=ih-80:color=#38bdf8@0.35:t=4,drawtext=text='{safe_title}':fontcolor=white:fontsize=44:x=(w-text_w)/2:y=(h-text_h)/2",
        "-c:v",
        "libx264",
        "-tune",
        "stillimage",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-shortest",
        str(mp4_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
    if proc.returncode != 0 or not mp4_path.exists():
        # Retry without drawtext in case fontconfig is minimal
        cmd_fallback = [
            "ffmpeg", "-y", "-f", "lavfi", "-i", f"color=c=#070b16:s={size}:r=30",
            "-i", vo["path"], "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(mp4_path),
        ]
        proc2 = subprocess.run(cmd_fallback, capture_output=True, text=True, timeout=90)
        if proc2.returncode != 0 or not mp4_path.exists():
            return {"ok": False, "error": f"FFmpeg error: {(proc2.stderr or proc.stderr)[-400:]}"}

    audit_record("VIDEO-STUDIO", "VIDEO-STUDIO", "video.render_mp4", "ok", f"MP4 renderizado ({aspect}): {mp4_name}")
    return {
        "ok": True,
        "filename": mp4_name,
        "aspect": aspect,
        "path": str(mp4_path),
        "sizeKb": round(mp4_path.stat().st_size / 1024, 1),
        "downloadUrl": f"/video/download/{mp4_name}",
        "audioDownloadUrl": vo["downloadUrl"],
    }


def run_fal_ai_generation(model_alias: str, prompt: str, extra_params: dict[str, Any] | None = None) -> dict[str, Any]:
    """Call fal.ai queue API (Kling, Wan, Flux, Talking Avatars) using FAL_KEY from Andromeda Vault or ENV."""
    fal_key = _resolve_key("FAL_KEY", "fal")
    if not fal_key:
        return {
            "ok": False,
            "error": "Falta FAL_KEY. Guárdala cifrada en Enterprise → Vault AES-256 con servicio 'fal' y clave 'FAL_KEY'.",
        }
    model_path = FAL_MODELS.get(model_alias, model_alias)
    payload = {"prompt": prompt, **(extra_params or {})}
    try:
        with httpx.Client(timeout=45.0) as client:
            r = client.post(
                f"https://queue.fal.run/{model_path}",
                headers={"Authorization": f"Key {fal_key}", "Content-Type": "application/json"},
                json=payload,
            )
            data = r.json() if r.headers.get("content-type", "").startswith("application/json") else {"raw": r.text}
            ok = 200 <= r.status_code < 300
            audit_record("VIDEO-STUDIO", "VIDEO-STUDIO", "video.fal_ai", "ok" if ok else "error", f"fal.ai {model_alias}: HTTP {r.status_code}")
            return {"ok": ok, "statusCode": r.status_code, "model": model_path, "response": data}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}

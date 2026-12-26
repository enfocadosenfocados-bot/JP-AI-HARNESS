"""ANDROMEDA OS — Voice & Audio Engine (SYSTRAN/faster-whisper STT + rany2/edge-tts TTS).

Enables voice commands and audio messages across Guía Maestro, Power Suite, and Mobile PWA,
running 100% locally/on-VPS at $0 API cost.
"""

from __future__ import annotations

import asyncio
import base64
import importlib.util
import os
import re
import shutil
import subprocess
import tempfile
import threading
import uuid
from pathlib import Path
from typing import Any

from freefall.skill_learner import REPO_ROOT


VOICE_OUT_DIR = REPO_ROOT / "downloads" / "andromeda_voice"
_WHISPER_LOCK = threading.Lock()
_WHISPER_MODEL: Any = None


def get_voice_status() -> dict[str, Any]:
    has_whisper = importlib.util.find_spec("faster_whisper") is not None
    has_edge_tts = importlib.util.find_spec("edge_tts") is not None
    has_ffmpeg = bool(shutil.which("ffmpeg"))
    return {
        "ok": True,
        "sttAvailable": has_whisper,
        "sttEngine": "SYSTRAN/faster-whisper (CPU int8)" if has_whisper else "unavailable",
        "ttsAvailable": has_edge_tts,
        "ttsEngine": "rany2/edge-tts (Neural $0)" if has_edge_tts else "unavailable",
        "ffmpegAvailable": has_ffmpeg,
        "defaultVoices": [
            {"id": "es-CO-SalomeNeural", "label": "Español Colombia — Salomé (F)"},
            {"id": "es-CO-GonzaloNeural", "label": "Español Colombia — Gonzalo (M)"},
            {"id": "es-MX-DaliaNeural", "label": "Español México — Dalia (F)"},
            {"id": "es-ES-AlvaroNeural", "label": "Español España — Álvaro (M)"},
            {"id": "en-US-AndrewNeural", "label": "English US — Andrew (M)"},
            {"id": "en-US-AriaNeural", "label": "English US — Aria (F)"},
        ],
    }


def _get_whisper_model() -> Any:
    global _WHISPER_MODEL
    with _WHISPER_LOCK:
        if _WHISPER_MODEL is None:
            from faster_whisper import WhisperModel  # type: ignore

            model_size = os.getenv("ANDROMEDA_WHISPER_MODEL", "tiny").strip() or "tiny"
            _WHISPER_MODEL = WhisperModel(model_size, device="cpu", compute_type="int8")
        return _WHISPER_MODEL


def transcribe_audio_base64(
    audio_b64: str,
    filename: str = "audio.webm",
    language: str = "es",
) -> dict[str, Any]:
    """Decode base64 audio (webm/mp3/wav/ogg/m4a) and transcribe locally with faster-whisper."""
    if not audio_b64 or not str(audio_b64).strip():
        return {"ok": False, "error": "No se recibió audio para transcribir."}

    raw_b64 = str(audio_b64).strip()
    if "," in raw_b64 and raw_b64.startswith("data:"):
        raw_b64 = raw_b64.split(",", 1)[1]

    try:
        audio_bytes = base64.b64decode(raw_b64)
    except Exception as exc:
        return {"ok": False, "error": f"Audio base64 inválido: {exc}"}

    if len(audio_bytes) < 100:
        return {"ok": False, "error": "El archivo de audio está vacío o es demasiado corto."}

    ext = Path(filename or "audio.webm").suffix or ".webm"
    tmp_dir = Path(tempfile.mkdtemp(prefix="andromeda_stt_"))
    try:
        in_path = tmp_dir / f"input{ext}"
        in_path.write_bytes(audio_bytes)

        wav_path = tmp_dir / "audio_16k.wav"
        ffmpeg_bin = shutil.which("ffmpeg")
        target_path = in_path
        if ffmpeg_bin:
            proc = subprocess.run(
                [ffmpeg_bin, "-y", "-i", str(in_path), "-ar", "16000", "-ac", "1", "-c:a", "pcm_s16le", str(wav_path)],
                capture_output=True,
                text=True,
                timeout=45,
            )
            if proc.returncode == 0 and wav_path.exists() and wav_path.stat().st_size > 100:
                target_path = wav_path

        if importlib.util.find_spec("faster_whisper") is None:
            return {
                "ok": False,
                "error": "faster-whisper no está instalado todavía. Ejecuta: uv pip install faster-whisper",
            }

        model = _get_whisper_model()
        lang_arg = (language or "").strip().lower() or None
        if lang_arg == "auto":
            lang_arg = None

        # Read 16kHz mono PCM WAV directly via stdlib wave + numpy (avoids PyAV version mismatches)
        audio_input: Any = str(target_path)
        if target_path.suffix.lower() == ".wav":
            import wave
            import numpy as np  # type: ignore

            with wave.open(str(target_path), "rb") as wf:
                frames = wf.readframes(wf.getnframes())
            audio_input = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0

        segments, info = model.transcribe(audio_input, language=lang_arg, beam_size=1, vad_filter=False)
        text = " ".join(seg.text.strip() for seg in segments).strip()
        return {
            "ok": True,
            "text": text,
            "language": getattr(info, "language", lang_arg or "es"),
            "duration": round(float(getattr(info, "duration", 0.0) or 0.0), 2),
            "engine": "faster-whisper",
        }
    except Exception as exc:
        return {"ok": False, "error": f"Error transcribiendo audio: {exc}"}
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def _clean_for_tts(text: str) -> str:
    s = re.sub(r"[#*`_~>\[\]\(\)]", " ", str(text or ""))
    s = re.sub(r"https?://\S+", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s[:480]


def synthesize_speech_base64(
    text: str,
    voice: str = "es-CO-SalomeNeural",
) -> dict[str, Any]:
    """Synthesize neural speech MP3 with edge-tts ($0) and return base64 data URI."""
    clean = _clean_for_tts(text)
    if not clean:
        return {"ok": False, "error": "Escribe el texto a sintetizar."}
    if importlib.util.find_spec("edge_tts") is None:
        return {"ok": False, "error": "edge-tts no está instalado. Ejecuta: uv pip install edge-tts"}

    VOICE_OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = VOICE_OUT_DIR / f"tts_{uuid.uuid4().hex[:8]}.mp3"
    chosen_voice = (voice or "es-CO-SalomeNeural").strip()

    async def _gen() -> None:
        import edge_tts  # type: ignore

        comm = edge_tts.Communicate(clean, chosen_voice)
        await comm.save(str(out_path))

    try:
        try:
            asyncio.run(_gen())
        except RuntimeError:
            loop = asyncio.new_event_loop()
            try:
                loop.run_until_complete(_gen())
            finally:
                loop.close()
        raw = out_path.read_bytes()
        b64 = base64.b64encode(raw).decode("ascii")
        # Keep voice folder clean (only last 20 clips)
        clips = sorted(VOICE_OUT_DIR.glob("tts_*.mp3"), key=lambda p: p.stat().st_mtime, reverse=True)
        for old in clips[20:]:
            try:
                old.unlink()
            except Exception:
                pass
        return {
            "ok": True,
            "voice": chosen_voice,
            "bytes": len(raw),
            "audioDataUri": f"data:audio/mpeg;base64,{b64}",
            "audioBase64": b64,
        }
    except Exception as exc:
        return {"ok": False, "error": f"Error sintetizando voz: {exc}"}


def run_voice_command(
    audio_b64: str,
    filename: str = "audio.webm",
    language: str = "es",
    model_id: str = "auto",
    speak_reply: bool = True,
    voice: str = "es-CO-SalomeNeural",
) -> dict[str, Any]:
    """End-to-end voice command: Audio -> faster-whisper STT -> Guía Maestro -> edge-tts audio reply."""
    from freefall.andromeda_guide import guide_chat

    stt = transcribe_audio_base64(audio_b64, filename=filename, language=language)
    if not stt.get("ok"):
        return stt

    transcript = str(stt.get("text") or "").strip()
    if not transcript:
        return {"ok": False, "error": "No se detectó voz clara en el audio. Intenta hablar más cerca del micrófono."}

    guide_res = guide_chat(transcript, model_id=model_id)
    msgs = ((guide_res.get("state") or {}).get("messages") or [])
    last_reply = ""
    for m in reversed(msgs):
        if m.get("role") == "assistant":
            last_reply = str(m.get("text") or "")
            break

    tts_res: dict[str, Any] = {}
    if speak_reply and last_reply:
        tts_res = synthesize_speech_base64(last_reply, voice=voice)

    return {
        "ok": bool(guide_res.get("ok")),
        "transcript": transcript,
        "language": stt.get("language"),
        "llmUsed": guide_res.get("llmUsed"),
        "reply": last_reply,
        "state": guide_res.get("state"),
        "audioDataUri": tts_res.get("audioDataUri", ""),
    }

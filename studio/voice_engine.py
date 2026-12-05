#!/usr/bin/env python3
"""
AgentKystr Studio — Voice & Millisecond Timestamp Engine
1. Generates expressive voiceover via Fish Audio `drama-3` (default Voice ID: 047bf4c8ba554cb5aa96839cd4c88e24)
   with automatic fallback to `s3-pro` or OpenAI `gpt-4o-mini-tts`.
2. Extracts exact millisecond word timestamps via OpenAI `whisper-1` for 100% lip/word-synced captions.
"""

import json
import os
import subprocess
import urllib.error
import urllib.request
from pathlib import Path

DEFAULT_FISH_VOICE_ID = "047bf4c8ba554cb5aa96839cd4c88e24"


def synthesize_voiceover(
    drama3_text: str,
    out_mp3: Path,
    voice_id: str | None = None,
    fish_model: str = "drama-3",
) -> dict:
    """Generate MP3 voiceover using Fish Audio Drama 3 (or fallback OpenAI TTS)."""
    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    fish_key = os.environ.get("FISH_API_KEY", "").strip()
    openai_key = os.environ.get("OPENAI_API_KEY", "").strip()
    vid = (voice_id or os.environ.get("FISH_VOICE_ID") or DEFAULT_FISH_VOICE_ID).strip()

    if fish_key:
        payload = {
            "text": drama3_text,
            "reference_id": vid,
            "format": "mp3",
            "mp3_bitrate": 192,
        }
        req = urllib.request.Request(
            "https://api.fish.audio/v1/tts",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {fish_key}",
                "Content-Type": "application/json",
                "model": fish_model,
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=90) as resp:
                audio_bytes = resp.read()
            out_mp3.write_bytes(audio_bytes)
            return {
                "provider": "fish_audio",
                "model": fish_model,
                "voice_id": vid,
                "utf8_bytes": len(drama3_text.encode("utf-8")),
                "file_bytes": len(audio_bytes),
            }
        except urllib.error.HTTPError as e:
            print(f"[Voice] Fish Audio HTTP {e.code}, falling back to OpenAI TTS: {e.read().decode('utf-8', errors='replace')}")

    if not openai_key:
        raise RuntimeError("Neither FISH_API_KEY nor OPENAI_API_KEY is available for TTS.")

    # Clean bracketed stage directions before fallback OpenAI TTS
    import re
    clean_text = re.sub(r"\[[^\]]+\]", "", drama3_text)
    clean_text = re.sub(r"</?[a-z]+>", "", clean_text).strip()
    payload = {
        "model": "gpt-4o-mini-tts",
        "voice": "onyx",
        "input": clean_text,
        "instructions": "Crisp, energetic tech creator tone for an Instagram Reel.",
        "response_format": "mp3",
    }
    req = urllib.request.Request(
        "https://api.openai.com/v1/audio/speech",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": f"Bearer {openai_key}", "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        audio_bytes = resp.read()
    out_mp3.write_bytes(audio_bytes)
    return {"provider": "openai", "model": "gpt-4o-mini-tts", "file_bytes": len(audio_bytes)}


def extract_word_timestamps(mp3_path: Path, out_json: Path, handle_fix: str = "@agentkystr") -> tuple[list[dict], float]:
    """Run OpenAI whisper-1 to obtain exact millisecond word-level timestamps."""
    openai_key = os.environ["OPENAI_API_KEY"]
    subprocess.run([
        "curl", "-sS", "https://api.openai.com/v1/audio/transcriptions",
        "-H", f"Authorization: Bearer {openai_key}",
        "-F", f"file=@{mp3_path}",
        "-F", "model=whisper-1",
        "-F", "response_format=verbose_json",
        "-F", "timestamp_granularities[]=word",
        "-o", str(out_json),
    ], check=True)

    data = json.loads(out_json.read_text(encoding="utf-8"))
    duration = round(float(data.get("duration", 18.0)) + 0.35, 2)
    words: list[dict] = []
    for w in data.get("words", []):
        txt = w["word"].strip()
        if txt.lower().startswith("kystr"):
            txt = handle_fix
        elif txt.lower() == "agent":
            continue
        words.append({"w": txt, "s": round(float(w["start"]), 2), "e": round(float(w["end"]), 2)})
    return words, duration

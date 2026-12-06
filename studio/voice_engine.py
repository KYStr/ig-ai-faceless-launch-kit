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


def _apply_tempo(mp3_path: Path, speed: float) -> None:
    """Apply pitch-preserving FFmpeg atempo adjustment in-place so voiceover hits snappy Reel pacing."""
    if abs(speed - 1.0) < 0.01:
        return
    tmp_out = mp3_path.with_suffix(".tempo.mp3")
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error",
        "-i", str(mp3_path),
        "-filter:a", f"atempo={speed:.2f}",
        "-c:a", "libmp3lame", "-b:a", "192k",
        str(tmp_out),
    ], check=True)
    tmp_out.replace(mp3_path)


def synthesize_voiceover(
    drama3_text: str,
    out_mp3: Path,
    voice_id: str | None = None,
    fish_model: str = "drama-3",
    speed: float | None = None,
) -> dict:
    """Generate MP3 voiceover using Fish Audio Drama 3 (or fallback OpenAI TTS) with default 1.25x Reel pacing."""
    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    fish_key = os.environ.get("FISH_API_KEY", "").strip()
    openai_key = os.environ.get("OPENAI_API_KEY", "").strip()
    vid = (voice_id or os.environ.get("FISH_VOICE_ID") or DEFAULT_FISH_VOICE_ID).strip()
    tempo = float(speed if speed is not None else os.environ.get("VOICE_SPEED", "1.25"))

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
            _apply_tempo(out_mp3, tempo)
            return {
                "provider": "fish_audio",
                "model": fish_model,
                "voice_id": vid,
                "speed": tempo,
                "utf8_bytes": len(drama3_text.encode("utf-8")),
                "file_bytes": out_mp3.stat().st_size,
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
    _apply_tempo(out_mp3, tempo)
    return {"provider": "openai", "model": "gpt-4o-mini-tts", "speed": tempo, "file_bytes": out_mp3.stat().st_size}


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
    full_text = (data.get("text") or "").strip()
    raw_words = data.get("words", [])

    # Align Whisper's punctuated tokens back onto word timestamps
    import re
    punct_tokens = full_text.split()
    p_idx = 0

    words: list[dict] = []
    for w in raw_words:
        txt = w["word"].strip()
        if txt.lower().startswith("kystr"):
            txt = handle_fix
        elif txt.lower() == "agent":
            continue
        punct = ""
        norm_w = re.sub(r"[^a-z0-9]", "", txt.lower())
        # Look ahead up to 4 tokens in punctuated text to attach trailing punctuation
        for look in range(p_idx, min(p_idx + 4, len(punct_tokens))):
            tok = punct_tokens[look]
            norm_tok = re.sub(r"[^a-z0-9]", "", tok.lower())
            if norm_w and (norm_tok == norm_w or norm_tok.endswith(norm_w)):
                m = re.search(r"([.,;:!?—-]+)$", tok)
                if m:
                    punct = m.group(1)
                p_idx = look + 1
                break
        words.append({
            "w": txt + (punct if punct and not txt.endswith(punct) else ""),
            "s": round(float(w["start"]), 2),
            "e": round(float(w["end"]), 2),
        })
    return words, duration


DANGLING_END_WORDS = {
    "a", "an", "the", "and", "or", "but", "nor", "so", "yet",
    "to", "of", "in", "on", "at", "by", "for", "from", "with", "into", "onto",
    "as", "if", "that", "which", "who", "while", "when", "where", "than",
    "is", "are", "was", "were", "be", "been", "being", "will", "would", "can",
    "their", "our", "your", "its", "my", "his", "her", "this", "these", "those",
    "no", "not", "very", "more", "most", "post", "pre", "non", "anti", "us",
}


def build_caption_chunks(words: list[dict], max_words: int = 4, max_chars: int = 29) -> list[dict]:
    """
    Group word-level timestamps into natural, broadcast-quality subtitle chunks:
    - Always breaks at sentence/clause punctuation (. , ; : ? ! —) or voice pauses >= 0.30s
    - Never leaves dangling articles/prepositions/conjunctions/possessives at the end of a chunk
    - Keeps lines crisp (<= 4-5 words / <= 29-32 chars) for clean single-line mobile legibility
    """
    import re
    if not words:
        return []

    chunks: list[list[dict]] = []
    cur: list[dict] = []

    def cur_chars(items: list[dict]) -> int:
        return sum(len(x["w"]) for x in items) + max(0, len(items) - 1)

    def is_dangling(word_str: str) -> bool:
        clean = re.sub(r"[^a-z0-9']", "", word_str.lower())
        return clean in DANGLING_END_WORDS or clean.endswith("'s")

    for i, w in enumerate(words):
        cur.append(w)
        nxt = words[i + 1] if i + 1 < len(words) else None
        gap = (nxt["s"] - w["e"]) if nxt else 1.0
        ends_punct = bool(re.search(r"[.,;:!?—]$", w["w"]))

        should_break = False
        if nxt is None:
            should_break = True
        elif ends_punct or gap >= 0.30:
            should_break = True
        elif len(cur) >= max_words or cur_chars(cur) >= max_chars:
            if is_dangling(w["w"]) and len(cur) >= 3:
                dangling = cur.pop()
                chunks.append(cur)
                cur = [dangling]
                continue
            should_break = True
        elif len(cur) >= 2 and nxt is not None:
            nxt_clean = re.sub(r"[^a-z0-9']", "", nxt["w"].lower())
            if nxt_clean in {"and", "but", "while", "because", "that", "to", "for", "with", "of"} and (
                len(cur) + 2 > max_words or cur_chars(cur) + len(nxt["w"]) + 7 > max_chars
            ):
                should_break = True

        if should_break and cur:
            chunks.append(cur)
            cur = []

    if cur:
        chunks.append(cur)

    # Merge any tiny 1-word orphan chunk cleanly (only if result stays <= 32 chars and no hard sentence end)
    merged: list[list[dict]] = []
    for ch in chunks:
        if (
            len(ch) == 1
            and merged
            and not re.search(r"[.!?]$", merged[-1][-1]["w"])
            and cur_chars(merged[-1]) + 1 + len(ch[0]["w"]) <= 32
        ):
            merged[-1].extend(ch)
        else:
            merged.append(ch)

    result: list[dict] = []
    for idx, ch in enumerate(merged):
        start_t = ch[0]["s"]
        end_t = merged[idx + 1][0]["s"] if idx + 1 < len(merged) else round(ch[-1]["e"] + 0.45, 2)
        result.append({
            "s": start_t,
            "e": round(max(ch[-1]["e"], end_t), 2),
            "words": ch,
        })
    return result


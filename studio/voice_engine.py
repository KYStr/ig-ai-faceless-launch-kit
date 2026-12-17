#!/usr/bin/env python3
"""
AgentKystr Studio — Voice & Millisecond Timestamp Engine
1. Generates expressive voiceover via Fish Audio `s3-pro` (default Voice ID: 536d3a5e000945adb7038665781a4aca — Ethan)
   with automatic fallback to OpenAI `gpt-4o-mini-tts`.
2. Extracts exact millisecond word timestamps via OpenAI `whisper-1` for 100% lip/word-synced captions.
"""

import json
import os
import subprocess
import urllib.error
import urllib.request
from pathlib import Path

DEFAULT_FISH_VOICE_ID = "536d3a5e000945adb7038665781a4aca"  # Fish Official: Ethan (curious clear tech explainer) — Account #1 @agentkystr
FINANCE_MEMO_FISH_VOICE_ID = "b1b4f30bc0f04d1ea366f0c209a0ed5f"  # Fish Official: Deep warm authoritative male (~95Hz) — Account #2 @capitalmemo
HEALTH_BIOMECH_FISH_VOICE_ID = "a66157c89b19428d98fe4db9bba3431a"  # Fish Voice: justyap (clear young US creator/coach) — Account #3 @biomechlab
RELATIONSHIP_FISH_VOICE_ID = "cbc3add1f54546e6a4a1964bacb8b122"  # Fish Official: Naomi (warm US female, ~205-210Hz) — Account #4 @securepatterns
RELATIONSHIP_MALE_FISH_VOICE_ID = "b1b4f30bc0f04d1ea366f0c209a0ed5f"  # Fish Official: Deep warm cinematic male (~95Hz) — Account #4 @securepatterns
RELATIONSHIP_STORY_FISH_VOICE_ID = RELATIONSHIP_FISH_VOICE_ID  # Account #4 Line 3 stays Naomi (+ Male duet)

VOICE_PROFILES = {
    "ai_tech": {
        "voice_id": DEFAULT_FISH_VOICE_ID,
        "speed": 1.12,
        "fish_model": "s3-pro",
        "openai_voice": "onyx",
        "openai_instructions": "Crisp, energetic tech creator tone for an Instagram Reel.",
    },
    "finance_memo": {
        "voice_id": FINANCE_MEMO_FISH_VOICE_ID,
        "speed": 1.00,
        "fish_model": "s3-pro",
        "openai_voice": "onyx",
        "openai_instructions": "Calm, authoritative, composed private-bank wealth advisor delivering clear actionable financial memos with measured pauses.",
    },
    "health_biomech": {
        "voice_id": HEALTH_BIOMECH_FISH_VOICE_ID,
        "speed": 1.00,
        "fish_model": "s3-pro",
        "openai_voice": "onyx",
        "openai_instructions": "Calm, crisp, authoritative sports-science and biomechanics coach explaining anatomy clearly for an Instagram Reel. Measured, confident pacing — articulate and never rushed.",
    },
    "relationship": {
        "voice_id": RELATIONSHIP_FISH_VOICE_ID,
        "speed": 1.00,
        "fish_model": "s3-pro",
        "openai_voice": "sage",
        "openai_instructions": "Warm, softly voiced, deeply grounded female relationship mentor telling an intimate late-night story with unhurried pauses.",
    },
    "relationship_story": {
        "voice_id": [RELATIONSHIP_FISH_VOICE_ID, RELATIONSHIP_MALE_FISH_VOICE_ID],
        "speed": 1.00,
        "fish_model": "s3-pro",
        "openai_voice": "sage",
        "openai_instructions": "Warm, softly voiced, deeply grounded late-night relationship storytelling with natural pauses and rising-falling cadence.",
    },
    "relationship_male": {
        "voice_id": RELATIONSHIP_MALE_FISH_VOICE_ID,
        "speed": 1.00,
        "fish_model": "s3-pro",
        "openai_voice": "ash",
        "openai_instructions": "Deep, warm, calm, grounded male voice speaking gently in a quiet late-night conversation.",
    },
    "relationship_duet": {
        "voice_id": [RELATIONSHIP_FISH_VOICE_ID, RELATIONSHIP_MALE_FISH_VOICE_ID],
        "speed": 1.00,
        "fish_model": "s3-pro",
        "openai_voice": "sage",
        "openai_instructions": "Warm, calm, emotionally nuanced late-night relationship storytelling with unhurried pauses.",
    },
}


# 6-beat cinematic emotional arc for Fish Audio S3 Pro storytelling (prevents flat monotone & adds real pauses!)
STORY_ARC_TONES = [
    "[Warm, calm, intimate, unhurried]",
    "[reflective, slower pace, gentle warmth]",
    "[Quiet, low, softly voiced, a little breathy, not whispering]",
    "[soft, tender, slight pause]",
    "[reflective, unhurried, gentle emotional weight]",
    "[brief pause, quiet, low, deeply grounded with a gentle falling ending]",
]


def enhance_storytelling_pacing(beats: list[dict], preserve_speakers: bool = False) -> str:
    """
    Format relationship storytelling beats for Fish Audio S3 Pro with:
      1. Natural paragraph breaks (`\\n\\n`) + `[short pause]` breathing between sentences/beats (never rushed!).
      2. Varied rising-falling emotional inflection across beats (never repeating flat tags back-to-back).
      3. Homograph protection (e.g. `a little tear` -> `a little rip` so TTS never says teardrop).
    """
    import re as _re

    formatted: list[str] = []
    seen_tones: list[str] = []
    n = max(1, len(beats))
    for i, b in enumerate(beats):
        sp = str(b.get("spoken", "")).strip()
        if not sp:
            continue
        if not preserve_speakers:
            sp = _re.sub(r"<\|speaker:\d+\|>\s*", "", sp).strip()

        # Homograph fix: noun 'a [small/little/tiny] tear' (rip in paper/fabric) -> 'rip'
        sp = _re.sub(r"\b(a\s+(?:small|little|tiny)\s+)tear\b", r"\1rip", sp, flags=_re.IGNORECASE)

        # Ensure emotional inflection varies across beats (replace repeated identical tone tags with arc progression)
        m_tag = _re.match(r"^(?:<\|speaker:\d+\|>\s*)?(\[[^\]]+\])", sp)
        arc_tone = STORY_ARC_TONES[min(i, len(STORY_ARC_TONES) - 1)] if i < n - 1 else STORY_ARC_TONES[-1]
        if m_tag:
            cur_tone = m_tag.group(1).strip().lower()
            if seen_tones and cur_tone == seen_tones[-1]:
                sp = sp[: m_tag.start(1)] + arc_tone + sp[m_tag.end(1) :]
                seen_tones.append(arc_tone.lower())
            else:
                seen_tones.append(cur_tone)
        else:
            if preserve_speakers and sp.startswith("<|speaker:"):
                sp = _re.sub(r"^(<\|speaker:\d+\|>\s*)", rf"\1{arc_tone} ", sp, count=1)
            else:
                sp = f"{arc_tone} {sp}"
            seen_tones.append(arc_tone.lower())

        # Insert one natural breathing [short pause] between sentences inside longer beats (if no pause tag yet)
        if "[short pause]" not in sp.lower() and "[pause]" not in sp.lower() and "[brief pause" not in sp.lower():
            # Add gentle pause after the first sentence boundary if there are >= 2 sentences
            sp = _re.sub(r"([.?!][\"”]?)\s+(?=[A-Z\"“])", r"\1 [short pause] ", sp, count=1)

        formatted.append(sp)

    return "\n\n".join(formatted)


def _apply_tempo(mp3_path: Path, speed: float) -> None:
    """Trim dead leading silence (start at 0.00s), apply pitch-preserving atempo, and master at 48kHz."""
    tmp_out = mp3_path.with_suffix(".tempo.mp3")
    filters = ["silenceremove=start_periods=1:start_duration=0.02:start_threshold=-45dB"]
    if abs(speed - 1.0) >= 0.01:
        filters.append(f"atempo={speed:.2f}")
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error",
        "-i", str(mp3_path),
        "-af", ",".join(filters),
        "-ar", "48000", "-c:a", "libmp3lame", "-b:a", "256k",
        str(tmp_out),
    ], check=True)
    tmp_out.replace(mp3_path)


def synthesize_voiceover(
    drama3_text: str,
    out_mp3: Path,
    voice_id: str | list[str] | None = None,
    fish_model: str | None = None,
    speed: float | None = None,
    profile: str | None = None,
) -> dict:
    """Generate MP3 voiceover using Fish Audio S3 Pro (supports [bracket] cues & multi-speaker reference_id arrays) or direct OpenAI TTS."""
    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    fish_key = os.environ.get("FISH_API_KEY", "").strip()
    openai_key = os.environ.get("OPENAI_API_KEY", "").strip()
    prof = VOICE_PROFILES.get(profile or "", {})
    force_openai = (prof.get("provider") == "openai") and voice_id is None
    raw_vid = voice_id if voice_id is not None else (prof.get("voice_id") or os.environ.get("FISH_VOICE_ID") or DEFAULT_FISH_VOICE_ID)
    vid: str | list[str] = [v.strip() for v in raw_vid] if isinstance(raw_vid, list) else str(raw_vid).strip()
    model_hdr = (fish_model or prof.get("fish_model") or os.environ.get("FISH_MODEL") or "s3-pro").strip()
    tempo = float(
        speed
        if speed is not None
        else (prof["speed"] if "speed" in prof else os.environ.get("VOICE_SPEED", "1.12"))
    )

    if fish_key and not force_openai:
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
                "model": model_hdr,
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                audio_bytes = resp.read()
            out_mp3.write_bytes(audio_bytes)
            _apply_tempo(out_mp3, tempo)
            return {
                "provider": "fish_audio",
                "model": model_hdr,
                "voice_id": vid,
                "speed": tempo,
                "utf8_bytes": len(drama3_text.encode("utf-8")),
                "file_bytes": out_mp3.stat().st_size,
            }
        except urllib.error.HTTPError as e:
            print(f"[Voice] Fish Audio HTTP {e.code}, falling back to OpenAI TTS: {e.read().decode('utf-8', errors='replace')}")

    if not openai_key:
        raise RuntimeError("Neither FISH_API_KEY nor OPENAI_API_KEY is available for TTS.")

    # Clean speaker tags & bracketed stage directions before fallback OpenAI TTS
    import re
    clean_text = re.sub(r"<\|[^|]+\|>", "", drama3_text)
    clean_text = re.sub(r"\[[^\]]+\]", "", clean_text)
    clean_text = re.sub(r"</?[a-z]+>", "", clean_text).strip()
    oa_voice = prof.get("openai_voice", "onyx")
    oa_instr = prof.get("openai_instructions", "Crisp, energetic tech creator tone for an Instagram Reel.")
    payload = {
        "model": "gpt-4o-mini-tts",
        "voice": oa_voice,
        "input": clean_text,
        "instructions": oa_instr,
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
    return {
        "provider": "openai",
        "model": "gpt-4o-mini-tts",
        "voice": oa_voice,
        "speed": tempo,
        "file_bytes": out_mp3.stat().st_size,
    }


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
    "found", "reported", "moving", "just", "won't", "don't", "didn't",
}

CAPTION_STOPWORDS = {
    "a", "an", "the", "and", "or", "but", "nor", "so", "yet",
    "to", "of", "in", "on", "at", "by", "for", "from", "with", "into", "onto",
    "as", "if", "that", "which", "who", "while", "when", "where", "than",
    "is", "are", "was", "were", "be", "been", "being", "will", "would", "can",
    "it", "its", "they", "them", "their", "we", "our", "you", "your", "this",
    "these", "those", "there", "there's", "here", "just", "very", "own", "up",
    "out", "about", "also", "have", "has", "had", "do", "does", "did", "what",
}


def build_caption_chunks(words: list[dict], max_words: int = 4, max_chars: int = 28) -> list[dict]:
    """
    Group word-level timestamps into natural, broadcast-quality subtitle chunks:
    - Always breaks at sentence/clause punctuation (. , ; : ? ! —) or voice pauses >= 0.28s
    - Never leaves dangling articles/prepositions/conjunctions/possessives/verbs at the end
    - Merges 1-word or 2-word orphan tails like "of 2027." cleanly back onto their parent phrase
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
        elif ends_punct or gap >= 0.28:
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

    # Merge tiny 1-word (or short 2-word prepositional tail like "of 2027.") orphans cleanly
    merged: list[list[dict]] = []
    for ch in chunks:
        first_clean = re.sub(r"[^a-z0-9']", "", ch[0]["w"].lower())
        is_short_prep_tail = len(ch) == 2 and first_clean in {"of", "to", "in", "on", "for", "by", "at"} and cur_chars(ch) <= 10
        if (
            (len(ch) == 1 or is_short_prep_tail)
            and merged
            and not re.search(r"[.!?]$", merged[-1][-1]["w"])
            and cur_chars(merged[-1]) + 1 + cur_chars(ch) <= 34
        ):
            merged[-1].extend(ch)
        else:
            merged.append(ch)

    result: list[dict] = []
    for idx, ch in enumerate(merged):
        start_t = ch[0]["s"]
        end_t = merged[idx + 1][0]["s"] if idx + 1 < len(merged) else round(ch[-1]["e"] + 0.35, 2)
        result.append({
            "s": start_t,
            "e": round(max(ch[-1]["e"], end_t), 2),
            "words": ch,
        })
    return result


def align_beats_and_captions(
    beats: list[dict],
    whisper_json_path: Path,
    keywords: list[str] | None = None,
    handle_fix: str = "@agentkystr",
) -> dict:
    """
    V3.1 Beat-Locked Alignment Engine (100% Audio-Visual Sync, Zero Desync Forever):
    1. Aligns the ORIGINAL punctuated & hyphenated script tokens (preserving `post-quantum`, `U.S.`, `,`, `?`, `—`)
       directly onto Whisper's exact word-level millisecond timestamps.
    2. Computes exact `beat_starts[k]` from the first spoken word of Beat `k`.
    3. Builds Beat-Contained, Phrase-Aware Caption Chunks (never straddling two beats!)
       with semantic `kw: true/false` flags so ONLY true keywords pop in emerald (NEVER `the/of/and/to`).
    4. Guarantees at least 2.2s hold on the final CTA beat + clean ending tail.
    """
    import re
    data = json.loads(whisper_json_path.read_text(encoding="utf-8"))
    raw_whisper = data.get("words", [])
    audio_dur = float(data.get("duration", 18.0))

    # Build normalized Whisper flat stream
    w_stream: list[dict] = []
    for w in raw_whisper:
        txt = (w.get("word") or "").strip()
        if not txt:
            continue
        w_stream.append({
            "norm": re.sub(r"[^a-z0-9]", "", txt.lower()),
            "s": float(w["start"]),
            "e": float(w["end"]),
        })

    kw_set: set[str] = set()
    for kw in (keywords or []):
        for part in re.split(r"[\s/,]+", kw.lower()):
            cl = re.sub(r"[^a-z0-9-]", "", part)
            if cl and cl not in CAPTION_STOPWORDS and len(cl) >= 2:
                kw_set.add(cl)
                for sub in cl.split("-"):
                    if sub and sub not in CAPTION_STOPWORDS and len(sub) >= 3:
                        kw_set.add(sub)

    def is_keyword_token(tok: str) -> bool:
        cl = re.sub(r"[^a-z0-9-]", "", tok.lower())
        if not cl or cl in CAPTION_STOPWORDS:
            return False
        if cl in kw_set or any(sub in kw_set for sub in cl.split("-") if len(sub) >= 3):
            return True
        if any(ch.isdigit() for ch in cl):
            return True
        if tok.startswith("@"):
            return True
        return False

    # Tokenize each beat cleanly while keeping hyphens & trailing punctuation intact
    beat_word_lists: list[list[dict]] = []
    w_ptr = 0
    last_e = 0.0

    for b_idx, beat in enumerate(beats):
        clean_spoken = re.sub(r"<\|[^|]+\|>", "", beat.get("spoken", ""))
        clean_spoken = re.sub(r"\[[^\]]+\]", "", clean_spoken)
        clean_spoken = re.sub(r"</?[a-z]+>", "", clean_spoken)
        # Collapse "Agent Kystr" into "@agentkystr" cleanly in display text while consuming 2 Whisper words
        clean_spoken = re.sub(r"\bAgent\s+Kystr\b", handle_fix, clean_spoken, flags=re.IGNORECASE)
        tokens = [t.strip() for t in clean_spoken.split() if t.strip() and not re.fullmatch(r"[—–-]+", t.strip())]

        aligned_beat_words: list[dict] = []
        for tok in tokens:
            # Expand hyphenated words or handle into expected whisper sub-parts for monotonic matching
            if tok.lower().startswith("@agentkystr"):
                sub_norms = ["agent", "kystr"]
            else:
                parts = [re.sub(r"[^a-z0-9]", "", p.lower()) for p in re.split(r"[-—–/]", tok)]
                sub_norms = [p for p in parts if p]
                if not sub_norms:
                    sub_norms = [re.sub(r"[^a-z0-9]", "", tok.lower())]

            matched_start = None
            matched_end = None
            for sn in sub_norms:
                if not sn:
                    continue
                # Look ahead up to 6 whisper tokens for monotonic match
                found_idx = None
                for look in range(w_ptr, min(w_ptr + 6, len(w_stream))):
                    wn = w_stream[look]["norm"]
                    if not wn:
                        continue
                    if wn == sn or (len(sn) >= 4 and (wn.startswith(sn[:4]) or sn.startswith(wn[:4]))):
                        found_idx = look
                        break
                if found_idx is not None:
                    if matched_start is None:
                        matched_start = w_stream[found_idx]["s"]
                    matched_end = w_stream[found_idx]["e"]
                    w_ptr = found_idx + 1

            if matched_start is None:
                # Graceful fallback: consume next whisper token if available or interpolate
                if w_ptr < len(w_stream):
                    matched_start = w_stream[w_ptr]["s"]
                    matched_end = w_stream[w_ptr]["e"]
                    w_ptr += 1
                else:
                    matched_start = last_e + 0.04
                    matched_end = matched_start + 0.22

            matched_start = max(last_e, matched_start)
            matched_end = max(matched_start + 0.08, matched_end)
            last_e = matched_end

            aligned_beat_words.append({
                "w": tok,
                "s": round(matched_start, 2),
                "e": round(matched_end, 2),
                "kw": is_keyword_token(tok),
            })

        beat_word_lists.append(aligned_beat_words)

    # Compute exact sentence-locked beat start times
    beat_starts: list[float] = []
    for b_idx, b_words in enumerate(beat_word_lists):
        if b_idx == 0:
            beat_starts.append(0.0)
        elif b_words:
            prev_t = beat_starts[-1]
            beat_starts.append(round(max(prev_t + 0.8, b_words[0]["s"]), 2))
        else:
            beat_starts.append(round(beat_starts[-1] + 2.5, 2))

    # Guarantee final CTA beat holds at least 2.3s + clean 0.8s tail after last word
    final_word_end = max([w["e"] for bw in beat_word_lists for w in bw] or [audio_dur])
    total_duration = round(max(audio_dur + 0.85, final_word_end + 0.85, beat_starts[-1] + 2.4), 2)

    # Build Beat-Contained Caption Chunks so captions NEVER bleed across a beat cut!
    all_chunks: list[dict] = []
    for b_idx, b_words in enumerate(beat_word_lists):
        if not b_words:
            continue
        beat_end = beat_starts[b_idx + 1] if b_idx + 1 < len(beat_starts) else total_duration
        sub_chunks = build_caption_chunks(b_words, max_words=4, max_chars=28)
        for ci, ch in enumerate(sub_chunks):
            ch["beat"] = b_idx
            if ci == len(sub_chunks) - 1:
                ch["e"] = round(min(beat_end, max(ch["words"][-1]["e"] + 0.25, ch["e"])), 2)
            all_chunks.append(ch)

    return {
        "beat_starts": beat_starts,
        "transition_times": beat_starts[1:],
        "caption_chunks": all_chunks,
        "duration": total_duration,
        "beat_words": beat_word_lists,
    }

